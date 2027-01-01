Test split: 1193 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01049 | 0.02197 | 8.027 | 8.636 | 84.33 | 175.3 | 0.5712 | 0.3878 | 0.462 | 0 |
| TrainMean | 0.005712 | 0.005494 | 8.027 | 8.636 | 22.98 | 45.48 | 0.5763 | 0.6983 | 0.6315 | 0 |
| Base1_w0025 | 0.009062 ± 0.001 | 0.01029 ± 0.0014 | 2.944 ± 0.33 | 2.932 ± 0.37 | 22.1 ± 3.1 | 44.66 ± 4.9 | 0.1175 ± 0.027 | 0.6016 ± 0.31 | 0.1942 ± 0.057 | 0 ± 0 |

Violations on test buses: limits 511, band (0.98, 1.04) 20261 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| Base1_w0025 | 31.89 ± 4.7 | 56.03 ± 0 |
