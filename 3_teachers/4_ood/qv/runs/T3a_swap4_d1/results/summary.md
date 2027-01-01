Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01116 | 0.02408 | 9.639 | 11.58 | 88.66 | 187.5 | 0.2585 | 0.09817 | 0.1423 | 0 |
| TrainMean | 0.005579 | 0.005148 | 9.639 | 11.58 | 23.1 | 45.78 | 0.4099 | 0.5293 | 0.462 | 0 |
| QV_w0025 | 0.002611 ± 0.00048 | 0.001868 ± 0.00022 | 1.774 ± 0.45 | 1.742 ± 0.47 | 4.844 ± 1.6 | 4.199 ± 1.4 | 0.6044 ± 0.039 | 0.9186 ± 0.019 | 0.7288 ± 0.034 | 0.3056 ± 0.29 |
| QV_w01 | 0.002338 ± 0.00015 | 0.001783 ± 0.00025 | 1.604 ± 0.54 | 1.718 ± 0.64 | 6.15 ± 2.9 | 6.019 ± 3.8 | 0.569 ± 0.044 | 0.945 ± 0.0096 | 0.7095 ± 0.031 | 0 ± 0 |

Violations on test buses: limits 12, band (0.98, 1.04) 7722 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| QV_w0025 | 1.739 ± 0.22 | 1.601e-06 ± 0 |
| QV_w01 | 1.72 ± 0.17 | 1.601e-06 ± 0 |
