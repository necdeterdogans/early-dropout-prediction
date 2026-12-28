"""Tests for dropout.flow's computing function. Tiny made-up table only."""

import pandas as pd

from dropout import flow

# week=2 -> cutoff=14.
WEEK = 2
CUTOFF = 14


def _row(id_student, code_presentation, date_registration, date_unregistration, final_result):
    return {
        "id_student": id_student,
        "code_module": "AAA",
        "code_presentation": code_presentation,
        "date_registration": date_registration,
        "date_unregistration": date_unregistration,
        "final_result": final_result,
    }


def test_participant_flow_matches_hand_computed_example():
    students = pd.DataFrame(
        [
            # 1: train, included (registered, present, no issue)
            _row(1, "2013J", -10.0, pd.NA, "Pass"),
            # 2: train, then also in 2014B -> duplicate removed there
            _row(2, "2013J", -10.0, pd.NA, "Pass"),
            _row(2, "2014B", -10.0, pd.NA, "Pass"),
            # 3: validation, not registered yet by week 2
            _row(3, "2014B", 20.0, pd.NA, "Pass"),
            # 4: validation, Withdrawn with unknown leaving date
            _row(4, "2014B", -10.0, pd.NA, "Withdrawn"),
            # 5: test, already gone by week 2
            _row(5, "2014J", -10.0, 5.0, "Withdrawn"),
            # 6: test, included
            _row(6, "2014J", -10.0, pd.NA, "Pass"),
        ]
    )

    result = flow.participant_flow(students, WEEK)

    counts = dict(zip(result["stage"], result["excluded_here"], strict=True))
    assert counts["Seen in an earlier split"] == 1  # student 2's 2014B row
    assert counts["Not registered yet"] == 1  # student 3
    assert counts["Unknown leaving date"] == 1  # student 4
    assert counts["Already gone"] == 1  # student 5

    assert result.loc[result["stage"] == "All enrolments", "remaining"].iloc[0] == 7
    assert result["remaining"].iloc[-1] == 3  # students 1, 2 (train row), 6


def test_split_enrolments_at_week_sums_to_the_funnels_final_count():
    students = pd.DataFrame(
        [
            _row(1, "2013J", -10.0, pd.NA, "Pass"),
            _row(2, "2013J", -10.0, pd.NA, "Pass"),
            _row(2, "2014B", -10.0, pd.NA, "Pass"),
            _row(3, "2014B", 20.0, pd.NA, "Pass"),
            _row(4, "2014B", -10.0, pd.NA, "Withdrawn"),
            _row(5, "2014J", -10.0, 5.0, "Withdrawn"),
            _row(6, "2014J", -10.0, pd.NA, "Pass"),
        ]
    )

    counts = flow.split_enrolments_at_week(students, WEEK)

    assert counts == {"train": 2, "validation": 0, "test": 1}
    assert sum(counts.values()) == 3
