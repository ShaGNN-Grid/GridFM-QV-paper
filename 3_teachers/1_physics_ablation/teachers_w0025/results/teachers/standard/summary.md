Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01117 | 0.0242 | 7.093 | 8.904 | 87.12 | 191.2 | 0.2301 | 0.0646 | 0.1009 | 0 |
| TrainMean | 0.005214 | 0.004671 | 7.093 | 8.904 | 19.15 | 39.31 | 0.2011 | 0.847 | 0.325 | 0 |
| GridFM_PF_noParkQ_phys0025_cosine | 0.002628 ± 0.00081 | 0.00315 ± 0.001 | 0.2512 ± 0.11 | 0.2743 ± 0.12 | 4.268 ± 1.7 | 14.22 ± 5.1 | 0.3471 ± 0.034 | 0.8003 ± 0.054 | 0.4836 ± 0.038 | 0.1111 ± 0.16 |
| GridFM_PF_phys0025_cosine | 0.008547 ± 0.0004 | 0.01329 ± 0.00027 | 0.3033 ± 0.093 | 0.349 ± 0.1 | 9.397 ± 0.27 | 31.8 ± 0.34 | 0.6329 ± 0.051 | 0.1528 ± 0.0063 | 0.2457 ± 0.0043 | 0.4861 ± 0.5 |
| GridFM_QU_phys0025_cosine | 0.0005406 ± 4.4e-05 | 0.0003428 ± 4.4e-05 | 0.1796 ± 0.044 | 0.2017 ± 0.054 | 0.2931 ± 0.092 | 0.3145 ± 0.095 | 0.7771 ± 0.015 | 0.9416 ± 0.0055 | 0.8514 ± 0.0091 | 0.625 ± 0.14 |
| GridFM_PF_MSEonly_cosine | 0.003567 ± 0.00058 | 0.003213 ± 0.00027 | 0.5186 ± 0.18 | 0.5415 ± 0.18 | 34.86 ± 14 | 41.81 ± 13 | 0.3945 ± 0.15 | 0.5115 ± 0.045 | 0.43 ± 0.081 | 0 ± 0 |
| GridFM_QU_MSEonly_cosine | 0.001503 ± 0.0003 | 0.001288 ± 0.00017 | 0.223 ± 0.028 | 0.2355 ± 0.027 | 15.16 ± 2.4 | 18.73 ± 2.3 | 0.6589 ± 0.092 | 0.8116 ± 0.02 | 0.7258 ± 0.063 | 0.3611 ± 0.19 |

Violations on test buses: limits 24, band (0.98, 1.04) 5038 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| GridFM_PF_noParkQ_phys0025_cosine | 10.98 ± 3.8 | 56.19 ± 0 |
| GridFM_PF_phys0025_cosine | 22.44 ± 0 | 56.19 ± 0 |
| GridFM_QU_phys0025_cosine | 0.2851 ± 0.037 | 1.59e-06 ± 0 |
| GridFM_PF_MSEonly_cosine | 22.44 ± 0 | 56.19 ± 0 |
| GridFM_QU_MSEonly_cosine | 1.513 ± 0.22 | 1.59e-06 ± 0 |
