"""Solve DK-118 hours with pandapower (used by make_dataset.py and ood/make_ood.py).

The solver-independent part (fleet, Energinet hour, HVDC, Q limits) comes from
inputs.py. pandapower then models
  - wind/solar     -> sgen (PQ) whose Q follows the Q(V) curve,
  - synchronous    -> gen (PV) with Q limits; at a limit it becomes a fixed-Q sgen (PQ),
                      condensers likewise with P = 0,
  - slack unit     -> ext_grid; at its Q limit its voltage is freed,
  - HVDC stations  -> fixed sgen injections (import > 0, export < 0).

Every step runs pandapower's Newton-Raphson AC power flow. Around it, Newton steps on the
wind/solar Q (and on the slack voltage when the slack sits at a Q limit) use dV/dQ from the AC
Jacobian, so Q(V) and V are solved together. PV units switch to PQ at a Q limit and switch back
when their voltage ends on the wrong side of the setpoint (pandapower's enforce_q_lims only
switches one way, which can leave a unit wrongly limited).

pandapower's own DERController (Q(V) curve, damped fixed point) diverges here with its default
damping: the curve is steep (full Q over 0.05 pu) compared with the grid's voltage sensitivity.
With damping 10 it reaches the same Q(V) point (checked in history/01_data_generation).
"""
from pathlib import Path
import copy
import functools
import json
import sys
import time
from types import SimpleNamespace
import numpy as np
import pandas as pd
import pandapower as pp
from pandapower.converter.pypower.from_ppc import from_ppc
try:
    from threadpoolctl import threadpool_limits
except ImportError:  # optional, only a speed-up
    threadpool_limits = None

HERE = Path(__file__).resolve().parent          # .../2_data_generation/pipeline
sys.path.insert(0, str(HERE))
from inputs import load, hour  # noqa: E402
from source_data import ZONES, sha  # noqa: E402

BASE_MVA = 100.0
QV_TOL_MVAR = 1e-5        # |Q - curve(V)| for every wind/solar unit, and slack |Q - limit|
Q_LIMIT_TOL_MVAR = 1e-4   # a PV unit beyond its limit by more than this is switched to PQ
V_SIDE_TOL_PU = 1e-6      # a limited unit this far on the wrong side of Vset is switched back
LOSS_TOL_MW = 1e-6        # zonal loss change between power flows (loss closure)
NR_MAX_ITERATION = 50     # pandapower's default (10) is too few for the first, flat-start runs
MAX_STEPS = 60            # power flows per phase
MAX_DV_PU = 0.03          # largest predicted voltage change per Newton step
QV_POINTS = ["qv_v1", "qv_v2", "qv_v3", "qv_v4"]  # dk_units columns: full injection, dead band, full absorption


def build_grid(env):
    """IEEE-118 lines, transformers and shunts as a pandapower net (no loads or units yet)."""
    ppc = {"version": "2", "baseMVA": BASE_MVA, "bus": env["bus"].copy(), "gen": env["gen"].copy(),
           "branch": env["branch"].copy()}
    net = from_ppc(ppc, f_hz=50)
    for table in ("load", "sgen", "gen", "ext_grid"):
        net[table] = net[table].drop(net[table].index)
    net["ybus"] = matrices(env).y  # MATPOWER bus order = pandapower bus index (from_ppc keeps BUS_I)
    return net


def matrices(env):
    """Ybus, Yf, Yt of the MATPOWER case (standard pi model, taps and shifts) and the other arrays
    discover_dk's export_data.arrays reads from its solver."""
    bus, br = env["bus"], env["branch"]
    n, nb, f, t = len(bus), len(br), br[:, 0].astype(int), br[:, 1].astype(int)
    ys = br[:, 10] / (br[:, 2] + 1j * br[:, 3])
    tap = np.where(br[:, 8] == 0, 1.0, br[:, 8]) * np.exp(1j * np.radians(br[:, 9]))
    ytt = ys + 0.5j * br[:, 10] * br[:, 4]
    yff, yft, ytf = ytt / (tap * np.conj(tap)), -ys / np.conj(tap), -ys / tap
    yf, yt, k = np.zeros((nb, n), complex), np.zeros((nb, n), complex), np.arange(nb)
    yf[k, f], yf[k, t], yt[k, f], yt[k, t] = yff, yft, ytf, ytt
    cf, ct = np.zeros((nb, n)), np.zeros((nb, n))
    cf[k, f], ct[k, t] = 1, 1
    y = cf.T @ yf + ct.T @ yt + np.diag((bus[:, 4] + 1j * bus[:, 5]) / BASE_MVA)
    gb = env["gen"][:, 0].astype(int)
    cg = np.zeros((n, len(gb)))
    cg[gb, np.arange(len(gb))] = 1
    return SimpleNamespace(s=BASE_MVA, y=y, yf=yf, yt=yt, f=f, t=t, cg=cg, costs=env["cost"])


def hour_loads(env, data, loss_mw=(0.0, 0.0)):
    """Bus loads in MW/Mvar, HVDC excluded, as in discover_dk: the measured gross consumption of
    each zone minus that zone's AC losses is delivered to its buses in fixed shares."""
    zone = np.where(env["zones"] == "DK1", 0, 1)
    delivered = data["gross"] - np.asarray(loss_mw)
    return data["wp"] * delivered[zone], data["wq"] * (delivered * data["qratio"])[zone]


def zone_losses(net):
    """AC losses per zone (DK1, DK2): branch losses split half to each end's zone, shunt losses to
    the bus's zone (discover_dk's PowerFlow.physics)."""
    zone, loss = net["zone_index"], np.zeros(2)
    # from_ppc turns two IEEE-118 branches (85-86, 67-115: tap 1 across voltage levels) into impedances
    for table, a, b in (("line", "from_bus", "to_bus"), ("trafo", "hv_bus", "lv_bus"), ("impedance", "from_bus", "to_bus")):
        pl = net[f"res_{table}"].pl_mw.to_numpy()
        np.add.at(loss, zone[net[table][a].to_numpy()], pl / 2)
        np.add.at(loss, zone[net[table][b].to_numpy()], pl / 2)
    np.add.at(loss, zone[net.shunt.bus.to_numpy()], net.res_shunt.p_mw.to_numpy())
    return loss


def _close_losses(net):
    """Move the loads to gross minus the losses of the last power flow; returns the loss change."""
    closure = net["loss_closure"]
    loss = zone_losses(net)
    change = float(np.abs(loss - closure["loss_mw"]).max())
    closure["loss_mw"] = loss
    pd_mw, qd_mvar = hour_loads(closure["env"], closure["data"], loss)
    b = net.load.bus.to_numpy()
    net.load["p_mw"], net.load["q_mvar"] = pd_mw[b], qd_mvar[b]
    return change


def build_hour(base, env, data, config, loss_closure=True):
    """One Energinet hour as a pandapower net; every wind/solar unit follows its Q(V) curve.

    loss_closure=True: loads follow gross consumption minus the solved AC losses, so
    every unit, the slack included, produces exactly its measured share. False: loads are the
    gross consumption and the slack covers the losses, as in a conventional power flow."""
    net = copy.deepcopy(base)
    reg, gen, btype = env["registry"], env["gen"], env["bus"][:, 1].astype(int)
    vset, points = config["volt_var"]["voltage_setpoint"], list(config["volt_var"]["v_points"])

    net["zone_index"] = np.where(env["zones"] == "DK1", 0, 1)
    if loss_closure:
        net["loss_closure"] = {"env": {"zones": env["zones"]}, "loss_mw": np.zeros(2),
                               "data": {k: data[k] for k in ("gross", "wp", "wq", "qratio")}}
    pd_mw, qd_mvar = hour_loads(env, data)
    b = np.flatnonzero((data["wp"] != 0) | (data["wq"] != 0))
    pp.create_loads(net, b, p_mw=pd_mw[b], q_mvar=qd_mvar[b], name=[f"load {k + 1}" for k in b])
    b = np.flatnonzero((data["foreign_p"] != 0) | (data["foreign_q"] != 0))
    pp.create_sgens(net, b, p_mw=data["foreign_p"][b], q_mvar=data["foreign_q"][b], type="HVDC",
                    name=[f"HVDC {k + 1}" for k in b])

    g = np.flatnonzero(gen[:, 7] > 0)
    u = pd.DataFrame({"bus": gen[g, 0].astype(int), "technology": reg.technology.to_numpy()[g],
                      "p_set_mw": data["nominal_pg"][g], "q_min_mvar": data["q_min"][g],
                      "q_max_mvar": data["q_max"][g]}, index=pd.Index(g, name="gen"))
    u["name"] = [f"{t} {k} @ IEEE {b + 1}" for t, k, b in zip(u.technology, u.index, u.bus)]
    u["role"] = np.select([btype[u.bus] == 3, u.technology.isin(["wind", "solar"]), btype[u.bus] == 2],
                          ["slack", "volt_var", "pv"], "fixed_q")
    u["element"] = u.role.map({"slack": "ext_grid", "volt_var": "sgen", "pv": "gen", "fixed_q": "sgen"})
    u["pp_index"], u["at_limit_sgen"] = -1, -1

    s = u[u.role == "slack"].iloc[0]
    u.loc[s.name, "pp_index"] = pp.create_ext_grid(net, bus=s.bus, vm_pu=vset, va_degree=0., min_q_mvar=s.q_min_mvar,
                                                   max_q_mvar=s.q_max_mvar, name=s["name"])
    r = u[u.role == "volt_var"]
    u.loc[r.index, "pp_index"] = pp.create_sgens(net, r.bus, p_mw=r.p_set_mw, q_mvar=0., sn_mva=reg.p_rated_mw.to_numpy()[r.index],
                                                 type=r.technology.to_numpy(), name=r["name"].to_numpy())
    r = u[u.role == "pv"]
    u.loc[r.index, "pp_index"] = pp.create_gens(net, r.bus, p_mw=r.p_set_mw, vm_pu=vset, min_q_mvar=r.q_min_mvar,
                                                max_q_mvar=r.q_max_mvar, name=r["name"].to_numpy())
    # the same units as fixed-Q injections, switched in while they sit at a Q limit
    u.loc[r.index, "at_limit_sgen"] = pp.create_sgens(net, r.bus, p_mw=r.p_set_mw, q_mvar=0., in_service=False,
                                                      type=[f"{t} at Q limit" for t in r.technology], name=r["name"].to_numpy())
    r = u[u.role == "fixed_q"]  # synchronous units without voltage control
    if len(r):
        u.loc[r.index, "pp_index"] = pp.create_sgens(net, r.bus, p_mw=r.p_set_mw, q_mvar=data["q_fixed"][r.index],
                                                     type=r.technology.to_numpy(), name=r["name"].to_numpy())
    u[QV_POINTS] = points  # each wind/solar unit's own Q(V) voltage points; set_qv_centres can move them
    net["dk_units"] = u
    # the slack's setpoint is kept here because solve() moves ext_grid.vm_pu while the slack is Q-limited;
    # the PV units' setpoints are their own net.gen.vm_pu
    net["slack_vset_pu"] = float(vset)
    return net


def set_voltage_setpoints(net, setpoints):
    """Own voltage setpoint per voltage-controlling unit, {0-based bus: pu}; the slack's included.
    Buses not listed keep config['volt_var']['voltage_setpoint']."""
    for b, v in setpoints.items():
        if b == int(net.ext_grid.bus.iat[0]):
            net["slack_vset_pu"] = float(v)
            net.ext_grid["vm_pu"] = float(v)
        else:
            net.gen.loc[net.gen.bus == b, "vm_pu"] = float(v)


def set_qv_centres(net, centres):
    """Move each wind/solar unit's Q(V) curve so its dead band is centred on its own voltage,
    {0-based bus: pu}; the curve keeps its shape."""
    u = net["dk_units"]
    for b, centre in centres.items():
        rows = u.index[(u.role == "volt_var") & (u.bus == b)]
        mid = u.loc[rows, QV_POINTS[1:3]].mean(axis=1).to_numpy()[:, None]
        u.loc[rows, QV_POINTS] = u.loc[rows, QV_POINTS].to_numpy() + (float(centre) - mid)


def voltage_opf(env, data, config, vmin=0.98, vmax=1.04):
    """One hour's loss-minimising voltage OPF (pandapower runopp): every unit's P is fixed to its
    Energinet value, and the OPF chooses the voltages of the synchronous units, condensers, slack
    and wind/solar within [vmin, vmax] and their Q limits. Minimising the slack's P = minimising
    losses (a unit cost of 1 on the slack's MW). Returns setpoints {bus: pu} for the voltage-holding
    units (slack included) and curve centres {bus: pu} for wind/solar, with losses_mw and converged."""
    net = build_hour(build_grid(env), env, data, config, loss_closure=False)
    u = net["dk_units"]
    net.gen["controllable"] = True
    net.gen["min_p_mw"] = net.gen["max_p_mw"] = net.gen["p_mw"]       # P fixed; only the voltage is free
    net.ext_grid["controllable"] = True
    net.ext_grid["min_p_mw"], net.ext_grid["max_p_mw"] = -1e4, 1e4
    net.sgen["controllable"] = False                                  # HVDC fixed
    re = u[u.role == "volt_var"]                                      # wind/solar: P fixed, Q free in its band
    net.sgen.loc[re.pp_index, "controllable"] = True
    net.sgen.loc[re.pp_index, "min_p_mw"] = net.sgen.loc[re.pp_index, "max_p_mw"] = net.sgen.loc[re.pp_index, "p_mw"]
    net.sgen.loc[re.pp_index, "min_q_mvar"] = re.q_min_mvar.to_numpy()
    net.sgen.loc[re.pp_index, "max_q_mvar"] = re.q_max_mvar.to_numpy()
    net.bus["min_vm_pu"], net.bus["max_vm_pu"] = vmin, vmax
    net.line["max_loading_percent"] = net.trafo["max_loading_percent"] = 1e4  # flows are set by the data
    pp.create_poly_cost(net, net.ext_grid.index[0], "ext_grid", cp1_eur_per_mw=1.0)
    try:
        pp.runopp(net, init="flat", calculate_voltage_angles=True)
    except Exception as error:
        return {"converged": False, "error": f"{type(error).__name__}: {error}"}
    vm = net.res_bus.vm_pu
    setpoints = {int(b): float(vm.at[b]) for b in list(net.gen.bus) + [int(net.ext_grid.bus.iat[0])]}
    p1, p2, p3, p4 = config["volt_var"]["v_points"]
    mid = (p2 + p3) / 2
    centres = {}
    for _, row in re.iterrows():
        v, q = float(vm.at[row.bus]), float(net.res_sgen.q_mvar.at[row.pp_index])
        if q < -1e-6 and row.q_min_mvar < 0:      # absorbing: on the right slope of its curve
            centres[int(row.bus)] = v - (p3 - mid) - (p4 - p3) * min(q / row.q_min_mvar, 1.0)
        elif q > 1e-6 and row.q_max_mvar > 0:     # injecting: on the left slope
            centres[int(row.bus)] = v + (mid - p2) + (p2 - p1) * min(q / row.q_max_mvar, 1.0)
        else:                                      # inside the dead band
            centres[int(row.bus)] = v
    return {"converged": True, "setpoints": setpoints, "curve_centres": centres,
            "losses_mw": float(net.res_line.pl_mw.sum() + net.res_trafo.pl_mw.sum() + net.res_impedance.pl_mw.sum())}


def voltage_schedule(env, config, hours, vmin=0.98, vmax=1.04, round_centres=True, log_every=50):
    """A fixed voltage schedule for the fleet: run voltage_opf over many hours and take, per unit,
    the median of its OPF voltages (setpoints) and curve centres. Centres are rounded to 0.01 pu and
    kept in [0.95, 1.05] (Energinet NC RfG). Returns {setpoints, curve_centres, opf: DataFrame}."""
    rows, setp, cent = [], {}, {}
    for k, ts in enumerate(hours):
        info = voltage_opf(env, hour(env, pd.Timestamp(ts), config), config, vmin, vmax)
        rows.append({"hour_utc": pd.Timestamp(ts).isoformat(), "converged": info["converged"],
                     "losses_mw": info.get("losses_mw")})
        if info["converged"]:
            for b, v in info["setpoints"].items():
                setp.setdefault(b, []).append(v)
            for b, v in info["curve_centres"].items():
                cent.setdefault(b, []).append(v)
        if log_every and k % log_every == 0:
            print(f"OPF {k + 1}/{len(hours)}", flush=True)
    setpoints = {b: float(np.median(v)) for b, v in setp.items()}
    centres = {b: float(np.median(v)) for b, v in cent.items()}
    if round_centres:
        centres = {b: float(np.clip(round(v, 2), 0.95, 1.05)) for b, v in centres.items()}
    return {"setpoints": setpoints, "curve_centres": centres, "opf": pd.DataFrame(rows)}


def qv_curve(vm, points, qmin, qmax):
    """discover_dk's Q(V) law (power_flow.curve) and its slope dQ/dV in Mvar per pu.
    points: the four voltages, shared (4,) or per unit (n, 4)."""
    a, b, c, d = np.asarray(points, float).T
    low, high = (b - vm) / (b - a), (vm - c) / (d - c)
    q = qmax * np.clip(low, 0, 1) + qmin * np.clip(high, 0, 1)
    slope = -qmax / (b - a) * ((low > 0) & (low < 1)) + qmin / (d - c) * ((high > 0) & (high < 1))
    return q, slope


def sensitivities(net, q_buses, pq):
    """At the current operating point, from the AC Jacobian (MATPOWER dSbus/dV):
    dVm[q_buses] per Mvar injected at q_buses and per pu of slack voltage, and the same for slack Q.
    pq marks the buses whose voltage is free (no PV unit holding it, not the slack)."""
    y = net["ybus"]
    v = net.res_bus.vm_pu.sort_index().to_numpy() * np.exp(1j * np.radians(net.res_bus.va_degree.sort_index().to_numpy()))
    i, vn = y @ v, v / np.abs(v)
    ds_dvm = v[:, None] * np.conj(y * vn[None, :]) + np.diag(np.conj(i) * vn)
    ds_dva = 1j * v[:, None] * np.conj(np.diag(i) - y * v[None, :])
    s = int(net.ext_grid.bus.iat[0])
    pvpq, pq = np.setdiff1d(np.arange(len(v)), [s]), np.flatnonzero(pq)
    jac = np.block([[ds_dva[np.ix_(pvpq, pvpq)].real, ds_dvm[np.ix_(pvpq, pq)].real],
                    [ds_dva[np.ix_(pq, pvpq)].imag, ds_dvm[np.ix_(pq, pq)].imag]])
    rows = len(pvpq) + np.searchsorted(pq, q_buses)
    rhs = np.zeros((len(jac), len(q_buses) + 1))
    rhs[rows, np.arange(len(q_buses))] = 1.0 / BASE_MVA                         # +1 Mvar injected
    rhs[:, -1] = -np.r_[ds_dvm[pvpq, s].real, ds_dvm[pq, s].imag]                # +1 pu slack voltage
    dx = np.linalg.solve(jac, rhs)
    dq_slack = BASE_MVA * (np.r_[ds_dva[s, pvpq].imag, ds_dvm[s, pq].imag] @ dx)
    dq_slack[-1] += BASE_MVA * ds_dvm[s, s].imag
    return dx[rows], dq_slack


def _set_state(net, units, q_re, v_slack, limited):
    re, pv = units["re"], units["pv"]
    net.sgen.loc[re.pp_index, "q_mvar"] = q_re
    net.ext_grid.vm_pu = v_slack
    side = np.array([limited[g] for g in pv.index])
    net.gen.loc[pv.pp_index, "in_service"] = side == ""
    net.sgen.loc[pv.at_limit_sgen, "in_service"] = side != ""
    net.sgen.loc[pv.at_limit_sgen, "q_mvar"] = np.where(side == "max", pv.q_max_mvar, pv.q_min_mvar)


def _switch(net, units, limited, slack, q_limits, slack_q_limits):
    """Update the PV/PQ active set; True if anything changed."""
    pv, changed = units["pv"], False
    vm = net.res_bus.vm_pu
    if q_limits:
        for g, row in pv.iterrows():
            if limited[g] == "":
                q = net.res_gen.q_mvar.at[row.pp_index]
                side = "max" if q > row.q_max_mvar + Q_LIMIT_TOL_MVAR else "min" if q < row.q_min_mvar - Q_LIMIT_TOL_MVAR else ""
            else:  # at Qmax the voltage must sit at or below the unit's setpoint, at Qmin at or above
                vset = net.gen.vm_pu.at[row.pp_index]
                wrong = (vm.at[row.bus] > vset + V_SIDE_TOL_PU) if limited[g] == "max" else (vm.at[row.bus] < vset - V_SIDE_TOL_PU)
                side = "" if wrong else limited[g]
            changed |= side != limited[g]
            limited[g] = side
    if slack_q_limits:
        q, v, vset = float(net.res_ext_grid.q_mvar.iat[0]), float(net.ext_grid.vm_pu.iat[0]), slack["vset"]
        if slack["side"] == "":
            side = "max" if q > slack["qmax"] + Q_LIMIT_TOL_MVAR else "min" if q < slack["qmin"] - Q_LIMIT_TOL_MVAR else ""
        else:
            wrong = v > vset + V_SIDE_TOL_PU if slack["side"] == "max" else v < vset - V_SIDE_TOL_PU
            side = "" if wrong else slack["side"]
            if wrong:
                slack["v"] = vset
        changed |= side != slack["side"]
        slack["side"] = side
    return changed


def _one_blas_thread(fn):
    """Many BLAS threads make the small dense solves here ~100x slower (seen with OpenBLAS on Windows)."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if threadpool_limits is None:
            return fn(*args, **kwargs)
        with threadpool_limits(1, user_api="blas"):
            return fn(*args, **kwargs)
    return wrapper


@_one_blas_thread
def solve(net, q_limits=True, slack_q_limits=True):
    """Q(V) of every wind/solar unit, PV units within their Q limits and the slack within its own.

    Wind/solar start at Q = 0. A heavily importing hour can have no AC solution without their
    reactive support (the first power flow diverges), so then they start at full injection instead."""
    start = time.perf_counter()
    u = net["dk_units"]
    units = {"re": u[u.role == "volt_var"], "pv": u[u.role == "pv"]}
    info = {"converged": False, "power_flows": 0, "newton_steps": 0, "switches": 0}
    for name, q0 in (("Q=0", np.zeros(len(units["re"]))), ("Q=Qmax", units["re"].q_max_mvar.to_numpy())):
        limited = {g: "" for g in units["pv"].index}
        slack = {"side": "", "vset": net["slack_vset_pu"], "v": net["slack_vset_pu"], "qmin": float(net.ext_grid.min_q_mvar.iat[0]),
                 "qmax": float(net.ext_grid.max_q_mvar.iat[0])}
        _reset_loads(net)
        net.converged = False  # next power flow starts from scratch, not from the failed attempt
        info["start"] = name
        try:
            _iterate(net, units, q0, limited, slack, q_limits, slack_q_limits, info)
            info["converged"] = True
            info.pop("error", None)
            break
        except Exception as error:  # keep failed hours, like discover_dk does
            info["error"] = f"{type(error).__name__}: {error}"
    info.update(slack_q_limited=slack["side"], slack_vm_pu=float(slack["v"]),
                runtime_s=time.perf_counter() - start)
    if info["converged"]:
        info["loss_dk1_mw"], info["loss_dk2_mw"] = zone_losses(net)
    return info


def _reset_loads(net):
    if "loss_closure" in net:
        closure = net["loss_closure"]
        closure["loss_mw"] = np.zeros(2)
        pd_mw, qd_mvar = hour_loads(closure["env"], closure["data"])
        b = net.load.bus.to_numpy()
        net.load["p_mw"], net.load["q_mvar"] = pd_mw[b], qd_mvar[b]


def _iterate(net, units, q, limited, slack, q_limits, slack_q_limits, info):
    re, pv = units["re"], units["pv"]
    bus_re, qmin_re, qmax_re = re.bus.to_numpy(), re.q_min_mvar.to_numpy(), re.q_max_mvar.to_numpy()
    points_re = re[QV_POINTS].to_numpy()
    # Q(V) first with every unit holding its voltage: an all-Q = 0 start can sit far above 1.1 pu,
    # and switching units to their limits from there takes away the voltage support.
    for limits in (False, True):
        for _ in range(MAX_STEPS):
            _set_state(net, units, q, slack["v"], limited)
            pp.runpp(net, init="results" if net.converged else "auto", max_iteration=NR_MAX_ITERATION)
            info["power_flows"] += 1
            loss_change = _close_losses(net) if "loss_closure" in net else 0.0
            if limits and _switch(net, units, limited, slack, q_limits, slack_q_limits):
                info["switches"] += 1
                continue
            vm = net.res_bus.vm_pu.to_numpy()
            target, slope = qv_curve(vm[bus_re], points_re, qmin_re, qmax_re)
            residual = q - target
            if slack["side"]:
                residual = np.r_[residual, net.res_ext_grid.q_mvar.iat[0] - slack["q" + slack["side"]]]
            if np.abs(residual).max() < QV_TOL_MVAR and loss_change < LOSS_TOL_MW:
                break
            free = np.ones(len(vm), bool)
            free[pv.bus[pv.index.map(limited) == ""].to_numpy()] = False
            free[int(net.ext_grid.bus.iat[0])] = False
            dvm, dq_slack = sensitivities(net, bus_re, free)
            n = len(q) + bool(slack["side"])
            jac = np.eye(n)
            jac[:len(q), :n] -= slope[:, None] * dvm[:, :n]
            if slack["side"]:
                jac[-1] = dq_slack
            step = -np.linalg.solve(jac, residual)
            dv = np.r_[dvm[:, :n] @ step, step[len(q):]]
            step *= min(1.0, MAX_DV_PU / max(np.abs(dv).max(), 1e-12))
            q = q + step[:len(q)]
            if slack["side"]:
                slack["v"] += step[-1]
            info["newton_steps"] += 1
        else:
            raise RuntimeError(f"no convergence (phase {'with' if limits else 'without'} limits), "
                               f"max residual {np.abs(residual).max():.3g} Mvar")
        if not (q_limits or slack_q_limits):
            break


def unit_results(net):
    """P, Q and terminal voltage of every discover_dk generator row, read from its pandapower element."""
    u = net["dk_units"].copy()
    limited = np.array([e == "gen" and not net.gen.in_service.at[i] for e, i in zip(u.element, u.pp_index)])
    el = np.where(limited, "sgen", u.element)
    idx = np.where(limited, u.at_limit_sgen, u.pp_index)
    u["p_mw"] = [net[f"res_{e}"].p_mw.at[i] for e, i in zip(el, idx)]
    u["q_mvar"] = [net[f"res_{e}"].q_mvar.at[i] for e, i in zip(el, idx)]
    u["vm_pu"] = net.res_bus.vm_pu.loc[u.bus].to_numpy()
    at_max = np.isclose(u.q_mvar, u.q_max_mvar, atol=1e-4)
    at_min = np.isclose(u.q_mvar, u.q_min_mvar, atol=1e-4)
    regulating = u.element.isin(["gen", "ext_grid"])
    u["q_limit"] = np.where(regulating & at_max, "max", np.where(regulating & at_min, "min", ""))
    return u


def as_solution(net, env, data, info):
    """The solved hour in discover_dk's solution layout (power_flow.PowerFlow.solve), so that its
    snapshots and export_data.arrays (GridFM DataKit schema) work unchanged."""
    m, u = matrices(env), unit_results(net)
    v = net.res_bus.vm_pu.sort_index().to_numpy() * np.exp(1j * np.radians(net.res_bus.va_degree.sort_index().to_numpy()))
    sf, st = v[m.f] * np.conj(m.yf @ v) * BASE_MVA, v[m.t] * np.conj(m.yt @ v) * BASE_MVA
    pg, qg = data["nominal_pg"].copy(), np.zeros(len(env["gen"]))
    pg[u.index], qg[u.index] = u.p_mw, u.q_mvar
    pd_mw, qd_mvar = np.zeros(len(v)), np.zeros(len(v))
    np.add.at(pd_mw, net.load.bus.to_numpy(), net.load.p_mw.to_numpy())
    np.add.at(qd_mvar, net.load.bus.to_numpy(), net.load.q_mvar.to_numpy())
    types = env["bus"][:, 1].copy()
    regulated = types != 1
    regulated[u.bus[u.element.isin(["gen", "ext_grid"]) & (u.q_limit != "")]] = False
    types[(types == 2) & ~regulated] = 1
    return {"success": info["converged"], "mode": "volt_var", "runtime": info["runtime_s"], "v": v, "pg": pg, "qg": qg,
            "pd": pd_mw, "qd": qd_mvar, "loss_z": zone_losses(net), "pf": sf.real, "qf": sf.imag, "pt": st.real, "qt": st.imag,
            "regulated": regulated, "bus_types": types, "reference_fixed_q": bool(not regulated[int(net.ext_grid.bus.iat[0])]),
            "q_switched_buses": [int(b) for b in np.flatnonzero((env["bus"][:, 1] != 1) & ~regulated)]}


def checks(net):
    """Physical consistency of a solved hour, independent of discover_dk."""
    u = unit_results(net)
    re = u.role == "volt_var"
    law, _ = qv_curve(u.vm_pu[re].to_numpy(), u.loc[re, QV_POINTS].to_numpy(), u.q_min_mvar[re].to_numpy(),
                      u.q_max_mvar[re].to_numpy())
    reg = u.element.isin(["gen", "ext_grid"])
    vset = np.array([net.gen.vm_pu.at[i] if e == "gen" else net["slack_vset_pu"] for e, i in zip(u.element, u.pp_index)])
    # bounded voltage control: interior Q -> V = Vset, Qmax -> V <= Vset, Qmin -> V >= Vset
    wrong_side = reg & (((u.q_limit == "max") & (u.vm_pu > vset + 1e-6)) |
                        ((u.q_limit == "min") & (u.vm_pu < vset - 1e-6)) |
                        ((u.q_limit == "") & ~np.isclose(u.vm_pu, vset, atol=1e-6)))
    cap = np.maximum(u.q_min_mvar.abs(), u.q_max_mvar.abs())
    return {"max_qv_law_error_mvar": float(np.abs(u.q_mvar[re].to_numpy() - law).max()),
            "q_limit_violations": int(((u.q_mvar < u.q_min_mvar - 1e-4) | (u.q_mvar > u.q_max_mvar + 1e-4)).sum()),
            "voltage_control_inconsistent": int(wrong_side.sum()),
            "sync_units_at_q_limit": int((u.q_limit != "").sum()),
            "renewables_at_q_limit": int((re & (cap > 0) & (u.q_mvar.abs() >= 0.995 * cap)).sum()),
            "vm_min": float(net.res_bus.vm_pu.min()), "vm_max": float(net.res_bus.vm_pu.max())}


def budget_error(env, data, solution):
    """Largest zonal accounting error in MW (run_smoke's check): unit production against the measured
    Energinet buckets, and delivered load plus losses against the measured gross consumption."""
    errors = []
    for j, z in enumerate(ZONES):
        group = (env["registry"].zone == z).to_numpy()
        errors.append(solution["pg"][group].sum() - data["group_targets"][3 * j:3 * j + 3].sum())
        errors.append(solution["pd"][env["zones"] == z].sum() + solution["loss_z"][j] - data["gross"][j])
    return float(np.abs(errors).max())


def _json(value):
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, (np.ndarray, Path)):
        return value.tolist() if isinstance(value, np.ndarray) else str(value)
    raise TypeError(type(value).__name__)


def generate(env, config, hours, out, arm="pf_volt_var", schedule=None, snapshots=True, log_every=25):
    """Solve the given hours and write:
      <out>/hours.csv                                   hour_id -> hour_utc
      <out>/<arm>/snapshots/case_NNN_{input,solution}.npz  inputs and solution arrays (if snapshots)
      <out>/<arm>/raw/*.parquet                         GridFM DataKit schema (pipeline/export_data.py)
      <out>/summary.csv                                 one row per hour: solver info, checks, budget error
      <out>/manifest.json                               settings, versions, hashes, totals
    schedule: a voltage_schedule() result {setpoints, curve_centres} applied to every hour; None keeps
    config's single setpoint and curve for all units.
    Failed hours are kept in summary.csv and left out of the parquet files."""
    from export_data import arrays, write_arm  # needs gridfm_datakit
    out = Path(out)
    if out.exists():
        raise FileExistsError("Choose a new output directory")  # a dataset is never appended to
    snaps = out / arm / "snapshots"
    snaps.mkdir(parents=True)
    hours = [pd.Timestamp(h) for h in hours]
    pd.DataFrame({"hour_id": range(len(hours)), "hour_utc": [h.isoformat() for h in hours]}).to_csv(out / "hours.csv", index=False)
    base, mats, width = build_grid(env), matrices(env), max(3, len(str(len(hours) - 1)))
    began, rows, processed = time.perf_counter(), [], []
    for hid, ts in enumerate(hours):
        data = hour(env, ts, config)
        stem = f"case_{hid:0{width}d}"
        if snapshots:
            np.savez_compressed(snaps / f"{stem}_input.npz", bus=env["bus"], gen=env["gen"], branch=env["branch"],
                                **{k: v for k, v in data.items() if isinstance(v, np.ndarray)})
        net = build_hour(base, env, data, config)
        if schedule is not None:
            set_voltage_setpoints(net, schedule["setpoints"])
            set_qv_centres(net, schedule["curve_centres"])
        info = solve(net)
        row = {"case_id": hid, "hour_id": hid, "hour_utc": ts.isoformat(), "arm": arm, **info}
        if info["converged"]:
            sol = as_solution(net, env, data, info)
            row.update(checks(net), max_budget_error_mw=budget_error(env, data, sol))
            if snapshots:
                np.savez_compressed(snaps / f"{stem}_solution.npz", **{k: v for k, v in sol.items() if isinstance(v, np.ndarray)})
            gen = env["gen"].copy()
            gen[:, 3], gen[:, 4] = data["q_max"], data["q_min"]
            processed.append(arrays(env, mats, gen, data, sol, hid))
            row["scenario_id"] = len(processed) - 1
        rows.append(row)
        if log_every and (hid % log_every == 0 or hid == len(hours) - 1):
            print(f"{hid + 1}/{len(hours)} {ts.isoformat()} converged={info['converged']} "
                  f"{time.perf_counter() - began:.0f} s", flush=True)
    write_arm(env, processed, out / arm / "raw")
    summary = pd.DataFrame(rows)
    summary.to_csv(out / "summary.csv", index=False)
    code = [HERE / "pp_dk.py", HERE / "inputs.py", HERE / "export_data.py"]
    manifest = {"solver": "pandapower AC power flow (Newton-Raphson) + pp_dk Q(V)/Q-limit Newton loop",
                "pandapower_version": pp.__version__, "arm": arm,
                "tolerances": {"qv_mvar": QV_TOL_MVAR, "q_limit_mvar": Q_LIMIT_TOL_MVAR, "v_side_pu": V_SIDE_TOL_PU, "loss_mw": LOSS_TOL_MW},
                "config": config, "input_hashes": {k: sha(v) for k, v in env["paths"].items()},
                "code_hashes": {p.name: sha(p) for p in code}, "scale": env["scale"],
                "voltage_schedule": None if schedule is None else {"setpoints": schedule["setpoints"], "curve_centres": schedule["curve_centres"]},
                "hours": len(hours), "converged": int(summary.converged.sum()),
                "max_budget_error_mw": float(summary.get("max_budget_error_mw", pd.Series([np.nan])).max()),
                "elapsed_seconds": time.perf_counter() - began}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, default=_json))
    return summary
