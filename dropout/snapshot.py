"""Describe what was known about each student at the end of a course week.

Pure functions only: no file reading, printing, or plotting.
"""

from __future__ import annotations

import pandas as pd

from dropout.data import KEY_COLUMNS

DAYS_PER_WEEK = 7
LAST_WEEK_DAYS = 7
WITHIN_WEEKS = 4
FEATURE_COLUMNS = ["clicks_before_start", "clicks", "active_days", "clicks_last_week"]
TARGET_COLUMNS = ["left", "left_within_4_weeks"]


def take_snapshot(
    students: pd.DataFrame, daily_clicks: pd.DataFrame, week: int
) -> pd.DataFrame:
    """One row per student and course, using only what was visible by the
    end of week `week` (day `week * 7 - 1` and earlier).

    Two target columns are added, "left" and "left_within_4_weeks".
    Both are answers, not features: never use them to predict each
    other or themselves.
    """
    cutoff = week * DAYS_PER_WEEK
    within_cutoff = cutoff + WITHIN_WEEKS * DAYS_PER_WEEK
    included = _select_included(students, cutoff)

    snapshot = included.copy()
    snapshot["left"] = snapshot["date_unregistration"].notna()
    snapshot["left_within_4_weeks"] = snapshot["date_unregistration"].notna() & (
        snapshot["date_unregistration"] < within_cutoff
    )
    snapshot = snapshot.drop(columns=["final_result", "date_unregistration"])

    features = _click_features(daily_clicks, cutoff)
    snapshot = snapshot.merge(features, on=KEY_COLUMNS, how="left")
    snapshot[FEATURE_COLUMNS] = snapshot[FEATURE_COLUMNS].fillna(0).astype("int64")
    snapshot["days_idle"] = snapshot["days_idle"].fillna(cutoff).astype("int64")

    return snapshot.reset_index(drop=True)


def exclusion_reasons(students: pd.DataFrame, cutoff: int) -> dict[str, pd.Series]:
    """Three mutually exclusive boolean masks, checked in this priority
    order, explaining why a student-course row is excluded from a
    week's snapshot: not registered yet, unknown leaving date, already
    gone. Any row not matched by one of these is included.
    """
    registered_before_cutoff = students["date_registration"].isna() | (
        students["date_registration"] < cutoff
    )
    still_present = students["date_unregistration"].isna() | (
        students["date_unregistration"] >= cutoff
    )
    unknown_leaving_date = (students["final_result"] == "Withdrawn") & students[
        "date_unregistration"
    ].isna()

    not_registered_yet = ~registered_before_cutoff
    unknown_date_reason = registered_before_cutoff & unknown_leaving_date
    already_gone = registered_before_cutoff & ~unknown_leaving_date & ~still_present

    return {
        "not_registered_yet": not_registered_yet,
        "unknown_leaving_date": unknown_date_reason,
        "already_gone": already_gone,
    }


def _select_included(students: pd.DataFrame, cutoff: int) -> pd.DataFrame:
    """Students registered before the cutoff, not yet gone, and whose
    leaving date (if any) is known.
    """
    reasons = exclusion_reasons(students, cutoff)
    excluded = reasons["not_registered_yet"] | reasons["unknown_leaving_date"] | reasons["already_gone"]
    return students[~excluded]


def _click_features(daily_clicks: pd.DataFrame, cutoff: int) -> pd.DataFrame:
    """One row per student and course with the click-based features.

    Only days before the cutoff are used, so nothing from the future
    leaks in.
    """
    visible = daily_clicks[daily_clicks["date"] < cutoff]
    since_start = visible[visible["date"] >= 0]

    clicks_before_start = _sum_by_key(
        visible[visible["date"] < 0], "sum_click", "clicks_before_start"
    )
    clicks = _sum_by_key(since_start, "sum_click", "clicks")
    active_days = (
        since_start.groupby(KEY_COLUMNS, observed=True)["date"]
        .nunique()
        .rename("active_days")
    )
    last_active_day = (
        since_start.groupby(KEY_COLUMNS, observed=True)["date"]
        .max()
        .rename("last_active_day")
    )

    last_week_start = cutoff - LAST_WEEK_DAYS
    last_week = visible[visible["date"] >= last_week_start]
    clicks_last_week = _sum_by_key(last_week, "sum_click", "clicks_last_week")

    features = pd.concat(
        [clicks_before_start, clicks, active_days, clicks_last_week, last_active_day],
        axis=1,
    ).reset_index()
    features["days_idle"] = (cutoff - 1) - features["last_active_day"]
    return features.drop(columns=["last_active_day"])


def _sum_by_key(rows: pd.DataFrame, value_column: str, result_name: str) -> pd.Series:
    return rows.groupby(KEY_COLUMNS, observed=True)[value_column].sum().rename(
        result_name
    )
