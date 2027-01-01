"""MAE and RMSE summary (paper names) from eval/evaluate.py output: <folder>/standard/metrics_per_run.csv ->
<folder>/summary_mae_rmse.md and .csv. Errors on all buses where the quantity is unknown (Vm: PQ, Q(V), REF;
Va: all but REF) and on the Q(V) buses only; mean ± std over seeds. RMSE/MAE > ~1.3 marks errors concentrated
in a few large ones.

Run from qu_experiment:
    python final_results/rmse_summary.py final_results/teachers final_results/students_12step_kd ...
"""
import sys
from pathlib import Path

import pandas as pd

NAMES = {
    "TrainMean": "Training mean",
    "GridFM_PF_noParkQ_cosine": "GridFM-Base1", "GridFM_PF_cosine": "GridFM-Base2", "GridFM_QU_cosine": "GridFM-Q(V)",
    "GridFM_PF_MSEonly_cosine": "GridFM-MSE", "GridFM_QU_MSEonly_cosine": "GridFM-Q(V)-MSE",
    "GridFM_QU_cosine_flat": "Q(V) student", "GridFM_QU_cosine_flat_distill": "Q(V) student + KD",
    "GridFM_QU_cosine_flat_traj": "Q(V) student + KD + traj",
    "GridFM_PF_noParkQ_cosine_flat": "Base1 student", "GridFM_PF_noParkQ_cosine_flat_distill": "Base1 student + KD",
}
COLS = [("Vm MAE (pu)", "Vm RMSE (pu)"), ("Vm MAE Q(U) (pu)", "Vm RMSE Q(U) (pu)"), ("Va MAE (deg)", "Va RMSE (deg)")]
HEAD = ["Vm MAE (pu)", "Vm RMSE (pu)", "Vm RMSE/MAE", "Vm MAE Q(V) (pu)", "Vm RMSE Q(V) (pu)",
        "Va MAE (deg)", "Va RMSE (deg)", "Va RMSE/MAE"]


def fmt(m, s):
    return f"{m:.3g}" + (f" ± {s:.1g}" if pd.notna(s) else "")


def summarize(folder):
    folder = Path(folder)
    d = pd.read_csv(folder / "standard" / "metrics_per_run.csv")
    d = d[d.model != "CurveCentre"]
    students = folder.name.startswith("students")
    label = {k: v + (" teacher" if students and k in ("GridFM_QU_cosine", "GridFM_PF_noParkQ_cosine") else "")
             for k, v in NAMES.items()}
    d["model"] = d.model.map(lambda m: label.get(m, m))
    g = d.groupby("model", sort=False)
    mean, std = g.mean(numeric_only=True), g.std(numeric_only=True)
    rows, csv = [], []
    for m in mean.index:
        r = {"model": m}
        for mae, rmse in COLS:
            r[mae], r[rmse] = fmt(mean.at[m, mae], std.at[m, mae]), fmt(mean.at[m, rmse], std.at[m, rmse])
        r["Vm RMSE/MAE"] = f"{mean.at[m, 'Vm RMSE (pu)'] / mean.at[m, 'Vm MAE (pu)']:.1f}"
        r["Va RMSE/MAE"] = f"{mean.at[m, 'Va RMSE (deg)'] / mean.at[m, 'Va MAE (deg)']:.1f}"
        rows.append(r)
        csv.append({"model": m, **{c: mean.at[m, c] for pair in COLS for c in pair},
                    **{f"{c} std": std.at[m, c] for pair in COLS for c in pair}})
    order = ["Vm MAE (pu)", "Vm RMSE (pu)", "Vm RMSE/MAE", "Vm MAE Q(U) (pu)", "Vm RMSE Q(U) (pu)",
             "Va MAE (deg)", "Va RMSE (deg)", "Va RMSE/MAE"]
    lines = [f"Test split, mean ± std over seeds ({folder.as_posix()}/standard, eval/evaluate.py). Vm on buses where "
             "it is unknown (PQ, Q(V), REF), Va on all buses but REF; 'Q(V)' = Q(V) buses only.", "",
             "| model | " + " | ".join(HEAD) + " |", "|" + "---|" * (len(HEAD) + 1)]
    lines += ["| " + r["model"] + " | " + " | ".join(r[c] for c in order) + " |" for r in rows]
    (folder / "summary_mae_rmse.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    pd.DataFrame(csv).to_csv(folder / "summary_mae_rmse.csv", index=False)
    print("\n".join(lines), "\n")


if __name__ == "__main__":
    for f in sys.argv[1:]:
        summarize(f)
