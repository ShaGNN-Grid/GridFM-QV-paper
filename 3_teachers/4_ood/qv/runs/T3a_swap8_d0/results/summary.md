Test split: 1067 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01 | 0.02201 | 8.367 | 8.998 | 81.56 | 172 | 0.2049 | 0.1023 | 0.1364 | - |
| TrainMean | 0.004783 | 0.004426 | 8.367 | 8.998 | 21.59 | 42.4 | 0.1625 | 0.5679 | 0.2527 | - |
| QV_w0025 | 0.003956 ± 5.8e-05 | 0.003165 ± 3.2e-05 | 1.933 ± 0.68 | 1.93 ± 0.53 | 7.248 ± 3.1 | 7.427 ± 3.5 | 0.3985 ± 0.043 | 0.9006 ± 0.066 | 0.5501 ± 0.032 | - |
| QV_w01 | 0.003142 ± 0.00053 | 0.002629 ± 0.00064 | 2.329 ± 0.76 | 2.492 ± 0.88 | 9.518 ± 6.5 | 11.44 ± 8.7 | 0.3952 ± 0.0062 | 0.9538 ± 0.047 | 0.5586 ± 0.011 | - |

Violations on test buses: limits 0, band (0.98, 1.04) 7459 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| QV_w0025 | 3.063 ± 0.2 | 1.533e-06 ± 0 |
| QV_w01 | 2.391 ± 0.46 | 1.533e-06 ± 0 |
