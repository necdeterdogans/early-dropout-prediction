"""Tests for dropout.evaluate. Numbers are worked out by hand below."""

import math

import numpy as np
import pandas as pd
import pytest

from dropout import evaluate


def test_score_matches_hand_computed_example():
    # 10 students. Flagged: positions 0, 1, 4. Actual positive: 0, 3, 4.
    # True positives (flagged AND actual): positions 0 and 4 -> 2.
    flagged = pd.Series(
        [True, True, False, False, True, False, False, False, False, False]
    )
    actual = pd.Series(
        [True, False, False, True, True, False, False, False, False, False]
    )

    result = evaluate.score(flagged, actual)

    assert result.n_flagged == 3
    assert result.precision == 2 / 3  # 2 true positives / 3 flagged
    assert result.recall == 2 / 3  # 2 true positives / 3 actual positives
    assert result.base_rate == 0.3  # 3 actual positives / 10 students


def test_score_precision_is_nan_when_nobody_is_flagged():
    flagged = pd.Series([False, False, False])
    actual = pd.Series([True, False, True])

    result = evaluate.score(flagged, actual)

    assert result.n_flagged == 0
    assert math.isnan(result.precision)
    assert result.recall == 0.0  # 0 true positives / 2 actual positives
    assert result.base_rate == 2 / 3


def test_score_recall_is_nan_when_nobody_is_actually_positive():
    flagged = pd.Series([True, False, True])
    actual = pd.Series([False, False, False])

    result = evaluate.score(flagged, actual)

    assert result.n_flagged == 2
    assert math.isnan(result.precision) is False
    assert result.precision == 0.0
    assert math.isnan(result.recall)
    assert result.base_rate == 0.0


def test_budget_score_with_no_ties():
    # Top 2 of 5 (share 0.4): scores 5 (actual True) and 4 (actual
    # False). 1 true positive of 2 flagged; 2 actual positives total.
    scores = np.array([5, 4, 3, 2, 1])
    actual = np.array([True, False, True, False, False])

    result = evaluate.budget_score(scores, actual, share=0.4)

    assert result.n_flagged == 2
    assert result.precision == pytest.approx(0.5)
    assert result.recall == pytest.approx(0.5)


def test_budget_score_with_a_tie_at_the_cutoff():
    # Budget is 3 of 5 (share 0.6). Score 5 is fully selected (1 true
    # positive). Score 4 ties across 3 students (1 of them actual
    # True), of whom only 2 more slots remain: expected true positives
    # from the tie = (2/3) * 1.
    scores = np.array([5, 4, 4, 4, 1])
    actual = np.array([True, True, False, False, False])

    result = evaluate.budget_score(scores, actual, share=0.6)

    expected_true_positives = 1 + (2 / 3) * 1
    assert result.n_flagged == 3
    assert result.precision == pytest.approx(expected_true_positives / 3)
    assert result.recall == pytest.approx(expected_true_positives / 2)


def test_budget_score_when_everyone_is_tied_recall_equals_the_budget_share():
    scores = np.array([2, 2, 2, 2])
    actual = np.array([True, False, True, False])
    share = 0.5

    result = evaluate.budget_score(scores, actual, share=share)

    assert result.n_flagged == 2
    assert result.recall == pytest.approx(share)
