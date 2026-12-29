"""Tests for dropout.assessments. Use tiny made-up tables, never the real data."""

import pandas as pd

from dropout import assessments


def _row(id_student, date, date_submitted, is_banked=0, id_assessment=1):
    return {
        "code_module": "AAA",
        "code_presentation": "2013J",
        "id_student": id_student,
        "id_assessment": id_assessment,
        "date": date,
        "date_submitted": date_submitted,
        "is_banked": is_banked,
    }


def _counts(result):
    row = result.iloc[0]
    return row["n_submitted"], row["n_due_not_submitted"], row["n_banked"]


def test_submission_on_or_after_cutoff_changes_nothing():
    cutoff = 10
    early = pd.DataFrame([_row(1, date=5, date_submitted=10)])
    late = pd.DataFrame([_row(1, date=5, date_submitted=100)])

    result_early = assessments.assessment_features(early, cutoff)
    result_late = assessments.assessment_features(late, cutoff)

    pd.testing.assert_frame_equal(result_early, result_late)
    assert _counts(result_early) == (0, 1, 0)  # due(5) < cutoff, not submitted before it


def test_late_submission_counts_as_not_submitted_before_the_cutoff():
    # Due on day 5, actually submitted on day 8 (late relative to its
    # own due date). At a cutoff before day 8, it must not be counted
    # as submitted.
    rows = pd.DataFrame([_row(1, date=5, date_submitted=8)])

    before_submission = assessments.assessment_features(rows, cutoff=6)
    assert _counts(before_submission) == (0, 1, 0)

    after_submission = assessments.assessment_features(rows, cutoff=9)
    assert _counts(after_submission) == (1, 0, 0)


def test_banked_work_is_neither_submitted_nor_missing():
    rows = pd.DataFrame([_row(1, date=5, date_submitted=3, is_banked=1)])

    result = assessments.assessment_features(rows, cutoff=10)

    assert _counts(result) == (0, 0, 1)


def test_assessment_without_a_date_is_never_due():
    # A second, banked row for the same student/course just forces a
    # row to exist in the result; it is not what the test is about.
    rows = pd.DataFrame(
        [
            _row(1, date=float("nan"), date_submitted=100, id_assessment=1),
            _row(1, date=5, date_submitted=3, is_banked=1, id_assessment=2),
        ]
    )

    result = assessments.assessment_features(rows, cutoff=10)

    assert _counts(result) == (0, 0, 1)
