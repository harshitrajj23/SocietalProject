"""Tests for end-to-end timetable generation, validation report, and multi-semester scheduling."""

from data.models import Classroom, Faculty, Laboratory, Timetable, TimetableEntry
from scheduler.constraint_validator import ConstraintValidator
from scheduler.timetable_generator import TimetableGenerator


def test_conflict_detection_and_validation_report():
    """Section 38: Demonstrate that intentionally conflicting dataset is detected."""
    faculty_list = [
        Faculty(faculty_id="F1", name="Dr. Conflict", subject="OS", required_hours=3, max_weekly_workload=18),
        Faculty(faculty_id="F2", name="Dr. Normal", subject="DBMS", required_hours=3, max_weekly_workload=18),
    ]
    classrooms = [Classroom(room_number="CR-101")]
    laboratories = [Laboratory(lab_id="L1", lab_name="Lab 1")]

    # Intentionally conflicting entries
    bad_entries = [
        TimetableEntry(
            day="Monday", period=1, semester="3rd", section="A",
            course_code="CS301", subject="OS", faculty="Dr. Conflict", room="CR-101",
        ),
        TimetableEntry(
            day="Monday", period=1, semester="5th", section="A",
            course_code="CS501", subject="OS Advanced", faculty="Dr. Conflict", room="CR-101",
        ),
    ]

    tt = Timetable(entries=bad_entries, academic_year="2026-2027", semesters=["3rd", "5th"])
    validator = ConstraintValidator(faculty_list=faculty_list, classrooms=classrooms, laboratories=laboratories)
    val_result = validator.validate_timetable(tt)

    assert not val_result.is_valid
    assert val_result.summary_counts["Faculty conflicts"] >= 1
    assert val_result.summary_counts["Room conflicts"] >= 1
    assert "Status: FAIL" in val_result.report_text


def test_scheduler_generation_single_semester():
    """Test timetable generator and deterministic solver producing valid schedule for single semester."""
    faculty_list = [
        Faculty(faculty_id="F1", name="Prof. Alpha", subject="DBMS", semester="3rd", section="A", required_hours=3, max_weekly_workload=18),
        Faculty(faculty_id="F2", name="Prof. Beta", subject="Algorithms", semester="3rd", section="A", required_hours=3, max_weekly_workload=18),
        Faculty(faculty_id="F3", name="Prof. Gamma", subject="Web Lab", semester="3rd", section="A", theory_or_lab="Lab", required_hours=2, max_weekly_workload=18),
    ]
    classrooms = [Classroom(room_number="CR-101"), Classroom(room_number="CR-102")]
    laboratories = [Laboratory(lab_id="L1", lab_name="Computer Lab 1")]

    generator = TimetableGenerator(
        faculty_list=faculty_list,
        classrooms=classrooms,
        laboratories=laboratories,
        working_days=["Monday", "Tuesday", "Wednesday"],
    )

    timetable, val_result, preflight_errors = generator.generate(target_semesters=["3rd"])

    assert len(preflight_errors) == 0
    assert val_result.is_valid
    assert len(timetable.entries) == 8  # 3 + 3 + 2 = 8 hours
    assert "Status: PASS" in val_result.report_text


def test_generate_all_four_semesters_no_faculty_conflicts():
    """Section 2 & 34: Generate across all four semesters (1st, 3rd, 5th, 7th) and assert 0 faculty collisions."""
    faculty_list = [
        # 1st Semester
        Faculty(faculty_id="F101", name="Dr. Ada Lovelace", department="CSE", subject="Programming in C", course_code="CS101", semester="1st", section="A", required_hours=3, max_weekly_workload=16),
        Faculty(faculty_id="F102", name="Dr. Carl Gauss", department="Math", subject="Calculus", course_code="MA101", semester="1st", section="A", required_hours=3, max_weekly_workload=18),
        # 3rd Semester
        Faculty(faculty_id="F103", name="Dr. Edgar Codd", department="CSE", subject="Database Systems", course_code="CS301", semester="3rd", section="A", required_hours=3, max_weekly_workload=18),
        Faculty(faculty_id="F104", name="Dr. Andrew Tanenbaum", department="CSE", subject="Operating Systems", course_code="CS303", semester="3rd", section="A", required_hours=3, max_weekly_workload=18),
        # 5th Semester (Dr. Edgar Codd teaches here too!)
        Faculty(faculty_id="F103", name="Dr. Edgar Codd", department="CSE", subject="Data Warehousing", course_code="CS501", semester="5th", section="A", required_hours=3, max_weekly_workload=18),
        Faculty(faculty_id="F105", name="Dr. Claude Shannon", department="CSE", subject="Computer Networks", course_code="CS502", semester="5th", section="A", required_hours=3, max_weekly_workload=16),
        # 7th Semester
        Faculty(faculty_id="F106", name="Dr. Alan Turing", department="CSE", subject="Artificial Intelligence", course_code="CS701", semester="7th", section="A", required_hours=3, max_weekly_workload=18),
        Faculty(faculty_id="F106", name="Dr. Alan Turing", department="CSE", subject="AI Lab", course_code="CS702", semester="7th", section="A", theory_or_lab="Lab", required_hours=2, max_weekly_workload=18),
    ]

    classrooms = [
        Classroom(room_number="CR-101", capacity=60),
        Classroom(room_number="CR-102", capacity=60),
        Classroom(room_number="CR-201", capacity=70),
        Classroom(room_number="CR-202", capacity=70),
    ]

    laboratories = [
        Laboratory(lab_id="LAB-1", lab_name="Computer Lab 1", capacity=35),
    ]

    working_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    periods = [{"period": p, "start_time": f"{8+p:02d}:00", "end_time": f"{9+p:02d}:00"} for p in range(1, 8)]

    generator = TimetableGenerator(
        faculty_list=faculty_list,
        classrooms=classrooms,
        laboratories=laboratories,
        working_days=working_days,
        periods=periods,
    )

    timetable, val_result, preflight_errors = generator.generate(
        target_semesters=["1st", "3rd", "5th", "7th"]
    )

    assert len(preflight_errors) == 0, f"Expected no preflight errors, got: {preflight_errors}"
    assert val_result.is_valid, f"Expected valid timetable, got conflicts: {val_result.hard_conflicts}"
    assert val_result.summary_counts["Faculty conflicts"] == 0
    assert val_result.summary_counts["Class conflicts"] == 0
    assert val_result.summary_counts["Room conflicts"] == 0
    assert val_result.summary_counts["Laboratory conflicts"] == 0
    assert "Status: PASS" in val_result.report_text

    # Verify all 4 semesters exist in generated timetable entries
    semesters_in_tt = {e.semester for e in timetable.entries}
    assert semesters_in_tt == {"1st", "3rd", "5th", "7th"}

    # Verify cross-semester faculty non-overlap specifically for Dr. Edgar Codd (who teaches in 3rd & 5th Sem)
    codd_slots = [(e.day, e.period) for e in timetable.entries if e.faculty == "Dr. Edgar Codd"]
    assert len(codd_slots) == 6  # 3 hrs (3rd Sem) + 3 hrs (5th Sem) = 6 slots
    assert len(set(codd_slots)) == 6, "Dr. Edgar Codd must never be double-booked across 3rd and 5th semester slots"
