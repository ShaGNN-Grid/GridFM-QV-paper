"""Train students with distill_deep/run_distill_deep.py unchanged, using the plugin qu_gridfm_noparkq
(which also registers the existing models), so GridFM-Base1 (GridFM_PF_noParkQ) teachers can be
distilled. Run from qu_experiment, with run_distill_deep.py's arguments, e.g.
  python noparkq/run_noparkq_students.py --models GridFM_PF_noParkQ_cosine --seeds 0 \
      --teachers noparkq/runs --arms flat flat_distill --out ../noparkq/students_12step
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "distill_deep")]
import run_distill_deep as rdd  # noqa: E402

_run = rdd.run


def run(cmd, env, log):
    cmd = ["qu_gridfm_noparkq" if c == "qu_gridfm" else c for c in cmd]
    env = dict(env, PYTHONPATH=os.pathsep.join([str(HERE), env["PYTHONPATH"]]))
    _run(cmd, env, log)


rdd.run = run

if __name__ == "__main__":
    rdd.main()
