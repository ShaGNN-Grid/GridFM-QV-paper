Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01038 | 0.02298 | 9.074 | 9.941 | 88.4 | 189.6 | 0.321 | 0.08099 | 0.1294 | 0 |
| TrainMean | 0.004915 | 0.004695 | 9.074 | 9.941 | 22.98 | 45.68 | 0.291 | 0.5506 | 0.3807 | 0 |
| QV_w0025 | 0.001857 ± 0.00018 | 0.001063 ± 0.00012 | 1.528 ± 0.27 | 1.427 ± 0.32 | 3.578 ± 1.1 | 3.482 ± 1.1 | 0.6674 ± 0.012 | 0.9147 ± 0.013 | 0.7717 ± 0.012 | 0.1667 ± 0.29 |
| QV_w01 | 0.001815 ± 0.00023 | 0.001339 ± 0.00034 | 1.909 ± 0.72 | 1.891 ± 0.85 | 4.95 ± 2.3 | 5.38 ± 3.2 | 0.5723 ± 0.051 | 0.9153 ± 0.01 | 0.7035 ± 0.042 | 0 ± 0 |

Violations on test buses: limits 2, band (0.98, 1.04) 4526 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| QV_w0025 | 0.9207 ± 0.16 | 1.597e-06 ± 0 |
| QV_w01 | 1.106 ± 0.22 | 1.597e-06 ± 0 |
