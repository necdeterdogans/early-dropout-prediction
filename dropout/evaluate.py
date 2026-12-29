"""Score how well a set of flags, or a top-share budget, matches an
actual outcome.

Pure function only: no file reading, printing, or plotting.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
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


def budget_score(scores: np.ndarray, actual: np.ndarray, share: float) -> Score:
    """Precision and recall when contacting the top `share` of students
    by `scores`. The budget is `ceil(share * n_total)` students.

    Ties at the budget boundary are not broken arbitrarily: the tied
    block contributes its expected share of true positives,
    `(slots left in the block / block size) * (positives in the
    block)` (PROTOCOL §6), a fixed, reproducible quantity.
    """
    scores = np.asarray(scores, dtype=float)
    actual = np.asarray(actual, dtype=bool)
    n_total = len(scores)
    n_actual_positive = int(actual.sum())
    budget = math.ceil(share * n_total)

    true_positives = _expected_true_positives(scores, actual, budget)

    precision = true_positives / budget if budget > 0 else float("nan")
    recall = true_positives / n_actual_positive if n_actual_positive > 0 else float("nan")
    base_rate = n_actual_positive / n_total if n_total > 0 else float("nan")

    return Score(n_flagged=budget, precision=precision, recall=recall, base_rate=base_rate)


def _expected_true_positives(scores: np.ndarray, actual: np.ndarray, budget: int) -> float:
    if budget <= 0:
        return 0.0

    order = np.argsort(-scores, kind="stable")
    sorted_scores = scores[order]
    sorted_actual = actual[order]

    boundary_score = sorted_scores[budget - 1]
    above_mask = sorted_scores > boundary_score
    tie_mask = sorted_scores == boundary_score

    n_above = int(above_mask.sum())
    positives_above = int(sorted_actual[above_mask].sum())

    tie_size = int(tie_mask.sum())
    positives_in_tie = int(sorted_actual[tie_mask].sum())
    slots_in_tie = budget - n_above
    expected_from_tie = (slots_in_tie / tie_size) * positives_in_tie if tie_size > 0 else 0.0

    return positives_above + expected_from_tie
