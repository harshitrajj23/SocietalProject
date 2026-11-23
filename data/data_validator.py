"""Data validation and pre-flight feasibility analysis.

Validates extracted Excel data against mandatory schema requirements and detects
impossible mathematical scheduling constraints before sending problems to the LLM.
"""

from __future__ import annotations

from typing import List, Tuple
import pandas as pd

from data.models import Classroom, Faculty, Laboratory
from utils.logging_config import get_logger

logger = get_logger("data_validator")


class ValidationIssue:
    """Represents a validation warning or error."""

    def __init__(self, category: str, message: str, is_fatal: bool = True) -> None:
        self.category = category
        self.message = message
        self.is_fatal = is_fatal

    def __str__(self) -> str:
        prefix = "ERROR" if self.is_fatal else "WARNING"
        return f"[{prefix}] ({self.category}): {self.message}"


def validate_faculty_data(df: pd.DataFrame) -> Tuple[List[Faculty], List[ValidationIssue]]:
    """Validate normalized faculty DataFrame and instantiate Faculty objects.

    Args:
        df: Normalized faculty DataFrame.

    Returns:
        Tuple of (valid_faculty_list, issues_list).
    """
    issues: List[ValidationIssue] = []
    faculty_list: List[Faculty] = []

    required_cols = {"name"}
    missing = required_cols - set(df.columns)
    if missing:
        issues.append(
            ValidationIssue(
                category="Faculty Schema",
                message=f"Missing mandatory column(s): {', '.join(missing)}",
                is_fatal=True,
            )
        )
        return faculty_list, issues

    for idx, row in df.iterrows():
        name = str(row.get("name", "")).strip()
        if not name or name.lower() in ("nan", "none"):
            continue

        fac_id = str(row.get("faculty_id", "")).strip()
        if not fac_id or fac_id.lower() in ("nan", "none"):
            fac_id = f"F_{idx + 1}"

        try:
            req_hours = int(float(row.get("required_hours", 0)))
        except (ValueError, TypeError):
            req_hours = 0

        try:
            max_workload = int(float(row.get("max_weekly_workload", 18)))
            if max_workload <= 0:
                max_workload = 18
        except (ValueError, TypeError):
            max_workload = 18

        theory_or_lab = str(row.get("theory_or_lab", "Theory")).strip().capitalize()
        if "lab" in theory_or_lab.lower():
            theory_or_lab = "Lab"
        else:
            theory_or_lab = "Theory"

        from data.data_normalizer import normalize_semester, parse_list_field

        semester = normalize_semester(row.get("semester", ""))
        section = str(row.get("section", "")).strip()
        unavail = parse_list_field(row.get("unavailable_slots", ""))
        preferred = parse_list_field(row.get("preferred_slots", ""))

        fac = Faculty(
            faculty_id=fac_id,
            name=name,
            department=str(row.get("department", "")).strip(),
            designation=str(row.get("designation", "")).strip(),
            subject=str(row.get("subject", "")).strip(),
            course_code=str(row.get("course_code", "")).strip(),
            semester=semester,
            section=section,
            theory_or_lab=theory_or_lab,
            required_hours=max(0, req_hours),
            max_weekly_workload=max_workload,
            preferred_slots=preferred,
            unavailable_slots=unavail,
        )
        faculty_list.append(fac)

    if not faculty_list:
        issues.append(
            ValidationIssue(
                category="Faculty Content",
                message="No valid faculty records found in uploaded file.",
                is_fatal=True,
            )
        )

    return faculty_list, issues


def validate_classroom_data(df: pd.DataFrame) -> Tuple[List[Classroom], List[ValidationIssue]]:
    """Validate normalized classroom DataFrame and instantiate Classroom objects.

    Args:
        df: Normalized classroom DataFrame.

    Returns:
        Tuple of (valid_classroom_list, issues_list).
    """
    issues: List[ValidationIssue] = []
    classrooms: List[Classroom] = []

    required_cols = {"room_number"}
    missing = required_cols - set(df.columns)
    if missing:
        issues.append(
            ValidationIssue(
                category="Classroom Schema",
                message=f"Missing mandatory column: room_number (found: {list(df.columns)})",
                is_fatal=True,
            )
        )
        return classrooms, issues

    for idx, row in df.iterrows():
        room_no = str(row.get("room_number", "")).strip()
        if not room_no or room_no.lower() in ("nan", "none"):
            continue

        try:
            capacity = int(float(row.get("capacity", 60)))
            if capacity <= 0:
                capacity = 60
        except (ValueError, TypeError):
            capacity = 60

        from data.data_normalizer import parse_list_field

        avail_days = parse_list_field(row.get("available_days", ""))
        avail_periods_raw = parse_list_field(row.get("available_periods", ""))
        avail_periods = []
        for p in avail_periods_raw:
            try:
                avail_periods.append(int(float(p)))
            except ValueError:
                pass

        cr = Classroom(
            room_number=room_no,
            room_name=str(row.get("room_name", "")).strip() or room_no,
            building=str(row.get("building", "")).strip(),
            floor=str(row.get("floor", "")).strip(),
            capacity=capacity,
            room_type=str(row.get("room_type", "Classroom")).strip() or "Classroom",
            available_days=avail_days,
            available_periods=avail_periods,
            department=str(row.get("department", "")).strip(),
            equipment=str(row.get("equipment", "")).strip(),
        )
        classrooms.append(cr)

    if not classrooms:
        issues.append(
            ValidationIssue(
                category="Classroom Content",
                message="No valid classroom records found in uploaded file.",
                is_fatal=True,
            )
        )

    return classrooms, issues


def validate_laboratory_data(df: pd.DataFrame) -> Tuple[List[Laboratory], List[ValidationIssue]]:
    """Validate normalized laboratory DataFrame and instantiate Laboratory objects.

    Args:
        df: Normalized laboratory DataFrame.

    Returns:
        Tuple of (valid_lab_list, issues_list).
    """
    issues: List[ValidationIssue] = []
    labs: List[Laboratory] = []

    # Can identify by lab_id or lab_name or room_number
    if "lab_id" not in df.columns and "lab_name" not in df.columns and "room_number" not in df.columns:
        issues.append(
            ValidationIssue(
                category="Laboratory Schema",
                message="Laboratory file must contain at least Lab ID, Lab Name, or Room Number.",
                is_fatal=True,
            )
        )
        return labs, issues

    for idx, row in df.iterrows():
        lab_name = str(row.get("lab_name", "")).strip()
        lab_id = str(row.get("lab_id", "")).strip()
        room_no = str(row.get("room_number", "")).strip()

        if not lab_name and not lab_id and not room_no:
            continue

        display_name = lab_name or lab_id or room_no
        actual_id = lab_id or room_no or f"LAB_{idx + 1}"

        try:
            capacity = int(float(row.get("capacity", 30)))
            if capacity <= 0:
                capacity = 30
        except (ValueError, TypeError):
            capacity = 30

        from data.data_normalizer import parse_list_field

        avail_days = parse_list_field(row.get("available_days", ""))
        avail_periods_raw = parse_list_field(row.get("available_periods", ""))
        avail_periods = []
        for p in avail_periods_raw:
            try:
                avail_periods.append(int(float(p)))
            except ValueError:
                pass

        lab = Laboratory(
            lab_id=actual_id,
            lab_name=display_name,
            room_number=room_no,
            capacity=capacity,
            lab_type=str(row.get("lab_type", "Laboratory")).strip() or "Laboratory",
            equipment=str(row.get("equipment", "")).strip(),
            department=str(row.get("department", "")).strip(),
            available_days=avail_days,
            available_periods=avail_periods,
            seats=capacity,
        )
        labs.append(lab)

    if not labs:
        issues.append(
            ValidationIssue(
                category="Laboratory Content",
                message="No valid laboratory records found in uploaded file.",
                is_fatal=True,
            )
        )

    return labs, issues

