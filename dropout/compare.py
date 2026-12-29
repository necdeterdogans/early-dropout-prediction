"""Compare the 14-day rule against candidate models.

These results use 2014B (the model-choice set) only. They are
optimistic because the model was chosen on this same data; the final
answer comes only from a single, later look at 2014J.

Computing is pure (fitting a model given data in, returning scores,
is still "computing" here — no file is read or written). Drawing and
all file I/O happen only in main().
"""

from __future__ import annotations

import itertools
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

from dropout import style
from dropout.assessments import ASSESSMENT_FEATURE_COLUMNS
from dropout.data import (
    KEY_COLUMNS,
    load_assessment_schedule,
    load_assessments,
    load_daily_clicks,
    load_students,
)
from dropout.evaluate import budget_score
from dropout.features import MODEL_INPUT_COLUMNS, build_features
from dropout.models import (
    GRADIENT_BOOSTING_LEARNING_RATE_GRID,
    GRADIENT_BOOSTING_MAX_ITER_GRID,
    GRADIENT_BOOSTING_MAX_LEAF_NODES_GRID,
    LOGISTIC_C_GRID,
    RANDOM_SEED,
    GradientBoostingSettings,
    LogisticRegressionSettings,
    fit_gradient_boosting,
    fit_logistic_regression,
)
from dropout.rule import missed_work_score
from dropout.splits import split_students, train_and_validation
from dropout.uncertainty import bootstrap_interval, paired_difference_interval

MAIN_TARGET = "left_within_4_weeks"
SECONDARY_TARGET = "left"
MAIN_BUDGET = 0.10
BUDGETS = (0.05, 0.10, 0.20)
CHOICE_WEEK = 4
WEEKS = (2, 4, 8, 12)
CHOICE_TOLERANCE = 0.002
TYPE_PRIORITY = {"logistic_regression": 0, "gradient_boosting": 1}
FEATURES_WITHOUT_ASSESSMENTS = [
    column for column in MODEL_INPUT_COLUMNS if column not in ASSESSMENT_FEATURE_COLUMNS
]

# (candidate key in a scores/table dict, style role, figure label), in
# the order the recall figures draw and label them. "chosen_model" is
# a stand-in key used only after the actual winning family's rows are
# relabelled (see main()); it is never a key in the raw `scores` dict.
CANDIDATE_ROLES_AND_LABELS = (
    ("rule", "rule", "14-day rule"),
    ("missed_work_rule", "missed_work_rule", "missed-work rule"),
    ("chosen_model", "chosen_model", "chosen model"),
    ("random", "random_reference", "random"),
)

FIGURES_DIR = Path("reports/figures")
TABLES_DIR = Path("reports/tables")


def random_reference_score(n: int) -> np.ndarray:
    """A reference with no real signal, at its exact expected value —
    not one random draw. Every student gets the same score, so
    budget_score's tie handling treats the whole population as one
    tie block: recall comes out to exactly the contact share, and
    precision to exactly the base rate, both analytically, not
    estimated from a sampled ranking.
    """
    return np.zeros(n)


def grid_search(
    train_feats: pd.DataFrame, val_feats: pd.DataFrame, target: str
) -> tuple[dict, pd.DataFrame]:
    """Fit every logistic regression and gradient boosting setting
    from PROTOCOL §4 on train_feats, score each by PR-AUC on
    val_feats, and choose one (ties within CHOICE_TOLERANCE go to the
    simpler model, logistic regression first).
    """
    X_train = train_feats[MODEL_INPUT_COLUMNS]
    y_train = train_feats[target]
    X_val = val_feats[MODEL_INPUT_COLUMNS]
    y_val = val_feats[target].to_numpy(dtype=bool)

    rows = []
    for c in LOGISTIC_C_GRID:
        settings = LogisticRegressionSettings(C=c)
        pipeline = fit_logistic_regression(X_train, y_train, settings)
        proba = pipeline.predict_proba(X_val)[:, 1]
        rows.append(_grid_row("logistic_regression", average_precision_score(y_val, proba), C=c))

    for learning_rate, max_leaf_nodes, max_iter in itertools.product(
        GRADIENT_BOOSTING_LEARNING_RATE_GRID,
        GRADIENT_BOOSTING_MAX_LEAF_NODES_GRID,
        GRADIENT_BOOSTING_MAX_ITER_GRID,
    ):
        settings = GradientBoostingSettings(learning_rate, max_leaf_nodes, max_iter)
        model = fit_gradient_boosting(X_train, y_train, settings)
        proba = model.predict_proba(X_val)[:, 1]
        rows.append(
            _grid_row(
                "gradient_boosting",
                average_precision_score(y_val, proba),
                learning_rate=learning_rate,
                max_leaf_nodes=max_leaf_nodes,
                max_iter=max_iter,
            )
        )

    results = pd.DataFrame(rows)
    return _choose_within_tolerance(results), results


def _grid_row(model_type: str, pr_auc: float, **settings) -> dict:
    row = {"model_type": model_type, "pr_auc": pr_auc}
    row.update({"C": np.nan, "learning_rate": np.nan, "max_leaf_nodes": np.nan, "max_iter": np.nan})
    row.update(settings)
    return row


def _choose_within_tolerance(results: pd.DataFrame) -> dict:
    best_pr_auc = results["pr_auc"].max()
    close_enough = results[results["pr_auc"] >= best_pr_auc - CHOICE_TOLERANCE].copy()
    close_enough["type_priority"] = close_enough["model_type"].map(TYPE_PRIORITY)
    close_enough["simplicity"] = close_enough.apply(_simplicity, axis=1)
    chosen = close_enough.sort_values(["type_priority", "simplicity"]).iloc[0]
    return chosen.to_dict()


def _simplicity(row: pd.Series) -> float:
    if row["model_type"] == "logistic_regression":
        return row["C"]
    return row["max_leaf_nodes"] * row["max_iter"]


def best_settings_per_type(results: pd.DataFrame) -> dict[str, dict]:
    """The single best-scoring setting of each model type, independent
    of PROTOCOL §4's tie-break rule — used to show both families side
    by side, not just the one chosen model.
    """
    return {
        model_type: group.loc[group["pr_auc"].idxmax()].to_dict()
        for model_type, group in results.groupby("model_type")
    }


def settings_from_row(row: dict) -> LogisticRegressionSettings | GradientBoostingSettings:
    if row["model_type"] == "logistic_regression":
        return LogisticRegressionSettings(C=row["C"])
    return GradientBoostingSettings(
        learning_rate=row["learning_rate"],
        max_leaf_nodes=int(row["max_leaf_nodes"]),
        max_iter=int(row["max_iter"]),
    )


def fit_candidate(
    model_type: str,
    settings: LogisticRegressionSettings | GradientBoostingSettings,
    train_feats: pd.DataFrame,
    target: str,
):
    X_train = train_feats[MODEL_INPUT_COLUMNS]
    y_train = train_feats[target]
    if model_type == "logistic_regression":
        return fit_logistic_regression(X_train, y_train, settings)
    return fit_gradient_boosting(X_train, y_train, settings)


def score_candidates(
    scores: dict[str, np.ndarray],
    actual: np.ndarray,
    groups: np.ndarray,
    budgets=BUDGETS,
) -> pd.DataFrame:
    """Recall and precision (with 95% bootstrap intervals) for every
    named score, at every budget.
    """
    rows = []
    for name, score_values in scores.items():
        for share in budgets:
            point = budget_score(score_values, actual, share)
            recall_ci = bootstrap_interval(
                lambda s, a, share=share: budget_score(s, a, share).recall,
                score_values,
                actual,
                groups=groups,
            )
            precision_ci = bootstrap_interval(
                lambda s, a, share=share: budget_score(s, a, share).precision,
                score_values,
                actual,
                groups=groups,
            )
            rows.append(
                {
                    "candidate": name,
                    "budget": share,
                    "n_flagged": point.n_flagged,
                    "recall": point.recall,
                    "recall_lower": recall_ci.lower,
                    "recall_upper": recall_ci.upper,
                    "precision": point.precision,
                    "precision_lower": precision_ci.lower,
                    "precision_upper": precision_ci.upper,
                }
            )
    return pd.DataFrame(rows)


def discrimination_table(scores: dict[str, np.ndarray], actual: np.ndarray) -> pd.DataFrame:
    """PR-AUC, ROC-AUC and Brier score, for the model candidates only
    (not the rule or the random reference, which are not probability
    forecasts in the same sense).
    """
    rows = []
    for name in ("logistic_regression", "gradient_boosting"):
        if name not in scores:
            continue
        proba = scores[name]
        rows.append(
            {
                "candidate": name,
                "pr_auc": average_precision_score(actual, proba),
                "roc_auc": roc_auc_score(actual, proba),
                "brier": brier_score_loss(actual, proba),
            }
        )
    return pd.DataFrame(rows)


def paired_difference_vs_rule(
    chosen_scores: np.ndarray,
    rule_scores: np.ndarray,
    actual: np.ndarray,
    groups: np.ndarray,
    share: float = MAIN_BUDGET,
):
    def recall_metric(s: np.ndarray, a: np.ndarray) -> float:
        return budget_score(s, a, share).recall

    return paired_difference_interval(recall_metric, chosen_scores, rule_scores, actual, groups=groups)


def calibration_table(probabilities: np.ndarray, actual: np.ndarray, n_bins: int = 10) -> pd.DataFrame:
    """Predicted vs. observed rate, in n_bins equal-count bins."""
    bins = pd.qcut(probabilities, q=n_bins, duplicates="drop")
    frame = pd.DataFrame({"probability": probabilities, "actual": actual, "bin": bins})
    grouped = frame.groupby("bin", observed=True).agg(
        predicted=("probability", "mean"), observed=("actual", "mean"), n=("actual", "size")
    )
    return grouped.reset_index(drop=True)


def permutation_importance_table(
    fitted_model, X: pd.DataFrame, y: pd.Series, seed: int = RANDOM_SEED, n_repeats: int = 20
) -> pd.DataFrame:
    result = permutation_importance(
        fitted_model, X, y, scoring="average_precision", n_repeats=n_repeats, random_state=seed
    )
    return pd.DataFrame(
        {
            "feature": X.columns,
            "importance_mean": result.importances_mean,
            "importance_std": result.importances_std,
        }
    ).sort_values("importance_mean", ascending=False).reset_index(drop=True)


# --------------------------------------------------------------------
# Drawing (shared style; no file reads or writes here)
# --------------------------------------------------------------------


LABEL_MIN_GAP_PCT = 2.5


def _declutter(final_values: dict, min_gap: float) -> dict:
    """Nudge nearly-equal values apart, keeping their relative order,
    so end-of-line labels at those values don't overlap. Only the
    label positions move; the lines themselves do not.
    """
    order = sorted(final_values, key=final_values.get)
    adjusted = {}
    previous = None
    for key in order:
        value = final_values[key]
        if previous is not None and value - previous < min_gap:
            value = previous + min_gap
        adjusted[key] = value
        previous = value
    return adjusted


def _annotate_candidate_lines(ax: plt.Axes, points: dict, x_nudge: float) -> None:
    """points: {candidate: (x_last, y_last, label)}."""
    label_y = _declutter({key: value[1] for key, value in points.items()}, LABEL_MIN_GAP_PCT)
    for candidate, (x_last, y_last, label) in points.items():
        ax.annotate(
            label,
            xy=(x_last, y_last),
            xytext=(x_last + x_nudge, label_y[candidate]),
            textcoords="data",
            va="center",
            fontsize=style.FONT_SIZE_PT - 1,
            annotation_clip=False,
        )


def plot_recall_by_week(table: pd.DataFrame) -> plt.Figure:
    """table: columns week, candidate, recall, recall_lower, recall_upper
    (one row per week per candidate, all at the same budget).
    """
    fig, ax = plt.subplots(figsize=style.figure_size(columns=1))
    points = {}
    for candidate, role, label in CANDIDATE_ROLES_AND_LABELS:
        subset = table[table["candidate"] == candidate].sort_values("week")
        if subset.empty:
            continue
        spec = style.ROLE_STYLE[role]
        ax.plot(
            subset["week"],
            subset["recall"] * 100,
            color=spec["color"],
            linestyle=spec["linestyle"],
            marker=spec["marker"],
            markersize=4,
            clip_on=False,
        )
        ax.fill_between(
            subset["week"],
            subset["recall_lower"] * 100,
            subset["recall_upper"] * 100,
            color=spec["color"],
            alpha=0.15,
            linewidth=0,
        )
        points[candidate] = (subset["week"].iloc[-1], subset["recall"].iloc[-1] * 100, label)
    _annotate_candidate_lines(ax, points, x_nudge=0.3)
    ax.set_xlabel("Course week")
    ax.set_ylabel("Recall at 10% budget (%)")
    ax.set_ylim(bottom=0)
    ax.set_xticks(list(WEEKS))
    ax.set_xlim(right=max(WEEKS) * 1.5)
    return fig


def plot_recall_by_budget(table: pd.DataFrame) -> plt.Figure:
    """table: columns candidate, budget, recall, recall_lower, recall_upper,
    all at CHOICE_WEEK."""
    fig, ax = plt.subplots(figsize=style.figure_size(columns=1))
    points = {}
    for candidate, role, label in CANDIDATE_ROLES_AND_LABELS:
        subset = table[table["candidate"] == candidate].sort_values("budget")
        if subset.empty:
            continue
        spec = style.ROLE_STYLE[role]
        ax.plot(
            subset["budget"] * 100,
            subset["recall"] * 100,
            color=spec["color"],
            linestyle=spec["linestyle"],
            marker=spec["marker"],
            markersize=4,
            clip_on=False,
        )
        points[candidate] = (subset["budget"].iloc[-1] * 100, subset["recall"].iloc[-1] * 100, label)
    _annotate_candidate_lines(ax, points, x_nudge=0.5)
    ax.set_xlabel("Contact budget (% of students)")
    ax.set_ylabel("Recall (%)")
    ax.set_ylim(bottom=0)
    ax.set_xticks([b * 100 for b in BUDGETS])
    ax.set_xlim(right=max(BUDGETS) * 100 * 1.5)
    return fig


def plot_calibration(table: pd.DataFrame) -> plt.Figure:
    fig, ax = plt.subplots(figsize=style.figure_size(columns=1, aspect=1.0))
    spec = style.ROLE_STYLE["chosen_model"]
    ax.scatter(
        table["predicted"] * 100,
        table["observed"] * 100,
        color=spec["color"],
        marker=spec["marker"],
        s=25,
    )
    limit = max(table["predicted"].max(), table["observed"].max()) * 100 * 1.1
    ax.plot([0, limit], [0, limit], color=style.ROLE_STYLE["random_reference"]["color"], linestyle=":")
    ax.set_xlabel("Predicted probability (%)")
    ax.set_ylabel("Observed rate (%)")
    ax.set_xlim(0, limit)
    ax.set_ylim(0, limit)
    return fig


def main() -> None:
    style.apply()

    data_dir = Path("data")
    students_all = load_students(data_dir)
    daily_clicks_all = load_daily_clicks(data_dir)
    submissions_all = load_assessments(data_dir)
    schedule_all = load_assessment_schedule(data_dir)

    students_tv = train_and_validation(students_all)
    daily_clicks_tv = daily_clicks_all.merge(students_tv[KEY_COLUMNS], on=KEY_COLUMNS)
    submissions_tv = submissions_all.merge(students_tv[KEY_COLUMNS], on=KEY_COLUMNS)

    splits_tv = split_students(students_tv)
    train_keys = splits_tv["train"][KEY_COLUMNS]
    val_keys = splits_tv["validation"][KEY_COLUMNS]

    def week_feats(week: int) -> pd.DataFrame:
        return build_features(students_tv, daily_clicks_tv, submissions_tv, schedule_all, week)

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    # --- Model choice: week 4, main target ---
    feats_choice = week_feats(CHOICE_WEEK)
    train_choice = feats_choice.merge(train_keys, on=KEY_COLUMNS)
    val_choice = feats_choice.merge(val_keys, on=KEY_COLUMNS)

    chosen, grid_results = grid_search(train_choice, val_choice, MAIN_TARGET)
    grid_results.to_csv(TABLES_DIR / "model_choice_grid_week4.csv", index=False)

    # Each family's own best-scoring setting, except the family PROTOCOL
    # §4's tie-break rule actually chose — that one uses `chosen`'s
    # settings instead, which may be simpler than its family's raw best.
    best_per_type = best_settings_per_type(grid_results)
    chosen_type = chosen["model_type"]
    logistic_settings = settings_from_row(
        chosen if chosen_type == "logistic_regression" else best_per_type["logistic_regression"]
    )
    boosting_settings = settings_from_row(
        chosen if chosen_type == "gradient_boosting" else best_per_type["gradient_boosting"]
    )

    main_table_rows = []
    secondary_table_rows = []
    paired_diff_rows = []
    discrimination_rows = {MAIN_TARGET: [], SECONDARY_TARGET: []}

    for target, target_rows in ((MAIN_TARGET, main_table_rows), (SECONDARY_TARGET, secondary_table_rows)):
        for week in WEEKS:
            feats = feats_choice if week == CHOICE_WEEK else week_feats(week)
            train_feats = feats.merge(train_keys, on=KEY_COLUMNS)
            val_feats = feats.merge(val_keys, on=KEY_COLUMNS)

            logistic_model = fit_candidate("logistic_regression", logistic_settings, train_feats, target)
            boosting_model = fit_candidate("gradient_boosting", boosting_settings, train_feats, target)

            X_val = val_feats[MODEL_INPUT_COLUMNS]
            actual = val_feats[target].to_numpy(dtype=bool)
            groups = val_feats["id_student"].to_numpy()

            scores = {
                "rule": val_feats["days_idle"].to_numpy(dtype=float),
                "missed_work_rule": missed_work_score(val_feats).to_numpy(dtype=float),
                "logistic_regression": logistic_model.predict_proba(X_val)[:, 1],
                "gradient_boosting": boosting_model.predict_proba(X_val)[:, 1],
                "random": random_reference_score(len(val_feats)),
            }

            budget_table = score_candidates(scores, actual, groups)
            budget_table.insert(0, "week", week)
            target_rows.append(budget_table)

            disc_table = discrimination_table(scores, actual)
            disc_table.insert(0, "week", week)
            discrimination_rows[target].append(disc_table)

            chosen_scores = scores[chosen_type]
            for baseline_name in ("rule", "missed_work_rule"):
                diff = paired_difference_vs_rule(chosen_scores, scores[baseline_name], actual, groups)
                paired_diff_rows.append(
                    {
                        "target": target,
                        "week": week,
                        "baseline": baseline_name,
                        "point": diff.point,
                        "lower": diff.lower,
                        "upper": diff.upper,
                    }
                )

            if target == MAIN_TARGET and week == CHOICE_WEEK:
                week4_scores = scores
                week4_val_feats = val_feats
                week4_logistic_model = logistic_model
                week4_boosting_model = boosting_model

    main_table = pd.concat(main_table_rows, ignore_index=True)
    secondary_table = pd.concat(secondary_table_rows, ignore_index=True)
    main_table.to_csv(TABLES_DIR / "comparison_main_target.csv", index=False)
    secondary_table.to_csv(TABLES_DIR / "comparison_secondary_target.csv", index=False)
    pd.DataFrame(paired_diff_rows).to_csv(TABLES_DIR / "paired_difference_vs_rule.csv", index=False)
    pd.concat(discrimination_rows[MAIN_TARGET], ignore_index=True).to_csv(
        TABLES_DIR / "discrimination_main_target.csv", index=False
    )
    pd.concat(discrimination_rows[SECONDARY_TARGET], ignore_index=True).to_csv(
        TABLES_DIR / "discrimination_secondary_target.csv", index=False
    )

    figure_candidates = [key for key, _, _ in CANDIDATE_ROLES_AND_LABELS]

    # --- RQ1 figure: recall@10% by week, rule/missed-work rule/chosen model/random ---
    recall_by_week = main_table[main_table["budget"] == MAIN_BUDGET].copy()
    recall_by_week["candidate"] = recall_by_week["candidate"].replace(
        {chosen_type: "chosen_model"}
    )
    recall_by_week = recall_by_week[recall_by_week["candidate"].isin(figure_candidates)]
    recall_by_week.to_csv(TABLES_DIR / "recall_by_week.csv", index=False)
    fig = plot_recall_by_week(recall_by_week)
    fig.savefig(FIGURES_DIR / "recall_by_week.png")
    fig.savefig(FIGURES_DIR / "recall_by_week.pdf")
    plt.close(fig)

    # --- RQ2 figure: recall vs budget at week 4 ---
    recall_by_budget = main_table[main_table["week"] == CHOICE_WEEK].copy()
    recall_by_budget["candidate"] = recall_by_budget["candidate"].replace({chosen_type: "chosen_model"})
    recall_by_budget = recall_by_budget[recall_by_budget["candidate"].isin(figure_candidates)]
    recall_by_budget.to_csv(TABLES_DIR / "recall_by_budget_week4.csv", index=False)
    fig = plot_recall_by_budget(recall_by_budget)
    fig.savefig(FIGURES_DIR / "recall_by_budget_week4.png")
    fig.savefig(FIGURES_DIR / "recall_by_budget_week4.pdf")
    plt.close(fig)

    # --- Calibration at week 4 (chosen model) ---
    chosen_model_week4 = week4_logistic_model if chosen_type == "logistic_regression" else week4_boosting_model
    calib = calibration_table(
        week4_scores[chosen_type], week4_val_feats[MAIN_TARGET].to_numpy(dtype=bool)
    )
    calib.to_csv(TABLES_DIR / "calibration_week4.csv", index=False)
    fig = plot_calibration(calib)
    fig.savefig(FIGURES_DIR / "calibration_week4.png")
    fig.savefig(FIGURES_DIR / "calibration_week4.pdf")
    plt.close(fig)

    # --- Week-4-only: with/without assessment features ---
    X_train_no_assess = train_choice[FEATURES_WITHOUT_ASSESSMENTS]
    y_train_choice = train_choice[MAIN_TARGET]
    if chosen_type == "logistic_regression":
        model_no_assess = fit_logistic_regression(X_train_no_assess, y_train_choice, logistic_settings)
    else:
        model_no_assess = fit_gradient_boosting(X_train_no_assess, y_train_choice, boosting_settings)
    proba_no_assess = model_no_assess.predict_proba(week4_val_feats[FEATURES_WITHOUT_ASSESSMENTS])[:, 1]
    actual_choice = week4_val_feats[MAIN_TARGET].to_numpy(dtype=bool)

    # --- Week-4-only: with/without CCC in 2014B ---
    without_ccc_mask = (week4_val_feats["code_module"] != "CCC").to_numpy()

    def _ablation_row(variant: str, proba: np.ndarray, mask: np.ndarray | None = None) -> dict:
        y = actual_choice if mask is None else actual_choice[mask]
        p = proba if mask is None else proba[mask]
        return {
            "variant": variant,
            "pr_auc": average_precision_score(y, p),
            "recall_at_10pct": budget_score(p, y, MAIN_BUDGET).recall,
        }

    ablation_rows = [
        _ablation_row("full_model (chosen type, all features, all modules)", week4_scores[chosen_type]),
        _ablation_row("without_assessment_features", proba_no_assess),
        _ablation_row("without_CCC", week4_scores[chosen_type], mask=without_ccc_mask),
    ]
    pd.DataFrame(ablation_rows).to_csv(TABLES_DIR / "week4_ablation.csv", index=False)

    # --- Week-4-only: permutation importance (chosen model) ---
    importance = permutation_importance_table(
        chosen_model_week4, week4_val_feats[MODEL_INPUT_COLUMNS], week4_val_feats[MAIN_TARGET]
    )
    importance.to_csv(TABLES_DIR / "permutation_importance_week4.csv", index=False)


if __name__ == "__main__":
    main()
