Test split: 1186 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01111 | 0.0221 | 9.117 | 10.63 | 75.63 | 157.4 | 0.4306 | 0.2707 | 0.3324 | 0.5007 |
| TrainMean | 0.006164 | 0.005439 | 9.117 | 10.63 | 22.96 | 45.24 | 0.4221 | 0.5895 | 0.492 | 0.9973 |
| QV_w0025 | 0.005323 ± 0.00027 | 0.004709 ± 0.00018 | 1.858 ± 0.48 | 1.806 ± 0.25 | 7.448 ± 2 | 7.712 ± 2.3 | 0.4367 ± 0.029 | 0.9267 ± 0.022 | 0.5932 ± 0.027 | 0.08111 ± 0.08 |
| QV_w01 | 0.004409 ± 0.00021 | 0.004005 ± 0.00027 | 2.135 ± 0.34 | 2.308 ± 0.46 | 9.798 ± 4.1 | 11.42 ± 5.7 | 0.4657 ± 0.038 | 0.9774 ± 0.0073 | 0.6302 ± 0.035 | 0.1096 ± 0.045 |

Violations on test buses: limits 2211, band (0.98, 1.04) 16269 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| QV_w0025 | 4.199 ± 0.15 | 1.601e-06 ± 0 |
| QV_w01 | 3.769 ± 0.39 | 1.601e-06 ± 0 |
