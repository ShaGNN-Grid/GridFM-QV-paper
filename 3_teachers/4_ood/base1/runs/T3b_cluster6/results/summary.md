Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01038 | 0.02298 | 9.074 | 9.941 | 88.4 | 189.6 | 0.321 | 0.08099 | 0.1294 | 0 |
| TrainMean | 0.004915 | 0.004695 | 9.074 | 9.941 | 22.98 | 45.68 | 0.291 | 0.5506 | 0.3807 | 0 |
| Base1_w0025 | 0.003546 ± 0.00081 | 0.004396 ± 0.00081 | 1.609 ± 0.095 | 1.406 ± 0.12 | 9.23 ± 2.9 | 20.2 ± 6.3 | 0.3249 ± 0.036 | 0.6842 ± 0.16 | 0.4347 ± 0.03 | 0 ± 0 |

Violations on test buses: limits 2, band (0.98, 1.04) 4526 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| Base1_w0025 | 14.84 ± 4.7 | 56.19 ± 0 |
