"""Tests for dropout.compare's pure functions. Tiny made-up data only."""

import numpy as np
import pandas as pd
import pytest

from dropout import compare
from dropout.evaluate import budget_score


def test_choose_within_tolerance_prefers_logistic_when_close():
    # Gradient boosting scores marginally higher, but within 0.002:
    # logistic regression must still be chosen (simpler, first).
    results = pd.DataFrame(
        [
            {"model_type": "logistic_regression", "pr_auc": 0.500, "C": 1.0, "learning_rate": np.nan, "max_leaf_nodes": np.nan, "max_iter": np.nan},
            {"model_type": "logistic_regression", "pr_auc": 0.490, "C": 10.0, "learning_rate": np.nan, "max_leaf_nodes": np.nan, "max_iter": np.nan},
            {"model_type": "gradient_boosting", "pr_auc": 0.501, "C": np.nan, "learning_rate": 0.1, "max_leaf_nodes": 31, "max_iter": 300},
        ]
    )

    chosen = compare._choose_within_tolerance(results)

    assert chosen["model_type"] == "logistic_regression"
    assert chosen["C"] == 1.0  # the better-scoring logistic setting, not just any


def test_choose_within_tolerance_picks_gradient_boosting_when_clearly_better():
    results = pd.DataFrame(
        [
            {"model_type": "logistic_regression", "pr_auc": 0.40, "C": 1.0, "learning_rate": np.nan, "max_leaf_nodes": np.nan, "max_iter": np.nan},
            {"model_type": "gradient_boosting", "pr_auc": 0.60, "C": np.nan, "learning_rate": 0.1, "max_leaf_nodes": 31, "max_iter": 300},
        ]
    )

    chosen = compare._choose_within_tolerance(results)

    assert chosen["model_type"] == "gradient_boosting"


def test_choose_within_tolerance_prefers_smaller_c_when_logistic_configs_tie():
    results = pd.DataFrame(
        [
            {"model_type": "logistic_regression", "pr_auc": 0.500, "C": 10.0, "learning_rate": np.nan, "max_leaf_nodes": np.nan, "max_iter": np.nan},
            {"model_type": "logistic_regression", "pr_auc": 0.5005, "C": 0.01, "learning_rate": np.nan, "max_leaf_nodes": np.nan, "max_iter": np.nan},
        ]
    )

    chosen = compare._choose_within_tolerance(results)

    assert chosen["C"] == 0.01


def test_random_reference_score_gives_the_exact_expected_recall():
    # A constant score ties every row, so budget_score treats the
    # whole population as one tie block: recall must come out to
    # exactly the contact share, not an estimate from one draw.
    scores = compare.random_reference_score(10)
    actual = np.array([True, False, True, True, False, False, False, False, False, False])

    result = budget_score(scores, actual, share=0.3)

    assert result.recall == pytest.approx(0.3)
    assert result.precision == pytest.approx(0.3)  # equals the base rate here


def test_discrimination_table_only_covers_model_candidates():
    scores = {
        "rule": np.array([1.0, 2.0, 3.0]),
        "random": np.array([0.1, 0.5, 0.9]),
        "logistic_regression": np.array([0.2, 0.6, 0.8]),
        "gradient_boosting": np.array([0.3, 0.4, 0.7]),
    }
    actual = np.array([False, True, True])

    table = compare.discrimination_table(scores, actual)

    assert set(table["candidate"]) == {"logistic_regression", "gradient_boosting"}


def test_calibration_table_bins_cover_every_row():
    rng = np.random.default_rng(0)
    probabilities = rng.random(50)
    actual = rng.integers(0, 2, 50).astype(bool)

    table = compare.calibration_table(probabilities, actual, n_bins=5)

    assert table["n"].sum() == 50
