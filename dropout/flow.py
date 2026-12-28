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


def plot_participant_flow(flow: pd.DataFrame, week: int) -> plt.Figure:
    fig, ax = plt.subplots(figsize=style.figure_size(columns=2, aspect=0.8))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    n = len(flow)
    box_width = 0.46
    box_height = 0.7 / n
    centers_y = [1 - (i + 0.5) / n for i in range(n)]

    for i, row in enumerate(flow.itertuples()):
        y = centers_y[i]
        if i == 0:
            label = "All enrolments"
        elif i == n - 1:
            label = f"Included in week {week} snapshot"
        else:
            label = "Remaining"
        _draw_box(ax, y, box_width, box_height, f"{label}\nn = {row.remaining:,}")

        if i > 0:
            y_prev = centers_y[i - 1]
            _draw_arrow(ax, y_prev - box_height / 2, y + box_height / 2)
            reason = f"Excluded: {row.stage.lower()} (n = {row.excluded_here:,})"
            ax.text(
                0.5 + box_width / 2 + 0.03,
                (y + y_prev) / 2,
                reason,
                ha="left",
                va="center",
                fontsize=style.FONT_SIZE_PT - 1,
            )

    return fig


def _draw_box(
    ax: plt.Axes, y: float, width: float, height: float, text: str
) -> None:
    ax.add_patch(
        FancyBboxPatch(
            (0.5 - width / 2, y - height / 2),
            width,
            height,
            boxstyle="round,pad=0.01",
            facecolor="white",
            edgecolor="black",
            clip_on=False,
        )
    )
    ax.text(0.5, y, text, ha="center", va="center", fontsize=style.FONT_SIZE_PT)


def _draw_arrow(ax: plt.Axes, y_from: float, y_to: float) -> None:
    ax.annotate(
        "",
        xy=(0.5, y_to),
        xytext=(0.5, y_from),
        arrowprops={"arrowstyle": "-|>", "color": "black"},
        annotation_clip=False,
    )


def main() -> None:
    style.apply()

    week = 4
    students = load_students(Path("data"))
    flow = participant_flow(students, week)

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    fig = plot_participant_flow(flow, week)
    fig.savefig(FIGURES_DIR / f"participant_flow_week{week}.png")
    fig.savefig(FIGURES_DIR / f"participant_flow_week{week}.pdf")
    plt.close(fig)

    flow.to_csv(TABLES_DIR / f"participant_flow_week{week}.csv", index=False)


if __name__ == "__main__":
    main()
