Test split: 1067 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01 | 0.02201 | 8.367 | 8.998 | 81.56 | 172 | 0.2049 | 0.1023 | 0.1364 | - |
| TrainMean | 0.004783 | 0.004426 | 8.367 | 8.998 | 21.59 | 42.4 | 0.1625 | 0.5679 | 0.2527 | - |
| Base1_w0025 | 0.005154 ± 0.0009 | 0.006116 ± 0.0012 | 2.282 ± 0.52 | 2.338 ± 0.59 | 13.67 ± 4.6 | 28.09 ± 6.7 | 0.2452 ± 0.049 | 0.6787 ± 0.067 | 0.3563 ± 0.047 | - |

Violations on test buses: limits 0, band (0.98, 1.04) 7459 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| Base1_w0025 | 20.67 ± 3.8 | 53.03 ± 0 |
