"""Tests for dropout.explore. Use tiny made-up tables, never the real data."""

import pandas as pd

from dropout import explore


def test_leaving_by_week_groups_before_start():
    students = pd.DataFrame({"date_unregistration": [-10.0, -1.0, float("nan")]})

    result = explore.leaving_by_week(students)

    before_start = result[result["label"] == "before start"]
    assert before_start["count"].iloc[0] == 2


def test_leaving_by_week_buckets_by_seven_day_week():
    students = pd.DataFrame({"date_unregistration": [0.0, 6.0, 7.0, 13.0, 14.0]})

    result = explore.leaving_by_week(students)

    counts = dict(zip(result["label"], result["count"], strict=True))
    assert counts["1"] == 2  # days 0 and 6
    assert counts["2"] == 2  # days 7 and 13
    assert counts["3"] == 1  # day 14


def test_leaving_by_week_ignores_students_without_leaving_date():
    students = pd.DataFrame({"date_unregistration": [float("nan"), float("nan")]})

    result = explore.leaving_by_week(students)

    assert result["count"].sum() == 0


def _student_row(id_student, date_unregistration, final_result):
    return {
        "code_module": "AAA",
        "code_presentation": "2013J",
        "id_student": id_student,
        "date_registration": -10.0,
        "date_unregistration": date_unregistration,
        "final_result": final_result,
    }


def test_weekly_activity_tracks_shrinking_left_later_group():
    students = pd.DataFrame(
        [
            _student_row(1, float("nan"), "Pass"),  # stays, active both weeks
            _student_row(2, float("nan"), "Fail"),  # stays, never active
            _student_row(3, 30.0, "Withdrawn"),  # leaves on day 30: active week1 only
            _student_row(4, 10.0, "Withdrawn"),  # leaves on day 10: gone by week 2
        ]
    )
    daily_clicks = pd.DataFrame(
        {
            "code_module": ["AAA", "AAA", "AAA", "AAA"],
            "code_presentation": ["2013J"] * 4,
            "id_student": [1, 1, 3, 4],
            "date": [3, 10, 2, 5],
            "sum_click": [5, 4, 3, 2],
        }
    )

    result = explore.weekly_activity(students, daily_clicks, [1, 2])

    week1 = result[result["week"] == 1].iloc[0]
    assert week1["pct_active_left_later"] == 100.0
    assert week1["pct_active_stayed"] == 50.0
    assert week1["n_left_later"] == 2
    assert week1["n_stayed"] == 2

    week2 = result[result["week"] == 2].iloc[0]
    assert week2["pct_active_left_later"] == 0.0
    assert week2["pct_active_stayed"] == 50.0
    assert week2["n_left_later"] == 1
    assert week2["n_stayed"] == 2


def test_rule_precision_recall_matches_hand_computed_example():
    # week=2 -> cutoff=14. days_idle: A=14 (never active), B=0 (active day 13),
    # C=13 (active day 0), D=14 (never active). min_days=14 flags A and D.
    students = pd.DataFrame(
        [
            _student_row(1, 20.0, "Withdrawn"),  # A: left=True, within_4_weeks=True
            _student_row(2, float("nan"), "Pass"),  # B: stays
            _student_row(3, float("nan"), "Fail"),  # C: stays
            _student_row(4, 50.0, "Withdrawn"),  # D: left=True, within_4_weeks=False
        ]
    )
    daily_clicks = pd.DataFrame(
        {
            "code_module": ["AAA", "AAA"],
            "code_presentation": ["2013J", "2013J"],
            "id_student": [2, 3],
            "date": [13, 0],
            "sum_click": [1, 1],
        }
    )

    table = explore.rule_precision_recall(
        students, daily_clicks, weeks=[2], min_days=14
    )

    left_row = table[table["target"] == "left"].iloc[0]
    assert left_row["n_students"] == 4
    assert left_row["n_flagged"] == 2  # A and D
    assert left_row["precision"] == 1.0  # both flagged (A, D) did leave
    assert left_row["recall"] == 1.0  # both leavers (A, D) were flagged
    assert left_row["base_rate"] == 0.5  # 2 of 4 students left

    within_row = table[table["target"] == "left_within_4_weeks"].iloc[0]
    assert within_row["n_flagged"] == 2  # A and D
    assert within_row["precision"] == 0.5  # only A, of the 2 flagged, qualifies
    assert within_row["recall"] == 1.0  # the only qualifying student (A) was flagged
    assert within_row["base_rate"] == 0.25  # 1 of 4 students qualifies
