"""Build and fit the candidate models.

One job: given settings and training data, return a fitted model.
No evaluation, no file reading, no printing, or plotting here.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

RANDOM_SEED = 0
CLICK_COUNT_COLUMNS = ["clicks_before_start", "clicks", "active_days", "clicks_last_week"]

# PROTOCOL §4: fixed before any model was fit or compared.
LOGISTIC_C_GRID = (0.01, 0.1, 1.0, 10.0)
GRADIENT_BOOSTING_LEARNING_RATE_GRID = (0.03, 0.1)
GRADIENT_BOOSTING_MAX_LEAF_NODES_GRID = (5, 15, 31)
GRADIENT_BOOSTING_MAX_ITER_GRID = (100, 300)


@dataclass(frozen=True)
class LogisticRegressionSettings:
    C: float


@dataclass(frozen=True)
class GradientBoostingSettings:
    learning_rate: float
    max_leaf_nodes: int
    max_iter: int


def fit_logistic_regression(
    X: pd.DataFrame, y: pd.Series, settings: LogisticRegressionSettings
) -> Pipeline:
    """log1p on click counts, then standardise every feature, then a
    linear model. No class weights or resampling: predicted
    probabilities stay meaningful.
    """
    preprocess = ColumnTransformer(
        [("log1p_clicks", FunctionTransformer(np.log1p), CLICK_COUNT_COLUMNS)],
        remainder="passthrough",
    )
    pipeline = Pipeline(
        [
            ("preprocess", preprocess),
            ("scale", StandardScaler()),
            ("model", LogisticRegression(C=settings.C, random_state=RANDOM_SEED)),
        ]
    )
    pipeline.fit(X, y)
    return pipeline


def fit_gradient_boosting(
    X: pd.DataFrame, y: pd.Series, settings: GradientBoostingSettings
) -> HistGradientBoostingClassifier:
    """HistGradientBoostingClassifier. No early stopping, no class
    weights or resampling.
    """
    model = HistGradientBoostingClassifier(
        learning_rate=settings.learning_rate,
        max_leaf_nodes=settings.max_leaf_nodes,
        max_iter=settings.max_iter,
        early_stopping=False,
        random_state=RANDOM_SEED,
    )
    model.fit(X, y)
    return model
