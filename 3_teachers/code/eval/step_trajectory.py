"""Per-correction-step predictions of a trained model (diagnostic for trajectory distillation).

Hooks the physics decoder, which runs once per correction step, and records each step's bus output
(Vm, Va, ...) for the test split. The outputs are de-normalised exactly as graphkit's predict_step does.
Prints the Vm MAE per step, for all buses and for a chosen bus group (default: the 345 kV region, which is
where the students collapse), and writes the per-step, per-bus mean |Vm error| to --out (CSV).

Run from qu_experiment (PYTHONPATH must include graphkit, the datakit vendor folder and this folder):
  python eval/step_trajectory.py --run runs_stability/GridFM_QU_cosine_s0 --out <csv> [--max-batches 5]
"""
import argparse
import glob
from pathlib import Path

import pandas as pd
import torch
import yaml

from gridfm_graphkit.cli import _load_plugins, _normalize_loaded_state_dict_keys
from gridfm_graphkit.datasets.hetero_powergrid_datamodule import LitGridHeteroDataModule
from gridfm_graphkit.datasets.globals import VM_OUT, VM_H
from gridfm_graphkit.io.param_handler import NestedNamespace, get_task

GROUP_345KV = [63, 64, 65, 68, 81]   # IEEE 1-based


def one(pattern):
    hits = sorted(glob.glob(pattern))
    if not hits:
        raise FileNotFoundError(pattern)
    return hits[-1]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True, help="run folder with config.yaml and train/*/*/artifacts")
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", required=True)
    ap.add_argument("--group", nargs="+", type=int, default=GROUP_345KV, help="1-based buses to report separately")
    ap.add_argument("--max-batches", type=int, default=None)
    a = ap.parse_args()

    run = Path(a.run)
    cfg = yaml.safe_load((run / "config.yaml").read_text())
    for k in [k for k in cfg["task"] if k.startswith(("teacher_", "kd_"))]:
        cfg["task"].pop(k)
    cfg["data"]["workers"] = 0
    args = NestedNamespace(**cfg)
    art = str(run / "train" / "*" / "*" / "artifacts")
    _load_plugins(["qu_gridfm"])
    dm = LitGridHeteroDataModule(args, a.data, normalizer_stats_path=one(art + "/stats/normalizer_stats.pt"))
    task = get_task(args, dm.data_normalizers)
    state = torch.load(one(art + "/model/best_model_state_dict.pt"), map_location="cpu")
    task.load_state_dict(_normalize_loaded_state_dict_keys(state))
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    task.to(dev).eval()
    dm.setup("test")
    norm = dm.data_normalizers[0]

    steps = []
    hook = task.model.physics_decoder.register_forward_hook(lambda m, i, o: steps.append(o.detach().clone()))
    rows = []
    with torch.no_grad():
        for b, batch in enumerate(dm.test_dataloader()[0] if isinstance(dm.test_dataloader(), list) else dm.test_dataloader()):
            if a.max_batches is not None and b >= a.max_batches:
                break
            batch = batch.to(dev)
            steps.clear()
            output, _ = task.shared_step(batch)
            norm.inverse_transform(batch)
            final = {"bus": output["bus"].clone(), "gen": output["gen"].clone()}
            norm.inverse_output(final, batch)
            vm_true = batch.y_dict["bus"][:, VM_H]
            bus_batch = batch.batch_dict["bus"]
            local = torch.cat([torch.arange(c, device=dev) for c in torch.bincount(bus_batch)])
            for k, s in enumerate(steps):
                o = {"bus": s.clone(), "gen": output["gen"].clone()}
                norm.inverse_output(o, batch)
                rows.append(pd.DataFrame({"step": k + 1, "bus": (local + 1).cpu().numpy(),
                                          "vm_pred": o["bus"][:, VM_OUT].cpu().numpy(),
                                          "vm_final": final["bus"][:, VM_OUT].cpu().numpy()}))
            truth = pd.DataFrame({"bus": (local + 1).cpu().numpy(), "vm_true": vm_true.cpu().numpy()}) if vm_true is not None else None
            if truth is not None:
                for r in rows[-len(steps):]:
                    r["vm_true"] = truth.vm_true.values
    hook.remove()

    d = pd.concat(rows)
    last = d.step.max()
    assert (d[d.step == last].vm_pred - d[d.step == last].vm_final).abs().max() < 1e-5, "last hooked step != model output"
    d["err"] = (d.vm_pred - d.vm_true).abs()
    per = d.groupby(["step", "bus"]).agg(err=("err", "mean"), vm_pred=("vm_pred", "mean"), vm_true=("vm_true", "mean")).reset_index()
    per.to_csv(a.out, index=False)
    g = d[d.bus.isin(a.group)]
    summary = pd.DataFrame({"Vm MAE all": d.groupby("step").err.mean(), f"Vm MAE {a.group}": g.groupby("step").err.mean(),
                            f"mean Vm {a.group}": g.groupby("step").vm_pred.mean()})
    print(run.name, f"(true mean Vm {a.group}: {g.vm_true.mean():.4f})")
    print(summary.round(5).to_string())


if __name__ == "__main__":
    main()
