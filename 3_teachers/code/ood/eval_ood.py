"""Evaluate the final models on the OOD test sets (predict-then-score, no retraining).

For every set in 2_data_generation/ood_test_data/ and every model below:
  1. copy the model's config, repointing task.qu_info and data.split_from_existing_files at the set
     (so the Q(V) decoder uses the set's curves and park locations; teacher entries removed)
  2. graphkit evaluate with the trained weights and normalizer stats -> predictions.parquet
  3. eval/evaluate.py scores all models of the set against the set's pandapower truth
Then <out>/overview.md collects every set and the in-distribution reference in one table.
The OOD results of the paper were made by 3_teachers/4_ood/qv/eval_ood_weights.py (GridFM-Q(V)) and
3_teachers/4_ood/base1/eval_ood_base1.py (GridFM-Base1), which reuse predict() below; this script runs all five
final teachers (w = 0.025) the same way.

Run from 3_teachers/code (gridfm311-cuda env, `data` linked as in 3_teachers/README.md):
  python ood/eval_ood.py                               # every set, seed 0
  python ood/eval_ood.py --seeds 0 1 2                 # all seeds
  python ood/eval_ood.py --sets T1b_droop_x2           # one set
Finished steps are skipped, so an interrupted run can simply be restarted.
"""
import argparse
import os
import shutil
import sys
from pathlib import Path

import pandas as pd
import yaml

HERE = Path(__file__).resolve().parents[1]                      # 3_teachers/code
sys.path.insert(0, str(HERE))
from run_experiment import environment, one, run  # noqa: E402

WORK = HERE.parents[1]
SETS = WORK / "2_data_generation" / "ood_test_data"
NETWORK = "dk118_qu"
T = "../1_physics_ablation/teachers_w0025/models/"
# label -> (trained run folder relative to code/, plugin); label must end in _s<seed> for evaluate.py
MODELS = {
    "GridFM_PF_noParkQ_phys0025_cosine_s{s}": (T + "GridFM_PF_noParkQ_phys0025_cosine_s{s}", "qu_gridfm_noparkq"),
    "GridFM_PF_phys0025_cosine_s{s}": (T + "GridFM_PF_phys0025_cosine_s{s}", "qu_gridfm"),
    "GridFM_QU_phys0025_cosine_s{s}": (T + "GridFM_QU_phys0025_cosine_s{s}", "qu_gridfm"),
    "GridFM_PF_MSEonly_cosine_s{s}": (T + "GridFM_PF_MSEonly_cosine_s{s}", "qu_gridfm"),
    "GridFM_QU_MSEonly_cosine_s{s}": (T + "GridFM_QU_MSEonly_cosine_s{s}", "qu_gridfm"),
}
# in-distribution reference: result folder -> {model name there: label here}
ID_RESULTS = {WORK / "3_teachers/1_physics_ablation/teachers_w0025/results/teachers/standard": {}}
METRICS = ["Vm RMSE (pu)", "Vm RMSE Q(U) (pu)", "Va RMSE (deg)", "PBE mean (MVA)", "PBE mean Q(U) (MVA)", "viol band F1"]


def predict(label, src, plugin, data, out, env):
    rdir = out / label
    if (rdir / "predictions.parquet").exists():
        return rdir
    rdir.mkdir(parents=True, exist_ok=True)
    cfg = yaml.safe_load((src / "config.yaml").read_text())
    cfg["task"]["qu_info"] = str(data / NETWORK / "qu_info.pt")
    cfg["data"]["split_from_existing_files"] = str(data / NETWORK / "splits")
    for k in ("teacher_checkpoint", "teacher_config", "kd_output"):
        cfg["task"].pop(k, None)
    (rdir / "config.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    art = str(src / "train" / "*" / "*" / "artifacts")
    shutil.rmtree(rdir / "eval", ignore_errors=True)
    run([sys.executable, "-m", "gridfm_graphkit", "evaluate", "--config", str(rdir / "config.yaml"), "--run_name", label,
         "--model_path", one(art + "/model/best_model_state_dict.pt"), "--normalizer_stats", one(art + "/stats/normalizer_stats.pt"),
         "--save_output", "--log_dir", str(rdir / "eval"), "--data_path", str(data), "--plugins", plugin,
         "--exp_name", NETWORK], env, rdir / "log.txt")
    shutil.copy(one(str(rdir / "eval" / "*" / "*" / "artifacts" / "test" / f"{NETWORK}_predictions.parquet")),
                rdir / "predictions.parquet")
    shutil.rmtree(rdir / "eval", ignore_errors=True)            # predictions kept; graphkit logs are large
    return rdir


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sets", nargs="*", default=None, help="set names (default: every finished set)")
    ap.add_argument("--seeds", nargs="+", type=int, default=[0])
    ap.add_argument("--out", default="runs_ood")
    a = ap.parse_args()
    out_root = HERE / a.out
    names = a.sets or sorted(p.name for p in SETS.iterdir() if (p / "dataset_meta.json").exists() and not p.name.startswith("_"))
    env = environment()
    env = dict(env, PYTHONPATH=os.pathsep.join([str(HERE / "noparkq"), env["PYTHONPATH"]]))   # Base1 plugin

    for name in names:
        data = SETS / name
        if not (data / "dataset_meta.json").exists():
            print(f"[{name}] not built, skipped", flush=True)
            continue
        out = out_root / name
        print(f"[{name}]", flush=True)
        runs = []
        for seed in a.seeds:
            for label, (src, plugin) in MODELS.items():
                src = (HERE / src.format(s=seed)).resolve()
                if not (src / "train.done").exists():
                    print(f"  {src} not found, skipped", flush=True)
                    continue
                runs.append(predict(label.format(s=seed), src, plugin, data, out, env))
        if not (out / "results" / "summary.md").exists():
            run([sys.executable, "eval/evaluate.py", "--data", str(data), "--network", NETWORK, "--out", str(out / "results"),
                 "--runs"] + [str(r) for r in runs], env, out / "evaluate_log.txt")

    # overview: in-distribution reference + every scored set, models in rows
    labels = {k.rsplit("_s", 1)[0] for k in MODELS}
    frames = []
    for res, rename in ID_RESULTS.items():
        d = pd.read_csv(res / "metrics_per_run.csv").replace({"model": rename})
        frames.append(d[d.model.isin(labels) & d.seed.isin(a.seeds)].assign(set="ID (test)"))
    for p in sorted(out_root.iterdir()) if out_root.exists() else []:
        f = p / "results" / "metrics_per_run.csv"
        if f.exists():
            d = pd.read_csv(f)
            frames.append(d[d.model.isin(labels) & d.seed.isin(a.seeds)].assign(set=p.name))
    allr = pd.concat(frames)
    allr.to_csv(out_root / "overview_per_run.csv", index=False)
    lines = ["# OOD overview, final models (seed " + ", ".join(map(str, a.seeds)) + ")", ""]
    for m in METRICS:
        tab = allr.groupby(["model", "set"])[m].mean().unstack("set")
        cols = ["ID (test)"] + [c for c in tab.columns if c != "ID (test)"]
        tab = tab[[c for c in cols if c in tab.columns]]
        lines += [f"## {m}", "", "| model | " + " | ".join(tab.columns) + " |", "|---" * (len(tab.columns) + 1) + "|"]
        lines += [f"| {i} | " + " | ".join("" if pd.isna(v) else f"{v:.4g}" for v in r) + " |" for i, r in tab.iterrows()]
        lines.append("")
    (out_root / "overview.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
