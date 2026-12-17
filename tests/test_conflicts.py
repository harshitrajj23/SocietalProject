"""Tests for deterministic collision detection including multi-semester faculty collisions."""

from data.models import TimetableEntry
from scheduler.conflict_detector import ConflictDetector


def test_multi_semester_faculty_conflict_detection():
    """Section 34: Detect same faculty assigned simultaneously across different semesters."""
    detector = ConflictDetector()

    # Same faculty on Monday Period 3 in both 3rd Sem and 5th Sem
    entries = [
        TimetableEntry(
            day="Monday",
            period=3,
            semester="3rd",
            section="A",
            course_code="CS301",
            subject="DBMS",
            faculty="Dr. ABC",
            room="CR-301",
            session_type="Theory",
        ),
        TimetableEntry(
            day="Monday",
            period=3,
            semester="5th",
            section="B",
            course_code="CS501",
            subject="Compiler Design",
            faculty="Dr. ABC",
            room="CR-502",
            session_type="Theory",
        ),
    ]

    conflicts = detector.detect_faculty_conflicts(entries)
    assert len(conflicts) == 1
    assert conflicts[0].conflict_type == "FacultyConflict"
    assert conflicts[0].faculty == "Dr. ABC"
    assert conflicts[0].day == "Monday"
    assert conflicts[0].period == 3


def test_classroom_conflict_detection():
    """Section 8: Classroom cannot be assigned to two classes simultaneously."""
    detector = ConflictDetector()

    entries = [
        TimetableEntry(
            day="Tuesday",
            period=2,
            semester="1st",
            section="A",
            course_code="MA101",
            subject="Calculus",
            faculty="Dr. Euler",
            room="CR-101",
            session_type="Theory",
        ),
        TimetableEntry(
            day="Tuesday",
            period=2,
            semester="3rd",
            section="A",
            course_code="CS302",
            subject="OS",
            faculty="Dr. Tanenbaum",
            room="CR-101",
            session_type="Theory",
        ),
    ]

    conflicts = detector.detect_classroom_conflicts(entries)
    assert len(conflicts) == 1
    assert conflicts[0].conflict_type == "ClassroomConflict"
    assert conflicts[0].room == "CR-101"


def test_section_conflict_detection():
    """Section 8: A section cannot attend two subjects at the same time."""
    detector = ConflictDetector()

    entries = [
        TimetableEntry(
            day="Wednesday",
            period=1,
            semester="3rd",
            section="A",
            course_code="CS301",
            subject="DBMS",
            faculty="Dr. ABC",
            room="CR-301",
            session_type="Theory",
        ),
        TimetableEntry(
            day="Wednesday",
            period=1,
            semester="3rd",
            section="A",
            course_code="CS304",
            subject="Data Networks",
            faculty="Dr. XYZ",
            room="CR-302",
            session_type="Theory",
        ),
    ]

    conflicts = detector.detect_section_conflicts(entries)
    assert len(conflicts) == 1
    assert conflicts[0].conflict_type == "SectionConflict"


def test_duplicate_entry_detection():
    """Section 35: Detect identical timetable entries."""
    detector = ConflictDetector()

    e = TimetableEntry(
        day="Monday",
        period=3,
        semester="3rd",
        section="A",
        course_code="CS301",
        subject="DBMS",
        faculty="Dr. ABC",
        room="CR-301",
        session_type="Theory",
    )

    conflicts = detector.detect_duplicate_entries([e, e])
    assert len(conflicts) == 1
    assert conflicts[0].conflict_type == "DuplicateEntryConflict"


def test_sample_data_generation_respects_faculty_availability(monkeypatch):
    """Reproduces availability violation: Dr. Ada Lovelace scheduled on unavailable Monday Period 1."""
    from pathlib import Path
    from unittest.mock import MagicMock
    from config.settings import Settings
    from data.data_normalizer import map_columns
    from data.data_validator import (
        validate_classroom_data,
        validate_faculty_data,
        validate_laboratory_data,
    )
    from data.excel_reader import read_excel_file
    from scheduler.timetable_generator import TimetableGenerator

    # Mock settings with is_api_key_valid=False and clear cache
    mock_settings = Settings(anthropic_api_key="")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setattr("config.settings.get_settings", lambda *args, **kwargs: mock_settings)
    monkeypatch.setattr("scheduler.timetable_generator.get_settings", lambda *args, **kwargs: mock_settings)
    monkeypatch.setattr("scheduler.timetable_repair.get_settings", lambda *args, **kwargs: mock_settings)

    root = Path(__file__).resolve().parent.parent
    df_fac = map_columns(read_excel_file(root / "data/sample_templates/faculty_sample.xlsx"), "faculty")
    faculty_list, _ = validate_faculty_data(df_fac)

    df_cr = map_columns(read_excel_file(root / "data/sample_templates/classroom_sample.xlsx"), "classroom")
    classrooms, _ = validate_classroom_data(df_cr)

    df_lab = map_columns(read_excel_file(root / "data/sample_templates/laboratory_sample.xlsx"), "laboratory")
    laboratories, _ = validate_laboratory_data(df_lab)

    periods = [{"period": p, "start_time": f"{8+p}:00", "end_time": f"{9+p}:00"} for p in range(1, 8)]
    working_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

    generator = TimetableGenerator(
        faculty_list=faculty_list,
        classrooms=classrooms,
        laboratories=laboratories,
        working_days=working_days,
        periods=periods,
        academic_year="2026-2027",
    )

    # Attach mock AI client to confirm OpenAI completion is never called
    mock_ai = MagicMock()
    generator.ai_client = mock_ai
    generator.repairer.ai_client = mock_ai

    tt, val, errs = generator.generate(target_semesters=["1st"])

    # Confirm the test never reaches the OpenAI client
    mock_ai.generate_completion.assert_not_called()

    # Assert that no faculty member is scheduled during an unavailable slot
    availability_conflicts = [c for c in val.hard_conflicts if c.conflict_type == "FacultyAvailabilityConflict"]
    assert len(availability_conflicts) == 0, f"Found availability conflicts: {[c.description for c in availability_conflicts]}"
    assert val.is_valid is True


def test_sample_data_generation_ai_timeout_fallback_respects_availability(monkeypatch):
    """Verify that when OpenAI generation raises APITimeoutError, generator falls back to deterministic planner."""
    from pathlib import Path
    from unittest.mock import MagicMock
    import anthropic
    from config.settings import Settings
    from data.data_normalizer import map_columns
    from data.data_validator import (
        validate_classroom_data,
        validate_faculty_data,
        validate_laboratory_data,
    )
    from data.excel_reader import read_excel_file
    from scheduler.timetable_generator import TimetableGenerator

    mock_settings = Settings(anthropic_api_key="sk-testkey1234567890abcdef1234567890abcdef")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-testkey1234567890abcdef1234567890abcdef")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-testkey1234567890abcdef1234567890abcdef")
    monkeypatch.setattr("config.settings.get_settings", lambda *args, **kwargs: mock_settings)
    monkeypatch.setattr("scheduler.timetable_generator.get_settings", lambda *args, **kwargs: mock_settings)
    monkeypatch.setattr("scheduler.timetable_repair.get_settings", lambda *args, **kwargs: mock_settings)

    root = Path(__file__).resolve().parent.parent
    df_fac = map_columns(read_excel_file(root / "data/sample_templates/faculty_sample.xlsx"), "faculty")
    faculty_list, _ = validate_faculty_data(df_fac)

    df_cr = map_columns(read_excel_file(root / "data/sample_templates/classroom_sample.xlsx"), "classroom")
    classrooms, _ = validate_classroom_data(df_cr)

    df_lab = map_columns(read_excel_file(root / "data/sample_templates/laboratory_sample.xlsx"), "laboratory")
    laboratories, _ = validate_laboratory_data(df_lab)

    periods = [{"period": p, "start_time": f"{8+p}:00", "end_time": f"{9+p}:00"} for p in range(1, 8)]
    working_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

    generator = TimetableGenerator(
        faculty_list=faculty_list,
        classrooms=classrooms,
        laboratories=laboratories,
        working_days=working_days,
        periods=periods,
        academic_year="2026-2027",
    )

    mock_ai = MagicMock()
    mock_ai.generate_completion.side_effect = anthropic.APITimeoutError(request=MagicMock())
    generator.ai_client = mock_ai
    generator.repairer.ai_client = mock_ai

    tt, val, errs = generator.generate(target_semesters=["1st"])

    # Assert fallback occurred: mock was called exactly once
    assert mock_ai.generate_completion.call_count == 1

    # Assert returned timetable has no FacultyAvailabilityConflict and is valid
    availability_conflicts = [c for c in val.hard_conflicts if c.conflict_type == "FacultyAvailabilityConflict"]
    assert len(availability_conflicts) == 0, f"Found availability conflicts: {[c.description for c in availability_conflicts]}"
    assert val.is_valid is True


def test_sample_data_generation_all_four_semesters(monkeypatch):
    """Run sample data for all four semesters ('1st', '3rd', '5th', '7th') and verify constraints."""
    from pathlib import Path
    from unittest.mock import MagicMock
    from config.settings import Settings
    from data.data_normalizer import map_columns
    from data.data_validator import (
        validate_classroom_data,
        validate_faculty_data,
        validate_laboratory_data,
    )
    from data.excel_reader import read_excel_file
    from scheduler.timetable_generator import TimetableGenerator

    mock_settings = Settings(anthropic_api_key="")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setattr("config.settings.get_settings", lambda *args, **kwargs: mock_settings)
    monkeypatch.setattr("scheduler.timetable_generator.get_settings", lambda *args, **kwargs: mock_settings)
    monkeypatch.setattr("scheduler.timetable_repair.get_settings", lambda *args, **kwargs: mock_settings)

    root = Path(__file__).resolve().parent.parent
    df_fac = map_columns(read_excel_file(root / "data/sample_templates/faculty_sample.xlsx"), "faculty")
    faculty_list, _ = validate_faculty_data(df_fac)

    df_cr = map_columns(read_excel_file(root / "data/sample_templates/classroom_sample.xlsx"), "classroom")
    classrooms, _ = validate_classroom_data(df_cr)

    df_lab = map_columns(read_excel_file(root / "data/sample_templates/laboratory_sample.xlsx"), "laboratory")
    laboratories, _ = validate_laboratory_data(df_lab)

    periods = [{"period": p, "start_time": f"{8+p}:00", "end_time": f"{9+p}:00"} for p in range(1, 8)]
    working_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

    generator = TimetableGenerator(
        faculty_list=faculty_list,
        classrooms=classrooms,
        laboratories=laboratories,
        working_days=working_days,
        periods=periods,
        academic_year="2026-2027",
    )

    mock_ai = MagicMock()
    generator.ai_client = mock_ai
    generator.repairer.ai_client = mock_ai

    tt, val, errs = generator.generate(target_semesters=["1st", "3rd", "5th", "7th"])

    mock_ai.generate_completion.assert_not_called()

    # Assertions: no FacultyAvailabilityConflict, no FacultyConflict across semesters, no DuplicateEntry, and val.is_valid is True
    availability_conflicts = [c for c in val.hard_conflicts if c.conflict_type == "FacultyAvailabilityConflict"]
    faculty_conflicts = [c for c in val.hard_conflicts if c.conflict_type == "FacultyConflict"]
    duplicate_conflicts = [c for c in val.hard_conflicts if c.conflict_type in ("DuplicateEntryConflict", "DuplicateEntry")]

    assert len(availability_conflicts) == 0, f"Found availability conflicts: {[c.description for c in availability_conflicts]}"
    assert len(faculty_conflicts) == 0, f"Found faculty conflicts: {[c.description for c in faculty_conflicts]}"
    assert len(duplicate_conflicts) == 0, f"Found duplicate conflicts: {[c.description for c in duplicate_conflicts]}"
    assert val.is_valid is True, f"Timetable validation failed:\n{val.report_text}"


def test_faculty_availability_violation_in_validator_report():
    """Verify that an availability violation is reported in report_text with 'Availability violations: 1' and Status: FAIL."""
    from data.models import Faculty, Timetable, TimetableEntry
    from scheduler.constraint_validator import ConstraintValidator

    faculty_list = [
        Faculty(
            faculty_id="F1",
            name="Dr. Ada Lovelace",
            subject="Programming in C",
            semester="1st",
            section="A",
            required_hours=1,
            max_weekly_workload=18,
            unavailable_slots=["Monday Period 1"],
        ),
    ]
    validator = ConstraintValidator(faculty_list=faculty_list)

    # Schedule faculty in their unavailable slot
    entry = TimetableEntry(
        day="Monday",
        period=1,
        semester="1st",
        section="A",
        course_code="CS101",
        subject="Programming in C",
        faculty="Dr. Ada Lovelace",
        room="CR-101",
        session_type="Theory",
    )
    timetable = Timetable(
        academic_year="2026-2027",
        entries=[entry],
        semesters=["1st"],
    )

    val_result = validator.validate_timetable(timetable)

    assert "Availability violations: 1" in val_result.report_text
    assert "Status: FAIL" in val_result.report_text
    assert val_result.is_valid is False


def test_subject_hours_validation_exact_and_underallocated():
    """Section 12: Verify subject hour check with exact hours (0 discrepancies) and underallocated hours (1 discrepancy)."""
    from data.models import Classroom, Faculty, Timetable, TimetableEntry
    from scheduler.constraint_validator import ConstraintValidator

    faculty = Faculty(
        faculty_id="F1",
        name="Dr. Alan Turing",
        subject="Algorithms",
        semester="3rd",
        section="A",
        required_hours=3,
        max_weekly_workload=18,
    )
    classrooms = [Classroom(room_number="CR-101")]
    validator = ConstraintValidator(faculty_list=[faculty], classrooms=classrooms)

    # Three Theory entries on Monday P3, P4, P5 in CR-101
    entries = [
        TimetableEntry(
            day="Monday",
            period=p,
            semester="3rd",
            section="A",
            course_code="CS301",
            subject="Algorithms",
            faculty="Dr. Alan Turing",
            room="CR-101",
            session_type="Theory",
        )
        for p in [3, 4, 5]
    ]
    timetable = Timetable(
        academic_year="2026-2027",
        entries=entries,
        semesters=["3rd"],
    )

    # 1. Validate full 3 hours: exact match -> PASS, Missing subject hours: 0
    val_full = validator.validate_timetable(timetable)
    assert "Missing subject hours: 0" in val_full.report_text
    hour_conflicts = [c for c in val_full.hard_conflicts if c.conflict_type == "SubjectHourDiscrepancy"]
    assert len(hour_conflicts) == 0
    assert val_full.is_valid is True

    # 2. Remove one entry (now 2 scheduled vs 3 required) -> FAIL, Missing subject hours: 1
    timetable.entries = entries[:2]
    val_removed = validator.validate_timetable(timetable)
    assert "Missing subject hours: 1" in val_removed.report_text
    assert "Status: FAIL" in val_removed.report_text
    assert val_removed.is_valid is False


def test_subject_hours_validation_overallocated():
    """Section 12 & 35: A Faculty with required_hours=3 given 4 hours produces SubjectHourExcess counted under Duplicate allocations."""
    from data.models import Classroom, Faculty, Timetable, TimetableEntry
    from scheduler.constraint_validator import ConstraintValidator

    faculty = Faculty(
        faculty_id="F1",
        name="Dr. Alan Turing",
        subject="Algorithms",
        semester="3rd",
        section="A",
        required_hours=3,
        max_weekly_workload=18,
    )
    classrooms = [Classroom(room_number="CR-101")]
    validator = ConstraintValidator(faculty_list=[faculty], classrooms=classrooms)

    # 4 Theory entries on Monday P1, P2, P3, P4 in CR-101
    entries = [
        TimetableEntry(
            day="Monday",
            period=p,
            semester="3rd",
            section="A",
            course_code="CS301",
            subject="Algorithms",
            faculty="Dr. Alan Turing",
            room="CR-101",
            session_type="Theory",
        )
        for p in [1, 2, 3, 4]
    ]
    timetable = Timetable(
        academic_year="2026-2027",
        entries=entries,
        semesters=["3rd"],
    )

    val_result = validator.validate_timetable(timetable)
    assert "Duplicate allocations: 1" in val_result.report_text
    assert "Missing subject hours: 0" in val_result.report_text
    assert "Workload violations: 0" in val_result.report_text
    assert "Status: FAIL" in val_result.report_text
    assert val_result.is_valid is False



