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
