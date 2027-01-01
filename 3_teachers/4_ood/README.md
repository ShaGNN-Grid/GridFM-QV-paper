# Modified (out-of-distribution) test sets

The final teachers GridFM-Q(V) and GridFM-Base1 (w = 0.025, trained on the random-day split) are evaluated
**without retraining** on test sets in which the same 1 196 test hours are re-solved with pandapower after one
change. The sets are made by `../../2_data_generation/ood/make_ood.py` and stored in
`../../2_data_generation/ood_test_data/`:

| set | change |
|---|---|
| `T1a_ref_m002`, `T1a_ref_p002` | V0 of all characteristics shifted by −0.02 / +0.02 pu |
| `T1b_droop_x05`, `T1b_droop_x2` | droop widths halved / doubled |
| `T1c_random_curves` | individual characteristic per park (V0 shift within ±0.02 pu, droop width × 0.5–2) |
| `T2_gain_09`, `T2_gain_11` | parks deliver 0.9 / 1.1 × q(Vm); the models still assume q(Vm) |
| `T3a_swap4_d*`, `T3a_swap8_d*` | 4 / 8 park–generator site exchanges in the same zone, three random placements |
| `T3b_cluster6` | 6 parks moved to the DK2 generator buses farthest from the training parks |
| `S2_combined` | individual characteristics + 0.9 gain + 4 exchanges |

Hours whose reference power flow does not converge are excluded (at most 11 % per set).

| folder | content |
|---|---|
| `qv/` | GridFM-Q(V): `eval_ood_weights.py`; per-set scores in `runs/<set>/results/` |
| `base1/` | GridFM-Base1: `eval_ood_base1.py`; `overview_per_run.csv` / `overview.md` merge Base1, GridFM-Q(V) and the training mean for every set (the OOD results of the paper) |

Run from the folder (`python eval_ood_weights.py`, then `python eval_ood_base1.py`). For every set, the model's
config is pointed at the set's characteristics and park locations, graphkit predicts the set's test hours with the
trained weights (`predict()` of `../code/ood/eval_ood.py`), and `../code/eval/evaluate.py` scores them against the
set's pandapower solution. The predictions are not included; the scripts write them again. The score files in
`qv/` also list the GridFM-Q(V) model at w = 0.1, which was evaluated at the same time.
