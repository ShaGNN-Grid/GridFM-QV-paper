Test split: 1196 hours. Mean ± std over seeds. CurveCentre/TrainMean need no training.

Primary (fair to all methods)

| model | Vm MAE (pu) | Vm MAE Q(U) (pu) | Va MAE (deg) | Va MAE Q(U) (deg) | PBE mean (MVA) | PBE mean Q(U) (MVA) | viol band recall | viol band precision | viol band F1 | viol limits recall |
|---|---|---|---|---|---|---|---|---|---|---|
| CurveCentre | 0.01176 | 0.02502 | 10.1 | 12.46 | 91.43 | 196.1 | 0.2726 | 0.1091 | 0.1558 | 0 |
| TrainMean | 0.005739 | 0.005279 | 10.1 | 12.46 | 23.05 | 45.75 | 0.1774 | 0.5681 | 0.2704 | 0 |
| Base1_w0025 | 0.00303 ± 0.00082 | 0.003763 ± 0.001 | 0.253 ± 0.11 | 0.2767 ± 0.12 | 4.335 ± 1.6 | 14.45 ± 4.9 | 0.2405 ± 0.025 | 0.8422 ± 0.052 | 0.3738 ± 0.032 | 0.09877 ± 0.14 |

Violations on test buses: limits 27, band (0.98, 1.04) 7660 (recall is noisy when few).

Secondary: decoder output at Q(U) park buses (GridFM_PF returns Pg = Qg = 0 by construction)

| model | Qg MAE Q(U) (Mvar) | Pg MAE Q(U) (MW) |
|---|---|---|
| Base1_w0025 | 11.3 ± 3.8 | 56.19 ± 0 |
