Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01117 | 0.0242 | 7.093 | 8.904 | 87.12 | 191.2 | 0.2301 | 0.0646 | 0.1009 | 0 |
| TrainMean | 0.005214 | 0.004671 | 7.093 | 8.904 | 19.15 | 39.31 | 0.2011 | 0.847 | 0.325 | 0 |
| GridFM_PF_noParkQ_phys0025_cosine_flat_distill | 0.005118 ± 0.00025 | 0.006312 ± 0.00029 | 0.402 ± 0.0061 | 0.4519 ± 0.0052 | 9.779 ± 0.81 | 30.61 ± 3.1 | 0.2958 ± 0.0091 | 0.6786 ± 0.077 | 0.4108 ± 0.0051 | 0 ± 0 |
| GridFM_PF_noParkQ_phys0025_cosine_flat | 0.005644 ± 0.00018 | 0.006823 ± 0.00014 | 0.4546 ± 0.048 | 0.5226 ± 0.062 | 10.08 ± 1 | 31.81 ± 4.2 | 0.2898 ± 0.011 | 0.6112 ± 0.023 | 0.3932 ± 0.015 | 0 ± 0 |

Violations on test buses: limits 24, band (0.98, 1.04) 5038 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| GridFM_PF_noParkQ_phys0025_cosine_flat_distill | 22.98 ± 2.2 | 56.19 ± 0 |
| GridFM_PF_noParkQ_phys0025_cosine_flat | 23.56 ± 3.3 | 56.19 ± 0 |
