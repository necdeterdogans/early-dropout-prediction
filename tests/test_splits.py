"""Tests for dropout.splits. Use a tiny made-up table, never the real data."""

import pandas as pd

from dropout import splits


def _row(id_student, code_presentation, code_module="AAA"):
    return {
        "id_student": id_student,
        "code_module": code_module,
        "code_presentation": code_presentation,
    }


def test_split_students_assigns_each_presentation_to_its_split():
    students = pd.DataFrame(
        [
            _row(1, "2013B"),
            _row(2, "2013J"),
            _row(3, "2014B"),
            _row(4, "2014J"),
        ]
    )

    result = splits.split_students(students)

    assert list(result["train"]["id_student"]) == [1, 2]
    assert list(result["validation"]["id_student"]) == [3]
    assert list(result["test"]["id_student"]) == [4]


def test_split_students_removes_student_seen_in_train_from_validation():
    students = pd.DataFrame(
        [
            _row(1, "2013B", "AAA"),
            _row(1, "2014B", "BBB"),  # same student, later presentation
        ]
    )

    result = splits.split_students(students)

    assert len(result["train"]) == 1
    assert len(result["validation"]) == 0


def test_split_students_removes_student_seen_in_validation_from_test():
    students = pd.DataFrame(
        [
            _row(1, "2014B", "AAA"),
            _row(1, "2014J", "BBB"),  # same student, next presentation
        ]
    )

    result = splits.split_students(students)

    assert len(result["validation"]) == 1
    assert len(result["test"]) == 0


def test_split_students_removes_student_seen_in_train_from_test_directly():
    students = pd.DataFrame(
        [
            _row(1, "2013J", "AAA"),
            _row(1, "2014J", "BBB"),  # same student, skips validation entirely
        ]
    )

    result = splits.split_students(students)

    assert len(result["train"]) == 1
    assert len(result["test"]) == 0


def test_train_and_validation_never_returns_a_2014j_row():
    students = pd.DataFrame(
        [
            _row(1, "2013B"),
            _row(2, "2013J"),
            _row(3, "2014B"),
            _row(4, "2014J"),
            _row(5, "2014J"),
        ]
    )

    result = splits.train_and_validation(students)

    assert "2014J" not in set(result["code_presentation"])
    assert list(result["id_student"]) == [1, 2, 3]


def test_train_and_validation_keeps_all_rows_from_other_presentations():
    students = pd.DataFrame(
        [_row(1, "2013B"), _row(2, "2013J"), _row(3, "2014B")]
    )

    result = splits.train_and_validation(students)

    assert len(result) == 3
