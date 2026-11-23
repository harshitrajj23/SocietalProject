"""Structured data models using Pydantic.

Defines validated domain entities for faculty, classrooms, laboratories, courses,
slots, timetable entries, conflicts, and validation results.
"""

from __future__ import annotations

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class Faculty(BaseModel):
    """Faculty profile and teaching assignment requirements."""

    faculty_id: str
    name: str
    department: Optional[str] = ""
    designation: Optional[str] = ""
    subject: Optional[str] = ""
    course_code: Optional[str] = ""
    semester: Optional[str] = ""
    section: Optional[str] = ""
    theory_or_lab: str = "Theory"
    required_hours: int = Field(default=0, ge=0)
    max_weekly_workload: int = Field(default=18, ge=1)
    preferred_slots: List[str] = Field(default_factory=list)
    unavailable_slots: List[str] = Field(default_factory=list)


class Classroom(BaseModel):
    """Lecture classroom specifications and availability."""

    room_number: str
    room_name: Optional[str] = ""
    building: Optional[str] = ""
    floor: Optional[str] = ""
    capacity: int = Field(default=60, ge=1)
    room_type: str = "Classroom"
    available_days: List[str] = Field(default_factory=list)
    available_periods: List[int] = Field(default_factory=list)
    department: Optional[str] = ""
    equipment: Optional[str] = ""


class Laboratory(BaseModel):
    """Laboratory room specifications and availability."""

    lab_id: str
    lab_name: str
    room_number: Optional[str] = ""
    capacity: int = Field(default=30, ge=1)
    lab_type: str = "Laboratory"
    equipment: Optional[str] = ""
    department: Optional[str] = ""
    available_days: List[str] = Field(default_factory=list)
    available_periods: List[int] = Field(default_factory=list)
    seats: Optional[int] = None


class Course(BaseModel):
    """Academic course assignment requirement."""

    course_code: str
    course_name: str
    semester: str
    section: str
    subject_type: str = "Theory"  # 'Theory' or 'Lab'
    required_hours: int = Field(default=3, ge=1)
    faculty_id: Optional[str] = None
    faculty_name: Optional[str] = None
    target_capacity: int = 60
    preferred_room: Optional[str] = None
    preferred_lab: Optional[str] = None


class TimeSlot(BaseModel):
    """A discrete scheduling time block."""

    day: str
    period: int
    start_time: str
    end_time: str


class TimetableEntry(BaseModel):
    """A scheduled slot allocation for a semester and section."""

    day: str
    period: int
    start_time: str = ""
    end_time: str = ""
    semester: str
    section: str
    course_code: str
    subject: str
    faculty: str
    room: str
    session_type: str = "Theory"  # 'Theory' or 'Lab'

    def slot_key(self) -> str:
        """Normalized unique key for time and location."""
        return f"{self.day}_{self.period}"


class Timetable(BaseModel):
    """Complete collection of generated timetable allocations."""

    entries: List[TimetableEntry] = Field(default_factory=list)
    academic_year: str = "2026-2027"
    semesters: List[str] = Field(default_factory=list)
    generated_at: Optional[str] = None


class Conflict(BaseModel):
    """Detailed record of a constraint violation."""

    conflict_type: str
    description: str
    day: Optional[str] = None
    period: Optional[int] = None
    semester: Optional[str] = None
    section: Optional[str] = None
    faculty: Optional[str] = None
    room: Optional[str] = None
    severity: str = "HARD"  # 'HARD' or 'SOFT'


class ValidationResult(BaseModel):
    """Overall outcome of deterministic timetable verification."""

    is_valid: bool
    hard_conflicts: List[Conflict] = Field(default_factory=list)
    soft_conflicts: List[Conflict] = Field(default_factory=list)
    summary_counts: Dict[str, int] = Field(default_factory=dict)
    report_text: str = ""
