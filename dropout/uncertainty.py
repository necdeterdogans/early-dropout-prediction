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
    n_resamples: int = N_RESAMPLES,
    seed: int = RANDOM_SEED,
) -> Interval:
    """95% bootstrap interval for metric(*arrays), resampling students
    (rows) with replacement.
    """
    arrays = [np.asarray(array) for array in arrays]
    n = len(arrays[0])
    point = metric(*arrays)

    rng = np.random.default_rng(seed)
    resampled_values = np.empty(n_resamples)
    for i in range(n_resamples):
        index = rng.integers(0, n, size=n)
        resampled_values[i] = metric(*(array[index] for array in arrays))

    lower, upper = np.percentile(resampled_values, [LOWER_PERCENTILE, UPPER_PERCENTILE])
    return Interval(point=point, lower=float(lower), upper=float(upper))


def paired_difference_interval(
    metric: Metric,
    scores_a: np.ndarray,
    scores_b: np.ndarray,
    actual: np.ndarray,
    n_resamples: int = N_RESAMPLES,
    seed: int = RANDOM_SEED,
) -> Interval:
    """95% bootstrap interval for metric(scores_a, actual) minus
    metric(scores_b, actual), resampling students once per draw and
    using that same resample for both scores.
    """
    scores_a = np.asarray(scores_a)
    scores_b = np.asarray(scores_b)
    actual = np.asarray(actual)
    n = len(actual)
    point = metric(scores_a, actual) - metric(scores_b, actual)

    rng = np.random.default_rng(seed)
    diffs = np.empty(n_resamples)
    for i in range(n_resamples):
        index = rng.integers(0, n, size=n)
        diffs[i] = metric(scores_a[index], actual[index]) - metric(scores_b[index], actual[index])

    lower, upper = np.percentile(diffs, [LOWER_PERCENTILE, UPPER_PERCENTILE])
    return Interval(point=point, lower=float(lower), upper=float(upper))
