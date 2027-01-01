"""Fair comparison of GridFM_PF, GridFM_QU (and ablations) plus no-training baselines on the test split.

Every method is scored from its predicted voltages against the raw pandapower truth with the same
formulas, so no method is judged by its own decoder:

Primary (fair to all methods)
  Vm error (pu)   MAE/RMSE where Vm is predicted (PQ, Q(U), REF buses), and at Q(U) buses only
  Va error (deg)  MAE/RMSE where Va is predicted (all but REF), and at Q(U) buses only
  PBE (MVA)       nodal power-balance residual of the predicted voltages with the real devices:
                  known P everywhere but REF, known Q at PQ buses, Q(U) parks on their Q(V) curve at
                  the predicted voltage; PV and REF Q (and REF P) are free, so not checked there
  violations      recall / precision / F1 of buses outside the limits (0.94-1.06) and outside the
                  schedule's operating band (from qu_info), on buses whose Vm is predicted. Read
                  recall with precision: a biased model that flags everything has high recall.
Secondary
  Pg, Qg at Q(U) buses as returned by each model's decoder. GridFM_PF returns 0 by construction.

Baselines (no training): CurveCentre = Vm at the Q(U) curve centre, per-bus train mean elsewhere (the
setpoint-leakage check); TrainMean = per-bus train mean everywhere. Va = per-bus train mean for both.

  python eval/evaluate.py --data data --runs runs/GridFM_PF_s0 runs/GridFM_QU_s0 ... --out runs/results
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import torch

V1, V2, V3, V4, QMIN, QMAX = range(6)
BASE_MVA = 100.0  # discover_dk export: branch admittances and GS/BS in pu on 100 MVA


def qv_curve(vm, p):
    low = np.clip((p[..., V2] - vm) / np.where(p[..., V2] > p[..., V1], p[..., V2] - p[..., V1], 1.0), 0, 1)
    high = np.clip((vm - p[..., V3]) / np.where(p[..., V4] > p[..., V3], p[..., V4] - p[..., V3], 1.0), 0, 1)
    return p[..., QMAX] * low + p[..., QMIN] * high


class Truth:
    """Raw pandapower truth for a set of scenarios, as [scenario, bus] arrays."""

    def __init__(self, data, network):
        root = Path(data) / network
        cols = ["scenario", "bus", "Pd", "Qd", "Pg", "Qg", "Vm", "Va", "PQ", "PV", "REF", "min_vm_pu", "max_vm_pu", "GS", "BS"]
        bus = pd.read_parquet(root / "raw" / "bus_data.parquet", columns=cols).sort_values(["scenario", "bus"])
        self.n_bus = int(bus.bus.max()) + 1
        self.n_scen = int(bus.scenario.max()) + 1
        shape = (self.n_scen, self.n_bus)
        for c in cols[2:]:
            setattr(self, c, bus[c].to_numpy(float).reshape(shape))
        self.Va = np.radians(self.Va)
        br = pd.read_parquet(root / "raw" / "branch_data.parquet")
        br = br[br.scenario == br.scenario.min()].sort_values("idx")
        if not (br.br_status == 1).all():
            raise ValueError("branches out of service are not supported by the PBE check")
        self.f, self.t = br.from_bus.to_numpy(int), br.to_bus.to_numpy(int)
        self.Y = {k: br[f"{k}_r"].to_numpy() + 1j * br[f"{k}_i"].to_numpy() for k in ("Yff", "Yft", "Ytf", "Ytt")}
        info = torch.load(root / "qu_info.pt", weights_only=True)
        self.qu = info["qu_bus"].numpy()
        self.params = info["qu_params"].numpy().astype(float)
        self.band = tuple(round(x, 4) for x in info["band"].tolist()) if "band" in info else (0.98, 1.04)
        self.split = {s: torch.load(root / "splits" / f"{s}.pt", weights_only=True).numpy() for s in ("train", "val", "test")}
        # OOD mismatch sets (2_data_generation/ood_test_data): the real inverter delivers q_gain x the curve in qu_info,
        # which is what the models are told. The balance check uses the real device law.
        meta = Path(data) / "dataset_meta.json"
        self.q_gain = float(json.loads(meta.read_text()).get("changes", {}).get("q_gain", 1.0)) if meta.exists() else 1.0
        self.pq_load = (self.PQ == 1) & ~self.qu
        self.vm_pred_mask = self.pq_load | self.qu | (self.REF == 1)
        self.va_pred_mask = self.REF != 1

    def pbe(self, sid, vm, va):
        """|nodal mismatch| in MVA per bus (NaN where not checkable) for predicted vm, va [len(sid), n_bus]."""
        v = vm * np.exp(1j * va)
        vf, vt = v[:, self.f], v[:, self.t]
        sf = vf * np.conj(self.Y["Yff"] * vf + self.Y["Yft"] * vt) * BASE_MVA
        st = vt * np.conj(self.Y["Ytf"] * vf + self.Y["Ytt"] * vt) * BASE_MVA
        s_out = np.zeros_like(v)
        for k in range(len(self.f)):
            s_out[:, self.f[k]] += sf[:, k]
            s_out[:, self.t[k]] += st[:, k]
        s_sh = (self.GS[sid] - 1j * self.BS[sid]) * np.abs(v) ** 2 * BASE_MVA
        qu = self.qu[sid]
        qg = np.where(qu, self.q_gain * qv_curve(vm, self.params[sid]), self.Qg[sid])  # parks on their (real) curve, PQ Q known
        mis = self.Pg[sid] + 1j * qg - (self.Pd[sid] + 1j * self.Qd[sid]) - s_out - s_sh
        ref, pv = self.REF[sid] == 1, self.PV[sid] == 1
        dp = np.where(ref, 0.0, mis.real)
        dq = np.where(ref | pv, 0.0, mis.imag)
        return np.where(ref, np.nan, np.hypot(dp, dq))


def score(truth, sid, vm, va, pg=None, qg=None):
    t = truth
    vm_t, va_t = t.Vm[sid], t.Va[sid]
    mv, ma, qu = t.vm_pred_mask[sid], t.va_pred_mask[sid], t.qu[sid]
    dvm, dva = vm - vm_t, np.degrees(va - va_t)
    pbe = t.pbe(sid, vm, va)
    lo, hi = t.min_vm_pu[sid], t.max_vm_pu[sid]
    r = {"Vm MAE (pu)": np.abs(dvm[mv]).mean(), "Vm RMSE (pu)": np.sqrt((dvm[mv] ** 2).mean()),
         "Vm MAE Q(U) (pu)": np.abs(dvm[qu]).mean(), "Vm RMSE Q(U) (pu)": np.sqrt((dvm[qu] ** 2).mean()),
         "Va MAE (deg)": np.abs(dva[ma]).mean(), "Va RMSE (deg)": np.sqrt((dva[ma] ** 2).mean()),
         "Va MAE Q(U) (deg)": np.abs(dva[qu]).mean(),
         "PBE mean (MVA)": np.nanmean(pbe), "PBE mean Q(U) (MVA)": np.nanmean(pbe[qu]),
         "PBE p95 (MVA)": np.nanpercentile(pbe, 95), "PBE max (MVA)": np.nanmax(pbe)}
    for name, (a, b) in (("limits", (lo, hi)), ("band", t.band)):
        true_v = ((vm_t < a) | (vm_t > b))[mv]
        pred_v = ((vm < a) | (vm > b))[mv]
        tp = (true_v & pred_v).sum()
        rec = tp / true_v.sum() if true_v.sum() else np.nan
        prec = tp / pred_v.sum() if pred_v.sum() else np.nan
        r[f"viol {name} n_true"] = int(true_v.sum())
        r[f"viol {name} recall"] = rec
        r[f"viol {name} precision"] = prec
        r[f"viol {name} F1"] = 2 * rec * prec / (rec + prec) if (rec + prec) > 0 else (0.0 if true_v.sum() else np.nan)
    if qg is not None:
        r["Qg MAE Q(U) (Mvar)"] = np.abs(qg[qu] - t.Qg[sid][qu]).mean()
        r["Pg MAE Q(U) (MW)"] = np.abs(pg[qu] - t.Pg[sid][qu]).mean()
    return r


def load_predictions(path, truth, sid):
    p = pd.read_parquet(path)
    p = p.set_index(["scenario", "bus"]).sort_index()
    idx = pd.MultiIndex.from_product([sid, range(truth.n_bus)], names=["scenario", "bus"])
    missing = idx.difference(p.index)
    if len(missing):
        raise ValueError(f"{path}: {len(missing)} test (scenario, bus) rows missing from the predictions")
    p = p.loc[idx]
    arr = {c: p[c].to_numpy(float).reshape(len(sid), truth.n_bus) for c in ("Vm_pred", "Va_pred", "Pg_pred", "Qg_pred", "Vm_target")}
    gap = np.abs(arr["Vm_target"] - truth.Vm[sid]).max()
    if gap > 1e-4:
        raise ValueError(f"{path}: predictions do not line up with the raw truth (max Vm target gap {gap:.2e})")
    return arr


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default="data")
    ap.add_argument("--network", default="dk118_qu")
    ap.add_argument("--runs", nargs="*", default=[], help="run folders holding predictions.parquet (name <model>_s<seed>)")
    ap.add_argument("--out", default="runs/results")
    a = ap.parse_args()

    truth = Truth(a.data, a.network)
    sid = np.sort(truth.split["test"])
    train = np.sort(truth.split["train"])
    print(f"test scenarios: {len(sid)} | train: {len(train)} | Q(U) buses: {int(truth.qu[0].sum())} | band {truth.band}")
    check = np.nanmax(truth.pbe(sid, truth.Vm[sid], truth.Va[sid]))
    print(f"PBE of the true solution (should be ~0): max {check:.2e} MVA")
    if check > 0.1:
        raise RuntimeError("the PBE check does not reproduce the truth; refusing to score")

    rows = []
    # no-training baselines
    vm_mean, va_mean = truth.Vm[train].mean(axis=0), truth.Va[train].mean(axis=0)
    centre = truth.params[sid][..., V2:V3 + 1].mean(axis=-1)
    known_vm = ~truth.vm_pred_mask[sid]
    known_va = ~truth.va_pred_mask[sid]
    vm_bmean = np.where(known_vm, truth.Vm[sid], vm_mean)
    va_bmean = np.where(known_va, truth.Va[sid], va_mean)
    vm_b0 = np.where(truth.qu[sid], centre, vm_bmean)
    rows.append({"model": "CurveCentre", "seed": 0, **score(truth, sid, vm_b0, va_bmean)})
    rows.append({"model": "TrainMean", "seed": 0, **score(truth, sid, vm_bmean, va_bmean)})

    for run in a.runs:
        run = Path(run)
        m = re.match(r"(.+)_s(\d+)$", run.name)
        model, seed = (m.group(1), int(m.group(2))) if m else (run.name, 0)
        pred = load_predictions(run / "predictions.parquet", truth, sid)
        rows.append({"model": model, "seed": seed, **score(truth, sid, pred["Vm_pred"], pred["Va_pred"],
                                                          pred["Pg_pred"], pred["Qg_pred"])})

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    per_run = pd.DataFrame(rows)
    per_run.to_csv(out / "metrics_per_run.csv", index=False)
    metrics = [c for c in per_run.columns if c not in ("model", "seed")]
    order = list(dict.fromkeys(per_run.model))
    mean = per_run.groupby("model", sort=False)[metrics].mean().loc[order]
    std = per_run.groupby("model", sort=False)[metrics].std().loc[order]
    n = per_run.groupby("model", sort=False).size().loc[order]
    mean.assign(seeds=n).to_csv(out / "metrics_mean.csv")
    std.to_csv(out / "metrics_std.csv")

    def fmt(model, col):
        v, s = mean.at[model, col], std.at[model, col]
        if pd.isna(v):
            return "-"
        return f"{v:.4g}" + (f" ± {s:.2g}" if n[model] > 1 and not pd.isna(s) else "")

    primary = ["Vm MAE (pu)", "Vm MAE Q(U) (pu)", "Va MAE (deg)", "Va MAE Q(U) (deg)", "PBE mean (MVA)",
               "PBE mean Q(U) (MVA)", "viol band recall", "viol band precision", "viol band F1", "viol limits recall"]
    secondary = ["Qg MAE Q(U) (Mvar)", "Pg MAE Q(U) (MW)"]
    lines = [f"Test split: {len(sid)} hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.", "",
             "Primary (fair to all methods)", "",
             "| model | " + " | ".join(primary) + " |", "|" + "---|" * (len(primary) + 1)]
    lines += [f"| {m} | " + " | ".join(fmt(m, c) for c in primary) + " |" for m in order]
    lines += ["", f"Violations on test buses: limits {int(per_run['viol limits n_true'].iloc[0])}, "
              f"band {truth.band} {int(per_run['viol band n_true'].iloc[0])} (recall is noisy when few).", "",
              "Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)", "",
              "| model | " + " | ".join(secondary) + " |", "|" + "---|" * (len(secondary) + 1)]
    lines += [f"| {m} | " + " | ".join(fmt(m, c) for c in secondary) + " |" for m in order if m not in ("CurveCentre", "TrainMean")]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
