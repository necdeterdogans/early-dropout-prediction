"""Tests for dropout.snapshot. Use tiny made-up tables, never the real data."""

import pandas as pd

from dropout import snapshot

# week=2 -> cutoff = 14, used by most tests below.
WEEK = 2
CUTOFF = 14


def _student_row(**overrides):
    row = {
        "code_module": "AAA",
        "code_presentation": "2013J",
        "id_student": 1,
        "date_registration": -10.0,
        "date_unregistration": pd.NA,
        "final_result": "Pass",
    }
    row.update(overrides)
    return row


def _no_clicks():
    return pd.DataFrame(
        columns=["code_module", "code_presentation", "id_student", "date", "sum_click"]
    )


def test_excludes_student_registered_after_cutoff():
    students = pd.DataFrame([_student_row(date_registration=20.0)])

    result = snapshot.take_snapshot(students, _no_clicks(), WEEK)

    assert len(result) == 0


def test_includes_student_with_missing_registration_date():
    students = pd.DataFrame([_student_row(date_registration=pd.NA)])

    result = snapshot.take_snapshot(students, _no_clicks(), WEEK)

    assert len(result) == 1


def test_includes_student_leaving_exactly_on_cutoff_day():
    students = pd.DataFrame([_student_row(date_unregistration=CUTOFF, final_result="Withdrawn")])

    result = snapshot.take_snapshot(students, _no_clicks(), WEEK)

    assert len(result) == 1
    assert bool(result.loc[0, "left"]) is True


def test_excludes_student_leaving_the_day_before_cutoff():
    students = pd.DataFrame(
        [_student_row(date_unregistration=CUTOFF - 1, final_result="Withdrawn")]
    )

    result = snapshot.take_snapshot(students, _no_clicks(), WEEK)

    assert len(result) == 0


def test_excludes_withdrawn_student_without_unregistration_date():
    students = pd.DataFrame(
        [_student_row(date_unregistration=pd.NA, final_result="Withdrawn")]
    )

    result = snapshot.take_snapshot(students, _no_clicks(), WEEK)

    assert len(result) == 0


def test_feature_values_for_an_active_student():
    students = pd.DataFrame([_student_row()])
    daily_clicks = pd.DataFrame(
        {
            "code_module": ["AAA"] * 6,
            "code_presentation": ["2013J"] * 6,
            "id_student": [1] * 6,
            "date": [-5, -2, 0, 3, 10, 13],
            "sum_click": [3, 2, 1, 4, 5, 2],
        }
    )

    result = snapshot.take_snapshot(students, daily_clicks, WEEK)

    row = result.iloc[0]
    assert row["clicks_before_start"] == 5
    assert row["clicks"] == 12
    assert row["active_days"] == 4
    assert row["clicks_last_week"] == 7
    assert row["days_idle"] == 0


def test_feature_values_for_a_never_active_student():
    students = pd.DataFrame([_student_row()])

    result = snapshot.take_snapshot(students, _no_clicks(), WEEK)

    row = result.iloc[0]
    assert row["clicks_before_start"] == 0
    assert row["clicks"] == 0
    assert row["active_days"] == 0
    assert row["clicks_last_week"] == 0
    assert row["days_idle"] == CUTOFF


def test_clicks_on_or_after_cutoff_do_not_change_the_snapshot():
    students = pd.DataFrame([_student_row()])
    daily_clicks_now = pd.DataFrame(
        {
            "code_module": ["AAA"],
            "code_presentation": ["2013J"],
            "id_student": [1],
            "date": [5],
            "sum_click": [3],
        }
    )
    daily_clicks_with_future = pd.concat(
        [
            daily_clicks_now,
            pd.DataFrame(
                {
                    "code_module": ["AAA", "AAA"],
                    "code_presentation": ["2013J", "2013J"],
                    "id_student": [1, 1],
                    "date": [CUTOFF, CUTOFF + 5],
                    "sum_click": [999, 999],
                }
            ),
        ],
        ignore_index=True,
    )

    before = snapshot.take_snapshot(students, daily_clicks_now, WEEK)
    after = snapshot.take_snapshot(students, daily_clicks_with_future, WEEK)

    pd.testing.assert_frame_equal(before, after)


def test_exclusion_reasons_prioritizes_not_registered_yet():
    # Withdrawn with no leaving date AND not yet registered: should be
    # "not_registered_yet", not "unknown_leaving_date" -- the two
    # reasons must be mutually exclusive.
    students = pd.DataFrame(
        [
            _student_row(
                date_registration=20.0,
                date_unregistration=pd.NA,
                final_result="Withdrawn",
            )
        ]
    )

    reasons = snapshot.exclusion_reasons(students, CUTOFF)

    assert bool(reasons["not_registered_yet"].iloc[0]) is True
    assert bool(reasons["unknown_leaving_date"].iloc[0]) is False
    assert bool(reasons["already_gone"].iloc[0]) is False


def test_left_within_4_weeks_true_the_day_before_the_boundary():
    # within_cutoff = CUTOFF + 28 = 42
    students = pd.DataFrame(
        [_student_row(date_unregistration=41.0, final_result="Withdrawn")]
    )

    result = snapshot.take_snapshot(students, _no_clicks(), WEEK)

    assert bool(result.loc[0, "left"]) is True
    assert bool(result.loc[0, "left_within_4_weeks"]) is True


def test_left_within_4_weeks_false_exactly_on_the_boundary():
    # within_cutoff = CUTOFF + 28 = 42
    students = pd.DataFrame(
        [_student_row(date_unregistration=42.0, final_result="Withdrawn")]
    )

    result = snapshot.take_snapshot(students, _no_clicks(), WEEK)

    assert bool(result.loc[0, "left"]) is True
    assert bool(result.loc[0, "left_within_4_weeks"]) is False


def test_left_within_4_weeks_false_when_student_never_leaves():
    students = pd.DataFrame([_student_row()])

    result = snapshot.take_snapshot(students, _no_clicks(), WEEK)

    assert bool(result.loc[0, "left"]) is False
    assert bool(result.loc[0, "left_within_4_weeks"]) is False


def test_answer_columns_are_not_in_the_output():
    students = pd.DataFrame([_student_row()])

    result = snapshot.take_snapshot(students, _no_clicks(), WEEK)

    assert "final_result" not in result.columns
    assert "date_unregistration" not in result.columns
