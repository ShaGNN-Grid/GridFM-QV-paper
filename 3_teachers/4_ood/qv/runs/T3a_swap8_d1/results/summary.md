Test split: 1193 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01049 | 0.02197 | 8.027 | 8.636 | 84.33 | 175.3 | 0.5712 | 0.3878 | 0.462 | 0 |
| TrainMean | 0.005712 | 0.005494 | 8.027 | 8.636 | 22.98 | 45.48 | 0.5763 | 0.6983 | 0.6315 | 0 |
| QV_w0025 | 0.006256 ± 0.0015 | 0.005115 ± 0.0019 | 2.527 ± 0.48 | 2.65 ± 0.57 | 8.39 ± 3.2 | 9.092 ± 3.8 | 0.2727 ± 0.056 | 0.9027 ± 0.081 | 0.418 ± 0.074 | 0 ± 0 |
| QV_w01 | 0.00444 ± 0.00016 | 0.003456 ± 0.00013 | 2.392 ± 0.57 | 2.5 ± 0.59 | 9.328 ± 4.8 | 10.67 ± 7.1 | 0.3535 ± 0.025 | 0.9693 ± 0.025 | 0.5178 ± 0.028 | 0 ± 0 |

Violations on test buses: limits 511, band (0.98, 1.04) 20261 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| QV_w0025 | 5.354 ± 2.1 | 1.626e-06 ± 0 |
| QV_w01 | 3.509 ± 0.18 | 1.626e-06 ± 0 |
