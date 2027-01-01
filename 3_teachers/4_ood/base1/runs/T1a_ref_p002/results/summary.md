Test split: 1189 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.0124 | 0.02454 | 9.881 | 12.17 | 95.49 | 206.2 | 0.5442 | 0.5282 | 0.5361 | 0.06761 |
| TrainMean | 0.006824 | 0.005733 | 9.881 | 12.17 | 23.2 | 45.96 | 0.6698 | 0.692 | 0.6807 | 0 |
| Base1_w0025 | 0.012 ± 0.00021 | 0.01465 ± 0.00036 | 0.6146 ± 0.046 | 0.583 ± 0.05 | 8.922 ± 1.1 | 28.57 ± 2.9 | 0.04778 ± 0.0034 | 0.8219 ± 0.05 | 0.09027 ± 0.0058 | 0.002908 ± 0.0041 |

Violations on test buses: limits 917, band (0.98, 1.04) 38081 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| Base1_w0025 | 14.67 ± 3.1 | 56.34 ± 0 |
