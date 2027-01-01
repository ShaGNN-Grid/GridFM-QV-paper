Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01115 | 0.02328 | 10.08 | 12.43 | 78.06 | 171.1 | 0.4325 | 0.207 | 0.28 | 0 |
| TrainMean | 0.005672 | 0.005268 | 10.08 | 12.43 | 23.11 | 45.77 | 0.3862 | 0.6654 | 0.4888 | 0 |
| QV_w0025 | 0.001553 ± 0.00015 | 0.001491 ± 0.00021 | 0.2266 ± 0.034 | 0.2649 ± 0.041 | 0.8432 ± 0.11 | 1.131 ± 0.16 | 0.7181 ± 0.015 | 0.9718 ± 0.00055 | 0.8258 ± 0.0095 | 0.1115 ± 0.11 |
| QV_w01 | 0.002071 ± 0.00032 | 0.001923 ± 0.00037 | 0.6302 ± 0.3 | 0.7743 ± 0.38 | 1.541 ± 0.78 | 2.131 ± 1.2 | 0.6156 ± 0.044 | 0.9757 ± 0.0028 | 0.7543 ± 0.034 | 0.0315 ± 0.055 |

Violations on test buses: limits 254, band (0.98, 1.04) 10302 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| QV_w0025 | 1.519 ± 0.21 | 1.59e-06 ± 0 |
| QV_w01 | 1.827 ± 0.33 | 1.59e-06 ± 0 |
