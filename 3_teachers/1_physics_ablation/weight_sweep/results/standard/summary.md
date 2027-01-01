Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01117 | 0.0242 | 7.093 | 8.904 | 87.12 | 191.2 | 0.2301 | 0.0646 | 0.1009 | 0 |
| TrainMean | 0.005214 | 0.004671 | 7.093 | 8.904 | 19.15 | 39.31 | 0.2011 | 0.847 | 0.325 | 0 |
| GridFM_QU_MSEonly_cosine | 0.001503 ± 0.0003 | 0.001288 ± 0.00017 | 0.223 ± 0.028 | 0.2355 ± 0.027 | 15.16 ± 2.4 | 18.73 ± 2.3 | 0.6589 ± 0.092 | 0.8116 ± 0.02 | 0.7258 ± 0.063 | 0.3611 ± 0.19 |
| GridFM_QU_phys0025_cosine | 0.0005406 ± 4.4e-05 | 0.0003428 ± 4.4e-05 | 0.1796 ± 0.044 | 0.2017 ± 0.054 | 0.2931 ± 0.092 | 0.3145 ± 0.095 | 0.7771 ± 0.015 | 0.9416 ± 0.0055 | 0.8514 ± 0.0091 | 0.625 ± 0.14 |
| GridFM_QU_phys005_cosine | 0.0008214 ± 0.00016 | 0.0005736 ± 0.00016 | 0.3166 ± 0.087 | 0.3733 ± 0.1 | 0.4626 ± 0.18 | 0.4952 ± 0.18 | 0.7357 ± 0.019 | 0.9318 ± 0.0079 | 0.8221 ± 0.01 | 0.1806 ± 0.31 |
| GridFM_QU_cosine | 0.001061 ± 0.0002 | 0.0007665 ± 0.00018 | 0.5528 ± 0.29 | 0.6687 ± 0.36 | 0.6092 ± 0.27 | 0.6649 ± 0.32 | 0.6365 ± 0.042 | 0.9385 ± 0.014 | 0.7582 ± 0.033 | 0 ± 0 |
| GridFM_QU_phys03_cosine | 0.001024 ± 0.00016 | 0.0007057 ± 0.00016 | 0.6148 ± 0.28 | 0.7741 ± 0.36 | 0.4148 ± 0.17 | 0.4757 ± 0.19 | 0.6319 ± 0.046 | 0.9399 ± 0.015 | 0.755 ± 0.032 | 0.01389 ± 0.024 |
| GridFM_QU_phys05_cosine | 0.001776 ± 0.00024 | 0.001189 ± 0.00027 | 1.373 ± 0.81 | 1.733 ± 1 | 0.7133 ± 0.31 | 0.8585 ± 0.37 | 0.4498 ± 0.02 | 0.9114 ± 0.017 | 0.6022 ± 0.021 | 0 ± 0 |

Violations on test buses: limits 24, band (0.98, 1.04) 5038 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| GridFM_QU_MSEonly_cosine | 1.513 ± 0.22 | 1.59e-06 ± 0 |
| GridFM_QU_phys0025_cosine | 0.2851 ± 0.037 | 1.59e-06 ± 0 |
| GridFM_QU_phys005_cosine | 0.4683 ± 0.13 | 1.59e-06 ± 0 |
| GridFM_QU_cosine | 0.6373 ± 0.17 | 1.59e-06 ± 0 |
| GridFM_QU_phys03_cosine | 0.6002 ± 0.13 | 1.59e-06 ± 0 |
| GridFM_QU_phys05_cosine | 1.034 ± 0.25 | 1.59e-06 ± 0 |
