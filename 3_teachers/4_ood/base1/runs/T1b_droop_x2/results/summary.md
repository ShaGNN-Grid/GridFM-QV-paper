Test split: 1195 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.0139 | 0.0285 | 10.06 | 12.4 | 95.04 | 201.4 | 0.3331 | 0.2341 | 0.275 | 0 |
| TrainMean | 0.007389 | 0.00703 | 10.06 | 12.4 | 23.06 | 45.69 | 0.416 | 0.6942 | 0.5203 | 0.508 |
| Base1_w0025 | 0.005478 ± 0.00069 | 0.007337 ± 0.00085 | 0.2754 ± 0.11 | 0.3041 ± 0.12 | 5.625 ± 1.3 | 19.12 ± 3.8 | 0.1232 ± 0.01 | 0.902 ± 0.019 | 0.2166 ± 0.015 | 0.00128 ± 0.0022 |

Violations on test buses: limits 1563, band (0.98, 1.04) 15954 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| Base1_w0025 | 14.81 ± 3.3 | 56.12 ± 0 |
