Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01176 | 0.02502 | 10.1 | 12.46 | 91.43 | 196.1 | 0.2726 | 0.1091 | 0.1558 | 0 |
| TrainMean | 0.005739 | 0.005279 | 10.1 | 12.46 | 23.05 | 45.75 | 0.1774 | 0.5681 | 0.2704 | 0 |
| QV_w0025 | 0.001118 ± 3.8e-05 | 0.001277 ± 2.8e-05 | 0.1804 ± 0.044 | 0.2028 ± 0.053 | 0.8532 ± 0.08 | 2.357 ± 0.048 | 0.5188 ± 0.011 | 0.9547 ± 0.0012 | 0.6722 ± 0.0097 | 0.5556 ± 0.13 |
| QV_w01 | 0.001625 ± 0.00017 | 0.001652 ± 0.00013 | 0.5522 ± 0.29 | 0.6683 ± 0.36 | 1.126 ± 0.24 | 2.55 ± 0.19 | 0.426 ± 0.027 | 0.9544 ± 0.0071 | 0.5888 ± 0.026 | 0 ± 0 |

Violations on test buses: limits 27, band (0.98, 1.04) 7660 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| QV_w0025 | 1.552 ± 0.012 | 1.59e-06 ± 0 |
| QV_w01 | 1.752 ± 0.11 | 1.59e-06 ± 0 |
