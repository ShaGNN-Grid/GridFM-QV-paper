"""Re-create the test predictions of trained models from their weights and score them (no training).

The repository holds the weights (best validation epoch) and normaliser of every model, not the predictions.
For each run folder, this script runs graphkit's evaluate with those weights on the test split (predict() of
ood/eval_ood.py, the same call used for the OOD study), writes <out>/<run>/predictions.parquet, and scores all
runs with eval/evaluate.py into <out>/results/ (summary.md, metrics_per_run.csv, metrics_mean.csv, ...).

Run from 3_teachers/code (with `data` linked as in 3_teachers/README.md), e.g. the final GridFM-Q(V) teacher:
  python rescore.py --runs ../1_physics_ablation/teachers_w0025/models/GridFM_QU_phys0025_cosine_s0 \
                           ../1_physics_ablation/teachers_w0025/models/GridFM_QU_phys0025_cosine_s1 \
                           ../1_physics_ablation/teachers_w0025/models/GridFM_QU_phys0025_cosine_s2 --out check
Season split: add --data ../2_season_split/data. Per-bus-type tables (RMSE per bus type, as in the paper):
  python final_results/bus_metrics.py --out check/bus_types --models "GridFM-Q(V)=check/GridFM_QU_phys0025_cosine"
GridFM-Base1 runs (name contains noParkQ) use their own plugin automatically. Finished runs are skipped.
"""
import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "ood"))
from eval_ood import NETWORK, environment, predict, run  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", nargs="+", required=True, help="trained run folders (<name>_s<seed>)")
    ap.add_argument("--data", default="data", help="dataset folder (default: the linked main dataset)")
    ap.add_argument("--out", default="check")
    a = ap.parse_args()
    data, out = (HERE / a.data).resolve(), (HERE / a.out).resolve()
    env = environment()
    env = dict(env, PYTHONPATH=os.pathsep.join([str(HERE / "noparkq"), env["PYTHONPATH"]]))   # Base1 plugin
    done = []
    for r in a.runs:
        src = (HERE / r).resolve()
        plugin = "qu_gridfm_noparkq" if "noParkQ" in src.name else "qu_gridfm"
        print(f"[{src.name}] {plugin}", flush=True)
        done.append(predict(src.name, src, plugin, data, out, env))
    run([sys.executable, str(HERE / "eval" / "evaluate.py"), "--data", str(data), "--network", NETWORK,
         "--out", str(out / "results"), "--runs"] + [str(d) for d in done], env, out / "evaluate_log.txt")
    print((out / "results" / "summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
