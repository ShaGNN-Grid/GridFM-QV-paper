Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01117 | 0.0242 | 7.093 | 8.904 | 87.12 | 191.2 | 0.2301 | 0.0646 | 0.1009 | 0 |
| TrainMean | 0.005214 | 0.004671 | 7.093 | 8.904 | 19.15 | 39.31 | 0.2011 | 0.847 | 0.325 | 0 |
| GridFM_QU_phys0025_cosine_flat_distill | 0.00279 ± 0.00024 | 0.002027 ± 0.00018 | 0.3982 ± 0.014 | 0.4478 ± 0.025 | 2.286 ± 0.21 | 2.667 ± 0.25 | 0.1174 ± 0.015 | 0.7553 ± 0.062 | 0.2031 ± 0.025 | 0 ± 0 |
| GridFM_QU_phys0025_cosine_flat | 0.002999 ± 0.00019 | 0.002179 ± 0.00018 | 0.472 ± 0.04 | 0.5437 ± 0.049 | 2.376 ± 0.26 | 2.788 ± 0.19 | 0.1089 ± 0.018 | 0.7256 ± 0.035 | 0.1892 ± 0.029 | 0 ± 0 |
| GridFM_QU_phys0025_cosine_flat_traj | 0.002398 ± 0.00068 | 0.001737 ± 0.00045 | 0.5241 ± 0.023 | 0.5998 ± 0.026 | 2.197 ± 0.33 | 2.605 ± 0.36 | 0.2115 ± 0.097 | 0.8496 ± 0.15 | 0.3353 ± 0.14 | 0 ± 0 |

Violations on test buses: limits 24, band (0.98, 1.04) 5038 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| GridFM_QU_phys0025_cosine_flat_distill | 1.801 ± 0.2 | 1.59e-06 ± 0 |
| GridFM_QU_phys0025_cosine_flat | 1.94 ± 0.2 | 1.59e-06 ± 0 |
| GridFM_QU_phys0025_cosine_flat_traj | 1.539 ± 0.47 | 1.59e-06 ± 0 |
