"""Shared figure style for the paper (Springer Nature artwork guidelines).

Figures are drawn at their final printed size, so they are included in LaTeX without scaling
(\\includegraphics{name}, no width option) and the lettering prints at exactly FONT_PT.
Springer: Helvetica/Arial lettering of 8-12 pt; figures no wider than the text width (130 mm here).
"""
import matplotlib as mpl
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

MM = 1 / 25.4  # inch per mm
# sn-jnl single-column layout (the paper's template, Article_Title/sn-jnl.cls): \textwidth = 31 pc = 130.8 mm,
# figure captions 8 pt, Computer Modern maths. FULL = text width, just under 31 pc so it never overflows.
FULL, MEDIUM, SINGLE = 130 * MM, 100 * MM, 84 * MM
FONT_PT = 8

# One palette for all figures: ColorBrewer Blues, single hue (light = small / background, dark = large /
# emphasis) plus greys; calm next to other figures, greyscale-printable and colour-blind safe
_BLUES = mpl.colormaps["Blues"]
# heatmap cells: light-to-mid grey (user's choice 2026-10-30 after Blues/YlGnBu/OrRd were judged not academic)
CMAP_LIGHT = LinearSegmentedColormap.from_list("greys_light", mpl.colormaps["Greys"](np.linspace(0.0, 0.5, 256)))
# bus maps: YlGnBu (yellow-green -> the same navy as the heatmap), for variety across the paper's figures;
# the palest yellow is cut so small-error markers stay visible on white
CMAP_SEQ = LinearSegmentedColormap.from_list("ylgnbu_seq", mpl.colormaps["YlGnBu"](np.linspace(0.2, 1.0, 256)))
BLUE = mpl.colors.to_hex(_BLUES(0.85))    # main curve / emphasis
PALE = mpl.colors.to_hex(_BLUES(0.15))    # shaded bands
INK = "0.3"                               # axis lines, separators
GREY = "0.6"                              # secondary curves, known quantities
LIGHT = "0.82"                            # network lines


def plain_log_ticks(cbar):
    """Log colour bars with plain numbers (0.01, 0.1, 1) instead of 10^n, in the text font."""
    cbar.ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda x, _: f"{x:g}"))
    cbar.ax.yaxis.set_minor_formatter(mpl.ticker.NullFormatter())


def despine(ax):
    """Left and bottom axis lines only. Not used: x-y plots in the paper keep the closed box (user's choice)."""
    ax.spines[["top", "right"]].set_visible(False)

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "mathtext.fontset": "cm",  # symbols (V_0, v_1, Q_g) in Computer Modern, as in the paper's equations
    "font.size": FONT_PT, "axes.titlesize": FONT_PT, "axes.labelsize": FONT_PT,
    "xtick.labelsize": FONT_PT, "ytick.labelsize": FONT_PT, "legend.fontsize": FONT_PT,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "lines.linewidth": 1.2, "pdf.fonttype": 42, "ps.fonttype": 42,  # embed TrueType text in PDFs
    "savefig.dpi": 300, "legend.frameon": False,
})
