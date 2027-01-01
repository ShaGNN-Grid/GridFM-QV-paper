Test split: 1189 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.009843 | 0.02061 | 8.664 | 9 | 79.73 | 173.1 | 0.3995 | 0.2117 | 0.2768 | 0 |
| TrainMean | 0.005217 | 0.004833 | 8.664 | 9 | 23.1 | 45.59 | 0.4812 | 0.7609 | 0.5896 | 0 |
| QV_w0025 | 0.004846 ± 0.00076 | 0.003754 ± 0.00082 | 2.095 ± 0.93 | 2.058 ± 0.94 | 6.339 ± 2.2 | 7.476 ± 2.3 | 0.4819 ± 0.036 | 0.9164 ± 0.037 | 0.6313 ± 0.037 | 0 ± 0 |
| QV_w01 | 0.003673 ± 0.00021 | 0.002873 ± 0.00034 | 2.534 ± 0.77 | 2.494 ± 0.71 | 9.264 ± 5.1 | 11.55 ± 7.5 | 0.4619 ± 0.0057 | 0.9701 ± 0.0055 | 0.6258 ± 0.0041 | 0 ± 0 |

Violations on test buses: limits 13, band (0.98, 1.04) 9476 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| QV_w0025 | 4.135 ± 1 | 1.622e-06 ± 0 |
| QV_w01 | 2.938 ± 0.34 | 1.622e-06 ± 0 |
