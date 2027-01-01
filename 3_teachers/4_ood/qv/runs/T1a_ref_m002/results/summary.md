Test split: 1188 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01128 | 0.02586 | 10.21 | 12.6 | 90.45 | 193.6 | 0.5255 | 0.2461 | 0.3352 | 0 |
| TrainMean | 0.004582 | 0.004295 | 10.21 | 12.6 | 22.72 | 45.26 | 0.4526 | 0.6358 | 0.5288 | 0 |
| QV_w0025 | 0.003711 ± 0.00043 | 0.003639 ± 0.00043 | 0.385 ± 0.07 | 0.4417 ± 0.12 | 1.946 ± 0.62 | 2.343 ± 0.73 | 0.5225 ± 0.037 | 0.767 ± 0.023 | 0.6214 ± 0.034 | 0.4012 ± 0.077 |
| QV_w01 | 0.003719 ± 0.001 | 0.003702 ± 0.0011 | 0.8249 ± 0.31 | 0.9854 ± 0.38 | 2.937 ± 1.8 | 4.261 ± 3.4 | 0.4894 ± 0.082 | 0.8086 ± 0.048 | 0.6086 ± 0.077 | 0.01852 ± 0.032 |

Violations on test buses: limits 54, band (0.98, 1.04) 5007 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| QV_w0025 | 3.411 ± 0.39 | 1.574e-06 ± 0 |
| QV_w01 | 3.494 ± 1.1 | 1.574e-06 ± 0 |
