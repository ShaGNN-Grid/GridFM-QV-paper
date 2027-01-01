"""Train and evaluate GridFM_PF_noParkQ (GridFM_PF without the Q check at the park buses).

Runs run_experiment.py unchanged, with the plugin qu_gridfm_noparkq in place of qu_gridfm (it
registers the existing models too, so other configs run exactly as before). Run from qu_experiment:
  python noparkq/run_noparkq.py --models GridFM_PF_noParkQ_cosine --seeds 0 \
      --configs noparkq/configs --out noparkq/runs
All other arguments are those of run_experiment.py.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import run_experiment as rx  # noqa: E402

_run = rx.run


def run(cmd, env, log):
    cmd = ["qu_gridfm_noparkq" if c == "qu_gridfm" else c for c in cmd]
    env = dict(env, PYTHONPATH=os.pathsep.join([str(HERE), env["PYTHONPATH"]]))
    _run(cmd, env, log)


rx.run = run

if __name__ == "__main__":
    rx.main()
