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


def _schedule_row(code_module, id_assessment, date, code_presentation="2013J"):
    return {
        "code_module": code_module,
        "code_presentation": code_presentation,
        "id_assessment": id_assessment,
        "date": date,
    }


def _submission_row(
    id_student, code_module, id_assessment, date_submitted, is_banked=0, code_presentation="2013J"
):
    return {
        "code_module": code_module,
        "code_presentation": code_presentation,
        "id_student": id_student,
        "id_assessment": id_assessment,
        "date_submitted": date_submitted,
        "is_banked": is_banked,
    }


def _no_submissions():
    return pd.DataFrame(
        columns=["code_module", "code_presentation", "id_student", "id_assessment", "date_submitted", "is_banked"]
    )


def _no_schedule():
    return pd.DataFrame(columns=["code_module", "code_presentation", "id_assessment", "date"])


def test_model_input_columns_excludes_targets_ids_module_and_demographics():
    assert set(features.MODEL_INPUT_COLUMNS).isdisjoint(FORBIDDEN_COLUMNS)


def test_students_with_no_submissions_stay_with_zero():
    students = pd.DataFrame([_student_row(1, "AAA"), _student_row(2, "AAA")])
    schedule = pd.DataFrame([_schedule_row("AAA", 1, date=5)])
    submissions = pd.DataFrame([_submission_row(2, "AAA", 1, date_submitted=3)])

    result = features.build_features(students, _no_clicks(), submissions, schedule, WEEK)

    row1 = result[result["id_student"] == 1].iloc[0]
    assert row1["n_submitted"] == 0
    assert row1["n_due_not_submitted"] == 1  # due day 5, never submitted
    assert row1["n_banked"] == 0

    row2 = result[result["id_student"] == 2].iloc[0]
    assert row2["n_submitted"] == 1
    assert row2["n_due_not_submitted"] == 0


def test_never_submitted_due_assessment_counts_as_missing():
    # Assessment due day 5 for module AAA. Student 2 submits it on
    # time; student 1 never submits it at all.
    students = pd.DataFrame([_student_row(1, "AAA"), _student_row(2, "AAA")])
    schedule = pd.DataFrame([_schedule_row("AAA", 1, date=5)])
    submissions = pd.DataFrame([_submission_row(2, "AAA", 1, date_submitted=3)])

    result = features.build_features(students, _no_clicks(), submissions, schedule, WEEK)

    row1 = result[result["id_student"] == 1].iloc[0]
    assert row1["n_due_not_submitted"] == 1


def test_deleting_a_submission_made_after_the_cutoff_changes_nothing():
    # WEEK = 2 -> cutoff = 14. Due day 5, submitted day 20: after the
    # cutoff. Whether that future row exists at all must not matter.
    students = pd.DataFrame([_student_row(1, "AAA")])
    schedule = pd.DataFrame([_schedule_row("AAA", 1, date=5)])
    with_late_submission = pd.DataFrame([_submission_row(1, "AAA", 1, date_submitted=20)])
    without_it = with_late_submission.iloc[0:0]

    result_with = features.build_features(students, _no_clicks(), with_late_submission, schedule, WEEK)
    result_without = features.build_features(students, _no_clicks(), without_it, schedule, WEEK)

    pd.testing.assert_frame_equal(result_with, result_without)


def test_banked_submission_covers_the_requirement_only_before_the_cutoff():
    # WEEK = 2 -> cutoff = 14. Due day 5. Banked on day 20 (after the
    # cutoff): must not yet count as covering the requirement.
    students = pd.DataFrame([_student_row(1, "AAA")])
    schedule = pd.DataFrame([_schedule_row("AAA", 1, date=5)])
    late_banked = pd.DataFrame(
        [_submission_row(1, "AAA", 1, date_submitted=20, is_banked=1)]
    )

    result = features.build_features(students, _no_clicks(), late_banked, schedule, WEEK)

    row1 = result[result["id_student"] == 1].iloc[0]
    assert row1["n_due_not_submitted"] == 1
    assert row1["n_banked"] == 0  # banked after the cutoff doesn't count yet either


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

    before = features.build_features(
        students, daily_clicks, _no_submissions(), _no_schedule(), WEEK
    )
    aaa_before = before.loc[before["id_student"] == 1, "clicks_percentile"].iloc[0]

    daily_clicks_changed = daily_clicks.copy()
    daily_clicks_changed.loc[daily_clicks_changed["id_student"] == 3, "sum_click"] = 5

    after = features.build_features(
        students, daily_clicks_changed, _no_submissions(), _no_schedule(), WEEK
    )
    aaa_after = after.loc[after["id_student"] == 1, "clicks_percentile"].iloc[0]

    assert aaa_before == aaa_after
