"""Assessment-based features: submissions, missed deadlines, banked work.

Pure functions only: no file reading, printing, or plotting.
"""

from __future__ import annotations

import pandas as pd

from dropout.data import KEY_COLUMNS

ASSESSMENT_FEATURE_COLUMNS = ["n_submitted", "n_due_not_submitted", "n_banked"]


def assessment_features(assessments: pd.DataFrame, cutoff: int) -> pd.DataFrame:
    """One row per student and course: submissions, due-but-missing
    assessments, and banked credits, all as known by the cutoff.

    Banked work (is_banked) is a credit carried over from an earlier
    attempt, not a submission made during this presentation, so it is
    counted separately and never as submitted or missing.
    """
    not_banked = assessments[assessments["is_banked"] == 0]
    banked = assessments[assessments["is_banked"] == 1]

    submitted_before_cutoff = not_banked["date_submitted"] < cutoff
    due_before_cutoff = not_banked["date"].notna() & (not_banked["date"] < cutoff)
    due_not_submitted = due_before_cutoff & ~submitted_before_cutoff

    n_submitted = _count(not_banked[submitted_before_cutoff], "n_submitted")
    n_due_not_submitted = _count(not_banked[due_not_submitted], "n_due_not_submitted")
    n_banked = _count(banked, "n_banked")

    features = pd.concat([n_submitted, n_due_not_submitted, n_banked], axis=1)
    return features.fillna(0).astype("int64").reset_index()


def _count(rows: pd.DataFrame, name: str) -> pd.Series:
    return rows.groupby(KEY_COLUMNS, observed=True).size().rename(name)
