Test split: 1199 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01145 | 0.02447 | 6.773 | 8.493 | 88.06 | 193.8 | 0.2177 | 0.06194 | 0.09644 | 0 |
| TrainMean | 0.005413 | 0.004692 | 6.773 | 8.493 | 21.26 | 46.14 | 0.1852 | 0.7907 | 0.3001 | 0 |
| GridFM_PF_noParkQ_phys0025_season | 0.00319 ± 0.00072 | 0.00382 ± 0.0009 | 0.2609 ± 0.039 | 0.279 ± 0.045 | 5.17 ± 1.4 | 17.34 ± 4.6 | 0.3579 ± 0.029 | 0.6591 ± 0.14 | 0.4583 ± 0.01 | 0.02381 ± 0.041 |
| GridFM_PF_phys0025_season | 0.008805 ± 0.00036 | 0.01366 ± 0.00042 | 0.2578 ± 0.031 | 0.2958 ± 0.032 | 9.392 ± 0.15 | 32.04 ± 0.14 | 0.6447 ± 0.048 | 0.1595 ± 0.0018 | 0.2555 ± 0.0019 | 0.4048 ± 0.48 |
| GridFM_QU_phys0025_season | 0.0007553 ± 0.00017 | 0.0005105 ± 0.00015 | 0.2319 ± 0.057 | 0.248 ± 0.06 | 0.52 ± 0.2 | 0.5546 ± 0.22 | 0.7298 ± 0.022 | 0.9226 ± 0.0043 | 0.8149 ± 0.015 | 0.2619 ± 0.25 |

Violations on test buses: limits 14, band (0.98, 1.04) 5118 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| GridFM_PF_noParkQ_phys0025_season | 13.29 ± 3.5 | 58.97 ± 0 |
| GridFM_PF_phys0025_season | 22.8 ± 0 | 58.97 ± 0 |
| GridFM_QU_phys0025_season | 0.4104 ± 0.11 | 1.693e-06 ± 0 |
