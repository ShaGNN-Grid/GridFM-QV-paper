"""Check GridFM_PF_noParkQ at the true solution (run from qu_experiment):
  python noparkq/check_noparkq.py
Feeds the true voltages and generator P through the GridFM_PF and GridFM_PF_noParkQ decoders:
  - both use the same inputs and masks (same transforms)
  - noParkQ closes the P balance at every bus and the Q balance at every bus (parks included)
  - GridFM_PF's Q gap at the parks equals the parks' true Q, so the two decoders differ only there
"""
import argparse
import sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "tests")]
import qu_gridfm_noparkq  # noqa: E402,F401  (registers both models)
from gridfm_graphkit.datasets.globals import QG_H  # noqa: E402
from check_plugin import load, residuals_at_truth  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config_pf", default="configs/GridFM_PF_cosine.yaml")
    ap.add_argument("--config_new", default="noparkq/configs/GridFM_PF_noParkQ_cosine.yaml")
    ap.add_argument("--data_path", default="data")
    ap.add_argument("--samples", type=int, default=20)
    a = ap.parse_args()
    args_pf, dm_pf = load(a.config_pf, a.data_path)
    args_new, dm_new = load(a.config_new, a.data_path)
    ds_pf, ds_new = dm_pf.train_datasets[0], dm_new.train_datasets[0]
    worst = {"new_P": 0.0, "new_Q": 0.0, "PF_Q_nonQU_minus_new": 0.0, "PF_Q_QU_vs_parkQ": 0.0}
    same_inputs = True
    for i in range(min(a.samples, len(ds_pf))):
        pf, new = ds_pf[i], ds_new[i]
        base, qu = float(pf.baseMVA), pf["bus"].qu
        same_inputs &= torch.equal(pf["bus"].x, new["bus"].x) and torch.equal(pf.mask_dict["bus"], new.mask_dict["bus"])
        rP, rQ = residuals_at_truth(args_new, new)
        pP, pQ = residuals_at_truth(args_pf, pf)
        worst["new_P"] = max(worst["new_P"], float(rP.abs().max()) * base)
        worst["new_Q"] = max(worst["new_Q"], float(rQ.abs().max()) * base)
        worst["PF_Q_nonQU_minus_new"] = max(worst["PF_Q_nonQU_minus_new"], float((pQ - rQ)[~qu].abs().max()) * base)
        worst["PF_Q_QU_vs_parkQ"] = max(worst["PF_Q_QU_vs_parkQ"], float((pQ[qu] + pf["bus"].y[qu, QG_H]).abs().max()) * base)
    print("  worst at the true solution (MW / Mvar):", {k: f"{v:.2e}" for k, v in worst.items()})
    tol = 1e-2
    checks = {
        "same inputs and masks as GridFM_PF": same_inputs,
        "noParkQ closes P at every bus": worst["new_P"] < tol,
        "noParkQ closes Q at every bus, parks included": worst["new_Q"] < tol,
        "same Q residual as GridFM_PF away from the parks": worst["PF_Q_nonQU_minus_new"] < tol,
        "GridFM_PF's Q gap at the parks = the parks' true Q": worst["PF_Q_QU_vs_parkQ"] < tol,
    }
    for k, ok in checks.items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {k}")
    print("ALL PASS" if all(checks.values()) else "FAILED")
    sys.exit(0 if all(checks.values()) else 1)


if __name__ == "__main__":
    main()
