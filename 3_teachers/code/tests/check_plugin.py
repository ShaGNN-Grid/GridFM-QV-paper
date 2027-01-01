"""Check the qu_gridfm plugin on a built dataset (run from the qu_experiment folder):

  python tests/check_plugin.py --config_pf configs/smoke/GridFM_PF.yaml --config_qu configs/smoke/GridFM_QU.yaml --data_path data_smoke

1. GridFM_PF and GridFM_QU load the same scenarios as the same graph (same generators and branches).
2. Masks: at Q(U) buses Vm and Va are predicted and the Qg input is hidden, in both.
3. Physics at the true solution: feed the true voltages through each model's decoder and nodal
   balance. GridFM_QU must close the balance at every bus; GridFM_PF at every bus except reactive
   power at the Q(U) buses, where the gap is exactly the parks' true Q (what GridFM_PF cannot represent).
"""
import argparse
import os
import sys

import torch
import yaml
from torch_scatter import scatter_add

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import qu_gridfm  # noqa: E402,F401  (registers the plugin)
from gridfm_graphkit.datasets.globals import PG_H, QG_H, VA_H, VM_H  # noqa: E402
from gridfm_graphkit.datasets.hetero_powergrid_datamodule import LitGridHeteroDataModule  # noqa: E402
from gridfm_graphkit.io.param_handler import NestedNamespace, get_physics_decoder  # noqa: E402
from gridfm_graphkit.models.utils import ComputeBranchFlow, ComputeNodeInjection, ComputeNodeResiduals  # noqa: E402


def load(config, data_path):
    args = NestedNamespace(**yaml.safe_load(open(config)))
    dm = LitGridHeteroDataModule(args, data_path)
    dm.setup("fit")
    return args, dm


def residuals_at_truth(args, data):
    """Nodal residuals when the decoder is fed the true Vm/Va and true generator P."""
    y_bus = data["bus"].y
    pred = torch.stack([y_bus[:, VM_H], y_bus[:, VA_H]], dim=1)
    e_bus = data["bus", "connects", "bus"].edge_index
    attr = data["bus", "connects", "bus"].edge_attr
    n = pred.size(0)
    Pft, Qft = ComputeBranchFlow()(pred, e_bus, attr)
    P_in, Q_in = ComputeNodeInjection()(Pft, Qft, e_bus, n)
    _, gen_to_bus = data["gen", "connected_to", "bus"].edge_index
    agg = scatter_add(data["gen"].y[:, PG_H], gen_to_bus, dim=0, dim_size=n)
    out = get_physics_decoder(args)(P_in, Q_in, pred, data["bus"].x, agg, data.mask_dict)
    return ComputeNodeResiduals()(P_in, Q_in, out, data["bus"].x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config_pf", default="configs/smoke/GridFM_PF.yaml")
    ap.add_argument("--config_qu", default="configs/smoke/GridFM_QU.yaml")
    ap.add_argument("--data_path", default="data_smoke")
    ap.add_argument("--samples", type=int, default=20)
    a = ap.parse_args()
    fails = []

    def check(name, ok, detail=""):
        print(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")
        if not ok:
            fails.append(name)

    args_pf, dm_pf = load(a.config_pf, a.data_path)
    args_qu, dm_qu = load(a.config_qu, a.data_path)
    check("same train/val/test scenarios", dm_pf.train_scenario_ids == dm_qu.train_scenario_ids
          and dm_pf.val_scenario_ids == dm_qu.val_scenario_ids and dm_pf.test_scenario_ids == dm_qu.test_scenario_ids,
          f"({len(dm_pf.train_scenario_ids)}/{len(dm_pf.val_scenario_ids)}/{len(dm_pf.test_scenario_ids)})")

    ds_pf, ds_qu = dm_pf.train_datasets[0], dm_qu.train_datasets[0]
    worst = {"QU_P": 0.0, "QU_Q": 0.0, "PF_P": 0.0, "PF_Q_nonQU": 0.0, "PF_Q_QU_vs_parkQ": 0.0}
    base = None
    for i in range(min(a.samples, len(ds_pf))):
        pf, qu_s = ds_pf[i], ds_qu[i]
        base = float(pf.baseMVA)
        qu = qu_s["bus"].qu
        if i == 0:
            check("same graph: generators", pf["gen"].x.shape == qu_s["gen"].x.shape)
            check("same graph: branches", torch.equal(pf["bus", "connects", "bus"].edge_index, qu_s["bus", "connects", "bus"].edge_index))
            check("bus input width GridFM_PF / GridFM_QU", (pf["bus"].x.size(1), qu_s["bus"].x.size(1)) == (args_pf.model.input_bus_dim, args_qu.model.input_bus_dim),
                  f"{pf['bus'].x.size(1)} / {qu_s['bus'].x.size(1)}")
            check("Q(U) buses found", int(qu.sum()) > 0, f"({int(qu.sum())})")
            for name, d in (("GridFM_PF", pf), ("GridFM_QU", qu_s)):
                m = d.mask_dict["bus"]
                check(f"{name}: Vm, Va predicted and Qg hidden at Q(U) buses", bool(m[qu][:, [VM_H, VA_H, QG_H]].all()))
                check(f"{name}: Qg input zero at Q(U) buses", bool((d["bus"].x[qu, QG_H] == 0).all()))
            check("GridFM_PF: Q(U) buses are PQ", bool(pf.mask_dict["PQ"][qu].all()))
            check("GridFM_QU: Q(U) buses are their own type", bool((~qu_s.mask_dict["PQ"][qu]).all() and qu_s.mask_dict["QU"][qu].all()))
        rP, rQ = residuals_at_truth(args_qu, qu_s)
        worst["QU_P"] = max(worst["QU_P"], float(rP.abs().max()))
        worst["QU_Q"] = max(worst["QU_Q"], float(rQ.abs().max()))
        rP, rQ = residuals_at_truth(args_pf, pf)
        park_q = pf["bus"].y[:, QG_H]  # true Q of the parks (normalized), the part GridFM_PF cannot represent
        worst["PF_P"] = max(worst["PF_P"], float(rP.abs().max()))
        worst["PF_Q_nonQU"] = max(worst["PF_Q_nonQU"], float(rQ[~qu].abs().max()))
        worst["PF_Q_QU_vs_parkQ"] = max(worst["PF_Q_QU_vs_parkQ"], float((rQ[qu] + park_q[qu]).abs().max()))
    mw = {k: v * base for k, v in worst.items()}  # normalized power -> MW / Mvar
    print("  worst residual at the true solution (MW / Mvar):", {k: f"{v:.2e}" for k, v in mw.items()})
    tol = 1e-2
    check("GridFM_QU closes P and Q balance at every bus", mw["QU_P"] < tol and mw["QU_Q"] < tol)
    check("GridFM_PF closes P balance at every bus", mw["PF_P"] < tol)
    check("GridFM_PF closes Q balance except at Q(U) buses", mw["PF_Q_nonQU"] < tol)
    check("GridFM_PF's Q gap at Q(U) buses = the parks' true Q", mw["PF_Q_QU_vs_parkQ"] < tol)
    print("ALL PASS" if not fails else f"{len(fails)} FAILED: {fails}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
