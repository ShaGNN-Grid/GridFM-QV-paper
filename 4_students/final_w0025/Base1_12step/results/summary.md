Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01117 | 0.0242 | 7.093 | 8.904 | 87.12 | 191.2 | 0.2301 | 0.0646 | 0.1009 | 0 |
| TrainMean | 0.005214 | 0.004671 | 7.093 | 8.904 | 19.15 | 39.31 | 0.2011 | 0.847 | 0.325 | 0 |
| GridFM_PF_noParkQ_phys0025_cosine_flat_distill | 0.005062 ± 0.001 | 0.006531 ± 0.0014 | 0.3476 ± 0.079 | 0.3849 ± 0.081 | 9.862 ± 2.5 | 33.03 ± 7.6 | 0.2897 ± 0.0054 | 0.7089 ± 0.18 | 0.4069 ± 0.033 | 0 ± 0 |
| GridFM_PF_noParkQ_phys0025_cosine_flat | 0.004786 ± 0.00026 | 0.006098 ± 0.00032 | 0.2735 ± 0.054 | 0.3102 ± 0.063 | 9.293 ± 0.8 | 32.21 ± 2.7 | 0.3001 ± 0.017 | 0.6381 ± 0.062 | 0.408 ± 0.027 | 0 ± 0 |

Violations on test buses: limits 24, band (0.98, 1.04) 5038 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| GridFM_PF_noParkQ_phys0025_cosine_flat_distill | 24.66 ± 5.6 | 56.19 ± 0 |
| GridFM_PF_noParkQ_phys0025_cosine_flat | 24.93 ± 2 | 56.19 ± 0 |
