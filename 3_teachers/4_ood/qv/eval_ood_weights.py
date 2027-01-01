"""OOD test of the GridFM-Q(V) teacher at physics weight w = 0.025 (seeds 0-2), no retraining.

Same procedure as ../../code/ood/eval_ood.py (whose predict() is reused unchanged): for every set in
2_data_generation/ood_test_data/, the model's config is repointed at the set's curves and park locations, graphkit
predicts the set's test hours, and eval/evaluate.py scores them against the set's pandapower truth.
Writes runs/<set>/ (predictions + results/) and overview.md / overview_per_run.csv (ID reference + every set).
Run from this folder (gridfm311-cuda env):  python eval_ood_weights.py   (restartable; finished steps are skipped)
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
CODE = HERE.parents[1] / "code"
SWEEP = HERE.parents[1] / "1_physics_ablation" / "weight_sweep"      # in-distribution reference results
MODEL_DIR = HERE.parents[1] / "1_physics_ablation" / "teachers_w0025" / "models"   # same weights as the sweep runs
sys.path.insert(0, str(CODE / "ood"))
from eval_ood import NETWORK, SETS, environment, predict, run  # noqa: E402

MODELS = {"QV_w0025": "GridFM_QU_phys0025_cosine"}   # label -> run prefix in MODEL_DIR
SEEDS = (0, 1, 2)
ID_RESULTS = SWEEP / "results" / "standard" / "metrics_per_run.csv"
METRICS = ["Vm RMSE (pu)", "Vm RMSE Q(U) (pu)", "Va RMSE (deg)", "PBE mean (MVA)", "PBE mean Q(U) (MVA)", "viol band F1"]


def main():
    names = sys.argv[1:] or sorted(p.name for p in SETS.iterdir()
                                   if (p / "dataset_meta.json").exists() and not p.name.startswith("_"))
    env = environment()
    out_root = HERE / "runs"
    for name in names:
        data, out = SETS / name, out_root / name
        print(f"[{name}]", flush=True)
        runs = [predict(f"{label}_s{s}", (MODEL_DIR / f"{prefix}_s{s}").resolve(), "qu_gridfm",
                        data, out, env) for label, prefix in MODELS.items() for s in SEEDS]
        if not (out / "results" / "summary.md").exists():
            run([sys.executable, str(CODE / "eval" / "evaluate.py"), "--data", str(data), "--network", NETWORK,
                 "--out", str(out / "results"), "--runs"] + [str(r) for r in runs], env, out / "evaluate_log.txt")

    rename = {prefix: label for label, prefix in MODELS.items()}
    d = pd.read_csv(ID_RESULTS).replace({"model": rename})
    frames = [d[d.model.isin(MODELS)].assign(set="ID (test)")]
    for p in sorted(out_root.iterdir()):
        f = p / "results" / "metrics_per_run.csv"
        if f.exists():
            r = pd.read_csv(f)
            frames.append(r[r.model.isin(MODELS)].assign(set=p.name))
    allr = pd.concat(frames)
    allr.to_csv(HERE / "overview_per_run.csv", index=False)
    lines = ["# OOD test, GridFM-Q(V) teacher at w = 0.025 (mean ± std over seeds 0-2)", ""]
    for m in METRICS:
        g = allr.groupby(["set", "model"])[m]
        mean, std = g.mean().unstack("model"), g.std().unstack("model")
        sets = ["ID (test)"] + [s for s in mean.index if s != "ID (test)"]
        lines += [f"## {m}", "", "| set | " + " | ".join(MODELS) + " |", "|---" * (len(MODELS) + 1) + "|"]
        lines += [f"| {s} | " + " | ".join(f"{mean.loc[s, k]:.4g} ± {std.loc[s, k]:.2g}" for k in MODELS) + " |"
                  for s in sets]
        lines.append("")
    (HERE / "overview.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
