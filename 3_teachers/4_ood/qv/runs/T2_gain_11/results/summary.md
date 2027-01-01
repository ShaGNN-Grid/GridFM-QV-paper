Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01093 | 0.02355 | 10.11 | 12.47 | 89.59 | 193.3 | 0.3561 | 0.07833 | 0.1284 | 0 |
| TrainMean | 0.005129 | 0.004562 | 10.11 | 12.47 | 23.03 | 45.74 | 0.326 | 0.5736 | 0.4157 | 0 |
| QV_w0025 | 0.0007834 ± 3.2e-05 | 0.000847 ± 2.7e-05 | 0.1795 ± 0.044 | 0.2019 ± 0.053 | 0.8469 ± 0.077 | 2.34 ± 0.041 | 0.832 ± 0.015 | 0.8427 ± 0.004 | 0.8373 ± 0.0074 | 0.6818 ± 0.16 |
| QV_w01 | 0.001188 ± 0.00018 | 0.001132 ± 0.00015 | 0.5524 ± 0.29 | 0.6682 ± 0.36 | 1.12 ± 0.24 | 2.532 ± 0.2 | 0.6928 ± 0.048 | 0.8534 ± 0.015 | 0.7644 ± 0.034 | 0 ± 0 |

Violations on test buses: limits 22, band (0.98, 1.04) 4209 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| QV_w0025 | 1.31 ± 0.022 | 1.59e-06 ± 0 |
| QV_w01 | 1.552 ± 0.095 | 1.59e-06 ± 0 |
