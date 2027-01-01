Test split: 1186 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01111 | 0.0221 | 9.117 | 10.63 | 75.63 | 157.4 | 0.4306 | 0.2707 | 0.3324 | 0.5007 |
| TrainMean | 0.006164 | 0.005439 | 9.117 | 10.63 | 22.96 | 45.24 | 0.4221 | 0.5895 | 0.492 | 0.9973 |
| Base1_w0025 | 0.007707 ± 0.0005 | 0.00924 ± 0.0005 | 1.864 ± 0.51 | 1.927 ± 0.61 | 15.25 ± 2.9 | 32.58 ± 2.5 | 0.1293 ± 0.016 | 0.7207 ± 0.049 | 0.2189 ± 0.023 | 0 ± 0 |

Violations on test buses: limits 2211, band (0.98, 1.04) 16269 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| Base1_w0025 | 23.12 ± 1.1 | 55.54 ± 0 |
