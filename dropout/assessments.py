"""Assessment-based features: submissions, missed deadlines, banked work.

Pure functions only: no file reading, printing, or plotting.
"""

from __future__ import annotations

import pandas as pd

from dropout.data import KEY_COLUMNS

ASSESSMENT_FEATURE_COLUMNS = ["n_submitted", "n_due_not_submitted", "n_banked"]
MODULE_COLUMNS = ["code_module", "code_presentation"]
ASSESSMENT_KEY_COLUMNS = [*MODULE_COLUMNS, "id_assessment"]


def assessment_features(
    submissions: pd.DataFrame,
    schedule: pd.DataFrame,
    students: pd.DataFrame,
    cutoff: int,
) -> pd.DataFrame:
    """One row per student and course: submissions, due-but-missing
    assessments, and banked credits, all as known by the cutoff.

    `students` is the exact population to compute this for (a week's
    snapshot, at least its key columns). A student who never submits
    anything has no row at all in `submissions`, so without this
    population a missing assessment could never be told apart from an
    assessment that was never due — `students` is what makes a never-
    submitted, due assessment count as missing instead of reading as 0.

    Banked work (is_banked) is a credit carried over from an earlier
    attempt, not a submission made during this presentation, so it is
    counted separately and never as submitted or missing. Like a
    submission, it only counts once its own date_submitted is before
    the cutoff.
    """
    not_banked = submissions[submissions["is_banked"] == 0]
    banked = submissions[submissions["is_banked"] == 1]

    submitted_before_cutoff = not_banked[not_banked["date_submitted"] < cutoff]
    banked_before_cutoff = banked[banked["date_submitted"] < cutoff]
    n_submitted = _count(submitted_before_cutoff, "n_submitted")
    n_banked = _count(banked_before_cutoff, "n_banked")

    n_due_not_submitted = _missing_before_cutoff(
        schedule, students, submitted_before_cutoff, banked_before_cutoff, cutoff
    )

    features = pd.concat([n_submitted, n_due_not_submitted, n_banked], axis=1)
    return features.fillna(0).astype("int64").reset_index()


def _missing_before_cutoff(
    schedule: pd.DataFrame,
    students: pd.DataFrame,
    submitted_before_cutoff: pd.DataFrame,
    banked_before_cutoff: pd.DataFrame,
    cutoff: int,
) -> pd.Series:
    """Every (student, assessment) pair due before the cutoff that is
    not covered by an on-time submission or an on-time banked credit.
    """
    due = schedule[schedule["date"].notna() & (schedule["date"] < cutoff)]
    due = due[ASSESSMENT_KEY_COLUMNS].drop_duplicates()
    required = students[KEY_COLUMNS].merge(due, on=MODULE_COLUMNS)

    covered = pd.concat(
        [
            submitted_before_cutoff[[*KEY_COLUMNS, "id_assessment"]],
            banked_before_cutoff[[*KEY_COLUMNS, "id_assessment"]],
        ]
    ).drop_duplicates()

    missing = required.merge(
        covered, on=[*KEY_COLUMNS, "id_assessment"], how="left", indicator=True
    )
    missing = missing[missing["_merge"] == "left_only"]

    return missing.groupby(KEY_COLUMNS, observed=True).size().rename("n_due_not_submitted")


def _count(rows: pd.DataFrame, name: str) -> pd.Series:
    return rows.groupby(KEY_COLUMNS, observed=True).size().rename(name)
