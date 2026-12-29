"""Tests for dropout.models. Tiny made-up data, never the real data."""

import numpy as np
import pandas as pd

from dropout import models

FEATURE_COLUMNS = ["clicks_before_start", "clicks", "active_days", "clicks_last_week", "days_idle"]


def _tiny_data(n=40, seed=0):
    rng = np.random.default_rng(seed)
    X = pd.DataFrame(
        {
            "clicks_before_start": rng.integers(0, 50, n),
            "clicks": rng.integers(0, 200, n),
            "active_days": rng.integers(0, 14, n),
            "clicks_last_week": rng.integers(0, 50, n),
            "days_idle": rng.integers(0, 14, n),
        }
    )
    y = pd.Series(rng.integers(0, 2, n).astype(bool))
    return X, y


def test_fit_logistic_regression_predicts_valid_probabilities():
    X, y = _tiny_data()
    settings = models.LogisticRegressionSettings(C=1.0)

    pipeline = models.fit_logistic_regression(X, y, settings)
    proba = pipeline.predict_proba(X)

    assert proba.shape == (len(X), 2)
    assert np.allclose(proba.sum(axis=1), 1.0)
    assert ((proba >= 0) & (proba <= 1)).all()


def test_fit_gradient_boosting_predicts_valid_probabilities():
    X, y = _tiny_data()
    settings = models.GradientBoostingSettings(learning_rate=0.1, max_leaf_nodes=5, max_iter=10)

    model = models.fit_gradient_boosting(X, y, settings)
    proba = model.predict_proba(X)

    assert proba.shape == (len(X), 2)
    assert np.allclose(proba.sum(axis=1), 1.0)
