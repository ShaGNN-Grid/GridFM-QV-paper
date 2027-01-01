Test split: 1162 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01018 | 0.0221 | 9.107 | 10.41 | 83.34 | 183.6 | 0.3168 | 0.09287 | 0.1436 | 0 |
| TrainMean | 0.004766 | 0.004178 | 9.107 | 10.41 | 22.38 | 43.99 | 0.2802 | 0.5679 | 0.3752 | 0 |
| QV_w0025 | 0.003255 ± 0.00036 | 0.002988 ± 0.0005 | 2.116 ± 0.92 | 2.244 ± 0.82 | 5.562 ± 1.9 | 7.126 ± 2.2 | 0.58 ± 0.0085 | 0.8848 ± 0.048 | 0.7003 ± 0.012 | 0 ± 0 |
| QV_w01 | 0.002713 ± 0.00028 | 0.002488 ± 0.0004 | 1.949 ± 0.5 | 2.207 ± 0.54 | 8.011 ± 4.9 | 11.28 ± 8.3 | 0.5205 ± 0.025 | 0.9526 ± 0.011 | 0.673 ± 0.023 | 0 ± 0 |

Violations on test buses: limits 1, band (0.98, 1.04) 4779 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| QV_w0025 | 3.186 ± 0.62 | 1.564e-06 ± 0 |
| QV_w01 | 2.325 ± 0.42 | 1.564e-06 ± 0 |
