Test split: 1162 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01018 | 0.0221 | 9.107 | 10.41 | 83.34 | 183.6 | 0.3168 | 0.09287 | 0.1436 | 0 |
| TrainMean | 0.004766 | 0.004178 | 9.107 | 10.41 | 22.38 | 43.99 | 0.2802 | 0.5679 | 0.3752 | 0 |
| Base1_w0025 | 0.004915 ± 0.00044 | 0.006239 ± 0.00022 | 2.463 ± 0.52 | 2.797 ± 0.61 | 16.05 ± 3.4 | 34.19 ± 3.3 | 0.2904 ± 0.024 | 0.7628 ± 0.14 | 0.4178 ± 0.03 | 0 ± 0 |

Violations on test buses: limits 1, band (0.98, 1.04) 4779 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| Base1_w0025 | 25.14 ± 3.2 | 54.28 ± 0 |
