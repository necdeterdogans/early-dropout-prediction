"""How enrolments become a week's final snapshot, across all splits.

Computing and drawing are separate functions. Files are read and saved
only in main().
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch

from dropout import style
from dropout.data import load_students
from dropout.snapshot import DAYS_PER_WEEK, exclusion_reasons
from dropout.splits import split_students

FIGURES_DIR = Path("reports/figures")
TABLES_DIR = Path("reports/tables")

EXCLUSION_STEPS = (
    ("Seen in an earlier split", "duplicate"),
    ("Not registered yet", "not_registered_yet"),
    ("Unknown leaving date", "unknown_leaving_date"),
    ("Already gone", "already_gone"),
)

BRANCH_ORDER = ("train", "validation", "test")
BRANCH_LABELS = {
    "train": "Training enrolments",
    "validation": "Model choice enrolments",
    "test": "Test enrolments",
}


def participant_flow(students: pd.DataFrame, week: int) -> pd.DataFrame:
    """Funnel from all enrolments down to the week's final snapshot:
    one row per stage, with how many remain after that stage and how
    many were excluded at that step.
    """
    cutoff = week * DAYS_PER_WEEK
    total = len(students)

    deduped = pd.concat(split_students(students).values(), ignore_index=True)
    removed_duplicate = total - len(deduped)

    reasons = exclusion_reasons(deduped, cutoff)
    excluded_counts = {
        "duplicate": removed_duplicate,
        "not_registered_yet": int(reasons["not_registered_yet"].sum()),
        "unknown_leaving_date": int(reasons["unknown_leaving_date"].sum()),
        "already_gone": int(reasons["already_gone"].sum()),
    }

    rows = [("All enrolments", total, 0)]
    remaining = total
    for label, key in EXCLUSION_STEPS:
        remaining -= excluded_counts[key]
        rows.append((label, remaining, excluded_counts[key]))

    return pd.DataFrame(rows, columns=["stage", "remaining", "excluded_here"])


def split_enrolments_at_week(students: pd.DataFrame, week: int) -> dict[str, int]:
    """Final included enrolments in the week's snapshot, one count per
    split. Sums to the same total as participant_flow's last row.
    """
    cutoff = week * DAYS_PER_WEEK
    counts = {}
    for name, split_df in split_students(students).items():
        reasons = exclusion_reasons(split_df, cutoff)
        excluded = (
            reasons["not_registered_yet"]
            | reasons["unknown_leaving_date"]
            | reasons["already_gone"]
        )
        counts[name] = len(split_df) - int(excluded.sum())
    return counts


FUNNEL_TOP = 0.97
SLOT_HEIGHT = 0.11
BOX_FILL = 0.55  # box height as a fraction of its vertical slot, so a
# clear gap separates one box from the next
ARROW_GAP = 0.07  # vertical travel reserved for the diverging arrows
BRANCH_HEIGHT = 0.14
BRANCH_WIDTH = 0.28
BRANCH_XS = (0.18, 0.5, 0.82)
BOX_PAD = 0.01  # must match the boxstyle "pad" in _draw_box: the
# rounded box is actually drawn this much bigger than its nominal
# width/height, so arrows need the same pad added to land on its real
# edge instead of just inside it.


def plot_participant_flow(
    flow: pd.DataFrame, week: int, split_counts: dict[str, int]
) -> plt.Figure:
    fig, ax = plt.subplots(figsize=style.figure_size(columns=2, aspect=0.8))
    ax.axis("off")

    n = len(flow)
    box_width = 0.46
    box_height = SLOT_HEIGHT * BOX_FILL
    centers_y = [FUNNEL_TOP - (i + 0.5) * SLOT_HEIGHT for i in range(n)]

    for i, row in enumerate(flow.itertuples()):
        y = centers_y[i]
        if i == 0:
            label = "All enrolments"
        elif i == n - 1:
            label = f"Included in week {week} snapshot"
        else:
            label = "Remaining"
        _draw_box(ax, 0.5, y, box_width, box_height, f"{label}\nn = {row.remaining:,}")

        if i > 0:
            y_prev = centers_y[i - 1]
            edge = box_height / 2 + BOX_PAD
            _draw_arrow(ax, 0.5, y_prev - edge, 0.5, y + edge)
            reason = f"Excluded: {row.stage.lower()} (n = {row.excluded_here:,})"
            ax.text(
                0.5 + box_width / 2 + 0.03,
                (y + y_prev) / 2,
                reason,
                ha="left",
                va="center",
                fontsize=style.FONT_SIZE_PT - 1,
            )

    last_bottom = centers_y[-1] - box_height / 2 - BOX_PAD
    branch_y = last_bottom - ARROW_GAP - BRANCH_HEIGHT / 2

    for x, split_name in zip(BRANCH_XS, BRANCH_ORDER, strict=True):
        _draw_arrow(ax, 0.5, last_bottom, x, branch_y + BRANCH_HEIGHT / 2 + BOX_PAD)
        text = f"{BRANCH_LABELS[split_name]}\nn = {split_counts[split_name]:,}"
        _draw_box(ax, x, branch_y, BRANCH_WIDTH, BRANCH_HEIGHT, text)

    ax.set_xlim(0, 1)
    ax.set_ylim(branch_y - BRANCH_HEIGHT / 2 - 0.03, FUNNEL_TOP + SLOT_HEIGHT / 2 + 0.02)

    return fig


def _draw_box(
    ax: plt.Axes, x: float, y: float, width: float, height: float, text: str
) -> None:
    ax.add_patch(
        FancyBboxPatch(
            (x - width / 2, y - height / 2),
            width,
            height,
            boxstyle=f"round,pad={BOX_PAD}",
            facecolor="white",
            edgecolor="black",
            clip_on=False,
        )
    )
    ax.text(x, y, text, ha="center", va="center", fontsize=style.FONT_SIZE_PT)


def _draw_arrow(ax: plt.Axes, x_from: float, y_from: float, x_to: float, y_to: float) -> None:
    ax.annotate(
        "",
        xy=(x_to, y_to),
        xytext=(x_from, y_from),
        arrowprops={
            "arrowstyle": "-|>",
            "color": "black",
            "shrinkA": 0,
            "shrinkB": 0,
        },
        annotation_clip=False,
    )


def main() -> None:
    style.apply()

    week = 4
    students = load_students(Path("data"))
    flow = participant_flow(students, week)
    split_counts = split_enrolments_at_week(students, week)

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    fig = plot_participant_flow(flow, week, split_counts)
    fig.savefig(FIGURES_DIR / f"participant_flow_week{week}.png")
    fig.savefig(FIGURES_DIR / f"participant_flow_week{week}.pdf")
    plt.close(fig)

    flow.to_csv(TABLES_DIR / f"participant_flow_week{week}.csv", index=False)


if __name__ == "__main__":
    main()
