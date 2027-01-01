Test split: 1189 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.0124 | 0.02454 | 9.881 | 12.17 | 95.49 | 206.2 | 0.5442 | 0.5282 | 0.5361 | 0.06761 |
| TrainMean | 0.006824 | 0.005733 | 9.881 | 12.17 | 23.2 | 45.96 | 0.6698 | 0.692 | 0.6807 | 0 |
| QV_w0025 | 0.00573 ± 0.00054 | 0.005108 ± 0.00046 | 0.5206 ± 0.036 | 0.551 ± 0.05 | 2.43 ± 0.62 | 2.902 ± 0.85 | 0.4681 ± 0.039 | 0.9875 ± 0.0036 | 0.6345 ± 0.035 | 0.006543 ± 0.0011 |
| QV_w01 | 0.005645 ± 0.0006 | 0.00498 ± 0.00069 | 0.8484 ± 0.38 | 1.002 ± 0.49 | 2.947 ± 1.2 | 3.794 ± 1.9 | 0.4689 ± 0.053 | 0.9896 ± 0.0019 | 0.6351 ± 0.047 | 0 ± 0 |

Violations on test buses: limits 917, band (0.98, 1.04) 38081 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| QV_w0025 | 4.227 ± 0.42 | 1.592e-06 ± 0 |
| QV_w01 | 4.068 ± 0.7 | 1.592e-06 ± 0 |
