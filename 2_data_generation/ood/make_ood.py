"""Build one out-of-distribution (OOD) test set for the Q(U) experiment (see README.md).

Re-solves the measured TEST hours of the base dataset with pandapower (pp_dk) after changing one or
more factors, and writes a DataKit set that the already-trained models are evaluated on (no retraining).
Factors (combine freely; Stage 1 changes one at a time, Stage 2 combines them):

  T1 curves     --ref-shift D          shift every park's curve centre by D pu
                --droop-scale S        scale every park's droop width (v2-v1, v4-v3) by S
                --random-curves SEED   each park its own curve: centre shift U(-0.02, 0.02) pu,
                                       droop scale log-uniform in [0.5, 2]; centres kept in [0.95, 1.05]
  T2 mismatch   --q-gain G             truth delivers G x the commanded Q(V); qu_info keeps the ideal
                                       curve, so the models assume a law that reality does not follow
  T3 spatial    --swap K --swap-seed N swap K renewable sites with K synchronous sites in the same zone
                --cluster K            K swaps in DK2 that put parks on the synchronous buses farthest
                                       (in hops) from every training park

Fixed in every set: measured Energinet hours, day split, network, fleet capacity per zone and
technology, and the voltage schedule (OPF setpoints and curve centres from the base dataset). For T3
the schedule is mapped to the new layout: a new park takes the setpoint of the unit it replaced as its
curve centre (rounded, in [0.95, 1.05]), a new synchronous unit takes the replaced park's curve centre
as its setpoint. The modified site_roles.csv is written into the set; the original is never edited.

Only the base TEST hours are solved; all scenarios go to test.pt (train.pt / val.pt hold a small
placeholder slice, needed by graphkit's loader and never scored).

Run in the dk-ppgen env from this folder:
  python make_ood.py --name T1a_ref_p002 --ref-shift 0.02
  python make_ood.py --name T3a_swap4_d0 --swap 4 --swap-seed 0 --hours 200    # quick trial
"""
import argparse
import json
import shutil
import sys
import tempfile
import time
from collections import deque
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import yaml

HERE = Path(__file__).resolve().parent                     # .../2_data_generation/ood
GEN = HERE.parent                                          # .../2_data_generation
BASE = GEN / "ML_input_dataset"                            # the main dataset (train/val/test)
SETS = GEN / "ood_test_data"                               # where the OOD sets are written
sys.path.insert(0, str(GEN / "pipeline"))
DATAKIT = GEN.parent / "1_gridfm_base" / "gridfm-datakit-main"   # parquet writer (export_data)
if DATAKIT.exists():
    sys.path.append(str(DATAKIT))
import pp_dk  # noqa: E402

NETWORK = "dk118_qu"
SPLITS = ("train", "val", "test")
SLACK_BUS = 68                                             # 0-based; stays the reference unit


def qv_curve_np(vm, p):
    v1, v2, v3, v4, qmin, qmax = (p[..., i] for i in range(6))
    low = np.clip((v2 - vm) / np.where(v2 > v1, v2 - v1, 1.0), 0, 1)
    high = np.clip((vm - v3) / np.where(v4 > v3, v4 - v3, 1.0), 0, 1)
    return qmax * low + qmin * high


def curve(base_points, centre, droop):
    """Four voltage points: base shape, droop width scaled by `droop`, dead band centred on `centre`."""
    v1, v2, v3, v4 = base_points
    pts = np.array([v2 - droop * (v2 - v1), v2, v3, v3 + droop * (v4 - v3)])
    return pts + (centre - (v2 + v3) / 2)


# ---------------------------------------------------------------- T3: new site layout
def eligible(roles, ports):
    """Rows that may change technology: not the slack, not a condenser, renewables not at HVDC ports
    (ports must stay PQ buses)."""
    re = roles.technology.isin(["wind", "solar"]) & ~roles.bus.isin(ports)
    sync = roles.technology.eq("synchronous") & roles.bus.ne(SLACK_BUS)
    return re, sync


def swap_random(roles, zones, ports, k, seed):
    rng = np.random.default_rng(seed)
    re, sync = eligible(roles, ports)
    pool = {z: (list(roles.index[re & (zones == z)]), list(roles.index[sync & (zones == z)])) for z in ("DK1", "DK2")}
    pairs = []
    for _ in range(k):
        cap = np.array([min(len(a), len(b)) for a, b in pool.values()], float)
        if cap.sum() == 0:
            raise ValueError(f"only {len(pairs)} swaps possible")
        z = list(pool)[rng.choice(len(pool), p=cap / cap.sum())]
        a, b = pool[z]
        pairs.append((a.pop(rng.integers(len(a))), b.pop(rng.integers(len(b)))))
    return pairs


def hops_from(sources, branch, n_bus):
    adj = [[] for _ in range(n_bus)]
    for f, t in branch[:, :2].astype(int):
        adj[f].append(t); adj[t].append(f)
    dist = np.full(n_bus, np.inf); q = deque()
    for s in sources:
        dist[s] = 0; q.append(s)
    while q:
        u = q.popleft()
        for v in adj[u]:
            if dist[v] == np.inf:
                dist[v] = dist[u] + 1; q.append(v)
    return dist


def swap_cluster(roles, zones, ports, k, seed, branch, n_bus):
    """K DK2 swaps: the synchronous sites farthest from any training park become parks."""
    rng = np.random.default_rng(seed)
    re, sync = eligible(roles, ports)
    dist = hops_from(roles.bus[roles.technology.isin(["wind", "solar"])].to_numpy(), branch, n_bus)
    cand = roles.index[sync & (zones == "DK2")]
    far = sorted(cand, key=lambda i: (-dist[roles.bus[i]], roles.bus[i]))[:k]
    donors = list(rng.permutation(roles.index[re & (zones == "DK2")]))[:k]
    if len(far) < k or len(donors) < k:
        raise ValueError("not enough DK2 sites for the cluster move")
    return list(zip(donors, far)), {int(roles.bus[i]): float(dist[roles.bus[i]]) for i in far}


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True, help="set name; written to ../ood_test_data/<name>/")
    ap.add_argument("--ref-shift", type=float, default=0.0)
    ap.add_argument("--droop-scale", type=float, default=1.0)
    ap.add_argument("--random-curves", type=int, default=None, metavar="SEED")
    ap.add_argument("--q-gain", type=float, default=1.0)
    ap.add_argument("--swap", type=int, default=0, metavar="K")
    ap.add_argument("--swap-seed", type=int, default=0)
    ap.add_argument("--cluster", type=int, default=0, metavar="K")
    ap.add_argument("--hours", default="all", help="'all' base test hours, or the first N (quick trial)")
    ap.add_argument("--base", default=str(BASE))
    a = ap.parse_args()
    if a.swap and a.cluster:
        raise SystemExit("use --swap or --cluster, not both")
    neutral = {"ref_shift": 0.0, "droop_scale": 1.0, "random_curves": None, "q_gain": 1.0, "swap": 0, "cluster": 0}
    changes = {k: getattr(a, k) for k, v in neutral.items() if getattr(a, k) != v}
    if changes.get("swap") or changes.get("cluster"):
        changes["swap_seed"] = a.swap_seed
    if not changes:
        raise SystemExit("nothing changed: set at least one factor")

    base = Path(a.base).resolve()
    out = SETS / a.name
    if out.exists():
        raise FileExistsError(f"{out} exists; choose a new --name")
    began = time.perf_counter()
    base_sched = json.loads((base / "voltage_schedule.json").read_text())
    band = base_sched["band"]
    setpoints = {int(b): float(v) for b, v in base_sched["setpoints"].items()}
    centres = {int(b): float(v) for b, v in base_sched["curve_centres"].items()}
    scen = pd.read_csv(base / NETWORK / "splits" / "scenarios.csv")
    test = scen[scen.split == "test"]
    hours = [pd.Timestamp(h) for h in test.hour_utc]
    if a.hours != "all":
        hours = hours[:int(a.hours)]

    config_path = GEN / "config" / "settings.yaml"
    config = yaml.safe_load(config_path.read_text())
    base_points = np.asarray(config["volt_var"]["v_points"], float)
    tmp = Path(tempfile.mkdtemp())
    meta_extra = {}

    # ---- T3: new site layout (a modified copy of site_roles.csv) ----
    if a.swap or a.cluster:
        env0 = pp_dk.load(config, config_path.parent)
        roles = pd.read_csv(config_path.parent / config["sources"]["site_roles"], dtype={"gen": "Int64", "link_mw": "Int64"})
        zones = env0["zones"][roles.bus.to_numpy()]
        ports = set(env0["ports"].bus.astype(int))
        if a.swap:
            pairs = swap_random(roles, zones, ports, a.swap, a.swap_seed)
        else:
            pairs, far = swap_cluster(roles, zones, ports, a.cluster, a.swap_seed, env0["branch"], len(env0["bus"]))
            meta_extra["cluster_hops_from_training_parks"] = far
        moves = []
        for r, s in pairs:
            br, bs = int(roles.bus[r]), int(roles.bus[s])
            moves.append({"park_from_bus": br + 1, "park_to_bus": bs + 1, "technology": roles.technology[r], "zone": str(zones[r])})
            roles.loc[r, "technology"], roles.loc[s, "technology"] = "synchronous", roles.technology[r]
            # schedule follows the role: new park centred where the old unit held its voltage, and back
            centres[bs] = float(np.clip(round(setpoints[bs], 2), 0.95, 1.05))
            setpoints[br] = centres.pop(br)
            setpoints.pop(bs)
        roles_path = tmp / "site_roles.csv"
        roles.to_csv(roles_path, index=False)
        config["sources"]["site_roles"] = str(roles_path)        # absolute: overrides the config-relative path
        meta_extra["swaps"] = moves
        print("site swaps:", *[f"{m['technology']} {m['park_from_bus']}->{m['park_to_bus']} ({m['zone']})" for m in moves], sep="\n  ")

    env = pp_dk.load(config, config_path.parent)
    gen, reg, bus = env["gen"], env["registry"], env["bus"]
    n_bus, n_gen = len(bus), len(gen)
    gen_bus = gen[:, 0].astype(int)
    park = (gen[:, 7] > 0) & reg.technology.isin(["wind", "solar"]).to_numpy() & (bus[gen_bus, 1] == 1)
    park_buses = sorted(int(b) for b in set(gen_bus[park]))
    missing = [b for b in park_buses if b not in centres]
    if missing:
        raise RuntimeError(f"park buses without a curve centre: {missing}")

    # ---- T1: one explicit curve per park bus ----
    rng = np.random.default_rng(a.random_curves) if a.random_curves is not None else None
    points_by_bus, per_park = {}, {}
    for b in park_buses:
        c, d = centres[b] + a.ref_shift, a.droop_scale
        if rng is not None:
            c = float(np.clip(c + rng.uniform(-0.02, 0.02), 0.95, 1.05))
            d = d * float(np.exp(rng.uniform(np.log(0.5), np.log(2.0))))
        points_by_bus[b] = curve(base_points, c, d)
        per_park[b + 1] = {"centre": round(float(c), 4), "droop_scale": round(float(d), 4)}

    def apply_points(net, _centres):
        u = net["dk_units"]
        for b, pts in points_by_bus.items():
            u.loc[(u.role == "volt_var") & (u.bus == b), pp_dk.QV_POINTS] = pts
    _orig_set, _orig_qv = pp_dk.set_qv_centres, pp_dk.qv_curve
    pp_dk.set_qv_centres = apply_points

    # ---- T2: the truth's controller deviates from the curve the models are given ----
    if a.q_gain != 1.0:
        def mismatch_curve(vm, points, qmin, qmax):
            target, slope = _orig_qv(vm, points, qmin, qmax)
            return a.q_gain * target, a.q_gain * slope
        pp_dk.qv_curve = mismatch_curve

    schedule = {"setpoints": setpoints, "curve_centres": centres}
    print(f"[{a.name}] changes {changes} | solving {len(hours)} test hours", flush=True)
    try:
        summary = pp_dk.generate(env, config, hours, out, arm=NETWORK, schedule=schedule, snapshots=False, log_every=200)
    finally:
        pp_dk.set_qv_centres, pp_dk.qv_curve = _orig_set, _orig_qv
    root = out / NETWORK
    try:
        (root / "snapshots").rmdir()
    except OSError:
        pass
    ok = summary[summary.converged].sort_values("scenario_id")
    assert (ok.scenario_id.to_numpy() == np.arange(len(ok))).all(), "scenario ids must be 0..n-1"
    if len(ok) == 0:
        raise RuntimeError("no hour converged")

    # ---- Q(U) side information: the IDEAL curve the models are told (mirrors make_dataset 4a) ----
    qu_bus = np.zeros((len(ok), n_bus), bool)
    qu_params = np.zeros((len(ok), n_bus, 6), np.float32)
    for k, ts in enumerate(ok.hour_utc):
        data = pp_dk.hour(env, pd.Timestamp(ts), config)
        qmin = np.zeros(n_bus); qmax = np.zeros(n_bus)
        np.add.at(qmin, gen_bus[park], data["q_min"][park])
        np.add.at(qmax, gen_bus[park], data["q_max"][park])
        qu_bus[k, park_buses] = True
        for b in park_buses:
            qu_params[k, b] = [*points_by_bus[b], qmin[b], qmax[b]]
    torch.save({"qu_bus": torch.from_numpy(qu_bus), "qu_params": torch.from_numpy(qu_params),
                "park_gen": torch.from_numpy(park), "v_points": torch.tensor(base_points),
                "band": torch.tensor(band)}, root / "qu_info.pt")

    # ---- splits: everything is test; train/val are a placeholder slice for the loader ----
    (root / "splits").mkdir()
    ids = torch.arange(len(ok))
    torch.save(ids, root / "splits" / "test.pt")
    torch.save(ids[:16], root / "splits" / "train.pt")
    torch.save(ids[:16], root / "splits" / "val.pt")
    ok.assign(split="test")[["scenario_id", "hour_utc", "split"]].to_csv(root / "splits" / "scenarios.csv", index=False)

    # ---- checks: truth follows q_gain x the written curve; parks are PQ buses ----
    bus_df = pd.read_parquet(root / "raw" / "bus_data.parquet", columns=["scenario", "bus", "Vm", "Qg", "PQ"]).sort_values(["scenario", "bus"])
    vm = bus_df.Vm.to_numpy().reshape(len(ok), n_bus)
    qg = bus_df.Qg.to_numpy().reshape(len(ok), n_bus)
    pq = bus_df.PQ.to_numpy().reshape(len(ok), n_bus) == 1
    ideal = qv_curve_np(vm, qu_params.astype(float))
    checks = {"law_max_err_mvar": float(np.abs(a.q_gain * ideal - qg)[qu_bus].max()),
              "mean_abs_ideal_minus_truth_mvar": float(np.abs(ideal - qg)[qu_bus].mean()),
              "qu_buses_are_pq": bool(pq[qu_bus].all()),
              "vm_min": float(vm.min()), "vm_max": float(vm.max())}
    print("checks:", checks, flush=True)
    if checks["law_max_err_mvar"] > 1e-3 or not checks["qu_buses_are_pq"]:
        raise RuntimeError(f"OOD set check failed: {checks}")

    if a.swap or a.cluster:
        shutil.copy(roles_path, out / "site_roles.csv")
    shutil.rmtree(tmp, ignore_errors=True)
    (out / "voltage_schedule.json").write_text(json.dumps({
        "band": band, "source": f"base schedule ({base}), mapped to this layout",
        "setpoints": {str(b): v for b, v in setpoints.items()},
        "curve_centres": {str(b): v for b, v in centres.items()},
        "park_curves_1based": per_park}, indent=1))
    meta = {"ood_set": a.name, "changes": changes, "base": str(base), "network": NETWORK, "band": band,
            "hours_requested": len(hours), "hours_solved": len(ok),
            "failed_hours": summary.loc[~summary.converged, "hour_utc"].tolist(),
            "q_u_buses_1based": [b + 1 for b in park_buses], "checks": checks, **meta_extra,
            "elapsed_s": time.perf_counter() - began}
    (out / "dataset_meta.json").write_text(json.dumps(meta, indent=1, default=str))
    print(f"[{a.name}] written {out} | solved {len(ok)}/{len(hours)} | {meta['elapsed_s'] / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
