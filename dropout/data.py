"""Turn the raw OULAD CSV files into clean tables. No downloading here."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

NA_VALUES = "?"
DAILY_CLICKS_CACHE_NAME = "daily_clicks.parquet"
DAILY_CLICKS_COLUMNS = [
    "code_module",
    "code_presentation",
    "id_student",
    "date",
    "sum_click",
]
DAILY_CLICKS_DTYPES = {
    "code_module": "category",
    "code_presentation": "category",
    "id_student": "int64",
    "date": "int64",
    "sum_click": "int64",
}


def load_students(data_dir: Path) -> pd.DataFrame:
    """Merge studentInfo with studentRegistration, one row per student per course."""
    student_info = pd.read_csv(data_dir / "studentInfo.csv", na_values=NA_VALUES)
    student_registration = pd.read_csv(
        data_dir / "studentRegistration.csv", na_values=NA_VALUES
    )
    return student_info.merge(
        student_registration,
        on=["code_module", "code_presentation", "id_student"],
        validate="one_to_one",
    )


def to_daily_clicks(raw: pd.DataFrame) -> pd.DataFrame:
    """Sum sum_click to one row per student, course and day.

    Negative days are activity before the course start and are kept.
    """
    group_columns = ["code_module", "code_presentation", "id_student", "date"]
    return raw.groupby(group_columns, observed=True)["sum_click"].sum().reset_index()


def load_daily_clicks(data_dir: Path) -> pd.DataFrame:
    """Load studentVle, reduce to daily clicks, and cache the result as parquet."""
    cache_path = data_dir / DAILY_CLICKS_CACHE_NAME
    if cache_path.exists():
        return pd.read_parquet(cache_path)

    raw = pd.read_csv(
        data_dir / "studentVle.csv",
        usecols=DAILY_CLICKS_COLUMNS,
        dtype=DAILY_CLICKS_DTYPES,
    )
    daily_clicks = to_daily_clicks(raw)
    daily_clicks.to_parquet(cache_path)
    return daily_clicks
