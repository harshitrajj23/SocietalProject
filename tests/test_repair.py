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
    assert len(final_val.hard_conflicts) > 0
    assert "DETAILS OF CONFLICTS" in final_val.report_text


def test_mock_attempt_llm_repair_valid_assert_heuristic_not_called(test_setup, monkeypatch):
    """(a) Mock _attempt_llm_repair to return True and make revision valid.

    Assert _heuristic_slot_repair is called 0 times (unittest.mock.patch.object) and
    final result is_valid is True.
    """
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
    assert not initial_val.is_valid

    mock_ai = MagicMock(spec=TimetableOpenAIClient)
    repairer = TimetableRepairer(validator=validator, ai_client=mock_ai, max_attempts=3)

    def side_effect_make_valid(tt, conflicts, days, periods_arg):
        tt.entries = [
            TimetableEntry(
                day="Monday", period=1, semester="1st", section="A",
                course_code="M1", subject="Math", faculty="Dr. Alpha", room="CR-101", session_type="Theory",
            ),
            TimetableEntry(
                day="Monday", period=1, semester="3rd", section="A",
                course_code="P1", subject="Physics", faculty="Dr. Beta", room="CR-102", session_type="Theory",
            ),
        ]
        return True

    with patch.object(repairer, "_attempt_llm_repair", side_effect=side_effect_make_valid) as mock_llm, \
         patch.object(repairer, "_heuristic_slot_repair", side_effect=lambda tt, *args, **kwargs: tt) as mock_heuristic:

        repaired_tt, final_val, attempts = repairer.repair_timetable(
            initial_timetable=conflicting_tt,
            initial_validation=initial_val,
            working_days=working_days,
            periods=periods,
        )

        assert mock_llm.call_count >= 1
        assert mock_heuristic.call_count == 0, (
            f"_heuristic_slot_repair was called {mock_heuristic.call_count} time(s); "
            "expected 0 calls when LLM repair successfully resolves all conflicts."
        )
        assert final_val.is_valid is True


def test_mock_attempt_llm_repair_leaves_conflicts_heuristic_called(test_setup, monkeypatch):
    """(b) Mock _attempt_llm_repair to return True but leave conflicts.

    Assert heuristic is called, and result is_valid is True only if heuristic actually fixes them.
    """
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
    assert not initial_val.is_valid

    # Case 1: Heuristic fixes the remaining conflicts
    mock_ai = MagicMock(spec=TimetableOpenAIClient)
    repairer = TimetableRepairer(validator=validator, ai_client=mock_ai, max_attempts=3)

    # LLM returns True but does not fix conflicts (entries remain conflicting)
    with patch.object(repairer, "_attempt_llm_repair", return_value=True) as mock_llm, \
         patch.object(repairer, "_heuristic_slot_repair", wraps=repairer._heuristic_slot_repair) as spy_heuristic:

        repaired_tt, final_val, attempts = repairer.repair_timetable(
            initial_timetable=conflicting_tt,
            initial_validation=initial_val,
            working_days=working_days,
            periods=periods,
        )

        assert mock_llm.call_count >= 1
        assert spy_heuristic.call_count >= 1, "Heuristic should be called when conflicts remain"
        assert final_val.is_valid is True

    # Case 2: Heuristic cannot fix the conflicts (unresolvable)
    repairer_unfixable = TimetableRepairer(validator=validator, ai_client=mock_ai, max_attempts=2)
    with patch.object(repairer_unfixable, "_attempt_llm_repair", return_value=True), \
         patch.object(repairer_unfixable, "_heuristic_slot_repair", side_effect=lambda tt, *args, **kwargs: tt) as mock_unfixable_heuristic:

        repaired_tt_fail, final_val_fail, attempts_fail = repairer_unfixable.repair_timetable(
            initial_timetable=conflicting_tt,
            initial_validation=initial_val,
            working_days=working_days,
            periods=periods,
        )

        assert mock_unfixable_heuristic.call_count >= 1
        assert final_val_fail.is_valid is False
        assert "Status: FAIL" in final_val_fail.report_text


def test_mock_attempt_llm_repair_json_error_fallback_to_heuristic(test_setup, monkeypatch, caplog):
    """(c) Mock _attempt_llm_repair to raise json.JSONDecodeError.

    Assert heuristic runs, nothing crashes, and no raw model text appears in logs or report.
    """
    import logging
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

    raw_model_garbage = "RAW_UNPARSED_MODEL_RESPONSE_xyz987_UNFENCED"
    mock_ai = MagicMock(spec=TimetableOpenAIClient)
    repairer = TimetableRepairer(validator=validator, ai_client=mock_ai, max_attempts=3)

    with caplog.at_level(logging.INFO), \
         patch.object(repairer, "_attempt_llm_repair", side_effect=json.JSONDecodeError("Expecting value", raw_model_garbage, 0)), \
         patch.object(repairer, "_heuristic_slot_repair", wraps=repairer._heuristic_slot_repair) as spy_heuristic:

        repaired_tt, final_val, attempts = repairer.repair_timetable(
            initial_timetable=conflicting_tt,
            initial_validation=initial_val,
            working_days=working_days,
            periods=periods,
        )

        # Assert heuristic ran and resolved conflicts
        assert spy_heuristic.call_count >= 1
        assert final_val.is_valid is True
        # Assert no raw unparsed model text leaked into logs or report
        assert raw_model_garbage not in caplog.text
        assert raw_model_garbage not in final_val.report_text


def test_mock_attempt_llm_repair_timeout_fallback_to_heuristic(test_setup, monkeypatch, caplog):
    """(d) Mock _attempt_llm_repair to raise openai.APITimeoutError.

    Assert heuristic runs, nothing crashes, and no raw model text appears in logs or report.
    """
    import logging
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

    mock_ai = MagicMock(spec=TimetableOpenAIClient)
    repairer = TimetableRepairer(validator=validator, ai_client=mock_ai, max_attempts=3)

    timeout_err = openai.APITimeoutError(request=MagicMock(url="https://api.openai.com/v1/chat/completions"))

    with caplog.at_level(logging.INFO), \
         patch.object(repairer, "_attempt_llm_repair", side_effect=timeout_err), \
         patch.object(repairer, "_heuristic_slot_repair", wraps=repairer._heuristic_slot_repair) as spy_heuristic:

        repaired_tt, final_val, attempts = repairer.repair_timetable(
            initial_timetable=conflicting_tt,
            initial_validation=initial_val,
            working_days=working_days,
            periods=periods,
        )

        assert spy_heuristic.call_count >= 1
        assert final_val.is_valid is True
        assert "Status: PASS" in final_val.report_text


def test_repair_failure_assert_is_valid_false_and_status_fail(test_setup, monkeypatch):
    """(e) In every case where no valid timetable results, assert is_valid is False and report text contains 'Status: FAIL'."""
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

    mock_ai = MagicMock(spec=TimetableOpenAIClient)
    repairer = TimetableRepairer(validator=validator, ai_client=mock_ai, max_attempts=2)

    # Subcase 1: Heuristic disabled, LLM fails/returns unchanged
    with patch.object(repairer, "_attempt_llm_repair", return_value=False), \
         patch.object(repairer, "_heuristic_slot_repair", side_effect=lambda tt, *args, **kwargs: tt):

        repaired_tt, final_val, attempts = repairer.repair_timetable(
            initial_timetable=conflicting_tt,
            initial_validation=initial_val,
            working_days=working_days,
            periods=periods,
        )

        assert final_val.is_valid is False
        assert "Status: FAIL" in final_val.report_text
        assert len(final_val.hard_conflicts) > 0

    # Subcase 2: LLM raises exception and heuristic cannot fix
    with patch.object(repairer, "_attempt_llm_repair", side_effect=json.JSONDecodeError("err", "doc", 0)), \
         patch.object(repairer, "_heuristic_slot_repair", side_effect=lambda tt, *args, **kwargs: tt):

        repaired_tt, final_val, attempts = repairer.repair_timetable(
            initial_timetable=conflicting_tt,
            initial_validation=initial_val,
            working_days=working_days,
            periods=periods,
        )

        assert final_val.is_valid is False
        assert "Status: FAIL" in final_val.report_text
        assert len(final_val.hard_conflicts) > 0

