"""Tests for dropout.assessments. Use tiny made-up tables, never the real data."""

import pandas as pd

from dropout import assessments

MODULE = "AAA"
PRESENTATION = "2013J"


def _students(*ids):
    return pd.DataFrame(
        [
            {"code_module": MODULE, "code_presentation": PRESENTATION, "id_student": i}
            for i in ids
        ]
    )


def _schedule_row(id_assessment, date):
    return {
        "code_module": MODULE,
        "code_presentation": PRESENTATION,
        "id_assessment": id_assessment,
        "date": date,
    }


def _submission_row(id_student, id_assessment, date_submitted, is_banked=0):
    return {
        "code_module": MODULE,
        "code_presentation": PRESENTATION,
        "id_student": id_student,
        "id_assessment": id_assessment,
        "date_submitted": date_submitted,
        "is_banked": is_banked,
    }


def _counts(result, id_student=1):
    row = result[result["id_student"] == id_student].iloc[0]
    return row["n_submitted"], row["n_due_not_submitted"], row["n_banked"]


def test_submission_on_or_after_cutoff_changes_nothing():
    cutoff = 10
    students = _students(1)
    schedule = pd.DataFrame([_schedule_row(1, date=5)])
    early = pd.DataFrame([_submission_row(1, 1, date_submitted=10)])
    late = pd.DataFrame([_submission_row(1, 1, date_submitted=100)])

    result_early = assessments.assessment_features(early, schedule, students, cutoff)
    result_late = assessments.assessment_features(late, schedule, students, cutoff)

    pd.testing.assert_frame_equal(result_early, result_late)
    assert _counts(result_early) == (0, 1, 0)  # due(5) < cutoff, not submitted before it


def test_late_submission_counts_as_not_submitted_before_the_cutoff():
    # Due on day 5, actually submitted on day 8 (late relative to its
    # own due date). At a cutoff before day 8, it must not be counted
    # as submitted.
    students = _students(1)
    schedule = pd.DataFrame([_schedule_row(1, date=5)])
    submissions = pd.DataFrame([_submission_row(1, 1, date_submitted=8)])

    before_submission = assessments.assessment_features(submissions, schedule, students, cutoff=6)
    assert _counts(before_submission) == (0, 1, 0)

    after_submission = assessments.assessment_features(submissions, schedule, students, cutoff=9)
    assert _counts(after_submission) == (1, 0, 0)


def test_never_submitted_due_assessment_counts_as_missing():
    students = _students(1, 2)
    schedule = pd.DataFrame([_schedule_row(1, date=5)])
    submissions = pd.DataFrame([_submission_row(2, 1, date_submitted=3)])  # only student 2

    result = assessments.assessment_features(submissions, schedule, students, cutoff=10)

    assert _counts(result, id_student=1) == (0, 1, 0)
    assert _counts(result, id_student=2) == (1, 0, 0)


def test_banked_work_is_neither_submitted_nor_missing():
    students = _students(1)
    schedule = pd.DataFrame([_schedule_row(1, date=5)])
    submissions = pd.DataFrame([_submission_row(1, 1, date_submitted=3, is_banked=1)])

    result = assessments.assessment_features(submissions, schedule, students, cutoff=10)

    assert _counts(result) == (0, 0, 1)


def test_banked_after_the_cutoff_does_not_yet_cover_the_requirement():
    students = _students(1)
    schedule = pd.DataFrame([_schedule_row(1, date=5)])
    submissions = pd.DataFrame([_submission_row(1, 1, date_submitted=20, is_banked=1)])

    result = assessments.assessment_features(submissions, schedule, students, cutoff=10)

    # Banked after the cutoff doesn't cover the requirement (still
    # missing) and, like a late submission, doesn't count as banked
    # yet either.
    assert _counts(result) == (0, 1, 0)


def test_n_banked_only_counts_banked_work_before_the_cutoff():
    students = _students(1)
    schedule = pd.DataFrame([_schedule_row(1, date=5), _schedule_row(2, date=5)])
    submissions = pd.DataFrame(
        [
            _submission_row(1, 1, date_submitted=3, is_banked=1),  # before cutoff
            _submission_row(1, 2, date_submitted=20, is_banked=1),  # after cutoff
        ]
    )

    result = assessments.assessment_features(submissions, schedule, students, cutoff=10)

    # Only the day-3 banked row counts; the day-20 one does not yet.
    assert _counts(result) == (0, 1, 1)


def test_assessment_without_a_date_is_never_due():
    students = _students(1)
    schedule = pd.DataFrame(
        [
            _schedule_row(1, date=float("nan")),
            _schedule_row(2, date=1),  # a second, dated assessment just anchors a row
        ]
    )
    submissions = pd.DataFrame(
        [
            _submission_row(1, 1, date_submitted=100),
            _submission_row(1, 2, date_submitted=1),
        ]
    )

    result = assessments.assessment_features(submissions, schedule, students, cutoff=10)

    # Assessment 1 has no due date, so it is never missing, regardless
    # of its submission. Assessment 2 was due and submitted on time.
    assert _counts(result) == (1, 0, 0)
