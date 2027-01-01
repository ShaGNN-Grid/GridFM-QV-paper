"""OOD test of the GridFM-Base1 teacher (w = 0.025, seeds 0-2), no retraining: the baseline for Section 4.2.

Same procedure as ../qv/eval_ood_weights.py (the GridFM-Q(V) OOD run) and ../../code/ood/eval_ood.py, whose
predict() is reused unchanged: for every set in 2_data_generation/ood_test_data/, the model's config is repointed
at the set's park locations (qu_info), graphkit predicts the set's test hours with the trained weights, and
eval/evaluate.py scores them against the set's pandapower truth. Base1 uses its own plugin (qu_gridfm_noparkq).
Writes runs/<set>/ and overview.md / overview_per_run.csv, which also collect the GridFM-Q(V) w = 0.025 results
from ../ood/runs/ so both teachers sit in one table. Nothing in ../ood or the model folders is changed.
Run from this folder (gridfm311-cuda env):  python eval_ood_base1.py   (restartable; finished steps are skipped)
"""
import os
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
TEACH = HERE.parents[1]                                     # 3_teachers
CODE = TEACH / "code"
sys.path.insert(0, str(CODE / "ood"))
from eval_ood import NETWORK, SETS, environment, predict, run  # noqa: E402

MODEL_DIR = TEACH / "1_physics_ablation" / "teachers_w0025" / "models"
BASE1 = ("Base1_w0025", "GridFM_PF_noParkQ_phys0025_cosine", "qu_gridfm_noparkq")   # label, run prefix, plugin
QV_OOD = HERE.parent / "qv" / "runs"                                                # GridFM-Q(V) w = 0.025 OOD runs
SEEDS = (0, 1, 2)
ID_RESULTS = TEACH / "1_physics_ablation" / "teachers_w0025" / "results" / "teachers" / "standard" / "metrics_per_run.csv"
RENAME = {"GridFM_PF_noParkQ_phys0025_cosine": "Base1_w0025", "GridFM_QU_phys0025_cosine": "QV_w0025",
          "TrainMean": "TrainMean"}
SHOW = ["TrainMean", "Base1_w0025", "QV_w0025"]
METRICS = ["Vm RMSE (pu)", "Vm RMSE Q(U) (pu)", "Va RMSE (deg)", "PBE mean (MVA)", "PBE mean Q(U) (MVA)", "viol band F1"]


def main():
    names = sys.argv[1:] or sorted(p.name for p in SETS.iterdir()
                                   if (p / "dataset_meta.json").exists() and not p.name.startswith("_"))
    env = environment()
    env = dict(env, PYTHONPATH=os.pathsep.join([str(CODE / "noparkq"), env["PYTHONPATH"]]))   # Base1 plugin
    out_root = HERE / "runs"
    label, prefix, plugin = BASE1
    for name in names:
        data, out = SETS / name, out_root / name
        print(f"[{name}]", flush=True)
        runs = [predict(f"{label}_s{s}", (MODEL_DIR / f"{prefix}_s{s}").resolve(), plugin, data, out, env)
                for s in SEEDS]
        if not (out / "results" / "summary.md").exists():
            run([sys.executable, str(CODE / "eval" / "evaluate.py"), "--data", str(data), "--network", NETWORK,
                 "--out", str(out / "results"), "--runs"] + [str(r) for r in runs], env, out / "evaluate_log.txt")

    # overview: ID reference + every set, Base1 (this folder) next to Q(V) (../ood) and the training mean
    d = pd.read_csv(ID_RESULTS).replace({"model": RENAME})
    frames = [d[d.model.isin(SHOW)].assign(set="ID (test)")]
    for p in sorted(out_root.iterdir()):
        for f in (p / "results" / "metrics_per_run.csv", QV_OOD / p.name / "results" / "metrics_per_run.csv"):
            if f.exists():
                r = pd.read_csv(f)
                r = r[r.model.isin(SHOW)]
                if f.is_relative_to(QV_OOD):
                    r = r[r.model != "TrainMean"]          # training mean taken once, from this folder's scoring
                frames.append(r.assign(set=p.name))
    allr = pd.concat(frames)
    allr.to_csv(HERE / "overview_per_run.csv", index=False)
    lines = ["# OOD test, GridFM-Base1 vs GridFM-Q(V), both at w = 0.025 (mean ± std over seeds 0-2)", ""]
    for m in METRICS:
        g = allr.groupby(["set", "model"])[m]
        mean, std = g.mean().unstack("model"), g.std().unstack("model")
        sets = ["ID (test)"] + [s for s in mean.index if s != "ID (test)"]
        cols = [c for c in SHOW if c in mean.columns]
        lines += [f"## {m}", "", "| set | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
        lines += [f"| {s} | " + " | ".join(
            f"{mean.loc[s, k]:.4g}" + ("" if pd.isna(std.loc[s, k]) else f" ± {std.loc[s, k]:.2g}") for k in cols)
            + " |" for s in sets]
        lines.append("")
    (HERE / "overview.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
