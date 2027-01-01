Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01117 | 0.0242 | 7.093 | 8.904 | 87.12 | 191.2 | 0.2301 | 0.0646 | 0.1009 | 0 |
| TrainMean | 0.005214 | 0.004671 | 7.093 | 8.904 | 19.15 | 39.31 | 0.2011 | 0.847 | 0.325 | 0 |
| GridFM_QU_phys0025_cosine_flat_distill | 0.001719 ± 0.00012 | 0.001279 ± 0.00012 | 0.309 ± 0.035 | 0.3448 ± 0.043 | 1.055 ± 0.15 | 1.144 ± 0.18 | 0.3806 ± 0.028 | 0.9158 ± 0.015 | 0.5375 ± 0.03 | 0 ± 0 |
| GridFM_QU_phys0025_cosine_flat | 0.001762 ± 0.00042 | 0.001317 ± 0.00036 | 0.3762 ± 0.1 | 0.4245 ± 0.12 | 1.15 ± 0.52 | 1.331 ± 0.62 | 0.373 ± 0.13 | 0.9093 ± 0.018 | 0.5203 ± 0.14 | 0 ± 0 |
| GridFM_QU_phys0025_cosine_flat_traj | 0.001294 ± 5.6e-05 | 0.0009182 ± 6.8e-05 | 0.2707 ± 0.056 | 0.2962 ± 0.056 | 0.8361 ± 0.17 | 0.9082 ± 0.18 | 0.5497 ± 0.038 | 0.9373 ± 0.021 | 0.6923 ± 0.029 | 0 ± 0 |

Violations on test buses: limits 24, band (0.98, 1.04) 5038 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| GridFM_QU_phys0025_cosine_flat_distill | 1.081 ± 0.12 | 1.59e-06 ± 0 |
| GridFM_QU_phys0025_cosine_flat | 1.12 ± 0.34 | 1.59e-06 ± 0 |
| GridFM_QU_phys0025_cosine_flat_traj | 0.7661 ± 0.06 | 1.59e-06 ± 0 |
