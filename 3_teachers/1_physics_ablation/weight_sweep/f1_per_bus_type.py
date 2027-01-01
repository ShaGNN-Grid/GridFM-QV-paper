"""Band-violation F1 (0.98-1.04 pu) per bus type for the physics-weight sweep, from the saved test predictions.

Same definition as ../code/eval/evaluate.py (a bus-hour is a violation if Vm is outside the band; scored only
where Vm is predicted), split into PQ load buses, Q(V) parks and the REF bus. PV buses hold their Vm set-point,
so they have no F1. Run from this folder:  python f1_per_bus_type.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CODE = HERE.parents[1] / "code"
sys.path.insert(0, str(CODE / "eval"))
from evaluate import Truth, load_predictions  # noqa: E402

MODELS = [("0", "GridFM_QU_MSEonly_cosine"), ("0.025", "GridFM_QU_phys0025_cosine"),
          ("0.05", "GridFM_QU_phys005_cosine"), ("0.1", "GridFM_QU_cosine"),
          ("0.3", "GridFM_QU_phys03_cosine"), ("0.5", "GridFM_QU_phys05_cosine")]


def f1(true_v, pred_v):
    tp = (true_v & pred_v).sum()
    rec = tp / true_v.sum() if true_v.sum() else np.nan
    prec = tp / pred_v.sum() if pred_v.sum() else np.nan
    return 2 * rec * prec / (rec + prec) if (rec + prec) > 0 else 0.0


def main():
    t = Truth(CODE / "data", "dk118_qu")
    sid = np.sort(t.split["test"])
    a, b = t.band
    vm_t = t.Vm[sid]
    true_all = (vm_t < a) | (vm_t > b)
    masks = {"PQ": t.pq_load[sid], "Q(V)": t.qu[sid], "REF": t.REF[sid] == 1, "all": t.vm_pred_mask[sid]}
    rows = []
    for w, prefix in MODELS:
        for s in (0, 1, 2):
            vm = load_predictions(HERE / "models" / f"{prefix}_s{s}" / "predictions.parquet", t, sid)["Vm_pred"]
            pred_all = (vm < a) | (vm > b)
            rows.append({"w": w, "seed": s, **{k: f1(true_all[m], pred_all[m]) for k, m in masks.items()}})
    per_run = pd.DataFrame(rows)
    out = HERE / "results"
    per_run.to_csv(out / "f1_per_bus_type_per_run.csv", index=False)
    g = per_run.groupby("w", sort=False)
    mean, std = g.mean(numeric_only=True), g.std(numeric_only=True)
    counts = {k: int(true_all[m].sum()) for k, m in masks.items()}
    lines = [f"Band {t.band} pu, test split ({len(sid)} hours); F1 mean ± std over seeds 0-2.",
             "True violations (bus-hours): " + ", ".join(f"{k} {v}" for k, v in counts.items()), "",
             "| w (physics) | " + " | ".join(masks) + " |", "|---" * (len(masks) + 1) + "|"]
    for w, _ in MODELS:
        lines.append(f"| {w} | " + " | ".join(f"{mean.loc[w, k]:.3f} ± {std.loc[w, k]:.3f}" for k in masks) + " |")
    (out / "f1_per_bus_type.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
