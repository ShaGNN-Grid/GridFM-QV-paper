"""Season-blocked split of the existing dataset. No data is re-solved.

Seasons (contiguous local dates): autumn 2025-10-07..11-30, winter 12-01..02-28, spring 03-01..05-31,
summer 2026-06-01..09-01. Per season one contiguous TEST block and one contiguous VAL block, sized in proportion
to the season length (8/14/14/14 days each, 50 + 50 days as in the random-day split). VAL starts at 20 % of the
season, TEST at 60 %; one buffer day before and after every TEST block is excluded from all splits, so no
training hour touches a test hour. Everything else is TRAIN.

Writes data/dk118_qu/ for graphkit: raw/ (junction to the original raw files, read only), qu_info.pt (copy),
splits/{train,val,test}.pt (scenario ids) + scenarios.csv, and split_meta.json. The original dataset is unchanged.
Run from this folder:  python make_season_split.py
"""
import _winapi
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import torch

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / "2_data_generation" / "ML_input_dataset" / "dk118_qu"
DST = HERE / "data" / "dk118_qu"
SEASONS = {"autumn": ("2025-10-07", "2025-11-30"), "winter": ("2025-12-01", "2026-02-28"),
           "spring": ("2026-03-01", "2026-05-31"), "summer": ("2026-06-01", "2026-09-01")}
BLOCK = {"autumn": 8, "winter": 14, "spring": 14, "summer": 14}
VAL_AT, TEST_AT, BUFFER = 0.2, 0.6, 1


def main():
    sc = pd.read_csv(SRC / "splits" / "scenarios.csv")
    sc["scenario_id"] = sc.scenario_id.astype(int)
    assert (sc.scenario_id.to_numpy() == np.arange(len(sc))).all()
    days = sorted(sc.day.unique())
    split_of_day, blocks = {}, {}
    for name, (a, b) in SEASONS.items():
        d = [x for x in days if a <= x <= b]
        L, k = len(d), BLOCK[name]
        v0, t0 = round(VAL_AT * L), round(TEST_AT * L)
        assert v0 + k < t0 - BUFFER and t0 + k + BUFFER <= L, name
        for i, x in enumerate(d):
            split_of_day[x] = ("test" if t0 <= i < t0 + k else "buffer" if t0 - BUFFER <= i < t0 + k + BUFFER
                               else "val" if v0 <= i < v0 + k else "train")
        blocks[name] = {"days": L, "val": [d[v0], d[v0 + k - 1]], "test": [d[t0], d[t0 + k - 1]],
                        "buffer": [d[t0 - 1], d[t0 + k]]}
    assert set(split_of_day) == set(days)
    sc["split"] = sc.day.map(split_of_day)

    if DST.exists():
        raise SystemExit(f"{DST} exists; delete it first to rebuild")
    (DST / "splits").mkdir(parents=True)
    _winapi.CreateJunction(str(SRC / "raw"), str(DST / "raw"))
    shutil.copy2(SRC / "qu_info.pt", DST / "qu_info.pt")
    for s in ("train", "val", "test"):
        torch.save(torch.from_numpy(sc.scenario_id[sc.split == s].to_numpy()), DST / "splits" / f"{s}.pt")
    sc.to_csv(DST / "splits" / "scenarios.csv", index=False)
    meta = {"design": __doc__.split("\n\n")[1], "blocks": blocks,
            "days_per_split": {s: int(sum(v == s for v in split_of_day.values())) for s in ("train", "val", "test", "buffer")},
            "hours_per_split": {s: int((sc.split == s).sum()) for s in ("train", "val", "test", "buffer")}}
    (HERE / "split_meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps({k: meta[k] for k in ("blocks", "days_per_split", "hours_per_split")}, indent=1))


if __name__ == "__main__":
    main()
