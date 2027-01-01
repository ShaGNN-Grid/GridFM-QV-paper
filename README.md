# GridFM with a Q(V) bus type: code, data and models

Code, data and trained models of the paper *Towards Efficient Edge AI for Power Flow in Renewable-Rich Grids with
Volt/VAR Control* (S. R. R. Puthanpurayil, V. A. Sanduleac, R. Teodorescu; Discover Artificial Intelligence).

Wind and solar parks under Volt/VAR control set their reactive power from their own terminal voltage, Q = q(V).
The existing GridFM treats a park bus as an ordinary PQ bus. GridFM-Q(V) gives the parks their own bus type: in
every correction step, the park's Q is taken from its characteristic at the predicted voltage.

| folder | content | size |
|---|---|---|
| [`2_data_generation/`](2_data_generation/) | Energinet hours on a Danish analogue of the IEEE 118-bus grid, solved with Q(V) control in pandapower: code, inputs, the dataset and the modified (out-of-distribution) test sets | 0.4 GB |
| [`3_teachers/`](3_teachers/) | the GridFM plugin, training and scoring code; physics-weight sweep, the five final teachers, season split, OOD tests | 1.9 GB |
| [`4_students/`](4_students/) | the distilled students (12 and 6 correction steps) of GridFM-Q(V) and GridFM-Base1 | 0.2 GB |

Each folder has its own README with its commands.

## Paper → repository

| in the paper | folder |
|---|---|
| dataset, Q(V) characteristic, data generation | `2_data_generation/` |
| physics-loss weight | `3_teachers/1_physics_ablation/weight_sweep/results/` |
| teacher comparison (RMSE per bus type, power balance, band F1) | `3_teachers/1_physics_ablation/teachers_w0025/results/teachers/` |
| season-based split | `3_teachers/2_season_split/results_baselines/` |
| modified test sets (out of distribution) | `3_teachers/4_ood/base1/overview.md`, sets in `2_data_generation/ood_test_data/` |
| students | `4_students/final_w0025/results_rmse/`, `4_students/final_w0025/*/results/` |

All results are on the test split (1 196 hours, 50 days not used in training), mean ± std over seeds 0, 1 and 2.

## Names

The paper writes Q(V); folder names write `QV`; run and task names keep the older `QU`.

| paper | run name | park bus |
|---|---|---|
| GridFM-Base1 | `GridFM_PF_noParkQ_phys0025_cosine` | PQ; park Q taken from the power balance (only P checked at the parks) |
| GridFM-Base2 (existing GridFM) | `GridFM_PF_phys0025_cosine` | PQ; park Q = 0 in the power balance |
| **GridFM-Q(V)** (proposed) | `GridFM_QU_phys0025_cosine` | own Q(V) bus type; Q = q(V) at the predicted voltage |
| GridFM-MSE | `GridFM_PF_MSEonly_cosine` | as Base2, trained without the physics loss |
| GridFM-Q(V)-MSE | `GridFM_QU_MSEonly_cosine` | as GridFM-Q(V), trained without the physics loss |

## Environments

| use | environment |
|---|---|
| data generation (CPU) | Python 3.11, `pandapower==3.5.6`, numpy, pandas, pyyaml, pyarrow, threadpoolctl, torch (CPU), `juliapkg==0.1.24` (imported by gridfm-datakit; Julia is never run), matpowercaseframes |
| training and scoring (GPU) | Python 3.11, torch 2.8.0 (CUDA 12.8), torch-geometric 2.7.0 with torch-scatter, lightning 2.6.1, mlflow, pandas, pyarrow, pyyaml, scipy, matplotlib; tested on an NVIDIA RTX 4500 Ada (24 GB) |

The existing GridFM libraries are used unchanged, in the versions of the paper:

```text
pip install gridfm-graphkit==0.0.6 gridfm-datakit==1.0.4
```

The Q(V) bus type is added from outside through graphkit's plugin mechanism (`3_teachers/code/qu_gridfm/`). Newer
graphkit versions changed the power-flow task and are not compatible.

## Quick check

Link the dataset once (`3_teachers/README.md`, Setup), then, from `3_teachers/code/`, re-create the test
predictions of the final GridFM-Q(V) teacher from its weights and score them (a few minutes on a GPU):

```text
python rescore.py --out check --runs ../1_physics_ablation/teachers_w0025/models/GridFM_QU_phys0025_cosine_s0 \
       ../1_physics_ablation/teachers_w0025/models/GridFM_QU_phys0025_cosine_s1 \
       ../1_physics_ablation/teachers_w0025/models/GridFM_QU_phys0025_cosine_s2
```

`check/results/metrics_per_run.csv` then matches
`3_teachers/1_physics_ablation/teachers_w0025/results/teachers/standard/metrics_per_run.csv`.

## Not included

- Test predictions (`rescore.py` writes them again from the weights) and Lightning checkpoints (needed only to
  resume training; the weights of the best validation epoch are included).
- Weights of the physics-weight sweep runs other than w = 0.025 (configs and results are included).
- graphkit's graph caches (`processed/`), rebuilt on first use.
- The edge-inference benchmark on the NVIDIA Jetson Orin Nano.

## License and sources

- Code: Apache License 2.0 ([`LICENSE`](LICENSE)).
- Dataset, trained models and results: CC BY 4.0 ([`LICENSE-DATA`](LICENSE-DATA)); please cite the paper.
- Third-party inputs keep their own terms ([`NOTICE`](NOTICE)): the IEEE 118-bus case from PGLib-OPF and the
  Energinet settlement data (Energi Data Service; source: Energinet). gridfm-graphkit and gridfm-datakit
  (Apache 2.0) are installed from PyPI, not included; the Q(V) plugin builds on gridfm-graphkit.
