Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01115 | 0.02328 | 10.08 | 12.43 | 78.06 | 171.1 | 0.4325 | 0.207 | 0.28 | 0 |
| TrainMean | 0.005672 | 0.005268 | 10.08 | 12.43 | 23.11 | 45.77 | 0.3862 | 0.6654 | 0.4888 | 0 |
| Base1_w0025 | 0.004884 ± 0.0007 | 0.006305 ± 0.00091 | 0.2618 ± 0.11 | 0.287 ± 0.12 | 5.708 ± 1.5 | 19.43 ± 4.3 | 0.1769 ± 0.018 | 0.8313 ± 0.052 | 0.2915 ± 0.026 | 0.0105 ± 0.015 |

Violations on test buses: limits 254, band (0.98, 1.04) 10302 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| Base1_w0025 | 13.34 ± 3.4 | 56.19 ± 0 |
