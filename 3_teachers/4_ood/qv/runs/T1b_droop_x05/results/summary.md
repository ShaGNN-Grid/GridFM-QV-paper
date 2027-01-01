Test split: 1183 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.009646 | 0.02083 | 10.11 | 12.46 | 83.21 | 183.1 | 0.5269 | 0.0756 | 0.1322 | 0 |
| TrainMean | 0.004556 | 0.004242 | 10.11 | 12.46 | 23.03 | 45.87 | 0.5011 | 0.5752 | 0.5356 | 0 |
| QV_w0025 | 0.0009726 ± 0.0001 | 0.0009318 ± 0.00013 | 0.3085 ± 0.15 | 0.367 ± 0.2 | 1.016 ± 0.49 | 1.414 ± 0.84 | 0.8678 ± 0.02 | 0.7892 ± 0.022 | 0.8265 ± 0.015 | 0.5926 ± 0.16 |
| QV_w01 | 0.001244 ± 0.0002 | 0.001209 ± 0.00015 | 0.7145 ± 0.41 | 0.8729 ± 0.54 | 1.677 ± 1 | 2.278 ± 1.5 | 0.7248 ± 0.06 | 0.786 ± 0.019 | 0.7538 ± 0.041 | 0 ± 0 |

Violations on test buses: limits 18, band (0.98, 1.04) 2716 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| QV_w0025 | 0.8886 ± 0.1 | 1.598e-06 ± 0 |
| QV_w01 | 1.174 ± 0.24 | 1.598e-06 ± 0 |
