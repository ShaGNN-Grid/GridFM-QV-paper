"""Build every OOD set of the plan (README.md): Stage 1 one factor at a time, Stage 2 combined.

  python make_all.py                     # all sets, full test split
  python make_all.py --hours 200         # trial: first 200 test hours, written to ../ood_test_data/_trial/
  python make_all.py --only T3a_swap4_d0 S2_combined

Sets that already exist are skipped, so an interrupted build can simply be restarted.
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

SETS = {
    # Stage 1 -- T1 curves
    "T1a_ref_p002":      ["--ref-shift", "0.02"],
    "T1a_ref_m002":      ["--ref-shift", "-0.02"],
    "T1b_droop_x2":      ["--droop-scale", "2.0"],
    "T1b_droop_x05":     ["--droop-scale", "0.5"],
    "T1c_random_curves": ["--random-curves", "0"],
    # Stage 1 -- T2 controller mismatch
    "T2_gain_09":        ["--q-gain", "0.9"],
    "T2_gain_11":        ["--q-gain", "1.1"],
    # Stage 1 -- T3 spatial
    **{f"T3a_swap{k}_d{d}": ["--swap", str(k), "--swap-seed", str(d)] for k in (4, 8) for d in (0, 1, 2)},
    "T3b_cluster6":      ["--cluster", "6"],
    # Stage 2 -- combined: parks at new buses, each with its own curve, imperfect inverter
    "S2_combined":       ["--random-curves", "0", "--q-gain", "0.9", "--swap", "4", "--swap-seed", "0"],
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hours", default="all")
    ap.add_argument("--only", nargs="*", default=None)
    a = ap.parse_args()
    names = a.only or list(SETS)
    unknown = set(names) - set(SETS)
    if unknown:
        raise SystemExit(f"unknown sets: {sorted(unknown)}")
    trial = a.hours != "all"
    failed = []
    for name in names:
        tag = f"_trial/{name}" if trial else name
        if (HERE.parent / "ood_test_data" / tag / "dataset_meta.json").exists():
            print(f"[{tag}] exists, skipped", flush=True)
            continue
        cmd = [sys.executable, str(HERE / "make_ood.py"), "--name", tag, "--hours", a.hours] + SETS[name]
        if subprocess.call(cmd, cwd=HERE):
            failed.append(name)
    print("DONE" if not failed else f"FAILED: {failed}", flush=True)


if __name__ == "__main__":
    main()
