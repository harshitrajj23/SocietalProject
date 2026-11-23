"""Intelligent column mapping and data normalization.

Detects column variations (e.g. 'Faculty Name', 'Faculty_Name', 'Name') and normalizes
them into standard canonical field names for Faculty, Classroom, Laboratory, and Course models.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List
import pandas as pd

from utils.logging_config import get_logger

logger = get_logger("data_normalizer")

# Canonical aliases dictionary
COLUMN_ALIASES: Dict[str, Dict[str, List[str]]] = {
    "faculty": {
        "faculty_id": ["faculty_id", "faculty id", "id", "fid", "emp_id", "teacher_id", "fac_id"],
        "name": ["faculty_name", "faculty name", "faculty", "name", "teacher_name", "instructor", "professor", "teacher"],
        "department": ["department", "dept", "branch", "discipline"],
        "designation": ["designation", "desig", "role", "title", "position"],
        "subject": ["subject/course", "subject", "course", "subject_name", "course_name", "paper"],
        "course_code": ["course_code", "course code", "code", "sub_code", "subject_code"],
        "semester": ["semester", "sem", "term", "academic_semester"],
        "section": ["section", "sec", "div", "division", "batch"],
        "theory_or_lab": ["theory/lab", "theory_lab", "type", "subject_type", "session_type", "mode"],
        "required_hours": ["required_hours", "required hours", "hours", "req_hours", "periods", "weekly_hours", "credits"],
        "max_weekly_workload": ["max_weekly_workload", "maximum weekly workload", "max_workload", "max_hours", "workload_limit", "max workload", "workload"],
        "preferred_slots": ["preferred_slots", "preferred slots", "preferred", "preferences"],
        "unavailable_slots": ["unavailable_slots", "unavailable slots", "unavailable", "not_available", "leave", "busy_slots"],
    },
    "classroom": {
        "room_number": ["room_number", "room number", "room_no", "room", "room no", "cr_no", "class_room", "room_id"],
        "room_name": ["room_name", "room name", "name", "classroom", "hall"],
        "building": ["building", "block", "wing"],
        "floor": ["floor", "level"],
        "capacity": ["capacity", "seats", "seating_capacity", "max_students", "room_capacity"],
        "room_type": ["room_type", "type", "category"],
        "available_days": ["available_days", "available days", "days", "working_days"],
        "available_periods": ["available_periods", "available periods", "periods", "slots"],
        "department": ["department", "dept"],
        "equipment": ["equipment", "facilities", "projector"],
    },
    "laboratory": {
        "lab_id": ["lab_id", "lab id", "id", "lid", "lab_code"],
        "lab_name": ["lab_name", "lab name", "laboratory", "name", "lab"],
        "room_number": ["room_number", "room number", "room_no", "room", "lab_room"],
        "capacity": ["capacity", "seats", "seating_capacity", "num_seats", "number of seats"],
        "lab_type": ["laboratory_type", "laboratory type", "lab_type", "type", "category"],
        "equipment": ["equipment", "software", "infrastructure", "tools"],
        "department": ["department", "dept"],
        "available_days": ["available_days", "available days", "days"],
        "available_periods": ["available_periods", "available periods", "periods", "slots"],
        "seats": ["seats", "number of seats", "workstations"],
    },
    "course": {
        "course_code": ["course_code", "course code", "code", "sub_code", "subject_code"],
        "course_name": ["course_name", "course name", "subject", "course", "subject_name", "title"],
        "semester": ["semester", "sem", "term"],
        "section": ["section", "sec", "division"],
        "subject_type": ["subject_type", "type", "theory/lab", "mode"],
        "required_hours": ["required_hours", "hours", "periods", "credits"],
        "faculty_id": ["faculty_id", "faculty id", "fid", "emp_id"],
        "faculty_name": ["faculty_name", "faculty", "name", "teacher"],
        "target_capacity": ["target_capacity", "students", "strength", "capacity"],
    },
}


def _clean_str(val: Any) -> str:
    """Normalize string and remove extra whitespace."""
    if pd.isna(val) or val is None:
        return ""
    return re.sub(r"\s+", " ", str(val)).strip()


def normalize_semester(val: Any) -> str:
    """Map semester representations to canonical format: '1st', '3rd', '5th', '7th'."""
    text = _clean_str(val).lower()
    if not text:
        return ""
    if "1" in text:
        return "1st"
    if "3" in text:
        return "3rd"
    if "5" in text:
        return "5th"
    if "7" in text:
        return "7th"
    return _clean_str(val)


def map_columns(df: pd.DataFrame, entity_type: str) -> pd.DataFrame:
    """Intelligently map dataframe column variations to standard field names.

    Args:
        df: Input pandas DataFrame.
        entity_type: 'faculty', 'classroom', 'laboratory', or 'course'.

    Returns:
        DataFrame with renamed standardized columns.
    """
    if df.empty:
        return df

    alias_map = COLUMN_ALIASES.get(entity_type, {})
    rename_dict: Dict[str, str] = {}

    # Build lookup from cleaned raw column names
    col_lookup = {_clean_str(col).lower(): col for col in df.columns}

    for canonical, aliases in alias_map.items():
        found = False
        for alias in aliases:
            cleaned_alias = alias.lower()
            if cleaned_alias in col_lookup:
                target_col = col_lookup[cleaned_alias]
                if target_col not in rename_dict:
                    rename_dict[target_col] = canonical
                    found = True
                    break
        if not found:
            # Try fuzzy substring or stripped punctuation match
            for raw_col in df.columns:
                sanitized_raw = re.sub(r"[^a-zA-Z0-9]", "", str(raw_col)).lower()
                sanitized_canonical = re.sub(r"[^a-zA-Z0-9]", "", canonical).lower()
                if sanitized_raw == sanitized_canonical and raw_col not in rename_dict:
                    rename_dict[raw_col] = canonical
                    break

    normalized_df = df.rename(columns=rename_dict)
    logger.debug(f"Normalized {entity_type} columns with mapping: {rename_dict}")
    return normalized_df


def parse_list_field(val: Any) -> List[str]:
    """Parse comma, semicolon, or newline separated strings into a list of strings."""
    if pd.isna(val) or not val:
        return []
    if isinstance(val, (list, tuple)):
        return [str(v).strip() for v in val if str(v).strip()]
    parts = re.split(r"[,;\n|]+", str(val))
    return [p.strip() for p in parts if p.strip()]


def parse_int_field(val: Any, default: int = 0) -> int:
    """Safely convert any value to int with a safe fallback."""
    if pd.isna(val) or val is None or val == "":
        return default
    try:
        return int(float(val))
    except (ValueError, TypeError):
        return default
