Test split: 1183 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.009646 | 0.02083 | 10.11 | 12.46 | 83.21 | 183.1 | 0.5269 | 0.0756 | 0.1322 | 0 |
| TrainMean | 0.004556 | 0.004242 | 10.11 | 12.46 | 23.03 | 45.87 | 0.5011 | 0.5752 | 0.5356 | 0 |
| Base1_w0025 | 0.003558 ± 0.00062 | 0.004677 ± 0.00074 | 0.2588 ± 0.11 | 0.2775 ± 0.12 | 6.292 ± 1.7 | 21.6 ± 5.3 | 0.5701 ± 0.045 | 0.7231 ± 0.061 | 0.6366 ± 0.042 | 0.09259 ± 0.16 |

Violations on test buses: limits 18, band (0.98, 1.04) 2716 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| Base1_w0025 | 12.86 ± 3.4 | 56.46 ± 0 |
