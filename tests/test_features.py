"""Tests for dropout.features. Use tiny made-up tables, never the real data."""

import pandas as pd

from dropout import features
from dropout.data import KEY_COLUMNS
from dropout.snapshot import TARGET_COLUMNS

WEEK = 2  # cutoff = 14

FORBIDDEN_COLUMNS = {
    *KEY_COLUMNS,
    *TARGET_COLUMNS,
    "gender",
    "region",
    "highest_education",
    "imd_band",
    "age_band",
    "num_of_prev_attempts",
    "studied_credits",
    "disability",
    "date_registration",
}


def _student_row(id_student, code_module, code_presentation="2013J"):
    return {
        "code_module": code_module,
        "code_presentation": code_presentation,
        "id_student": id_student,
        "date_registration": -10.0,
        "date_unregistration": pd.NA,
        "final_result": "Pass",
    }


def _no_clicks():
    return pd.DataFrame(
        columns=["code_module", "code_presentation", "id_student", "date", "sum_click"]
    )


def _assessment_row(id_student, code_module, date, date_submitted, is_banked=0):
    return {
        "code_module": code_module,
        "code_presentation": "2013J",
        "id_student": id_student,
        "id_assessment": 1,
        "date": date,
        "date_submitted": date_submitted,
        "is_banked": is_banked,
    }


def test_model_input_columns_excludes_targets_ids_module_and_demographics():
    assert set(features.MODEL_INPUT_COLUMNS).isdisjoint(FORBIDDEN_COLUMNS)


def test_students_with_no_submissions_stay_with_zero():
    students = pd.DataFrame([_student_row(1, "AAA"), _student_row(2, "AAA")])
    assessments = pd.DataFrame([_assessment_row(2, "AAA", date=5, date_submitted=3)])

    result = features.build_features(students, _no_clicks(), assessments, WEEK)

    row1 = result[result["id_student"] == 1].iloc[0]
    assert row1["n_submitted"] == 0
    assert row1["n_due_not_submitted"] == 0
    assert row1["n_banked"] == 0


def test_percentiles_do_not_depend_on_another_course():
    students = pd.DataFrame(
        [
            _student_row(1, "AAA"),
            _student_row(2, "AAA"),
            _student_row(3, "BBB"),
        ]
    )
    daily_clicks = pd.DataFrame(
        {
            "code_module": ["AAA", "AAA", "BBB"],
            "code_presentation": ["2013J", "2013J", "2013J"],
            "id_student": [1, 2, 3],
            "date": [1, 1, 1],
            "sum_click": [10, 20, 999],
        }
    )
    assessments = pd.DataFrame(columns=_assessment_row(0, "AAA", 0, 0).keys())

    before = features.build_features(students, daily_clicks, assessments, WEEK)
    aaa_before = before.loc[before["id_student"] == 1, "clicks_percentile"].iloc[0]

    daily_clicks_changed = daily_clicks.copy()
    daily_clicks_changed.loc[daily_clicks_changed["id_student"] == 3, "sum_click"] = 5

    after = features.build_features(students, daily_clicks_changed, assessments, WEEK)
    aaa_after = after.loc[after["id_student"] == 1, "clicks_percentile"].iloc[0]

    assert aaa_before == aaa_after
