"""Bus-wise evaluation of trained models on the test split (run from qu_experiment).

Uses eval/evaluate.py's truth, prediction loading and power-balance check unchanged, and splits the
errors by bus type. Each quantity is scored only where it is unknown at that bus type:
  Vm RMSE  PQ load buses, Q(V) park buses, reference bus
  Va RMSE  PQ load buses, Q(V) park buses, PV buses
  PBE      known injections only: PQ (P and Q), PV (P), Q(V) (P and q(Vm)); the reference bus is free (mean |mismatch|)
Bus types are taken per test hour (PV units at a reactive limit are PQ in that hour). --metric mae gives MAE
instead of RMSE (the paper reports RMSE, user's decision 2026-10-30).

  python final_results/bus_metrics.py --models GridFM-Base2=runs_stability/GridFM_PF_cosine \
      GridFM-QU=runs_stability/GridFM_QU_cosine --out final_results/teachers

Each NAME=PREFIX takes the runs PREFIX_s0, PREFIX_s1, ... Writes to --out:
  bus_type_per_run.csv, bus_type_summary.md   errors per bus type (mean ± std over seeds)
  per_bus.csv                                 Vm RMSE (or MAE) and PBE per bus, averaged over seeds
  fig_bus_map.pdf/.png                        per-bus Vm RMSE (or MAE) on the grid layout, one panel per model
"""
import argparse
import glob
import re
import sys
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LogNorm

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "eval")]
from evaluate import Truth, load_predictions  # noqa: E402
from paper_style import CMAP_LIGHT, CMAP_SEQ, FULL, GREY, INK, LIGHT, MM, plain_log_ticks  # noqa: E402  (paper style)

BASE_DATA = HERE.parents[2] / "2_data_generation" / "base_data"
ZONES = BASE_DATA / "zones" / "zonal_map.csv"
POSITIONS = BASE_DATA / "zones" / "bus_layout.csv"     # drawing positions of the buses (map figure)
CASE = BASE_DATA / "grid" / "pglib_opf_case118_ieee.m"
TYPES = ("PQ", "Q(V)", "PV", "REF")
warnings.filterwarnings("ignore", message="Mean of empty slice")  # PV buses whose Vm is never predicted


def bus_types(t, sid):
    """[hours, bus] masks per bus type for the test hours."""
    qu = t.qu[sid]
    return {"PQ": t.pq_load[sid], "Q(V)": qu, "PV": (t.PV[sid] == 1) & ~qu, "REF": t.REF[sid] == 1}


def score(t, sid, vm, va, metric="rmse"):
    """Errors per bus type; metric "rmse" (root mean square) or "mae" (mean absolute) for Vm and Va."""
    types = bus_types(t, sid)
    dvm, dva = np.abs(vm - t.Vm[sid]), np.abs(np.degrees(va - t.Va[sid]))
    agg = (lambda e: np.sqrt(np.mean(e ** 2))) if metric == "rmse" else np.mean
    agg_bus = (lambda e: np.sqrt(np.nanmean(e ** 2, axis=0))) if metric == "rmse" else (lambda e: np.nanmean(e, axis=0))
    tag = metric.upper()
    pbe = t.pbe(sid, vm, va)
    r = {}
    for name, m in types.items():
        if name != "PV":
            r[f"Vm {tag} {name} (pu)"] = agg(dvm[m & t.vm_pred_mask[sid]])
        if name != "REF":
            r[f"Va {tag} {name} (deg)"] = agg(dva[m & t.va_pred_mask[sid]])
            r[f"PBE {name} (MVA)"] = np.nanmean(pbe[m])
    per_bus = {"vm_err": agg_bus(np.where(t.vm_pred_mask[sid], dvm, np.nan)), "pbe": np.nanmean(pbe, axis=0)}
    return r, per_bus


def heatmap(mean, std, out, ref="best", name="fig_bus_type_heatmap", cmap=None, vm_scale=1.0, colorbar=False,
            ref_bg="white"):
    """Models x bus-type metrics as a shaded table (paper style, user's choice "option 1b"). Shading = mean
    error over seeds relative to the lowest error of the column, training mean included (ref="best";
    log scale, light grey: white = best, darker = many times worse); ref="train" divides by the training
    mean instead (misleading for PBE). Cell text: mean ± std over seeds, Vm in pu. The training-mean row
    is a white reference row in grey italics. No colour bar (explained in the caption), no bold. Text
    width (130 mm), 8 pt lettering, saved at exactly that size."""
    cols = list(mean.columns)
    # colour reference: "train" = training-mean error of the column; "best" = lowest error of the column,
    # counting the training-mean reference too (at the REF bus every model is worse than the training mean)
    base = mean.loc["Training mean", cols] if ref == "train" else mean[cols].min()
    rel = mean[cols] / base
    rel.loc["Training mean"] = np.nan  # the reference row itself: neutral background, not coloured
    # two-level header: bus type above, quantity and unit per column
    group = [re.search(r"(PQ|Q\(V\)|PV|REF)", c).group(1) for c in cols]
    # column labels are the symbols only; the units are given once in a note under the table
    labels = [c.split()[0].replace("Vm", "$V_m$").replace("Va", "$V_a$") for c in cols]
    scale = {c: vm_scale if c.endswith("(pu)") else 1.0 for c in cols}  # vm_scale 1e3: Vm in 10^-3 pu
    # light ColorBrewer YlGnBu (paper palette): pale yellow = small error, blue = large
    fig, ax = plt.subplots(figsize=(FULL, (9 * len(mean) + 22) * MM), layout="constrained")
    # colour range covers all teacher and student ratios; anything beyond is flagged by an arrow
    lo, hi = (0.01, 20) if ref == "train" else (1, 100)
    r = rel.to_numpy(float)
    extend = {(False, False): "neither", (True, False): "min", (False, True): "max", (True, True): "both"}[
        (bool(np.nanmin(r) < lo), bool(np.nanmax(r) > hi))]
    cmap = (cmap or CMAP_LIGHT).with_extremes(bad=ref_bg)  # ref_bg: background of the reference row
    norm = LogNorm(vmin=lo, vmax=hi)
    im = ax.imshow(r, cmap=cmap, norm=norm, aspect="auto")
    # white text on dark cells (relative luminance of the cell colour < 0.45)
    lum = lambda rgba: 0.2126 * rgba[0] + 0.7152 * rgba[1] + 0.0722 * rgba[2]
    dark = np.vectorize(lambda x: bool(np.isfinite(x) and lum(cmap(norm(x))) < 0.45))(r)
    ax.set_xticks(np.arange(-0.5, len(cols)), minor=True)
    ax.set_yticks(np.arange(-0.5, len(mean)), minor=True)
    ax.grid(which="minor", color="w", lw=1.5)
    ax.tick_params(which="minor", length=0)

    def num(v):  # two significant digits throughout (0.0039, 0.34, 1.1, 25)
        s = f"{v:#.2g}"
        return s[:-1] if s.endswith(".") else s
    for i, m in enumerate(mean.index):  # no bold: the colour already marks the best cells
        for j, c in enumerate(cols):
            s = std.at[m, c]
            text = num(mean.at[m, c] * scale[c]) + ("" if pd.isna(s) else f"\n±{s * scale[c]:.1g}")
            ax.text(j, i, text, ha="center", va="center", linespacing=1.05,
                    color=INK if m == "Training mean" else ("w" if dark[i, j] else "k"),
                    fontstyle="italic" if m == "Training mean" and ref_bg == "white" else "normal")
    ax.set_xticks(range(len(cols)), labels)
    ax.set_yticks(range(len(mean)), mean.index)
    ax.tick_params(length=0)
    starts = [j for j in range(len(cols)) if j == 0 or group[j] != group[j - 1]] + [len(cols)]
    for a, b in zip(starts[:-1], starts[1:]):
        header = group[a] + (" bus" if group[a] == "REF" else " buses")
        ax.text((a + b - 1) / 2, -0.62, header, ha="center", va="bottom")
        if a:
            ax.axvline(a - 0.5, color=INK, lw=0.8)
    ax.axhline(0.5, color=INK, lw=0.8)  # reference row | models
    vm_unit = "10$^{-3}$ pu" if vm_scale == 1e3 else "pu"
    metric = "RMSE" if any("RMSE" in c for c in cols) else "MAE"
    ax.set_xlabel(f"{metric} of $V_m$ ({vm_unit}) and $V_a$ (deg); mean PBE (MVA)\nmean $\\pm$ std over three seeds",
                  labelpad=6)
    for side in ax.spines.values():
        side.set_visible(False)
    label = "Error / training-mean error" if ref == "train" else "Error / lowest error in column"
    # slim colour bar on the right, spanning exactly the coloured model rows (not the grey reference row)
    if colorbar:
        frac = (len(mean) - 1) / len(mean)
        cax = ax.inset_axes([1.015, 0, 0.022, frac])
        cbar = fig.colorbar(im, cax=cax, label=label, extend=extend)
        plain_log_ticks(cbar)
        if ref == "train":
            cbar.ax.axhline(1, color=INK, lw=0.8)  # = training mean
    for ext in ("pdf", "png"):
        fig.savefig(out / f"{name}.{ext}")  # exact print size (no tight cropping)


def layout(n_bus):
    z = pd.read_csv(ZONES).set_index("bus").loc[range(n_bus)]
    z = z.join(pd.read_csv(POSITIONS, index_col="bus")[["layout_x", "layout_y"]])
    block = re.search(r"mpc\.bus\s*=\s*\[(.*?)\];", CASE.read_text(), re.S).group(1)
    rows = [r.split() for r in block.strip().splitlines() if r.strip() and not r.strip().startswith("%")]
    kv = {int(r[0]): float(r[9]) for r in rows}
    z["kV"] = z.ieee_bus.map(kv)
    return z


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", nargs="+", required=True, help="NAME=RUN_PREFIX (seeds PREFIX_s*)")
    ap.add_argument("--data", default="data")
    ap.add_argument("--network", default="dk118_qu")
    ap.add_argument("--out", default="final_results/teachers")
    ap.add_argument("--metric", choices=["rmse", "mae"], default="rmse", help="Vm/Va error measure")
    a = ap.parse_args()
    tag = a.metric.upper()

    t = Truth(a.data, a.network)
    sid = np.sort(t.split["test"])
    train = np.sort(t.split["train"])
    assert np.nanmax(t.pbe(sid, t.Vm[sid], t.Va[sid])) < 0.1, "PBE check does not reproduce the truth"
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    rows, per_bus = [], {}
    vm_known, va_known = ~t.vm_pred_mask[sid], ~t.va_pred_mask[sid]
    vm_b = np.where(vm_known, t.Vm[sid], t.Vm[train].mean(axis=0))
    va_b = np.where(va_known, t.Va[sid], t.Va[train].mean(axis=0))
    r, _ = score(t, sid, vm_b, va_b, a.metric)
    rows.append({"model": "Training mean", "seed": 0, **r})
    for spec in a.models:
        name, prefix = spec.split("=", 1)
        runs = sorted(glob.glob(f"{prefix}_s[0-9]*"))
        runs = [Path(p) for p in runs if (Path(p) / "predictions.parquet").exists()]
        if not runs:
            raise FileNotFoundError(f"no finished runs for {prefix}_s*")
        bus_vals = []
        for run in runs:
            p = load_predictions(run / "predictions.parquet", t, sid)
            r, b = score(t, sid, p["Vm_pred"], p["Va_pred"], a.metric)
            rows.append({"model": name, "seed": int(run.name.rsplit("_s", 1)[1]), **r})
            bus_vals.append(b)
        per_bus[name] = {k: np.nanmean([b[k] for b in bus_vals], axis=0) for k in bus_vals[0]}
        print(f"{name}: {len(runs)} seeds")

    df = pd.DataFrame(rows)
    df.to_csv(out / "bus_type_per_run.csv", index=False)
    cols = [c for c in df.columns if c not in ("model", "seed")]
    order = list(dict.fromkeys(df.model))
    mean, std = (df.groupby("model", sort=False)[cols].agg(f).loc[order] for f in ("mean", "std"))
    n = df.groupby("model", sort=False).size().loc[order]
    fmt = lambda m, c: f"{mean.at[m, c]:.4g}" + (f" ± {std.at[m, c]:.2g}" if n[m] > 1 else "")
    lines = [f"Test split: {len(sid)} hours; mean ± std over seeds. Errors only where the quantity is unknown.", ""]
    for group in (f"Vm {tag}", f"Va {tag}", "PBE"):
        gc = [c for c in cols if c.startswith(group)]
        lines += [f"| model | " + " | ".join(gc) + " |", "|" + "---|" * (len(gc) + 1)]
        lines += [f"| {m} | " + " | ".join(fmt(m, c) for c in gc) + " |" for m in order] + [""]
    (out / "bus_type_summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    heatmap(mean, std, out)

    z = layout(t.n_bus)
    types = bus_types(t, sid)
    dominant = np.array(TYPES)[np.argmax([types[k].sum(axis=0) for k in TYPES], axis=0)]
    table = z[["ieee_bus", "zone", "kV"]].assign(type=dominant)
    for name, v in per_bus.items():
        table[f"{name} Vm {tag}"] = v["vm_err"]
        table[f"{name} PBE"] = v["pbe"]
    table.to_csv(out / "per_bus.csv")

    vals = np.concatenate([v["vm_err"][np.isfinite(v["vm_err"])] for v in per_bus.values()])
    norm = LogNorm(vmin=max(vals.min(), 1e-5), vmax=vals.max())
    # text width (130 mm), at most three panels per row, 8 pt lettering; saved at exactly this size
    ncols = min(3, len(per_bus))
    nrows = -(-len(per_bus) // ncols)
    panel = (130 - 20) / ncols
    fig, axes = plt.subplots(nrows, ncols, figsize=(FULL, nrows * panel * 1.25 * MM + 14 * MM), squeeze=False,
                             layout="constrained")
    marker = {"PQ": "o", "Q(V)": "^", "PV": "s", "REF": "*"}
    for ax, (name, v) in zip(axes.flat, per_bus.items()):
        for f_, t_ in zip(t.f, t.t):
            ax.plot(z.layout_x.iloc[[f_, t_]], z.layout_y.iloc[[f_, t_]], color=LIGHT, lw=0.4, zorder=1)
        for ty, mk in marker.items():
            m = dominant == ty
            vv = v["vm_err"][m]
            ok = np.isfinite(vv) & (ty != "PV")  # PV: Vm is a given setpoint, drawn grey
            ax.scatter(z.layout_x[m][~ok], z.layout_y[m][~ok], marker=mk, s=6, c=GREY, zorder=2)
            sc = ax.scatter(z.layout_x[m][ok], z.layout_y[m][ok], marker=mk, s=9 if ty != "REF" else 36,
                            c=vv[ok], cmap=CMAP_SEQ, norm=norm, edgecolors=INK, linewidths=0.3, zorder=3)
        ax.set_title(name)
        ax.axis("off")  # schematic layout: no axes, as in the heatmap
    for ax in axes.flat[len(per_bus):]:
        ax.axis("off")
    from matplotlib.lines import Line2D
    mid = CMAP_SEQ(0.5)  # bus-type keys filled like the map points (mid of the colour scale), PV grey as drawn
    keys = [("o", "PQ", mid), ("^", "Q(V)", mid), ("*", "REF", mid), ("s", "PV ($V_m$ known)", GREY)]
    handles = [Line2D([], [], ls="", marker=mk, ms=6 if mk == "*" else 4, color=c,
                      markeredgecolor=c if lab.startswith("PV") else INK, markeredgewidth=0.3, label=lab)
               for mk, lab, c in keys]
    fig.legend(handles=handles, loc="outside lower center", ncol=4, handletextpad=0.3, columnspacing=1.5)
    plain_log_ticks(fig.colorbar(sc, ax=axes.ravel().tolist(), label=f"$V_m$ {tag} (pu)", shrink=0.85, aspect=25))
    for ext in ("pdf", "png"):
        fig.savefig(out / f"fig_bus_map.{ext}")  # exact print size (no tight cropping)
    print("wrote", out)


if __name__ == "__main__":
    main()
