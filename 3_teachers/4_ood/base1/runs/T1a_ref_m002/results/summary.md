Test split: 1188 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01128 | 0.02586 | 10.21 | 12.6 | 90.45 | 193.6 | 0.5255 | 0.2461 | 0.3352 | 0 |
| TrainMean | 0.004582 | 0.004295 | 10.21 | 12.6 | 22.72 | 45.26 | 0.4526 | 0.6358 | 0.5288 | 0 |
| Base1_w0025 | 0.009884 ± 0.00025 | 0.01257 ± 0.00031 | 0.4003 ± 0.13 | 0.4312 ± 0.12 | 7.318 ± 1.3 | 24.75 ± 3.4 | 0.2393 ± 0.017 | 0.5862 ± 0.021 | 0.3394 ± 0.015 | 0.006173 ± 0.011 |

Violations on test buses: limits 54, band (0.98, 1.04) 5007 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| Base1_w0025 | 14.44 ± 3.3 | 55.67 ± 0 |
