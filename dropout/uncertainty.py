"""Bootstrap uncertainty for a metric, resampling students.

Pure functions only: no file reading, printing, or plotting.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

N_RESAMPLES = 1000
RANDOM_SEED = 0
LOWER_PERCENTILE = 2.5
UPPER_PERCENTILE = 97.5

Metric = Callable[..., float]


@dataclass
class Interval:
    point: float
    lower: float
    upper: float


def bootstrap_interval(
    metric: Metric,
    *arrays: np.ndarray,
    groups: np.ndarray,
    n_resamples: int = N_RESAMPLES,
    seed: int = RANDOM_SEED,
) -> Interval:
    """95% bootstrap interval for metric(*arrays), resampling
    `groups` (students) with replacement. Every row of a drawn
    student is kept together, so a student with more than one row
    (e.g. two courses) is never split across the resample.
    """
    arrays = [np.asarray(array) for array in arrays]
    point = metric(*arrays)

    rng = np.random.default_rng(seed)
    layout = _GroupLayout(groups)
    resampled_values = np.empty(n_resamples)
    for i in range(n_resamples):
        row_index = layout.resample_row_index(rng)
        resampled_values[i] = metric(*(array[row_index] for array in arrays))

    lower, upper = np.percentile(resampled_values, [LOWER_PERCENTILE, UPPER_PERCENTILE])
    return Interval(point=point, lower=float(lower), upper=float(upper))


def paired_difference_interval(
    metric: Metric,
    scores_a: np.ndarray,
    scores_b: np.ndarray,
    actual: np.ndarray,
    groups: np.ndarray,
    n_resamples: int = N_RESAMPLES,
    seed: int = RANDOM_SEED,
) -> Interval:
    """95% bootstrap interval for metric(scores_a, actual) minus
    metric(scores_b, actual), resampling students (not rows) once per
    draw and using that same resample for both scores.
    """
    scores_a = np.asarray(scores_a)
    scores_b = np.asarray(scores_b)
    actual = np.asarray(actual)
    point = metric(scores_a, actual) - metric(scores_b, actual)

    rng = np.random.default_rng(seed)
    layout = _GroupLayout(groups)
    diffs = np.empty(n_resamples)
    for i in range(n_resamples):
        row_index = layout.resample_row_index(rng)
        diffs[i] = metric(scores_a[row_index], actual[row_index]) - metric(
            scores_b[row_index], actual[row_index]
        )

    lower, upper = np.percentile(diffs, [LOWER_PERCENTILE, UPPER_PERCENTILE])
    return Interval(point=point, lower=float(lower), upper=float(upper))


class _GroupLayout:
    """Row indices sorted by group, so a bootstrap resample can grab
    every row of a drawn group in one vectorized pass, without a
    Python-level loop over groups on every draw.
    """

    def __init__(self, groups: np.ndarray) -> None:
        groups = np.asarray(groups)
        unique_groups, inverse = np.unique(groups, return_inverse=True)
        self._order = np.argsort(inverse, kind="stable")
        self._boundaries = np.searchsorted(inverse[self._order], np.arange(len(unique_groups) + 1))
        self._n_groups = len(unique_groups)

    def resample_row_index(self, rng: np.random.Generator) -> np.ndarray:
        drawn = rng.integers(0, self._n_groups, size=self._n_groups)
        starts = self._boundaries[drawn]
        sizes = self._boundaries[drawn + 1] - starts
        total = int(sizes.sum())

        block_start_in_output = np.cumsum(sizes) - sizes
        within_block_offset = np.arange(total) - np.repeat(block_start_in_output, sizes)
        row_order_index = np.repeat(starts, sizes) + within_block_offset

        return self._order[row_order_index]
