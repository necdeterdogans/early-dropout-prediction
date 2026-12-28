"""When do students leave, and when do future leavers behave differently?

This only shows when students left and how active they were beforehand.
It cannot show why they left.

Computing and drawing are separate functions. Files are read and saved
only in main().
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from dropout import style
from dropout.data import load_daily_clicks, load_students
from dropout.evaluate import score
from dropout.rule import flag_idle
from dropout.snapshot import take_snapshot

DAYS_PER_WEEK = 7
BEFORE_START_WEEK = 0
WEEKS = range(1, 21)
LEAVING_CHART_MAX_WEEK = 36
LEAVING_CHART_TICKS = (0, 5, 10, 15, 20, 25, 30, 35)

RULE_WEEKS = (2, 4, 8, 12, 16)
RULE_MIN_DAYS = 14
RULE_TARGETS = ("left", "left_within_4_weeks")
RULE_PANEL_LABELS = {
    "left": "(a) Left at any later time",
    "left_within_4_weeks": "(b) Left within 4 weeks",
}

FIGURES_DIR = Path("reports/figures")
TABLES_DIR = Path("reports/tables")


def leaving_by_week(students: pd.DataFrame) -> pd.DataFrame:
    """Count students leaving in each course week.

    Only students with a known leaving date are counted. Everyone who
    left before day 0 is grouped into one "before start" bucket.
    """
    left = students.loc[
        students["date_unregistration"].notna(), ["date_unregistration"]
    ].copy()
    before_start = left["date_unregistration"] < 0
    week_number = (left["date_unregistration"] // DAYS_PER_WEEK + 1).astype("int64")
    left["week"] = week_number.where(~before_start, BEFORE_START_WEEK)
    left["label"] = left["week"].astype(str)
    left.loc[before_start, "label"] = "before start"

    return (
        left.groupby(["week", "label"])
        .size()
        .reset_index(name="count")
        .sort_values("week")
        .reset_index(drop=True)
    )


def weekly_activity(
    students: pd.DataFrame, daily_clicks: pd.DataFrame, weeks
) -> pd.DataFrame:
    """For each week, the share of students active in the last visible
    week, split by whether they eventually left.

    The "left later" group is not the same students from one row to the
    next: once a student has already left by a given week, that week's
    snapshot no longer includes them.
    """
    rows = [_activity_for_week(students, daily_clicks, week) for week in weeks]
    return pd.DataFrame(rows)


def _activity_for_week(
    students: pd.DataFrame, daily_clicks: pd.DataFrame, week: int
) -> dict:
    snapshot = take_snapshot(students, daily_clicks, week)
    left_later = snapshot[snapshot["left"]]
    stayed = snapshot[~snapshot["left"]]
    return {
        "week": week,
        "pct_active_left_later": _pct_active(left_later),
        "pct_active_stayed": _pct_active(stayed),
        "n_left_later": len(left_later),
        "n_stayed": len(stayed),
    }


def _pct_active(group: pd.DataFrame) -> float:
    if len(group) == 0:
        return float("nan")
    return 100 * (group["clicks_last_week"] > 0).mean()


def rule_precision_recall(
    students: pd.DataFrame,
    daily_clicks: pd.DataFrame,
    weeks=RULE_WEEKS,
    min_days: int = RULE_MIN_DAYS,
) -> pd.DataFrame:
    """Precision, recall and base rate of the idle-days rule, by week
    and target.
    """
    rows = [
        _rule_score_for_week(students, daily_clicks, week, min_days, target)
        for week in weeks
        for target in RULE_TARGETS
    ]
    return pd.DataFrame(rows)


def _rule_score_for_week(
    students: pd.DataFrame,
    daily_clicks: pd.DataFrame,
    week: int,
    min_days: int,
    target: str,
) -> dict:
    snapshot = take_snapshot(students, daily_clicks, week)
    flagged = flag_idle(snapshot, min_days=min_days)
    result = score(flagged, snapshot[target])
    return {
        "week": week,
        "target": target,
        "n_students": len(snapshot),
        "n_flagged": result.n_flagged,
        "precision": result.precision,
        "recall": result.recall,
        "base_rate": result.base_rate,
    }


def plot_leaving_by_week(counts: pd.DataFrame) -> plt.Figure:
    """Bars sit at their real week number, so a week with no data in
    between shows up as empty space rather than being squeezed next to
    its neighbour. The axis is cut off at LEAVING_CHART_MAX_WEEK so a
    handful of far-out weeks do not compress the rest of the chart; a
    note on the chart says how many rows that hides.
    """
    fig, ax = plt.subplots(figsize=style.figure_size(columns=2, aspect=0.4))
    ax.bar(
        counts["week"],
        counts["count"],
        width=0.8,
        color=style.ROLE_STYLE["left_later"]["color"],
    )
    ax.set_xlabel("Course week")
    ax.set_ylabel("Number of students who left")
    ax.set_ylim(bottom=0)
    ax.set_xlim(-0.4, LEAVING_CHART_MAX_WEEK)
    ax.set_xticks(LEAVING_CHART_TICKS)
    ax.set_xticklabels(
        ["Before start" if week == 0 else str(week) for week in LEAVING_CHART_TICKS]
    )

    hidden = counts[counts["week"] > LEAVING_CHART_MAX_WEEK]
    if len(hidden) > 0:
        _note_hidden_weeks(ax, hidden)

    return fig


def _note_hidden_weeks(ax: plt.Axes, hidden: pd.DataFrame) -> None:
    n_hidden = int(hidden["count"].sum())
    record_word = "record" if n_hidden == 1 else "records"
    weeks_text = ", ".join(str(week) for week in sorted(hidden["week"].unique()))
    ax.text(
        0.98,
        0.95,
        f"{n_hidden} {record_word} at week {weeks_text} not shown",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=style.FONT_SIZE_PT - 1,
    )


def plot_weekly_activity(activity: pd.DataFrame) -> plt.Figure:
    fig, ax = plt.subplots(figsize=style.figure_size(columns=1))
    _plot_role(ax, activity["week"], activity["pct_active_left_later"], "left_later")
    _plot_role(ax, activity["week"], activity["pct_active_stayed"], "stayed")
    ax.set_xlabel("Course week")
    ax.set_ylabel("Active in the past 7 days (%)")
    ax.set_ylim(bottom=0)
    ax.set_xlim(1, 20)
    ax.set_xticks([1, 5, 10, 15, 20])
    return fig


def plot_rule_precision_recall(table: pd.DataFrame) -> plt.Figure:
    fig, axes = plt.subplots(1, 2, figsize=style.figure_size(columns=2), sharey=True)
    max_pct = 100 * table[["precision", "recall", "base_rate"]].to_numpy().max()

    for ax, target in zip(axes, RULE_TARGETS, strict=True):
        subset = table[table["target"] == target]
        for role in ("precision", "recall", "base_rate"):
            _plot_role(ax, subset["week"], subset[role] * 100, role)
        ax.set_xlabel("Course week")
        ax.set_xticks(list(RULE_WEEKS))
        ax.set_xlim(right=subset["week"].max() * 1.4)
        _panel_label(ax, RULE_PANEL_LABELS[target])

    # Set once, after both panels are plotted: sharey means both already
    # use this range, but the limit must reflect the larger of the two
    # panels' data, not just whichever panel was plotted first.
    axes[0].set_ylim(0, max_pct * 1.15)
    axes[0].set_ylabel("Percentage (%)")
    return fig


def _panel_label(ax: plt.Axes, text: str) -> None:
    """A panel label, not a plot title: placed above the axes, used to
    tell two side-by-side panels apart, not to describe the figure.
    """
    ax.text(
        0.0,
        1.02,
        text,
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        fontsize=style.FONT_SIZE_PT,
    )


def _plot_role(ax: plt.Axes, x: pd.Series, y: pd.Series, role: str) -> None:
    spec = style.ROLE_STYLE[role]
    ax.plot(
        x,
        y,
        color=spec["color"],
        linestyle=spec["linestyle"],
        marker=spec["marker"],
        markersize=4,
        clip_on=False,
    )
    _label_line_end(ax, x, y, role.replace("_", " "))


def _label_line_end(ax: plt.Axes, x: pd.Series, y: pd.Series, text: str) -> None:
    ax.annotate(
        text,
        xy=(x.iloc[-1], y.iloc[-1]),
        xytext=(6, 0),
        textcoords="offset points",
        va="center",
        fontsize=style.FONT_SIZE_PT - 1,
        annotation_clip=False,
    )


def main() -> None:
    style.apply()

    data_dir = Path("data")
    students = load_students(data_dir)
    daily_clicks = load_daily_clicks(data_dir)

    leaving_counts = leaving_by_week(students)
    activity = weekly_activity(students, daily_clicks, WEEKS)
    rule_table = rule_precision_recall(students, daily_clicks)

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    _save_figure(plot_leaving_by_week(leaving_counts), "leaving_by_week")
    leaving_counts.to_csv(TABLES_DIR / "leaving_by_week.csv", index=False)

    _save_figure(plot_weekly_activity(activity), "weekly_activity")
    activity.to_csv(TABLES_DIR / "weekly_activity.csv", index=False)

    _save_figure(plot_rule_precision_recall(rule_table), "rule_precision_recall")
    rule_table.to_csv(TABLES_DIR / "rule_precision_recall.csv", index=False)


def _save_figure(fig: plt.Figure, name: str) -> None:
    fig.savefig(FIGURES_DIR / f"{name}.png")
    fig.savefig(FIGURES_DIR / f"{name}.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
