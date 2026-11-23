"""Tests for iterative timetable repair loop (Section 13)."""

import json
from unittest.mock import MagicMock, patch
import openai
import pytest

from ai.openai_client import TimetableOpenAIClient
from data.models import Classroom, Faculty, Timetable, TimetableEntry
from scheduler.constraint_validator import ConstraintValidator
from scheduler.timetable_repair import TimetableRepairer


@pytest.fixture
def test_setup():
    """Setup standard testing environment for repair."""
    faculty_list = [
        Faculty(faculty_id="F1", name="Dr. Alpha", subject="Math", semester="1st", section="A", required_hours=1, max_weekly_workload=18),
        Faculty(faculty_id="F2", name="Dr. Beta", subject="Physics", semester="3rd", section="A", required_hours=1, max_weekly_workload=18),
    ]
    classrooms = [
        Classroom(room_number="CR-101"),
        Classroom(room_number="CR-102"),
    ]
    validator = ConstraintValidator(faculty_list=faculty_list, classrooms=classrooms, laboratories=[])
    working_days = ["Monday", "Tuesday"]
    periods = [{"period": 1}, {"period": 2}, {"period": 3}]
    return validator, working_days, periods


def test_repair_loop_breaks_once_then_fixes(test_setup, monkeypatch):
    """Verify repair loop when LLM breaks the timetable initially and fixes it on attempt 1."""
    validator, working_days, periods = test_setup
    monkeypatch.setenv("OPENAI_API_KEY", "mock-openai-key-valid-12345")

    # Initial timetable with a room collision: both in CR-101 on Monday Period 1
    conflicting_tt = Timetable(
        academic_year="2026-2027",
        entries=[
            TimetableEntry(
                day="Monday", period=1, semester="1st", section="A",
                course_code="M1", subject="Math", faculty="Dr. Alpha", room="CR-101",
            ),
            TimetableEntry(
                day="Monday", period=1, semester="3rd", section="A",
                course_code="P1", subject="Physics", faculty="Dr. Beta", room="CR-101",
            ),
        ],
    )
    initial_val = validator.validate_timetable(conflicting_tt)
    assert not initial_val.is_valid

    # Mock AI Client to return fixed timetable (Physics moved to CR-102)
    mock_ai = MagicMock(spec=TimetableOpenAIClient)
    fixed_json_response = """
    {
      "academic_year": "2026-2027",
      "entries": [
        {"day": "Monday", "period": 1, "semester": "1st", "section": "A", "course_code": "M1", "subject": "Math", "faculty": "Dr. Alpha", "room": "CR-101", "session_type": "Theory"},
        {"day": "Monday", "period": 1, "semester": "3rd", "section": "A", "course_code": "P1", "subject": "Physics", "faculty": "Dr. Beta", "room": "CR-102", "session_type": "Theory"}
      ]
    }
    """
    mock_ai.generate_completion.return_value = fixed_json_response

    repairer = TimetableRepairer(validator=validator, ai_client=mock_ai, max_attempts=3)
    repaired_tt, final_val, attempts = repairer.repair_timetable(
        initial_timetable=conflicting_tt,
        initial_validation=initial_val,
        working_days=working_days,
        periods=periods,
    )

    assert final_val.is_valid
    assert attempts == 1
    assert "Status: PASS" in final_val.report_text
    assert final_val.summary_counts["Room conflicts"] == 0


def test_repair_loop_never_fixes(test_setup, monkeypatch):
    """Verify repair loop when LLM never resolves conflicts; confirms unresolved status and FAIL."""
    validator, working_days, periods = test_setup
    monkeypatch.setenv("OPENAI_API_KEY", "mock-openai-key-valid-12345")

    conflicting_tt = Timetable(
        academic_year="2026-2027",
        entries=[
            TimetableEntry(
                day="Monday", period=1, semester="1st", section="A",
                course_code="M1", subject="Math", faculty="Dr. Alpha", room="CR-101",
            ),
            TimetableEntry(
                day="Monday", period=1, semester="3rd", section="A",
                course_code="P1", subject="Physics", faculty="Dr. Beta", room="CR-101",
            ),
        ],
    )
    initial_val = validator.validate_timetable(conflicting_tt)

    # Mock AI client that repeatedly returns the exact same unresolved conflict
    mock_ai = MagicMock(spec=TimetableOpenAIClient)
    unresolved_response = """
    {
      "academic_year": "2026-2027",
      "entries": [
        {"day": "Monday", "period": 1, "semester": "1st", "section": "A", "course_code": "M1", "subject": "Math", "faculty": "Dr. Alpha", "room": "CR-101", "session_type": "Theory"},
        {"day": "Monday", "period": 1, "semester": "3rd", "section": "A", "course_code": "P1", "subject": "Physics", "faculty": "Dr. Beta", "room": "CR-101", "session_type": "Theory"}
      ]
    }
    """
    mock_ai.generate_completion.return_value = unresolved_response

    repairer = TimetableRepairer(validator=validator, ai_client=mock_ai, max_attempts=3)

    # Disable heuristic fallback for this test so we purely evaluate unresolved LLM responses
    repairer._heuristic_slot_repair = lambda tt, conflicts, days, periods: tt

    repaired_tt, final_val, attempts = repairer.repair_timetable(
        initial_timetable=conflicting_tt,
        initial_validation=initial_val,
        working_days=working_days,
        periods=periods,
    )

    assert not final_val.is_valid
    assert attempts == 3
    assert "Status: FAIL" in final_val.report_text
