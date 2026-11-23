"""Tests for Excel, CSV, and PDF timetable exporters."""

import io
import pandas as pd
import pytest

from data.models import Classroom, Faculty, Laboratory, Timetable, TimetableEntry, ValidationResult
from export.csv_exporter import export_timetable_to_csv
from export.excel_exporter import export_timetable_to_excel
from export.pdf_exporter import export_timetable_to_pdf


@pytest.fixture
def sample_export_data():
    """Create rich timetable fixture for testing exports."""
    entries = [
        TimetableEntry(
            day="Monday", period=1, start_time="09:00", end_time="10:00",
            semester="1st", section="A", course_code="CS101", subject="Programming in C",
            faculty="Dr. Ada Lovelace", room="CR-101", session_type="Theory",
        ),
        TimetableEntry(
            day="Monday", period=2, start_time="10:00", end_time="11:00",
            semester="3rd", section="A", course_code="CS301", subject="Database Systems",
            faculty="Dr. Edgar Codd", room="CR-102", session_type="Theory",
        ),
        TimetableEntry(
            day="Tuesday", period=3, start_time="11:00", end_time="12:00",
            semester="5th", section="A", course_code="CS501", subject="Computer Networks",
            faculty="Dr. Claude Shannon", room="CR-201", session_type="Theory",
        ),
        TimetableEntry(
            day="Wednesday", period=4, start_time="12:00", end_time="13:00",
            semester="7th", section="A", course_code="CS701", subject="AI Lab",
            faculty="Dr. Alan Turing", room="AI Lab", session_type="Lab",
        ),
    ]
    timetable = Timetable(academic_year="2026-2027", entries=entries, semesters=["1st", "3rd", "5th", "7th"])

    faculty_list = [
        Faculty(faculty_id="F1", name="Dr. Ada Lovelace", max_weekly_workload=16),
        Faculty(faculty_id="F2", name="Dr. Edgar Codd", max_weekly_workload=18),
        Faculty(faculty_id="F3", name="Dr. Claude Shannon", max_weekly_workload=16),
        Faculty(faculty_id="F4", name="Dr. Alan Turing", max_weekly_workload=18),
    ]
    classrooms = [
        Classroom(room_number="CR-101", capacity=60),
        Classroom(room_number="CR-102", capacity=60),
        Classroom(room_number="CR-201", capacity=70),
    ]
    laboratories = [
        Laboratory(lab_id="L1", lab_name="AI Lab", capacity=30),
    ]
    validation = ValidationResult(
        is_valid=True,
        summary_counts={"Faculty conflicts": 0, "Room conflicts": 0},
        report_text="VALIDATION RESULT\nStatus: PASS",
    )
    return timetable, validation, faculty_list, classrooms, laboratories


def test_excel_exporter_sheet_names_and_columns(sample_export_data):
    """Section 19: Verify multi-sheet Excel export contains all 8 required worksheets and correct columns."""
    timetable, validation, faculty_list, classrooms, laboratories = sample_export_data

    excel_bytes = export_timetable_to_excel(
        timetable=timetable,
        validation_result=validation,
        faculty_list=faculty_list,
        classrooms=classrooms,
        laboratories=laboratories,
        working_days=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
        periods_count=7,
    )

    excel_file = pd.ExcelFile(io.BytesIO(excel_bytes), engine="openpyxl")
    sheet_names = excel_file.sheet_names

    # Check all 8 worksheets required by Section 19
    expected_sheets = [
        "1st Semester",
        "3rd Semester",
        "5th Semester",
        "7th Semester",
        "Faculty Workload",
        "Room Utilization",
        "Laboratory Utilization",
        "Validation Report",
    ]
    for sheet in expected_sheets:
        assert sheet in sheet_names, f"Expected sheet '{sheet}' missing from Excel export"

    # Check columns in Faculty Workload
    df_workload = pd.read_excel(excel_file, sheet_name="Faculty Workload")
    assert "Faculty Name" in df_workload.columns
    assert "Theory Hours" in df_workload.columns
    assert "Lab Hours" in df_workload.columns
    assert "Total Weekly Hours" in df_workload.columns
    assert "Permitted Max Workload" in df_workload.columns
    assert "Status" in df_workload.columns

    # Check columns in Room Utilization
    df_room = pd.read_excel(excel_file, sheet_name="Room Utilization")
    assert "Room Number" in df_room.columns
    assert "Seating Capacity" in df_room.columns
    assert "Occupied Slots" in df_room.columns
    assert "Utilization Rate (%)" in df_room.columns

    # Check columns in Laboratory Utilization
    df_lab = pd.read_excel(excel_file, sheet_name="Laboratory Utilization")
    assert "Laboratory Name" in df_lab.columns
    assert "Workstation Capacity" in df_lab.columns
    assert "Occupied Slots" in df_lab.columns
    assert "Utilization Rate (%)" in df_lab.columns

    # Check columns in Validation Report
    df_val = pd.read_excel(excel_file, sheet_name="Validation Report")
    assert "Metric" in df_val.columns
    assert "Details" in df_val.columns


def test_csv_exporter_columns_and_formatting(sample_export_data):
    """Verify flat CSV export format and columns."""
    timetable, _, _, _, _ = sample_export_data

    csv_bytes = export_timetable_to_csv(timetable)
    df_csv = pd.read_csv(io.BytesIO(csv_bytes))

    expected_cols = [
        "Academic Year", "Day", "Period", "Start Time", "End Time",
        "Semester", "Section", "Course Code", "Subject", "Faculty", "Room", "Session Type",
    ]
    for col in expected_cols:
        assert col in df_csv.columns, f"Expected column '{col}' missing from CSV export"

    assert len(df_csv) == 4


def test_pdf_exporter_binary_output(sample_export_data):
    """Verify PDF export produces valid PDF binary structure."""
    timetable, _, _, _, _ = sample_export_data

    pdf_bytes = export_timetable_to_pdf(timetable)
    assert pdf_bytes.startswith(b"%PDF"), "PDF binary must begin with '%PDF' magic header"
    assert len(pdf_bytes) > 1000, "PDF export should not be empty"
