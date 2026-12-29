"""Tests for dropout.rule. Use a tiny made-up table, never the real data."""

import pandas as pd

from dropout import rule


def test_flag_idle_flags_students_at_or_above_min_days():
    snapshot = pd.DataFrame({"days_idle": [13, 14, 15, 0]})

    flagged = rule.flag_idle(snapshot, min_days=14)

    assert list(flagged) == [False, True, True, False]


def test_flag_idle_uses_the_default_min_days():
    snapshot = pd.DataFrame({"days_idle": [13, 14]})

    flagged = rule.flag_idle(snapshot)

    assert list(flagged) == [False, True]


def test_missed_work_score_ranks_by_n_due_not_submitted_first():
    # Student 0 has fewer missed assessments but is idle far longer;
    # it must still rank below student 1, which has more missed work.
    snapshot = pd.DataFrame(
        {"n_due_not_submitted": [1, 2, 0], "days_idle": [100, 0, 50]}
    )

    score = rule.missed_work_score(snapshot)

    assert score.iloc[1] > score.iloc[0] > score.iloc[2]


def test_missed_work_score_breaks_ties_with_days_idle():
    snapshot = pd.DataFrame({"n_due_not_submitted": [1, 1], "days_idle": [5, 10]})

    score = rule.missed_work_score(snapshot)

    assert score.iloc[1] > score.iloc[0]
