# Physics-loss weight of the GridFM-Q(V) teacher

Loss = w × physics loss (power balance after each correction step, weighted towards the last steps) + (1 − w) ×
masked MSE of Vm and Va. Everything else is the GridFM-Q(V) teacher: same data and split, 12 correction steps,
hidden size 48, 8 heads, 200 epochs, cosine schedule, seeds 0, 1, 2.

| w | config (`configs/`) |
|---|---|
| 0 | `GridFM_QU_MSEonly_cosine` (= GridFM-Q(V)-MSE) |
| **0.025** (final) | `GridFM_QU_phys0025_cosine` |
| 0.05 | `GridFM_QU_phys005_cosine` |
| 0.1 | `GridFM_QU_cosine` |
| 0.3 | `GridFM_QU_phys03_cosine` |
| 0.5 | `GridFM_QU_phys05_cosine` |

The configs differ only in `training.loss_weights`. w = 0.025 has the lowest validation MSE in all three seeds and
is used for all final models; its weights are in `../teachers_w0025/models/GridFM_QU_phys0025_cosine_s*`. The
weights of the other sweep runs are not included; `models/` holds their configs and training logs.

Results (`results/`): `bus_type_summary.md` (RMSE per bus type, mean ± std over seeds), `standard/` (all-bus
metrics incl. band F1), `f1_per_bus_type.md` (`f1_per_bus_type.py`).

Train, predict and score one weight (from `3_teachers/code/`, about 75 min per run on one GPU; results in
`<out>/results/`):

```text
python run_experiment.py --models GridFM_QU_phys005_cosine --seeds 0 1 2 \
       --configs ../1_physics_ablation/weight_sweep/configs --out sweep_runs
```
