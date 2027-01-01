# Students: distilled GridFM-Q(V) and GridFM-Base1 (w = 0.025)

Smaller students of the final GridFM-Q(V) and GridFM-Base1 teachers
(`../3_teachers/1_physics_ablation/teachers_w0025/models/`), each trained with the teacher of the same seed.
Hidden size 24, 4 attention heads; 12 correction steps (1.3 M parameters) or 6 steps (0.6 M). Cosine schedule,
200 epochs, seeds 0, 1, 2. The loss is the teacher's (w = 0.025), plus the distillation terms below.

All students use **flat start**: the voltage output starts at Vm = 1.0 pu, so training learns the deviations from it.

| run suffix | label in the results | knowledge distillation |
|---|---|---|
| `_flat_s<seed>` | noKD | none |
| `_flat_distill_s<seed>` | outKD | output KD: MSE between student and frozen teacher (Vm, Va), weight 0.75 |
| `_flat_traj_s<seed>` | trajKD | output KD + trajectory KD (student step k matched to teacher step round(k·12/L)), 0.75 each; Q(V) students only |

Runs: `final_w0025/{QV_12step, QV_6step, Base1_12step, Base1_6step}/<run>_s<seed>/`, same layout as the teachers.
The `teacher_checkpoint` path in each `config.yaml` is the one of the training machine; a new run writes its own.

Results:
- `final_w0025/results_rmse/bus_type_summary.md`: RMSE of Vm and Va and power-balance error per bus type, teachers
  and all students (mean ± std over seeds); `bus_type_per_run.csv` per seed
- `final_w0025/<folder>/results/`: all-bus metrics per folder (`metrics_mean.csv`, `metrics_std.csv`,
  `metrics_per_run.csv`, incl. band F1)

## Run (from `3_teachers/code/`)

```text
# re-create the test predictions from the included weights and score them
python rescore.py --out check_students --runs ../../4_students/final_w0025/QV_12step/GridFM_QU_phys0025_cosine_flat_traj_s0 ...

# train again; --teachers is relative to 3_teachers/code, --out relative to 3_teachers/code/distill_deep
T=../1_physics_ablation/teachers_w0025/models
python distill_deep/run_distill_deep.py --models GridFM_QU_phys0025_cosine --seeds 0 1 2 --teachers $T \
       --arms flat flat_distill flat_traj --out runs_QV_12step
python distill_deep/run_distill_deep.py --models GridFM_QU_phys0025_cosine --seeds 0 1 2 --teachers $T --layers 6 \
       --arms flat flat_distill flat_traj --out runs_QV_6step
python noparkq/run_noparkq_students.py --models GridFM_PF_noParkQ_phys0025_cosine --seeds 0 1 2 --teachers $T \
       --arms flat flat_distill --out runs_Base1_12step
python noparkq/run_noparkq_students.py --models GridFM_PF_noParkQ_phys0025_cosine --seeds 0 1 2 --teachers $T --layers 6 \
       --arms flat flat_distill --out runs_Base1_6step
```

The student options (flat start, output and trajectory KD) are in `3_teachers/code/qu_gridfm/tasks.py`.
