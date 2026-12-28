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

from dropout.data import load_daily_clicks, load_students
from dropout.snapshot import take_snapshot

DAYS_PER_WEEK = 7
BEFORE_START_WEEK = 0
WEEKS = range(1, 21)
REPORTS_DIR = Path("reports")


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


LEAVING_CHART_MAX_WEEK = 40


def plot_leaving_by_week(counts: pd.DataFrame) -> plt.Figure:
    """Bars sit at their real week number, so a week with no data in
    between shows up as empty space rather than being squeezed next to
    its neighbour. The axis is cut off at LEAVING_CHART_MAX_WEEK so a
    handful of far-out weeks do not compress the rest of the chart; a
    note on the chart says how many rows that hides.
    """
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar(counts["week"], counts["count"], width=0.8)
    ax.set_title("When students left (only students with a known leaving date)")
    ax.set_xlabel("Course week (0 = before the course started)")
    ax.set_ylabel("Number of students who left")
    ax.set_ylim(bottom=0)
    ax.set_xlim(right=LEAVING_CHART_MAX_WEEK)

    hidden = counts[counts["week"] > LEAVING_CHART_MAX_WEEK]
    if len(hidden) > 0:
        _note_hidden_weeks(ax, hidden)

    fig.tight_layout()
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
        fontsize=9,
    )


def plot_weekly_activity(activity: pd.DataFrame) -> plt.Figure:
    fig, ax = plt.subplots()
    ax.plot(activity["week"], activity["pct_active_left_later"], marker="o")
    ax.plot(activity["week"], activity["pct_active_stayed"], marker="o")
    ax.set_title("Share of students active in their last visible week")
    ax.set_xlabel("Course week")
    ax.set_ylabel("Students active in the last 7 visible days (%)")
    ax.set_ylim(bottom=0)
    ax.set_xlim(right=activity["week"].max() * 1.15)
    _label_line_end(ax, activity["week"], activity["pct_active_left_later"], "left later")
    _label_line_end(ax, activity["week"], activity["pct_active_stayed"], "stayed")
    fig.tight_layout()
    return fig


def _label_line_end(ax: plt.Axes, x: pd.Series, y: pd.Series, text: str) -> None:
    ax.annotate(
        text,
        xy=(x.iloc[-1], y.iloc[-1]),
        xytext=(6, 0),
        textcoords="offset points",
        va="center",
    )


def main() -> None:
    data_dir = Path("data")
    students = load_students(data_dir)
    daily_clicks = load_daily_clicks(data_dir)

    leaving_counts = leaving_by_week(students)
    activity = weekly_activity(students, daily_clicks, WEEKS)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    leaving_fig = plot_leaving_by_week(leaving_counts)
    leaving_fig.savefig(REPORTS_DIR / "leaving_by_week.png")
    plt.close(leaving_fig)

    activity_fig = plot_weekly_activity(activity)
    activity_fig.savefig(REPORTS_DIR / "weekly_activity.png")
    plt.close(activity_fig)


if __name__ == "__main__":
    main()
