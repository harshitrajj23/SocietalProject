"""Tests for Section 32: LLM Prompt Design."""

from ai.timetable_prompt import (
    SYSTEM_PROMPT,
    build_planning_user_prompt,
    build_repair_user_prompt,
)
from data.models import Classroom, Conflict, Faculty, Laboratory


def test_system_prompt_section_32_compliance():
    """Section 32: Verify system prompt contains all required instructions."""
    assert "You are an expert university academic timetable planner." in SYSTEM_PROMPT
    assert "HARD CONSTRAINTS" in SYSTEM_PROMPT
    assert "SOFT CONSTRAINTS" in SYSTEM_PROMPT
    assert "USE ONLY SUPPLIED ENTITIES" in SYSTEM_PROMPT
    assert "Never invent" in SYSTEM_PROMPT
    assert "Zero tolerance" in SYSTEM_PROMPT.lower() or "ZERO TOLERANCE" in SYSTEM_PROMPT


def test_build_planning_user_prompt():
    """Verify context assembly for planning prompt."""
    faculty_list = [Faculty(faculty_id="F1", name="Dr. Smith", subject="Math")]
    classrooms = [Classroom(room_number="CR-101")]
    laboratories = [Laboratory(lab_id="L1", lab_name="Lab 1")]

    prompt = build_planning_user_prompt(
        faculty_list=faculty_list,
        classrooms=classrooms,
        laboratories=laboratories,
        working_days=["Monday", "Tuesday"],
        periods=[{"period": 1}],
        target_semesters=["1st", "3rd"],
    )

    assert "Dr. Smith" in prompt
    assert "CR-101" in prompt
    assert "Lab 1" in prompt
    assert "target_semesters" in prompt


def test_build_repair_user_prompt():
    """Verify focused payload assembly for repair prompt."""
    conflicts = [
        Conflict(
            conflict_type="FacultyConflict",
            description="Faculty collision on Monday Period 1",
            day="Monday",
            period=1,
            faculty="Dr. Smith",
        )
    ]
    current_entries = [{"day": "Monday", "period": 1, "faculty": "Dr. Smith"}]

    prompt = build_repair_user_prompt(
        current_entries=current_entries,
        conflicts=conflicts,
        classrooms=[Classroom(room_number="CR-101")],
        laboratories=[],
        working_days=["Monday"],
        periods=[{"period": 1}],
    )

    assert "FacultyConflict" in prompt
    assert "Faculty collision on Monday Period 1" in prompt
    assert "Modify ONLY the conflicting assignments" in prompt
