"""Tests for Section 36 Pre-Flight Infeasibility Detection.

Verifies that impossible scheduling situations are caught prior to timetable generation
using the exact Section 36 message style:
'Timetable cannot be generated because the available resources are insufficient.'
"""

from data.models import Classroom, Course, Faculty, Laboratory
from scheduler.feasibility import (
    SECTION_36_PREFIX,
    check_preflight_feasibility,
)


def test_feasibility_faculty_workload_exceeds_slots():
    """Section 36: Faculty requires more hours than total weekly teaching slots."""
    fac = Faculty(
        faculty_id="F12",
        name="Dr. Overloaded",
        required_hours=24,
        max_weekly_workload=30,
    )
    # 4 days x 5 periods = 20 slots
    errors = check_preflight_feasibility(
        faculty_list=[fac],
        classrooms=[Classroom(room_number="CR-101")],
        laboratories=[Laboratory(lab_id="L1", lab_name="Lab 1")],
        working_days=["Monday", "Tuesday", "Wednesday", "Thursday"],
        periods_per_day=5,
    )

    assert any(
        err.startswith(SECTION_36_PREFIX) and "Reason: Faculty workload exceeds available slots." in err
        for err in errors
    )
    assert any(
        "Affected entity: Faculty 'Dr. Overloaded' requires 24 hours but only 20 valid teaching slots are available." in err
        for err in errors
    )


def test_feasibility_faculty_workload_exceeds_cap():
    """Section 36: Faculty requires hours exceeding maximum workload limit."""
    fac = Faculty(
        faculty_id="F1",
        name="Dr. Workaholic",
        required_hours=22,
        max_weekly_workload=18,
    )
    # 5 days x 7 periods = 35 slots (slots are plenty, but exceeds 18 workload cap)
    errors = check_preflight_feasibility(
        faculty_list=[fac],
        classrooms=[Classroom(room_number="CR-101")],
        laboratories=[Laboratory(lab_id="L1", lab_name="Lab 1")],
        working_days=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
        periods_per_day=7,
    )

    assert len(errors) == 1
    err = errors[0]
    assert err.startswith(SECTION_36_PREFIX)
    assert "Reason: Faculty workload exceeds permitted workload limit." in err
    assert "Dr. Workaholic" in err
    assert "exceeding their maximum permitted workload of 18 hours" in err


def test_feasibility_insufficient_lab_slots():
    """Section 36: More classes require a laboratory than available lab slots."""
    fac_labs = [
        Faculty(faculty_id="F1", name="Prof. A", subject="Lab 1", theory_or_lab="Lab", required_hours=10),
        Faculty(faculty_id="F2", name="Prof. B", subject="Lab 2", theory_or_lab="Lab", required_hours=10),
    ]
    # 1 lab x 3 days x 5 periods = 15 lab slots total, but 20 lab hours required
    errors = check_preflight_feasibility(
        faculty_list=fac_labs,
        classrooms=[Classroom(room_number="CR-101")],
        laboratories=[Laboratory(lab_id="L1", lab_name="Computer Lab 1")],
        working_days=["Monday", "Tuesday", "Wednesday"],
        periods_per_day=5,
    )

    assert any(
        err.startswith(SECTION_36_PREFIX) and "Reason: More classes require a laboratory than available lab slots." in err
        for err in errors
    )


def test_feasibility_room_capacity_insufficient():
    """Section 36: Room capacity is insufficient for section student count."""
    courses = [
        Course(
            course_code="CS101",
            course_name="Introduction to Computing",
            semester="1st",
            section="A",
            required_hours=3,
            target_capacity=85,
        )
    ]
    classrooms = [Classroom(room_number="CR-101", capacity=60)]

    errors = check_preflight_feasibility(
        faculty_list=[],
        classrooms=classrooms,
        laboratories=[],
        working_days=["Monday", "Tuesday"],
        periods_per_day=5,
        courses=courses,
    )

    assert any(
        err.startswith(SECTION_36_PREFIX) and "Reason: Room capacity is insufficient." in err
        for err in errors
    )
    assert any("requires capacity of 85 students, but maximum classroom capacity is 60" in err for err in errors)


def test_feasibility_unique_lab_contention():
    """Section 36: Two compulsory courses require the same unique laboratory simultaneously beyond capacity."""
    fac_list = [
        Faculty(faculty_id="F1", name="Prof. A", subject="Robotics Lab", semester="3rd", theory_or_lab="Lab", required_hours=12),
        Faculty(faculty_id="F2", name="Prof. B", subject="Robotics Lab Advanced", semester="5th", theory_or_lab="Lab", required_hours=12),
    ]
    # Total required = 24 hours. Single unique lab has 4 days x 5 periods = 20 slots.
    unique_lab = [Laboratory(lab_id="L_ROBOT", lab_name="Robotics Lab")]

    errors = check_preflight_feasibility(
        faculty_list=fac_list,
        classrooms=[Classroom(room_number="CR-101")],
        laboratories=unique_lab,
        working_days=["Monday", "Tuesday", "Wednesday", "Thursday"],
        periods_per_day=5,
    )

    assert any(
        err.startswith(SECTION_36_PREFIX) and "Reason: Two compulsory courses require the same unique laboratory simultaneously." in err
        for err in errors
    )


def test_feasibility_faculty_availability_insufficient():
    """Section 36: Faculty availability is insufficient after accounting for unavailable periods."""
    fac = Faculty(
        faculty_id="F1",
        name="Dr. Busy",
        required_hours=15,
        max_weekly_workload=18,
        unavailable_slots=[
            "Monday Period 1", "Monday Period 2", "Monday Period 3", "Monday Period 4", "Monday Period 5",
            "Tuesday Period 1", "Tuesday Period 2", "Tuesday Period 3", "Tuesday Period 4", "Tuesday Period 5",
        ],
    )
    # Total weekly slots = 4 days x 5 periods = 20 slots. Unavailable = 10 slots. Remaining available = 10 slots.
    # Required = 15 hours > 10 slots.
    errors = check_preflight_feasibility(
        faculty_list=[fac],
        classrooms=[Classroom(room_number="CR-101")],
        laboratories=[],
        working_days=["Monday", "Tuesday", "Wednesday", "Thursday"],
        periods_per_day=5,
    )

    assert any(
        err.startswith(SECTION_36_PREFIX) and "Reason: Faculty availability is insufficient." in err
        for err in errors
    )
