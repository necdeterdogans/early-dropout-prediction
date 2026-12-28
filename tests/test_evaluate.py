"""Tests for dropout.evaluate. Numbers are worked out by hand below."""

import math

import pandas as pd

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
