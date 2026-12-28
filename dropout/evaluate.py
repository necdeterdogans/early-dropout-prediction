"""Score how well a set of flags matches an actual outcome.

Pure function only: no file reading, printing, or plotting.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class Score:
    n_flagged: int
    precision: float
    recall: float
    base_rate: float


def score(flagged: pd.Series, actual: pd.Series) -> Score:
    """Compare flags against the actual outcome.

    precision and recall are NaN when they cannot be computed (nobody
    flagged, or nobody actually positive).
    """
    flagged = flagged.astype(bool)
    actual = actual.astype(bool)

    n_flagged = int(flagged.sum())
    n_actual_positive = int(actual.sum())
    n_total = len(actual)
    true_positives = int((flagged & actual).sum())

    precision = true_positives / n_flagged if n_flagged > 0 else float("nan")
    recall = true_positives / n_actual_positive if n_actual_positive > 0 else float("nan")
    base_rate = n_actual_positive / n_total if n_total > 0 else float("nan")

    return Score(
        n_flagged=n_flagged, precision=precision, recall=recall, base_rate=base_rate
    )
