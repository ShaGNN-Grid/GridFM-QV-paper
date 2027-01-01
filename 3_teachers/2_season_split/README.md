# Season-based split

Tests temporal generalisation: Base1, Base2 and Q(V) (w = 0.025) are retrained and tested on a split in which every
test day lies in an unseen period. Everything except the split is as for the final teachers
(`../1_physics_ablation/teachers_w0025/`).

**Split** (`make_season_split.py` → `data/dk118_qu/`, design in `split_meta.json`): seasons autumn 2025-10-07..11-30,
winter 12-01..02-28, spring 03-01..05-31, summer 2026-06-01..09-01. Per season one contiguous test block and one
contiguous validation block, sized in proportion to the season (8/14/14/14 days each, 50 + 50 days in total as in
the random-day split); one buffer day before and after every test block is excluded, which leaves 222 training days
(5 293 / 1 199 / 1 199 h).

| paper | config (`configs/`) and runs (`models/<config>_s<seed>`) |
|---|---|
| GridFM-Base1 | `GridFM_PF_noParkQ_phys0025_season` |
| GridFM-Base2 | `GridFM_PF_phys0025_season` |
| GridFM-Q(V) | `GridFM_QU_phys0025_season` |

Results (`results_baselines/`): `bus_type_summary.md` (per bus type) and `standard/` (all-bus metrics with band F1).

## Setup

`data/dk118_qu/` needs a link `raw` to the raw files of the main dataset (`make_season_split.py` creates it on
Windows). On Linux / macOS, in `data/dk118_qu/`: `ln -s ../../../../2_data_generation/ML_input_dataset/dk118_qu/raw raw`

## Run (from `3_teachers/code/`)

```text
# re-create the test predictions from the included weights and score them
python rescore.py --data ../2_season_split/data --out check_season \
       --runs ../2_season_split/models/GridFM_QU_phys0025_season_s0 ...

# train again
python run_experiment.py --models GridFM_QU_phys0025_season GridFM_PF_phys0025_season --seeds 0 1 2 \
       --configs ../2_season_split/configs --data ../2_season_split/data --out season_runs
python noparkq/run_noparkq.py --models GridFM_PF_noParkQ_phys0025_season --seeds 0 1 2 \
       --configs ../2_season_split/configs --data ../2_season_split/data --out season_runs
```
