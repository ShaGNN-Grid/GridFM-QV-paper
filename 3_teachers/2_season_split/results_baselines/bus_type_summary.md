Test split: 1199 hours; mean ± std over seeds. Errors only where the quantity is unknown.

| model | Vm RMSE PQ (pu) | Vm RMSE Q(V) (pu) | Vm RMSE REF (pu) |
|---|---|---|---|
| Training mean | 0.007916 | 0.006573 | 0.003649 |
| GridFM-Base1 | 0.004312 ± 0.00085 | 0.005301 ± 0.0011 | 0.004688 ± 0.00045 |
| GridFM-Base2 | 0.01109 ± 0.00047 | 0.02071 ± 0.00057 | 0.0203 ± 0.00053 |
| GridFM-Q(V) | 0.001965 ± 0.00044 | 0.001423 ± 0.0004 | 0.004963 ± 0.0011 |

| model | Va RMSE PQ (deg) | Va RMSE Q(V) (deg) | Va RMSE PV (deg) |
|---|---|---|---|
| Training mean | 9.923 | 12.28 | 6.329 |
| GridFM-Base1 | 0.412 ± 0.08 | 0.4635 ± 0.094 | 0.3664 ± 0.048 |
| GridFM-Base2 | 0.3902 ± 0.067 | 0.4749 ± 0.079 | 0.3274 ± 0.047 |
| GridFM-Q(V) | 0.3831 ± 0.1 | 0.436 ± 0.12 | 0.33 ± 0.079 |

| model | PBE PQ (MVA) | PBE Q(V) (MVA) | PBE PV (MVA) |
|---|---|---|---|
| Training mean | 11.33 | 46.14 | 14.96 |
| GridFM-Base1 | 0.5835 ± 0.19 | 17.34 ± 4.6 | 0.6169 ± 0.18 |
| GridFM-Base2 | 0.9266 ± 0.23 | 32.04 ± 0.14 | 0.5319 ± 0.17 |
| GridFM-Q(V) | 0.5167 ± 0.2 | 0.5546 ± 0.22 | 0.4539 ± 0.13 |
