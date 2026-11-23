"""Tests for data validation schemas and data normalization."""

import pandas as pd

from data.data_normalizer import normalize_semester
from data.data_validator import (
    validate_classroom_data,
    validate_faculty_data,
    validate_laboratory_data,
)


def test_semester_normalization():
    """Verify canonical semester normalization ('1st', '3rd', '5th', '7th')."""
    assert normalize_semester("Semester 1") == "1st"
    assert normalize_semester("3rd Sem") == "3rd"
    assert normalize_semester("5") == "5th"
    assert normalize_semester("VII") == "7th" or normalize_semester("7th Semester") == "7th"


def test_faculty_data_validation_missing_name():
    """Verify fatal error when mandatory faculty name column is missing."""
    df_invalid = pd.DataFrame({"department": ["CSE"], "required_hours": [4]})
    faculty_list, issues = validate_faculty_data(df_invalid)
    assert len(faculty_list) == 0
    assert any(issue.is_fatal and "Missing mandatory column" in issue.message for issue in issues)


def test_classroom_data_validation_missing_room():
    """Verify fatal error when room_number is missing."""
    df_invalid = pd.DataFrame({"capacity": [60]})
    classrooms, issues = validate_classroom_data(df_invalid)
    assert len(classrooms) == 0
    assert any(issue.is_fatal for issue in issues)


def test_laboratory_data_validation_valid():
    """Verify parsing valid laboratory DataFrame."""
    df_valid = pd.DataFrame([
        {"lab_id": "L1", "lab_name": "AI Lab", "capacity": 30, "room_number": "LAB-101"}
    ])
    labs, issues = validate_laboratory_data(df_valid)
    assert len(labs) == 1
    assert labs[0].lab_name == "AI Lab"
    assert labs[0].capacity == 30
