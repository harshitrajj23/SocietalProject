"""CSV timetable exporter module.

Exports flat timetable records with standard formatting for downstream databases.
"""

from __future__ import annotations

from typing import Optional
import pandas as pd

from data.models import Timetable
from utils.logging_config import get_logger

logger = get_logger("csv_exporter")


def export_timetable_to_csv(
    timetable: Timetable, semester: Optional[str] = None
) -> bytes:
    """Serialize timetable entries into CSV byte string.

    Args:
        timetable: Generated Timetable object.
        semester: Optional semester filter (e.g., '3rd').

    Returns:
        bytes: UTF-8 encoded CSV string.
    """
    entries = timetable.entries
    if semester:
        entries = [e for e in entries if e.semester.lower() == semester.lower()]

    rows = [
        {
            "Academic Year": timetable.academic_year,
            "Day": e.day,
            "Period": e.period,
            "Start Time": e.start_time,
            "End Time": e.end_time,
            "Semester": e.semester,
            "Section": e.section,
            "Course Code": e.course_code,
            "Subject": e.subject,
            "Faculty": e.faculty,
            "Room": e.room,
            "Session Type": e.session_type,
        }
        for e in entries
    ]

    df = pd.DataFrame(rows)
    csv_str = df.to_csv(index=False, encoding="utf-8")
    return csv_str.encode("utf-8")
