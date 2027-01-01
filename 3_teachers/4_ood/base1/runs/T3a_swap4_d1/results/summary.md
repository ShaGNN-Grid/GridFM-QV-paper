Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01116 | 0.02408 | 9.639 | 11.58 | 88.66 | 187.5 | 0.2585 | 0.09817 | 0.1423 | 0 |
| TrainMean | 0.005579 | 0.005148 | 9.639 | 11.58 | 23.1 | 45.78 | 0.4099 | 0.5293 | 0.462 | 0 |
| Base1_w0025 | 0.005329 ± 0.0007 | 0.006499 ± 0.00096 | 2.028 ± 0.49 | 1.741 ± 0.35 | 14.63 ± 2 | 30.24 ± 5.7 | 0.2073 ± 0.028 | 0.5525 ± 0.23 | 0.2947 ± 0.063 | 0 ± 0 |

Violations on test buses: limits 12, band (0.98, 1.04) 7722 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| Base1_w0025 | 22.65 ± 4 | 56.19 ± 0 |
