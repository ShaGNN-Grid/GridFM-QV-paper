"""Build the GridFM_PF/GridFM_QU dataset with the pandapower Q(V) pipeline.

Order matters (no leakage):
  1. Day-based split of the complete Energinet days (Danish local dates) into train/val/test.
  2. Voltage schedule (OPF setpoints + Q(V) curve centres) from TRAIN days only.
  3. Every selected hour solved by pipeline/pp_dk.py with that schedule and
     written in GridFM DataKit format (<out>/<network>/raw/*.parquet).
  4. Q(U) side information for the GridFM plugin (<out>/<network>/qu_info.pt) and the split files
     (<out>/<network>/splits/{train,val,test}.pt, scenario ids) for split_from_existing_files.

Inputs: base_data/ and config/settings.yaml. Nothing outside --out is written.

Example (all complete hours, ~2 h), from this folder:
  python make_dataset.py --out ML_input_dataset_new --hours all
Small smoke dataset:
  python make_dataset.py --out data_smoke --hours 120 --schedule-hours 40
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import yaml

HERE = Path(__file__).resolve().parent         # .../2_data_generation
sys.path.insert(0, str(HERE / "pipeline"))
import pp_dk  # noqa: E402

SPLITS = ("train", "val", "test")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def local_day(ts, tz):
    ts = pd.Timestamp(ts)
    ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts
    return ts.tz_convert(tz).date().isoformat()


def qv_curve_np(vm, p):
    v1, v2, v3, v4, qmin, qmax = (p[..., i] for i in range(6))
    low = np.clip((v2 - vm) / np.where(v2 > v1, v2 - v1, 1.0), 0, 1)
    high = np.clip((vm - v3) / np.where(v4 > v3, v4 - v3, 1.0), 0, 1)
    return qmax * low + qmin * high


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="ML_input_dataset", help="new output folder (GridFM --data_path)")
    ap.add_argument("--network", default="dk118_qu", help="dataset name (GridFM data.networks)")
    ap.add_argument("--hours", default="all", help="'all' complete hours, or a number of random hours")
    ap.add_argument("--fractions", nargs=3, type=float, default=[0.7, 0.15, 0.15], metavar=("TRAIN", "VAL", "TEST"))
    ap.add_argument("--schedule-hours", type=int, default=300, help="train hours the voltage-schedule OPF runs on")
    ap.add_argument("--band", nargs=2, type=float, default=[0.98, 1.04], help="OPF target voltage band (pu)")
    ap.add_argument("--tz", default="Europe/Copenhagen", help="time zone that defines a day for the split")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    out = (HERE / args.out) if not Path(args.out).is_absolute() else Path(args.out)
    if out.exists():
        raise FileExistsError(f"{out} exists; choose a new --out (datasets are never appended to)")
    if abs(sum(args.fractions) - 1) > 1e-9:
        raise ValueError("--fractions must sum to 1")
    began = time.perf_counter()
    rng = np.random.default_rng(args.seed)

    config_path = HERE / "config" / "settings.yaml"
    config = yaml.safe_load(config_path.read_text())
    env = pp_dk.load(config, config_path.parent)
    all_hours = [pd.Timestamp(h) for h in np.sort(env["complete"].HourUTC.unique())]
    print(f"complete Energinet hours: {len(all_hours)}", flush=True)

    # 1. day-based split, before anything else (keyed by the ISO string pp_dk.generate writes)
    day_of = {h.isoformat(): local_day(h, args.tz) for h in all_hours}
    days = np.array(sorted(set(day_of.values())))
    order = rng.permutation(len(days))
    n_val, n_test = round(args.fractions[1] * len(days)), round(args.fractions[2] * len(days))
    split_of_day = {}
    for rank, i in enumerate(order):
        split_of_day[days[i]] = "test" if rank < n_test else "val" if rank < n_test + n_val else "train"
    print("days per split:", {s: sum(v == s for v in split_of_day.values()) for s in SPLITS}, flush=True)

    if args.hours == "all":
        hours = all_hours
    else:
        pick = rng.choice(len(all_hours), size=int(args.hours), replace=False)
        hours = [all_hours[i] for i in sorted(pick)]

    # 2. voltage schedule from train days only
    train_pool = [h for h in all_hours if split_of_day[day_of[h.isoformat()]] == "train"]
    pick = rng.choice(len(train_pool), size=min(args.schedule_hours, len(train_pool)), replace=False)
    schedule_hours = [train_pool[i] for i in sorted(pick)]
    print(f"voltage schedule: OPF on {len(schedule_hours)} train hours, band {args.band}", flush=True)
    schedule = pp_dk.voltage_schedule(env, config, schedule_hours, vmin=args.band[0], vmax=args.band[1], log_every=100)
    opf = schedule["opf"]
    print(f"  OPF solved {int(opf.converged.sum())}/{len(opf)}", flush=True)

    # 3. solve and write every selected hour in DataKit format: generate() creates <out>/<network>/raw
    print(f"solving {len(hours)} hours with pandapower...", flush=True)
    summary = pp_dk.generate(env, config, hours, out, arm=args.network, schedule=schedule,
                             snapshots=False, log_every=250)
    root = out / args.network
    try:
        (root / "snapshots").rmdir()  # empty: snapshots are not written
    except OSError:
        pass
    (out / "voltage_schedule.json").write_text(json.dumps({
        "band": args.band, "source": "train days only", "opf_hours": [h.isoformat() for h in schedule_hours],
        "setpoints": {str(b): v for b, v in schedule["setpoints"].items()},
        "curve_centres": {str(b): v for b, v in schedule["curve_centres"].items()}}, indent=1))

    ok = summary[summary.converged].sort_values("scenario_id")
    assert (ok.scenario_id.to_numpy() == np.arange(len(ok))).all(), "scenario ids must be 0..n-1"
    print(f"solved {len(ok)}/{len(summary)} hours", flush=True)

    # 4a. Q(U) side information
    gen, reg, bus = env["gen"], env["registry"], env["bus"]
    n_bus, n_gen = len(bus), len(gen)
    gen_bus = gen[:, 0].astype(int)
    park = (gen[:, 7] > 0) & reg.technology.isin(["wind", "solar"]).to_numpy() & (bus[gen_bus, 1] == 1)
    base_points = np.asarray(config["volt_var"]["v_points"], float)
    mid = base_points[1:3].mean()
    centres = schedule["curve_centres"]
    points = np.zeros((n_gen, 4))
    for g in np.flatnonzero(park):
        points[g] = base_points + (centres.get(int(gen_bus[g]), mid) - mid)
    park_buses = sorted(int(b) for b in set(gen_bus[park]))
    for b in park_buses:  # one curve per Q(U) bus: all parks on a bus must share their voltage points
        on_bus = np.flatnonzero(park & (gen_bus == b))
        if not np.allclose(points[on_bus], points[on_bus[0]]):
            raise ValueError(f"bus {b}: parks with different Q(V) voltage points cannot share a Q(U) bus")
        if np.any((gen_bus == b) & (gen[:, 7] > 0) & ~park):
            raise ValueError(f"bus {b} has a park and another generator; not supported by the Q(U) bus type")

    qu_bus = np.zeros((len(ok), n_bus), bool)
    qu_params = np.zeros((len(ok), n_bus, 6), np.float32)
    for k, ts in enumerate(ok.hour_utc):
        data = pp_dk.hour(env, pd.Timestamp(ts), config)
        qmin = np.zeros(n_bus)
        qmax = np.zeros(n_bus)
        np.add.at(qmin, gen_bus[park], data["q_min"][park])
        np.add.at(qmax, gen_bus[park], data["q_max"][park])
        qu_bus[k, park_buses] = True
        for b in park_buses:
            g = np.flatnonzero(park & (gen_bus == b))[0]
            qu_params[k, b] = [*points[g], qmin[b], qmax[b]]
    torch.save({"qu_bus": torch.from_numpy(qu_bus), "qu_params": torch.from_numpy(qu_params),
                "park_gen": torch.from_numpy(park), "v_points": torch.tensor(base_points),
                "band": torch.tensor(args.band)}, root / "qu_info.pt")

    # 4b. split files (scenario ids) for data.split_from_existing_files
    split_of_scenario = np.array([split_of_day[day_of[ts]] for ts in ok.hour_utc])
    (root / "splits").mkdir()
    for s in SPLITS:
        torch.save(torch.from_numpy(np.flatnonzero(split_of_scenario == s)), root / "splits" / f"{s}.pt")
    ok.assign(day=[day_of[t] for t in ok.hour_utc], split=split_of_scenario)[
        ["scenario_id", "hour_utc", "day", "split"]].to_csv(root / "splits" / "scenarios.csv", index=False)

    # checks on what was written
    bus_df = pd.read_parquet(root / "raw" / "bus_data.parquet", columns=["scenario", "bus", "Vm", "Qg", "Pg", "PQ"])
    bus_df = bus_df.sort_values(["scenario", "bus"])
    vm = bus_df.Vm.to_numpy().reshape(len(ok), n_bus)
    qg = bus_df.Qg.to_numpy().reshape(len(ok), n_bus)
    pq = bus_df.PQ.to_numpy().reshape(len(ok), n_bus) == 1
    law_err = np.abs(qv_curve_np(vm, qu_params.astype(float)) - qg)[qu_bus]
    fixed_pq = pq & ~qu_bus & ((np.abs(bus_df.Pg.to_numpy().reshape(len(ok), n_bus)) > 1e-6) | (np.abs(qg) > 1e-6))
    checks = {"qv_law_max_err_mvar": float(law_err.max()), "qu_buses_are_pq": bool(pq[qu_bus].all()),
              "limited_units_at_pq_buses_mean": float(fixed_pq.sum(axis=1).mean())}
    print("checks:", checks, flush=True)
    if checks["qv_law_max_err_mvar"] > 1e-3 or not checks["qu_buses_are_pq"]:
        raise RuntimeError(f"dataset check failed: {checks}")

    meta = {"network": args.network, "seed": args.seed, "fractions": args.fractions, "tz": args.tz,
            "band": args.band, "hours_requested": args.hours, "hours_selected": len(hours), "hours_solved": len(ok),
            "failed_hours": summary.loc[~summary.converged, "hour_utc"].tolist(),
            "days": {s: sorted(d for d, v in split_of_day.items() if v == s) for s in SPLITS},
            "scenarios_per_split": {s: int((split_of_scenario == s).sum()) for s in SPLITS},
            "schedule_hours": len(schedule_hours), "schedule_opf_solved": int(opf.converged.sum()),
            "q_u_buses": [b + 1 for b in park_buses], "checks": checks,
            "hashes": {"settings.yaml": sha(config_path), "pp_dk.py": sha(HERE / "pipeline" / "pp_dk.py"),
                       "make_dataset.py": sha(__file__)},
            "elapsed_s": time.perf_counter() - began}
    (out / "dataset_meta.json").write_text(json.dumps(meta, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print("scenarios per split:", meta["scenarios_per_split"], f"| {meta['elapsed_s'] / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
