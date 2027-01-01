Test split: 1195 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.0139 | 0.0285 | 10.06 | 12.4 | 95.04 | 201.4 | 0.3331 | 0.2341 | 0.275 | 0 |
| TrainMean | 0.007389 | 0.00703 | 10.06 | 12.4 | 23.06 | 45.69 | 0.416 | 0.6942 | 0.5203 | 0.508 |
| QV_w0025 | 0.002661 ± 0.00024 | 0.002555 ± 0.00026 | 0.291 ± 0.11 | 0.3479 ± 0.14 | 1.086 ± 0.26 | 1.439 ± 0.32 | 0.5739 ± 0.027 | 0.9791 ± 0.002 | 0.7234 ± 0.022 | 0.3623 ± 0.26 |
| QV_w01 | 0.003334 ± 0.00013 | 0.003138 ± 9.2e-05 | 0.7042 ± 0.35 | 0.8744 ± 0.44 | 2.115 ± 1.2 | 3.066 ± 1.8 | 0.5127 ± 0.014 | 0.9721 ± 0.0061 | 0.6713 ± 0.012 | 0.3984 ± 0.11 |

Violations on test buses: limits 1563, band (0.98, 1.04) 15954 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| QV_w0025 | 1.416 ± 0.15 | 1.589e-06 ± 0 |
| QV_w01 | 1.697 ± 0.068 | 1.589e-06 ± 0 |
