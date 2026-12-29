"""Tests for dropout.uncertainty. Tiny made-up arrays, never the real data."""

import numpy as np

from dropout import uncertainty


def _mean(values: np.ndarray) -> float:
    return float(np.mean(values))


def test_bootstrap_interval_point_is_the_metric_on_the_full_data():
    values = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    groups = np.array([1, 2, 3, 4, 5])

    result = uncertainty.bootstrap_interval(_mean, values, groups=groups, n_resamples=200, seed=0)

    assert result.point == _mean(values)
    assert result.lower <= result.point <= result.upper


def test_bootstrap_interval_is_reproducible_with_the_same_seed():
    values = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0])
    groups = np.array([1, 2, 3, 4, 5, 6, 7])

    first = uncertainty.bootstrap_interval(_mean, values, groups=groups, n_resamples=200, seed=0)
    second = uncertainty.bootstrap_interval(_mean, values, groups=groups, n_resamples=200, seed=0)

    assert first == second


def test_bootstrap_resamples_students_and_keeps_all_their_rows_together():
    # Student "A" has two rows (two courses); student "B" has one.
    # Whenever "A" is drawn, both of its rows must appear together.
    groups = np.array(["A", "A", "B"])
    seen = []

    def capture(resampled_groups: np.ndarray) -> float:
        seen.append(resampled_groups.copy())
        return 0.0

    uncertainty.bootstrap_interval(capture, groups, groups=groups, n_resamples=30, seed=1)

    for resample in seen:
        n_a = int((resample == "A").sum())
        assert n_a % 2 == 0  # "A"'s two rows only ever appear as a pair


def test_paired_difference_of_a_score_with_itself_is_exactly_zero():
    scores = np.array([5.0, 3.0, 1.0, 4.0, 2.0])
    # All actual positive, so every resample (even with repeats) still
    # has at least one actual positive and recall is always defined.
    actual = np.array([True, True, True, True, True])
    groups = np.array([1, 2, 3, 4, 5])

    def recall_at_half(score_values, actual_values):
        from dropout.evaluate import budget_score

        return budget_score(score_values, actual_values, share=0.5).recall

    result = uncertainty.paired_difference_interval(
        recall_at_half, scores, scores, actual, groups=groups, n_resamples=50, seed=0
    )

    assert result.point == 0.0
    assert result.lower == 0.0
    assert result.upper == 0.0
