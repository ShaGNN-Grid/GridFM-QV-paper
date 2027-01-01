# Teachers: GridFM with the Q(V) bus type

All teachers use the same data, graph and network (12 correction steps, hidden size 48, 8 attention heads,
20.1 M parameters), cosine learning-rate schedule (5 warm-up epochs, 5e-4 → 1e-6), 200 epochs and seeds 0, 1, 2.
They differ only in how the park buses are represented and in the loss, (1 − w) × masked MSE + w × physics loss,
with **w = 0.025**.

| paper | park bus | loss |
|---|---|---|
| GridFM-Base1 | PQ, park P as negative load; park Q from the power balance, so only P is checked at the parks | w = 0.025 |
| GridFM-Base2 (existing GridFM) | PQ, park P as negative load, park Q = 0 in the power balance | w = 0.025 |
| **GridFM-Q(V)** | own Q(V) bus type, park Q = q(Vm) at the predicted voltage | w = 0.025 |
| GridFM-MSE | as Base2 | MSE only (w = 0) |
| GridFM-Q(V)-MSE | as GridFM-Q(V) | MSE only (w = 0) |

In all models, the park's Q is hidden from the input and Vm and Va are predicted at the park buses.

## Folders

| folder | content |
|---|---|
| `code/` | shared code of teachers and students |
| `1_physics_ablation/weight_sweep/` | GridFM-Q(V) at w = 0, 0.025, 0.05, 0.1, 0.3, 0.5: configs and results |
| `1_physics_ablation/teachers_w0025/` | **the five final teachers**: configs, weights, results per bus type and all-bus metrics |
| `2_season_split/` | Base1, Base2, Q(V) retrained and tested on the season-based split: split, configs, weights, results |
| `4_ood/` | GridFM-Q(V) and GridFM-Base1 on the modified test sets, no retraining |

## What GridFM-Q(V) changes (`code/qu_gridfm/`)

The loss is the existing GridFM loss with the weight w: (1 − w) × masked MSE of Vm and Va + w × physics loss,
where the physics loss is the power-balance mismatch after each correction step, weighted towards the last steps.
Three things are new:

1. **Bus type** (`transforms.py`): the park buses get a Q(V) indicator in the input; their P is known.
2. **Mask** (`transforms.py`): the park's Q is masked; Vm and Va are predicted there.
3. **Power-balance step** (`decoders.py`): in each correction step, the park's Q is taken from its characteristic at
   the predicted voltage and enters the power balance at every bus. The characteristic parameters are used only
   here, not as network inputs.

With the true voltages, the mismatch closes at every bus (checked by `code/tests/check_plugin.py`); for Base2 it
stays open at the parks by exactly the parks' Q.

## Code (`code/`)

| path | what |
|---|---|
| `run_experiment.py` | train, test with the best-validation weights, score; finished steps are skipped |
| `rescore.py` | re-create the test predictions of trained models from their weights and score them |
| `qu_gridfm/` | the GridFM plugin: `transforms.py` (bus types, masks), `decoders.py` (power-balance step with q(Vm)), `tasks.py` (tasks; distillation, flat start and cosine schedule for the students), `info.py` (Q(V) characteristic) |
| `noparkq/` | GridFM-Base1: plugin `qu_gridfm_noparkq`, `run_noparkq.py`, `check_noparkq.py`; `run_noparkq_students.py` for its students |
| `distill_deep/run_distill_deep.py` | the student runner (see `../4_students/`) |
| `eval/evaluate.py` | scoring of every model from its predicted voltages against the solved data, with the same formulas for all; `step_trajectory.py` = outputs per correction step |
| `ood/eval_ood.py` | predict-then-score on a modified test set |
| `final_results/` | `bus_metrics.py` (errors per bus type, heatmap, grid map), `rmse_summary.py`, `paper_style.py` (figure style) |
| `configs/` | base configs; the configs of the final runs are in the study folders |
| `tests/check_plugin.py` | plugin checks, including the power balance at the true solution |

## Setup

The configs read the data from `code/data/`. Link it to the dataset once:

```text
Windows (cmd, in 3_teachers\code):  mklink /J data ..\..\2_data_generation\ML_input_dataset
Linux / macOS (in 3_teachers/code): ln -s ../../2_data_generation/ML_input_dataset data
```

The first run builds graphkit's cache `data/dk118_qu/processed/` (a few minutes, about 310 MB). All commands run
from `code/`; each study folder's README gives its commands. Add `--num_workers 0` to the training runners if
dataloader workers fail.

## Model run folders (`<study>/models/<run>_s<seed>/`)

| path | content |
|---|---|
| `train/<exp>/<run>/artifacts/model/best_model_state_dict.pt` | weights of the best validation epoch (used for all results) |
| `train/<exp>/<run>/artifacts/stats/normalizer_stats.pt` | normaliser |
| `train/<exp>/<run>/artifacts/test/`, `metrics/`, `params/` | graphkit's own test metrics, training curves and parameters (MLflow format) |
| `config.yaml` | full graphkit config of the run (data paths as at training time; `rescore.py` sets them) |
| `log.txt`, `train.done` | training log; marker that lets the runners skip a finished run |

The test predictions (`predictions.parquet`) are not included: `rescore.py` writes them again from the weights.
On the development PC this reproduces the stored metrics to within 3e-5 (relative; GPU rounding).
