"""Train and evaluate the Q(U) experiment: GridFM_PF vs GridFM_QU (and ablations), several seeds.

For each model and seed (same data, same day-based split, same hyperparameters, same seed list):
  1. train with graphkit's CLI (`--plugins qu_gridfm`), from scratch
  2. re-run the test split with the best validation weights and save the predictions
  3. finally score every run and the no-training baselines with eval/evaluate.py

Run from this folder:
  python run_experiment.py --models B2 P1 --seeds 0 1 2
  python run_experiment.py --smoke                         # tiny end-to-end check on data_smoke
Finished steps are skipped, so an interrupted run can simply be restarted.

graphkit is taken from $GRIDFM_GRAPHKIT, else ../../1_gridfm_base/gridfm-graphkit-main,
else whatever `import gridfm_graphkit` finds. It is never modified. ../../1_gridfm_base/gridfm-datakit-main
is put on the path as well (graphkit's CLI imports it).
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "1_gridfm_base"
VENDOR = BASE / "gridfm-graphkit-main"
DATAKIT = BASE / "gridfm-datakit-main"


def environment():
    paths = [str(HERE)]
    graphkit = os.environ.get("GRIDFM_GRAPHKIT") or (str(VENDOR) if VENDOR.exists() else None)
    if graphkit:
        paths.insert(0, graphkit)
    if DATAKIT.exists():
        paths.append(str(DATAKIT))
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(paths + [env["PYTHONPATH"]] if env.get("PYTHONPATH") else paths)
    env.setdefault("PYTHONWARNINGS", "ignore::FutureWarning")
    return env


def run(cmd, env, log):
    print("  $", " ".join(cmd), flush=True)
    with open(log, "a", encoding="utf-8") as fh:
        code = subprocess.call(cmd, env=env, cwd=HERE, stdout=fh, stderr=subprocess.STDOUT)
    if code:
        raise RuntimeError(f"command failed (exit {code}); see {log}")


def one(path_glob):
    hits = sorted(glob.glob(path_glob), key=os.path.getmtime)
    if not hits:
        raise FileNotFoundError(path_glob)
    return hits[-1]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", nargs="+", default=["GridFM_PF", "GridFM_QU"], help="config names in --configs")
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    ap.add_argument("--configs", default="configs")
    ap.add_argument("--data", default="data")
    ap.add_argument("--network", default="dk118_qu")
    ap.add_argument("--out", default="runs")
    ap.add_argument("--num_workers", type=int, default=None, help="override data.workers (0 on Windows if workers fail)")
    ap.add_argument("--epochs", type=int, default=None, help="override training.epochs (quick preliminary runs only)")
    ap.add_argument("--smoke", action="store_true", help="configs/smoke + data_smoke + runs_smoke, seed 0")
    a = ap.parse_args()
    if a.smoke:
        a.configs, a.data, a.out, a.seeds = "configs/smoke", "data_smoke", "runs_smoke", [0]

    env = environment()
    out = HERE / a.out
    workers = [] if a.num_workers is None else ["--num_workers", str(a.num_workers)]
    common = ["--data_path", a.data, "--plugins", "qu_gridfm", "--exp_name", a.network] + workers
    run_dirs = []
    for model in a.models:
        base = yaml.safe_load((HERE / a.configs / f"{model}.yaml").read_text())
        for seed in a.seeds:
            name = f"{model}_s{seed}"
            rdir = out / name
            rdir.mkdir(parents=True, exist_ok=True)
            run_dirs.append(rdir)
            cfg = dict(base, seed=seed)
            if a.epochs is not None:
                cfg["training"] = dict(cfg["training"], epochs=a.epochs)
            (rdir / "config.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
            config = str(rdir / "config.yaml")
            log = rdir / "log.txt"
            print(f"[{name}]", flush=True)

            if not (rdir / "train.done").exists():
                shutil.rmtree(rdir / "train", ignore_errors=True)
                run([sys.executable, "-m", "gridfm_graphkit", "train", "--config", config, "--run_name", name,
                     "--log_dir", str(rdir / "train")] + common, env, log)
                (rdir / "train.done").write_text("ok")
            if not (rdir / "predictions.parquet").exists():
                art = str(rdir / "train" / "*" / "*" / "artifacts")
                best = one(art + "/model/best_model_state_dict.pt")
                stats = one(art + "/stats/normalizer_stats.pt")
                shutil.rmtree(rdir / "eval", ignore_errors=True)
                run([sys.executable, "-m", "gridfm_graphkit", "evaluate", "--config", config, "--run_name", name,
                     "--model_path", best, "--normalizer_stats", stats, "--save_output",
                     "--log_dir", str(rdir / "eval")] + common, env, log)
                shutil.copy(one(str(rdir / "eval" / "*" / "*" / "artifacts" / "test" / f"{a.network}_predictions.parquet")),
                            rdir / "predictions.parquet")

    print("[evaluate]", flush=True)
    run([sys.executable, "eval/evaluate.py", "--data", a.data, "--network", a.network, "--out", str(out / "results"),
         "--runs"] + [str(d) for d in run_dirs], env, out / "evaluate_log.txt")
    print((out / "results" / "summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
