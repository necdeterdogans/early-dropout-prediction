"""The model input table for one week: snapshot, assessment features,
and within-course percentiles.

Computing only: no file reading, printing, or plotting.
"""

from __future__ import annotations

import pandas as pd

from dropout.assessments import ASSESSMENT_FEATURE_COLUMNS, assessment_features
from dropout.data import KEY_COLUMNS
from dropout.snapshot import DAYS_PER_WEEK, take_snapshot

PERCENTILE_SOURCE_COLUMNS = [
    "clicks_before_start",
    "clicks",
    "active_days",
    "clicks_last_week",
    "days_idle",
]
PERCENTILE_COLUMNS = [f"{column}_percentile" for column in PERCENTILE_SOURCE_COLUMNS]

MODEL_INPUT_COLUMNS = [
    *PERCENTILE_SOURCE_COLUMNS,
    *ASSESSMENT_FEATURE_COLUMNS,
    *PERCENTILE_COLUMNS,
]


def build_features(
    students: pd.DataFrame,
    daily_clicks: pd.DataFrame,
    submissions: pd.DataFrame,
    schedule: pd.DataFrame,
    week: int,
) -> pd.DataFrame:
    """One row per student and course: the week's snapshot, assessment
    features, and percentiles within the same module and presentation.

    Percentiles are computed over every row of this table, before any
    later removal of students repeated across presentations, so that
    removal never changes what a student's percentile would have been.
    """
    cutoff = week * DAYS_PER_WEEK
    snapshot = take_snapshot(students, daily_clicks, week)

    features = assessment_features(submissions, schedule, snapshot[KEY_COLUMNS], cutoff)
    snapshot = snapshot.merge(features, on=KEY_COLUMNS, how="left")
    snapshot[ASSESSMENT_FEATURE_COLUMNS] = (
        snapshot[ASSESSMENT_FEATURE_COLUMNS].fillna(0).astype("int64")
    )

    return _add_percentiles(snapshot)


def _add_percentiles(snapshot: pd.DataFrame) -> pd.DataFrame:
    """Percentile rank of each source column within its own module and
    presentation. Ties share the average rank.
    """
    percentiles = (
        snapshot.groupby(["code_module", "code_presentation"], observed=True)[
            PERCENTILE_SOURCE_COLUMNS
        ]
        .rank(pct=True, method="average")
        .add_suffix("_percentile")
    )
    return pd.concat([snapshot, percentiles], axis=1)
