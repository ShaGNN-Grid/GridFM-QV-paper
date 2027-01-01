Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01093 | 0.02355 | 10.11 | 12.47 | 89.59 | 193.3 | 0.3561 | 0.07833 | 0.1284 | 0 |
| TrainMean | 0.005129 | 0.004562 | 10.11 | 12.47 | 23.03 | 45.74 | 0.326 | 0.5736 | 0.4157 | 0 |
| Base1_w0025 | 0.002547 ± 0.00077 | 0.003109 ± 0.00094 | 0.2508 ± 0.11 | 0.2737 ± 0.12 | 4.402 ± 1.7 | 14.71 ± 5.1 | 0.4022 ± 0.038 | 0.7747 ± 0.06 | 0.5288 ± 0.039 | 0.1212 ± 0.17 |

Violations on test buses: limits 22, band (0.98, 1.04) 4209 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| Base1_w0025 | 11.05 ± 3.8 | 56.19 ± 0 |
