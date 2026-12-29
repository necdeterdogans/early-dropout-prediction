"""Tests for dropout.data. Use tiny made-up tables, never the real data."""

import pandas as pd
import pytest

from dropout import data


def test_to_daily_clicks_sums_same_day_into_one_row():
    raw = pd.DataFrame(
        {
            "code_module": ["AAA", "AAA", "AAA"],
            "code_presentation": ["2013J", "2013J", "2013J"],
            "id_student": [1, 1, 1],
            "date": [5, 5, 5],
            "sum_click": [2, 3, 4],
        }
    )

    result = data.to_daily_clicks(raw)

    assert len(result) == 1
    assert result.loc[0, "sum_click"] == 9


def test_to_daily_clicks_keeps_same_student_in_two_courses_separate():
    raw = pd.DataFrame(
        {
            "code_module": ["AAA", "BBB"],
            "code_presentation": ["2013J", "2013J"],
            "id_student": [1, 1],
            "date": [5, 5],
            "sum_click": [2, 3],
        }
    )

    result = data.to_daily_clicks(raw)

    assert len(result) == 2


def test_to_daily_clicks_keeps_negative_days():
    raw = pd.DataFrame(
        {
            "code_module": ["AAA"],
            "code_presentation": ["2013J"],
            "id_student": [1],
            "date": [-10],
            "sum_click": [1],
        }
    )

    result = data.to_daily_clicks(raw)

    assert result.loc[0, "date"] == -10


def test_load_students_reads_question_mark_as_missing(tmp_path):
    pd.DataFrame(
        {
            "code_module": ["AAA"],
            "code_presentation": ["2013J"],
            "id_student": [1],
            "imd_band": ["?"],
            "final_result": ["Pass"],
        }
    ).to_csv(tmp_path / "studentInfo.csv", index=False)
    pd.DataFrame(
        {
            "code_module": ["AAA"],
            "code_presentation": ["2013J"],
            "id_student": [1],
            "date_registration": [-50],
            "date_unregistration": ["?"],
        }
    ).to_csv(tmp_path / "studentRegistration.csv", index=False)

    students = data.load_students(tmp_path)

    assert pd.isna(students.loc[0, "imd_band"])
    assert pd.isna(students.loc[0, "date_unregistration"])


def test_load_students_raises_on_duplicated_registration(tmp_path):
    pd.DataFrame(
        {
            "code_module": ["AAA"],
            "code_presentation": ["2013J"],
            "id_student": [1],
            "final_result": ["Pass"],
        }
    ).to_csv(tmp_path / "studentInfo.csv", index=False)
    pd.DataFrame(
        {
            "code_module": ["AAA", "AAA"],
            "code_presentation": ["2013J", "2013J"],
            "id_student": [1, 1],
            "date_registration": [-50, -50],
        }
    ).to_csv(tmp_path / "studentRegistration.csv", index=False)

    with pytest.raises(pd.errors.MergeError):
        data.load_students(tmp_path)


def test_load_assessments_merges_and_reads_question_mark_as_missing(tmp_path):
    pd.DataFrame(
        {
            "code_module": ["AAA"],
            "code_presentation": ["2013J"],
            "id_assessment": [1],
            "assessment_type": ["TMA"],
            "date": ["?"],
            "weight": [10],
        }
    ).to_csv(tmp_path / "assessments.csv", index=False)
    pd.DataFrame(
        {
            "id_assessment": [1],
            "id_student": [11],
            "date_submitted": [5],
            "is_banked": [0],
            "score": [80],
        }
    ).to_csv(tmp_path / "studentAssessment.csv", index=False)

    assessments = data.load_assessments(tmp_path)

    assert pd.isna(assessments.loc[0, "date"])
    assert "score" not in assessments.columns


def test_load_assessment_schedule_reads_question_mark_as_missing(tmp_path):
    pd.DataFrame(
        {
            "code_module": ["AAA"],
            "code_presentation": ["2013J"],
            "id_assessment": [1],
            "assessment_type": ["Exam"],
            "date": ["?"],
            "weight": [100],
        }
    ).to_csv(tmp_path / "assessments.csv", index=False)

    schedule = data.load_assessment_schedule(tmp_path)

    assert pd.isna(schedule.loc[0, "date"])
