"""A simple rule to flag students who might need help.

Pure function only: no file reading, printing, or plotting.
"""

from __future__ import annotations

import pandas as pd

DEFAULT_MIN_IDLE_DAYS = 14


def flag_idle(snapshot: pd.DataFrame, min_days: int = DEFAULT_MIN_IDLE_DAYS) -> pd.Series:
    """True for students idle for at least min_days."""
    return snapshot["days_idle"] >= min_days


def missed_work_score(snapshot: pd.DataFrame) -> pd.Series:
    """A second, simple rule that also uses assessment data: rank by
    n_due_not_submitted (descending), ties broken by days_idle
    (descending).

    Encoded as one number so the usual descending-sort tie logic
    (PROTOCOL §6) still applies: n_due_not_submitted dominates because
    it is multiplied by more than the largest days_idle in the
    snapshot, so no amount of days_idle can outweigh one more missed
    assessment.
    """
    multiplier = snapshot["days_idle"].max() + 1
    return snapshot["n_due_not_submitted"] * multiplier + snapshot["days_idle"]
