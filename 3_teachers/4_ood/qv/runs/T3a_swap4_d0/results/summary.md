Test split: 1081 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01043 | 0.02196 | 8.627 | 9.874 | 81.58 | 172.4 | 0.2109 | 0.09386 | 0.1299 | - |
| TrainMean | 0.005296 | 0.004652 | 8.627 | 9.874 | 21.69 | 42.57 | 0.1676 | 0.5592 | 0.2579 | - |
| QV_w0025 | 0.003335 ± 0.00013 | 0.002553 ± 7.1e-05 | 1.767 ± 0.42 | 1.697 ± 0.22 | 5.919 ± 1.9 | 5.793 ± 2 | 0.4681 ± 0.037 | 0.9109 ± 0.041 | 0.6172 ± 0.027 | - |
| QV_w01 | 0.002472 ± 0.00028 | 0.001873 ± 0.00025 | 1.931 ± 0.45 | 2.068 ± 0.58 | 8.239 ± 4.6 | 9.363 ± 5.4 | 0.5046 ± 0.055 | 0.9628 ± 0.031 | 0.6603 ± 0.044 | - |

Violations on test buses: limits 0, band (0.98, 1.04) 7215 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| QV_w0025 | 2.632 ± 0.2 | 1.54e-06 ± 0 |
| QV_w01 | 1.908 ± 0.4 | 1.54e-06 ± 0 |
