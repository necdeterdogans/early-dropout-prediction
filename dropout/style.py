"""Shared matplotlib style for publication-quality figures.

Call apply() once before building any figure. Use figure_size() for
consistent sizing and ROLE_STYLE for a consistent color, line style and
marker per named role, so the same group looks the same across every
figure and still reads correctly in black and white.
"""

from __future__ import annotations

import matplotlib.pyplot as plt

ONE_COLUMN_WIDTH_IN = 3.4
TWO_COLUMN_WIDTH_IN = 7.0
FONT_SIZE_PT = 9
DPI = 300
PDF_FONT_TYPE = 42  # embed real outlines, not Type 3 bitmap fonts

# Okabe-Ito color-blind-safe palette. Every role has its own color, line
# style and marker, so a role stays distinguishable from every other
# role even in black and white, and even across roles that never share
# a figure. All 8 Okabe-Ito colors are already spoken for, so
# missed_work_rule and random_reference borrow from the IBM and plain
# gray color-blind-safe conventions instead, picked dark enough to
# read clearly on white.
ROLE_STYLE = {
    "stayed": {"color": "#0072B2", "linestyle": "-", "marker": "o"},
    "left_later": {"color": "#D55E00", "linestyle": "--", "marker": "s"},
    "precision": {"color": "#56B4E9", "linestyle": "-", "marker": "o"},
    "recall": {"color": "#CC79A7", "linestyle": "--", "marker": "s"},
    "base_rate": {"color": "#009E73", "linestyle": ":", "marker": "^"},
    "rule": {"color": "#E69F00", "linestyle": "-", "marker": "o"},
    # IBM's color-blind-safe palette's purple: dark enough to read on
    # white, unlike the Okabe-Ito yellow this replaced.
    "missed_work_rule": {"color": "#785EF0", "linestyle": "-.", "marker": "v"},
    "chosen_model": {"color": "#000000", "linestyle": "-", "marker": "D"},
    # Gray, not from the Okabe-Ito set, is the conventional way to draw
    # a chance/baseline reference line without it competing visually
    # with the real candidates above.
    "random_reference": {"color": "#999999", "linestyle": ":", "marker": "x"},
}


def apply() -> None:
    """Set the shared rcParams. Call once before building any figure."""
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["STIXGeneral"],
            "font.size": FONT_SIZE_PT,
            "figure.dpi": DPI,
            "savefig.dpi": DPI,
            "pdf.fonttype": PDF_FONT_TYPE,
            "ps.fonttype": PDF_FONT_TYPE,
            "figure.constrained_layout.use": True,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.titlesize": FONT_SIZE_PT,
            "axes.labelsize": FONT_SIZE_PT,
            "xtick.labelsize": FONT_SIZE_PT,
            "ytick.labelsize": FONT_SIZE_PT,
            "legend.fontsize": FONT_SIZE_PT,
        }
    )


def figure_size(columns: int = 1, aspect: float = 0.62) -> tuple[float, float]:
    """Figure size in inches: 1 column (3.4in) or 2 columns (7in) wide."""
    width = ONE_COLUMN_WIDTH_IN if columns == 1 else TWO_COLUMN_WIDTH_IN
    return (width, width * aspect)
