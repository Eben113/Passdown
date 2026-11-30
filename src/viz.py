"""Shared chart style for all notebooks (static matplotlib, light surface).

Colours follow a validated categorical order; text always uses neutral inks,
never the series colour. Use HIGHLIGHT/MUTED for 'one region vs the rest' charts.
"""
import matplotlib as mpl
import matplotlib.pyplot as plt

SURFACE = "#ffffff"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
MUTED = "#c4c4c4"

# Categorical slots in fixed order (never cycled past 8)
CAT = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
HIGHLIGHT = CAT[0]       # focus series (Sub-Saharan Africa)
SECOND = CAT[1]          # comparison series
FEMALE, MALE = CAT[1], CAT[0]
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
DIVERGING = ("#ec4647", "#efefef", "#257de0")   # negative, midpoint, positive


def apply():
    mpl.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
        "figure.dpi": 110, "savefig.dpi": 150, "savefig.bbox": "tight",
        "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "axes.titlepad": 20, "axes.labelcolor": TEXT_2,
        "axes.edgecolor": GRID, "axes.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
        "axes.axisbelow": True, "xtick.color": TEXT_2, "ytick.color": TEXT_2,
        "text.color": TEXT, "lines.linewidth": 2, "legend.frameon": False,
        "axes.prop_cycle": mpl.cycler(color=CAT),
    })


def subtitle(ax, text):
    """Grey one-line subtitle under the left-aligned title."""
    ax.text(0, 1.02, text, transform=ax.transAxes, color=TEXT_2, fontsize=9, va="bottom")


def source(fig, text, y=-0.02):
    fig.text(0.01, y, f"Source: {text}", color=TEXT_2, fontsize=8, ha="left", va="top")


def save(fig, name, folder="../reports/figures"):
    import os
    os.makedirs(folder, exist_ok=True)
    fig.savefig(f"{folder}/{name}.png")
