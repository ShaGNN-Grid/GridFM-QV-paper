Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01117 | 0.0242 | 7.093 | 8.904 | 87.12 | 191.2 | 0.2301 | 0.0646 | 0.1009 | 0 |
| TrainMean | 0.005214 | 0.004671 | 7.093 | 8.904 | 19.15 | 39.31 | 0.2011 | 0.847 | 0.325 | 0 |
| GridFM_PF_noParkQ_phys0025_cosine | 0.002628 ± 0.00081 | 0.00315 ± 0.001 | 0.2512 ± 0.11 | 0.2743 ± 0.12 | 4.268 ± 1.7 | 14.22 ± 5.1 | 0.3471 ± 0.034 | 0.8003 ± 0.054 | 0.4836 ± 0.038 | 0.1111 ± 0.16 |

Violations on test buses: limits 24, band (0.98, 1.04) 5038 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| GridFM_PF_noParkQ_phys0025_cosine | 10.98 ± 3.8 | 56.19 ± 0 |
