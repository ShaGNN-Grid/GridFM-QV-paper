# Final teachers (physics weight w = 0.025)

Loss = 0.025 × physics loss + 0.975 × masked MSE for every model with a physics loss (w chosen in
`../weight_sweep/`); the two MSE-only models use w = 0. Seeds 0, 1, 2.

| paper | config (`configs/`) and runs (`models/<config>_s<seed>`) | runner |
|---|---|---|
| GridFM-Base1 | `GridFM_PF_noParkQ_phys0025_cosine` | `noparkq/run_noparkq.py` |
| GridFM-Base2 (existing GridFM) | `GridFM_PF_phys0025_cosine` | `run_experiment.py` |
| **GridFM-Q(V)** | `GridFM_QU_phys0025_cosine` | `run_experiment.py` |
| GridFM-MSE | `GridFM_PF_MSEonly_cosine` | `run_experiment.py` |
| GridFM-Q(V)-MSE | `GridFM_QU_MSEonly_cosine` | `run_experiment.py` |

Each run folder holds `config.yaml`, the weights of the best validation epoch and the normaliser
(`train/<exp>/<run>/artifacts/`), graphkit's training record and `log.txt`.

Results (`results/teachers/`): `bus_type_summary.md` (RMSE of Vm, Va and power-balance error per bus type, mean ±
std over seeds), `standard/` (all-bus metrics, band precision / recall / F1), per-bus tables and figures.

From `3_teachers/code/`:

```text
# re-create the test predictions from the included weights and score them (no training)
python rescore.py --out check_teachers --runs ../1_physics_ablation/teachers_w0025/models/GridFM_QU_phys0025_cosine_s0 ...

# train again (about 75 min per run on one GPU)
python run_experiment.py --models GridFM_QU_phys0025_cosine GridFM_PF_phys0025_cosine GridFM_PF_MSEonly_cosine \
       GridFM_QU_MSEonly_cosine --seeds 0 1 2 --configs ../1_physics_ablation/teachers_w0025/configs --out new_teachers
python noparkq/run_noparkq.py --models GridFM_PF_noParkQ_phys0025_cosine --seeds 0 1 2 \
       --configs ../1_physics_ablation/teachers_w0025/configs --out new_teachers

# per-bus-type tables of a set of runs (NAME=PREFIX means the runs PREFIX_s0, _s1, _s2)
python final_results/bus_metrics.py --out new_teachers/bus_types \
       --models "GridFM-Q(V)=new_teachers/GridFM_QU_phys0025_cosine" "GridFM-Base1=new_teachers/GridFM_PF_noParkQ_phys0025_cosine"
```
