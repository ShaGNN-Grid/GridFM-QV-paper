# Out-of-distribution (OOD) test sets for the Q(U) experiment

Question: did GridFM_QU learn the **Q(V) physics as a bus type**, or only the training distribution?
Every set re-solves the **measured test hours** of the training dataset with pandapower (`pp_dk`)
after changing one factor (Stage 1) or several (Stage 2). The trained models are only evaluated on
them; nothing is retrained.

## Factors

| test | what changes | sets |
|---|---|---|
| **T1 curves** | the parks' Q(V) curves | `T1a_ref_p002`, `T1a_ref_m002` (centre ±0.02 pu) · `T1b_droop_x2`, `T1b_droop_x05` (droop width) · `T1c_random_curves` (own curve per park: centre ±0.02, droop ×0.5–2) |
| **T2 mismatch** | the real inverter delivers `gain ×` the commanded Q; models are given the ideal curve | `T2_gain_09`, `T2_gain_11` |
| **T3 spatial** | where the parks are: renewable and synchronous sites swapped within a zone | `T3a_swap{4,8}_d{0,1,2}` (K random swaps, 3 draws) · `T3b_cluster6` (6 DK2 swaps onto the synchronous buses farthest from any training park) |
| **Stage 2** | combined | `S2_combined` = T1c + T2 (gain 0.9) + T3a (K = 4, draw 0) |

Kept fixed everywhere: Energinet hours, network, fleet capacity per zone and technology, voltage
schedule of the training dataset. For T3 the schedule follows the role: a new park takes the
replaced unit's setpoint as its curve centre, a new synchronous unit takes the replaced park's
centre as its setpoint. Never moved: the slack (bus 69), the two condensers, parks at HVDC port
buses (ports must stay PQ). All 345 kV generator sites already host parks, so "move parks into the
345 kV area" is not possible with the 54 existing sites; T3b moves them into the synchronous DK2 area instead.

**Pipeline check:** a near-identity set (gain 1.0000001) reproduces the training data's test hours to
1e-8 pu (Vm), 5e-8 deg (Va), 8e-6 Mvar (Qg).

## Files

```
ood/
├── make_ood.py         one set from any combination of factors (--ref-shift, --droop-scale,
│                       --random-curves, --q-gain, --swap/--swap-seed, --cluster)
├── make_all.py         the plan above; skips finished sets
└── sets_full_log.txt   log of the build
../ood_test_data/<name>/   DataKit set: dk118_qu/{raw/*.parquet, qu_info.pt, splits/}, dataset_meta.json
                     (changes, checks, failed hours, swaps), voltage_schedule.json (+ per-park curves),
                     site_roles.csv (T3 only; the original base_data/generators/site_roles.csv is never edited)
```

The sets were built when this folder was `discover_dk_organized/data_panda/ood/` and the role file
had its earlier two-file format; the paths and the `site_roles.csv` copies inside the sets record that.

Only the base test hours are solved and all go to `test.pt`; `train.pt`/`val.pt` hold a 16-scenario
placeholder needed by graphkit's loader (never scored; normalizer stats come from each model's training run).

## Commands

Build (CPU, `dk-ppgen` env; the vendored datakit is added to the path by `make_ood.py`):
```text
python make_all.py --hours 200     # trial -> ../ood_test_data/_trial/
python make_all.py                 # full test split (1,196 hours per set)
python make_ood.py --name my_set --swap 4 --swap-seed 5    # any single set
```

Evaluate (GPU, `gridfm311-cuda` env, from `3_teachers/code/`, datakit on `PYTHONPATH`):
```text
python ood/eval_ood.py --trial     # trial sets -> runs_ood/_trial/
python ood/eval_ood.py             # all finished sets -> runs_ood/<set>/, runs_ood/overview.md
```
Models scored: the six teachers and the two 12-step students (distilled, scratch), seed 0 by default.

## Reading the results
- **T1:** GridFM_QU should hold while GridFM_PF / GridFM_PF_Curve degrade. The sharpest comparison is
  GridFM_QU vs GridFM_PF_Curve (same curve information, physics vs input).
- **T2:** graceful degradation → robust; a break while GridFM_PF_MSEonly holds → the method's boundary of validity.
- **T3:** GridFM_QU holding → the Q(V) bus is a reusable component, not memorised locations.
- **Stage 2 vs Stage 1:** combined error ≈ sum of individual effects → independent factors; much larger → interaction.
- **Students vs teacher on every set:** does the 1.3M-parameter student generalise, or only fit the easy in-distribution data?
