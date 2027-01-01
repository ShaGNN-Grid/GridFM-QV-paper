"""Experiment A: deeper student (12 correction steps, H = 24) for the Q(U) model.

Motivation: the 6-step, H = 24 student of the Q(U) teacher collapsed to near-zero voltages in the
345 kV transformer-coupled sub-network (IEEE buses 63-65, 68, 81), while the PF student did not.
The Q(V) decoder turns every correction step into a fixed-point update through a steep curve, so
the hypothesis is that the student needs the teacher's correction depth, not its width.

Identical to ../run_distill.py except the student architecture and the output folder:
  student: num_layers 12 (teacher: 12), hidden_size 24 (teacher: 48), attention_head 4
  arms:    distill (output KD 0.75 to the frozen teacher of the same seed) and scratch (no KD)
  loss:    the teacher's blend (0.1 physics residual + 0.9 masked MSE) [+ KD]

Run from the qu_experiment folder (data paths are relative to it):
  python distill_deep/run_distill_deep.py --models GridFM_QU --seeds 0
Outputs: distill_deep/runs/<model>_<arm>_s<seed>/, scored in distill_deep/runs/results/.
From the 400-epoch teachers (runs_long/):
  python distill_deep/run_distill_deep.py --models GridFM_QU GridFM_PF --seeds 0 --epochs 400 \
         --teachers runs_long --out runs_long
"""
import argparse
import copy
import shutil
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent          # .../qu_experiment/distill_deep
EXP = HERE.parent                               # .../qu_experiment
sys.path.insert(0, str(EXP))
from run_experiment import environment, run, one  # noqa: E402  same graphkit plumbing (cwd = qu_experiment)

STUDENT = {"num_layers": 12, "hidden_size": 24, "attention_head": 4}

# Student failure checks (see runs_distill/Phase1_student_failure_analysis_v2.docx): each arm = (uses teacher, task fields)
ARMS = {
    "distill": (True, {}),                                   # output KD
    "scratch": (False, {}),                                  # no teacher
    "flat": (False, {"flat_start": True}),                   # B1: first step starts near 1.0 pu
    "leak": (False, {"qv_leak": 0.05}),                      # B2: Q(V) curve with sloped ends in training
    "traj": (True, {"kd_traj": 0.75}),                       # B3: output KD + trajectory (per-step) KD
    "flat_distill": (True, {"flat_start": True}),            # B1 + output KD
    "flat_traj": (True, {"flat_start": True, "kd_traj": 0.75}),  # B1 + output KD + trajectory KD
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", nargs="+", default=["GridFM_QU"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[0])
    ap.add_argument("--arms", nargs="+", default=["distill", "scratch"])
    ap.add_argument("--kd-output", type=float, default=0.75)
    ap.add_argument("--network", default="dk118_qu")
    ap.add_argument("--epochs", type=int, default=None)
    ap.add_argument("--teachers", default="runs", help="teacher run folder, relative to qu_experiment (e.g. runs_long)")
    ap.add_argument("--out", default="runs", help="output folder, relative to distill_deep (e.g. runs_long)")
    ap.add_argument("--layers", type=int, default=STUDENT["num_layers"])
    ap.add_argument("--hidden", type=int, default=STUDENT["hidden_size"])
    ap.add_argument("--heads", type=int, default=STUDENT["attention_head"])
    a = ap.parse_args()
    student = {"num_layers": a.layers, "hidden_size": a.hidden, "attention_head": a.heads}

    env = environment()
    teachers, out = EXP / a.teachers, HERE / a.out
    common = ["--data_path", "data", "--plugins", "qu_gridfm", "--exp_name", a.network]
    run_dirs = []

    for model in a.models:
        for seed in a.seeds:
            tdir = teachers / f"{model}_s{seed}"
            if not (tdir / "train.done").exists():
                raise FileNotFoundError(f"teacher not trained: {tdir}")
            ckpt = one(str(tdir / "train" / "*" / "*" / "artifacts" / "model" / "best_model_state_dict.pt"))
            tcfg = tdir / "config.yaml"
            base = yaml.safe_load(tcfg.read_text())

            for arm in a.arms:
                name = f"{model}_{arm}_s{seed}"
                rdir = out / name
                rdir.mkdir(parents=True, exist_ok=True)
                run_dirs.append(rdir)
                cfg = copy.deepcopy(base)
                cfg["seed"] = seed
                cfg["model"] = dict(cfg["model"], **student)
                use_teacher, extra = ARMS[arm]
                if use_teacher:
                    cfg["task"] = dict(cfg["task"], teacher_checkpoint=str(ckpt),
                                       teacher_config=str(tcfg), kd_output=a.kd_output)
                cfg["task"] = dict(cfg["task"], **extra)
                if a.epochs is not None:
                    cfg["training"] = dict(cfg["training"], epochs=a.epochs)
                (rdir / "config.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
                config, log = str(rdir / "config.yaml"), rdir / "log.txt"
                print(f"[{name}]", flush=True)

                if not (rdir / "train.done").exists():
                    shutil.rmtree(rdir / "train", ignore_errors=True)
                    run([sys.executable, "-m", "gridfm_graphkit", "train", "--config", config,
                         "--run_name", name, "--log_dir", str(rdir / "train")] + common, env, log)
                    (rdir / "train.done").write_text("ok")
                if not (rdir / "predictions.parquet").exists():
                    art = str(rdir / "train" / "*" / "*" / "artifacts")
                    shutil.rmtree(rdir / "eval", ignore_errors=True)
                    run([sys.executable, "-m", "gridfm_graphkit", "evaluate", "--config", config,
                         "--run_name", name, "--model_path", one(art + "/model/best_model_state_dict.pt"),
                         "--normalizer_stats", one(art + "/stats/normalizer_stats.pt"),
                         "--save_output", "--log_dir", str(rdir / "eval")] + common, env, log)
                    shutil.copy(one(str(rdir / "eval" / "*" / "*" / "artifacts" / "test" / f"{a.network}_predictions.parquet")),
                                rdir / "predictions.parquet")

    print("[evaluate]", flush=True)
    run([sys.executable, "eval/evaluate.py", "--data", "data", "--network", a.network,
         "--out", str(out / "results"), "--runs"] + [str(d) for d in run_dirs], env, out / "evaluate_log.txt")
    print((out / "results" / "summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
