Test split: 1081 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01043 | 0.02196 | 8.627 | 9.874 | 81.58 | 172.4 | 0.2109 | 0.09386 | 0.1299 | - |
| TrainMean | 0.005296 | 0.004652 | 8.627 | 9.874 | 21.69 | 42.57 | 0.1676 | 0.5592 | 0.2579 | - |
| Base1_w0025 | 0.00432 ± 0.00065 | 0.004772 ± 0.0008 | 1.696 ± 0.62 | 1.709 ± 0.75 | 11.66 ± 3.5 | 23.81 ± 4.7 | 0.233 ± 0.022 | 0.7064 ± 0.052 | 0.3495 ± 0.024 | - |

Violations on test buses: limits 0, band (0.98, 1.04) 7215 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| Base1_w0025 | 17.98 ± 2.6 | 53.38 ± 0 |
