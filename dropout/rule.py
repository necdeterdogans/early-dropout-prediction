"""A simple rule to flag students who might need help.

Pure function only: no file reading, printing, or plotting.
"""

from __future__ import annotations

import pandas as pd

DEFAULT_MIN_IDLE_DAYS = 14


def flag_idle(snapshot: pd.DataFrame, min_days: int = DEFAULT_MIN_IDLE_DAYS) -> pd.Series:
    """True for students idle for at least min_days."""
    return snapshot["days_idle"] >= min_days
