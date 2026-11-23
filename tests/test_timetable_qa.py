"""Tests for ChatGPT-style timetable Question Answering engine (Section 22, 23, 24)."""

from unittest.mock import MagicMock
import pytest

from ai.openai_client import TimetableOpenAIClient
from chat.timetable_qa import TimetableQAEngine
from data.models import Faculty, Laboratory, Timetable, TimetableEntry


@pytest.fixture
def qa_engine_setup():
    """Build active timetable and QA engine instance."""
    entries = [
        TimetableEntry(
            day="Monday", period=1, start_time="09:00", end_time="10:00",
            semester="1st", section="A", course_code="CS101", subject="Programming in C",
            faculty="Dr. Ada Lovelace", room="CR-101", session_type="Theory",
        ),
        TimetableEntry(
            day="Monday", period=2, start_time="10:00", end_time="11:00",
            semester="1st", section="A", course_code="CS102", subject="Programming Lab",
            faculty="Dr. Ada Lovelace", room="Computer Lab 1", session_type="Lab",
        ),
        TimetableEntry(
            day="Monday", period=2, start_time="10:00", end_time="11:00",
            semester="3rd", section="A", course_code="CS301", subject="Database Systems",
            faculty="Dr. Edgar Codd", room="CR-102", session_type="Theory",
        ),
        TimetableEntry(
            day="Wednesday", period=4, start_time="12:00", end_time="13:00",
            semester="7th", section="A", course_code="CS701", subject="Robotics",
            faculty="Dr. Alan Turing", room="AI & Robotics Lab", session_type="Lab",
        ),
        TimetableEntry(
            day="Friday", period=3, start_time="11:00", end_time="12:00",
            semester="5th", section="A", course_code="CS501", subject="Computer Networks",
            faculty="Dr. Claude Shannon", room="CR-201", session_type="Theory",
        ),
    ]
    tt = Timetable(academic_year="2026-2027", entries=entries, semesters=["1st", "3rd", "5th", "7th"])

    faculty_list = [
        Faculty(faculty_id="F1", name="Dr. Ada Lovelace"),
        Faculty(faculty_id="F2", name="Dr. Edgar Codd"),
        Faculty(faculty_id="F3", name="Dr. Alan Turing"),
        Faculty(faculty_id="F4", name="Dr. Claude Shannon"),
        Faculty(faculty_id="F5", name="Dr. Free Teacher"),
    ]
    laboratories = [
        Laboratory(lab_id="L1", lab_name="Computer Lab 1"),
        Laboratory(lab_id="L2", lab_name="AI & Robotics Lab"),
    ]

    mock_ai = MagicMock(spec=TimetableOpenAIClient)
    engine = TimetableQAEngine(
        timetable=tt,
        faculty_list=faculty_list,
        classrooms=[],
        laboratories=laboratories,
        ai_client=mock_ai,
    )
    return engine, mock_ai


def test_empty_and_whitespace_questions_make_no_api_call(qa_engine_setup):
    """Section 24: Verify empty and whitespace-only questions reject without API call."""
    engine, mock_ai = qa_engine_setup

    ans_empty = engine.ask("")
    assert "Please enter a valid question" in ans_empty
    mock_ai.generate_completion.assert_not_called()

    ans_spaces = engine.ask("      \n\t  ")
    assert "Please enter a valid question" in ans_spaces
    mock_ai.generate_completion.assert_not_called()

    ans_short = engine.ask("hi")
    assert "Please provide more details" in ans_short
    mock_ai.generate_completion.assert_not_called()


def test_qa_who_is_teaching_subject(qa_engine_setup):
    """Section 22: 'Who is teaching DBMS for 3rd semester?'."""
    engine, mock_ai = qa_engine_setup
    answer = engine.ask("Who is teaching Database Systems for 3rd semester?")
    assert "Dr. Edgar Codd" in answer
    assert "Database Systems" in answer
    mock_ai.generate_completion.assert_not_called()


def test_qa_who_is_free_at_time(qa_engine_setup):
    """Section 22: 'Which faculty is free on Monday Period 4?'."""
    engine, mock_ai = qa_engine_setup
    # Period 4 Monday has no classes scheduled in our fixture, so all are free
    answer = engine.ask("Which faculty is free on Monday Period 4?")
    assert "Faculty free on Monday Period 4" in answer
    assert "Dr. Ada Lovelace" in answer
    assert "Dr. Free Teacher" in answer
    mock_ai.generate_completion.assert_not_called()


def test_qa_show_semester_timetable(qa_engine_setup):
    """Section 22: 'Show the timetable for 5th semester.'."""
    engine, mock_ai = qa_engine_setup
    answer = engine.ask("Show the timetable for 5th semester.")
    assert "Timetable for 5th Semester" in answer
    assert "Computer Networks" in answer
    assert "Dr. Claude Shannon" in answer
    mock_ai.generate_completion.assert_not_called()


def test_qa_which_laboratory_used_at_time(qa_engine_setup):
    """Section 22: 'Which laboratory is used on Wednesday Period 4?'."""
    engine, mock_ai = qa_engine_setup
    answer = engine.ask("Which laboratory is used on Wednesday Period 4?")
    assert "AI & Robotics Lab" in answer
    assert "Dr. Alan Turing" in answer
    mock_ai.generate_completion.assert_not_called()


def test_qa_hours_for_faculty(qa_engine_setup):
    """Section 22: 'How many hours is Dr. Ada Lovelace teaching?'."""
    engine, mock_ai = qa_engine_setup
    answer = engine.ask("How many hours is Dr. Ada Lovelace teaching?")
    assert "Workload for Dr. Ada Lovelace" in answer
    assert "Total teaching hours: **2**" in answer
    assert "Theory hours: **1**" in answer
    assert "Laboratory hours: **1**" in answer
    mock_ai.generate_completion.assert_not_called()


def test_qa_classes_in_a_lab(qa_engine_setup):
    """Section 22: 'Show all classes in Computer Lab 1'."""
    engine, mock_ai = qa_engine_setup
    answer = engine.ask("Show all classes in Computer Lab 1")
    assert "Schedule for room/lab 'Computer Lab 1'" in answer
    assert "Programming Lab" in answer
    assert "Dr. Ada Lovelace" in answer
    mock_ai.generate_completion.assert_not_called()
