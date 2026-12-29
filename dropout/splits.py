"""Chronological train/validation/test splits by presentation.

No student appears in more than one split: a student seen in an
earlier split is removed from every later one, even if they also show
up in a later presentation under a different module.

Pure functions only: no file reading, printing, or plotting.
"""

from __future__ import annotations

import pandas as pd

TRAIN_PRESENTATIONS = ("2013B", "2013J")
VALIDATION_PRESENTATION = "2014B"
TEST_PRESENTATION = "2014J"


def split_students(students: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Three non-overlapping subsets of student-course rows, split by
    the calendar presentation they belong to.
    """
    train = students[students["code_presentation"].isin(TRAIN_PRESENTATIONS)]
    validation_raw = students[students["code_presentation"] == VALIDATION_PRESENTATION]
    test_raw = students[students["code_presentation"] == TEST_PRESENTATION]

    train_ids = set(train["id_student"])
    validation_raw_ids = set(validation_raw["id_student"])

    validation = validation_raw[~validation_raw["id_student"].isin(train_ids)]
    seen_ids = train_ids | validation_raw_ids
    test = test_raw[~test_raw["id_student"].isin(seen_ids)]

    return {"train": train, "validation": validation, "test": test}


def train_and_validation(students: pd.DataFrame) -> pd.DataFrame:
    """Every row from a presentation used in step 5: 2013B, 2013J and
    2014B. 2014J (the locked test presentation) never appears here —
    use this everywhere in step 5, before any other filtering, so the
    test set cannot be touched by mistake.
    """
    return students[students["code_presentation"] != TEST_PRESENTATION]
