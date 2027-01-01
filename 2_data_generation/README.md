# 2 Data generation: Energinet hours with Volt/VAR control

Measured Danish hours are mapped onto a Danish analogue of the IEEE 118-bus grid and solved with AC
power flow, with every wind and solar park on its Q(V) characteristic. The result is the dataset in
`ML_input_dataset/`, in the gridfm-datakit format, and the out-of-distribution test sets in `ood_test_data/`.

```
base_data/  →  make_dataset.py  →  ML_input_dataset/ (train / val / test)  →  ood/make_ood.py  →  ood_test_data/
```

| folder / file | content |
|---|---|
| `base_data/` | inputs (below) |
| `config/settings.yaml` | model settings: renewable Qmax = 0.33 × rated P, synchronous Q limits, capacity headroom, HVDC as fixed injections, default Q(V) breakpoints |
| `pipeline/` | the code `make_dataset.py` runs (all five files are used, see below) |
| `make_dataset.py` | builds `ML_input_dataset/` (steps below) |
| `ML_input_dataset/` | the dataset used for training, validation and the in-distribution test |
| `ood/` | `make_ood.py`, `make_all.py`: build the OOD test sets from the test hours (see `ood/README.md`) |
| `ood_test_data/` | the 15 OOD test sets (test only) |
| `logs/` | log of the full data generation |

## Code (`pipeline/`)

`make_dataset.py` imports `pp_dk.py`, which imports the other four files.

| file | used for |
|---|---|
| `source_data.py` | reads the inputs: case118 (with the six 1.5× line uprates), `zonal_map.csv`, `site_roles.csv`, and `settlement.csv` (sums the Energinet columns into wind, solar and synchronous, keeps the complete hours) |
| `inputs.py` | `load()` builds DK-118 once: technology of each unit, bus types (synchronous units PV, bus 69 slack), unit sizes from the Energinet peaks × scale × headroom, Q limits, HVDC stations. `hour()` turns one Energinet hour into injections: unit P, loads, HVDC and Great Belt exchanges, Q limits of the hour |
| `pp_dk.py` | the solver: builds the pandapower net of an hour, solves it with the Q(V) Newton loop (`solve`), checks it, runs the voltage-schedule OPF (`voltage_schedule`), and writes all hours (`generate`) |
| `export_data.py` | writes the solved hours as gridfm-datakit parquet tables (called by `generate`) |
| `bootstrap.py` | imported first by `inputs.py`: one BLAS/OpenMP thread per process (the small dense solves are much slower with many threads) |

## Inputs (`base_data/`)

| file | content |
|---|---|
| `energinet/settlement.csv` | Energinet *Production and Consumption – Settlement* (Energi Data Service, dataset 57), hourly per price area DK1/DK2: production by technology, gross consumption, exchanges; metadata in `settlement_metadata.json` |
| `grid/pglib_opf_case118_ieee.m` | IEEE 118-bus network (PGLib-OPF) |
| `zones/zonal_map.csv` | bus → DK1 / DK2: two zones of 59 buses with 7 tie lines (balanced minimum-cut bisection, Kernighan–Lin); made from case118 by `zones/make_zonal_map.ipynb` |
| `zones/bus_layout.csv` | fixed drawing positions of the buses, used only for the bus-wise map figure |
| `generators/site_roles.csv` | role of each case118 generator (wind, solar, synchronous, condenser) and the five HVDC border buses with their link ratings; made from case118 by `generators/make_site_roles.ipynb` |

## Steps (`make_dataset.py`)

1. **Day split first.** The complete Energinet days are split 70/15/15 into train/validation/test at
   random (seed 0, Danish local dates). A day never appears in two splits.
2. **Voltage schedule from training days only.** A loss-minimising OPF on 300 training hours gives the
   voltage setpoints of the synchronous units and the centre V0 of each park's Q(V) curve, inside
   0.98–1.04 pu. The curve has breakpoints V0 + (−0.06, −0.01, +0.01, +0.06) pu: full injection
   Qmax below the first, a dead band in the middle, full absorption Qmin = −Qmax above the last.
3. **Every hour solved** with `pipeline/pp_dk.py` (pandapower 3.5.6). The hour's measured production
   and consumption are distributed to the buses (`pipeline/inputs.py`).
4. **Written** in gridfm-datakit format (`ML_input_dataset/dk118_qu/raw/*.parquet`), together with the
   Q(V) information for the GridFM plugin (`qu_info.pt`) and the split files (`splits/`).

### How an hour is solved

Normal load flow: slack bus V and θ fixed, PV buses P and V, PQ buses P and Q; Newton–Raphson until the
P and Q mismatches are about 0; a PV unit past its Q limit becomes PQ at that limit.

With Q(V) buses, each park has P fixed and Q = f(V):

1. Each park starts at Q = 0. If the solve fails, it is repeated from Q = Qmax.
2. Newton–Raphson with the parks' Q held fixed gives the voltages, the parks included.
3. Each park's Q is corrected towards f(V) with a Newton step that uses ∂V/∂Q from the power-flow
   Jacobian, so the correction allows for the voltage change it causes.
4. Steps 2–3 repeat until every park has |Q − f(V)| < 1e-5 Mvar; then once more with the Q limits of
   the synchronous units and the slack enforced (a limited unit returns to PV if its voltage ends on
   the wrong side of its setpoint).
5. The loads are gross consumption minus the zonal AC losses of the last power flow, so the measured
   zonal totals close (losses converged to 1e-6 MW).

The result satisfies the power balance at every bus, has every park on its curve and every unit within
its Q limits.

## The dataset (`ML_input_dataset/`)

| | |
|---|---|
| hours | 7,882 of 7,898 complete hours solved; 16 heavy-import winter hours do not solve (listed in `dataset_meta.json`) |
| days train / val / test | 230 / 50 / 50 |
| hours train / val / test | 5,489 / 1,197 / 1,196 |
| voltage schedule | OPF on 300 training hours (294 solved), band 0.98–1.04 pu |
| Q(V) park buses | 32 |
| Q(V) law in the written data | max error 1.3e-4 Mvar |
| synchronous units at a Q limit | 7.7 per hour on average (they are PQ buses in that hour) |

| file | content |
|---|---|
| `dk118_qu/raw/*.parquet` | bus, generator, branch and admittance tables per hour (gridfm-datakit) |
| `dk118_qu/qu_info.pt` | per hour: which buses are Q(V) buses, and each park's curve (v1–v4, Qmin, Qmax) |
| `dk118_qu/splits/` | scenario ids of train / val / test (read by graphkit), `scenarios.csv` = scenario → hour, day, split |
| `summary.csv` | one row per hour: converged, start used, power flows, Newton steps, checks |
| `dataset_meta.json`, `manifest.json` | settings, split days, checks, versions and file hashes |
| `voltage_schedule.json`, `hours.csv` | the schedule used; hour id → UTC hour |

The dataset was written when this folder had its earlier layout (`data/`, `discover_dk_organized/`,
two role files); the paths and hashes in `manifest.json` and `dataset_meta.json` record that layout.
The restructured code was checked to give bit-identical network and hourly inputs for all 7,898 hours.

## Run

From this folder, with gridfm-datakit on `PYTHONPATH` (see the top-level README):

```text
python make_dataset.py --out ML_input_dataset_new --hours all             # about 2 h
python make_dataset.py --out data_test --hours 5 --schedule-hours 5       # a few seconds
```

The output folder must not exist; a dataset is never appended to.
