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
