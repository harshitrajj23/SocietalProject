"""Large-scale, multi-section, and stress tests for university timetable generation."""

from __future__ import annotations

import copy
import io
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from chat.timetable_qa import TimetableQAEngine
from config.settings import Settings
from data.data_normalizer import map_columns
from data.data_validator import (
    validate_classroom_data,
    validate_faculty_data,
    validate_laboratory_data,
)
from data.excel_reader import read_excel_file
from data.models import Classroom, Course, Faculty, Laboratory, Timetable, TimetableEntry
from data.sample_datasets import (
    get_campus_enterprise_dataset,
    get_infeasible_stress_dataset,
    get_large_university_dataset,
    get_mega_university_dataset,
)
from export.csv_exporter import export_timetable_to_csv
from export.excel_exporter import export_timetable_to_excel
from export.pdf_exporter import export_timetable_to_pdf
from scheduler.constraint_validator import ConstraintValidator
from scheduler.feasibility import SECTION_36_PREFIX, check_preflight_feasibility
from scheduler.timetable_generator import TimetableGenerator
from scheduler.timetable_repair import TimetableRepairer
from utils.ui_helpers import (
    build_faculty_profile_html,
    build_room_profile_html,
    build_section_stats_html,
    build_timetable_grid_html,
    build_validation_audit_html,
    compute_dataset_summary,
    get_custom_css,
    get_theme_config,
    get_theme_names,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = ROOT_DIR / "data" / "sample_templates"


def _offline_settings() -> Settings:
    return Settings(anthropic_api_key="")


def _build_5day_periods():
    return [{"period": p, "start_time": f"{8+p:02d}:00", "end_time": f"{9+p:02d}:00"} for p in range(1, 8)]


def test_large_university_12_sections_generation_and_validation():
    """Verify full 12-section (1st/3rd/5th/7th x A/B/C), 29-faculty, 72-course scheduling."""
    faculty_list, classrooms, laboratories = get_large_university_dataset()
    assert len(faculty_list) == 72
    assert len({f.name for f in faculty_list}) == 29
    assert len(classrooms) == 12
    assert len(laboratories) == 8

    working_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    periods = _build_5day_periods()

    with patch("scheduler.timetable_generator.get_settings", return_value=_offline_settings()), \
         patch("scheduler.timetable_repair.get_settings", return_value=_offline_settings()):
        gen = TimetableGenerator(
            faculty_list=faculty_list,
            classrooms=classrooms,
            laboratories=laboratories,
            working_days=working_days,
            periods=periods,
            academic_year="2026-2027",
        )
        tt, val, preflight_errors = gen.generate(target_semesters=["1st", "3rd", "5th", "7th"])

    assert preflight_errors == []
    assert val.is_valid is True, f"Expected valid timetable:\n{val.report_text}"
    assert "Status: PASS" in val.report_text
    assert len(tt.entries) == 207
    assert len(val.hard_conflicts) == 0
    assert len(val.soft_conflicts) == 0

    # All 12 (semester, section) combinations must be populated
    sections_covered = {(e.semester, e.section) for e in tt.entries}
    expected_sections = {
        (sem, sec)
        for sem in ("1st", "3rd", "5th", "7th")
        for sec in ("A", "B", "C")
    }
    assert sections_covered == expected_sections

    # Uniform day distribution across Monday-Friday (no empty or severely overloaded days)
    day_counts = Counter(e.day for e in tt.entries)
    assert set(day_counts.keys()) == set(working_days)
    assert min(day_counts.values()) >= 30
    assert max(day_counts.values()) <= 55

    # Theory subjects should be spread across separate days (zero same-day repetition per section)
    subj_day_counts = Counter(
        (e.semester, e.section, e.subject, e.day)
        for e in tt.entries
        if e.session_type == "Theory"
    )
    assert max(subj_day_counts.values()) == 1

    # Verify cross-semester faculty non-overlap and unavailability compliance
    curie_days = {e.day for e in tt.entries if e.faculty == "Dr. Marie Curie"}
    assert "Friday" not in curie_days

    lovelace_slots = {(e.day, e.period) for e in tt.entries if e.faculty == "Dr. Ada Lovelace"}
    assert ("Monday", 1) not in lovelace_slots
    assert ("Friday", 7) not in lovelace_slots

    for cross_fac in ("Dr. Carl Gauss", "Dr. Leonhard Euler", "Dr. Claude Shannon", "Dr. Alan Turing"):
        fac_slots = [(e.day, e.period) for e in tt.entries if e.faculty == cross_fac]
        assert len(fac_slots) == len(set(fac_slots)), f"Double-booking detected for {cross_fac}"


def test_mega_16_sections_6_days_8_periods_stress_generation():
    """Stress test 16 sections across 6 days x 8 periods (~320 weekly hours, including 4h labs)."""
    semesters = ["1st", "3rd", "5th", "7th"]
    sections = ["A", "B", "C", "D"]
    working_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    periods = [{"period": p, "start_time": f"{7+p:02d}:00", "end_time": f"{8+p:02d}:00"} for p in range(1, 9)]

    faculty_list = []
    classrooms = [Classroom(room_number=f"R-{101+i}", capacity=70) for i in range(16)]
    laboratories = [Laboratory(lab_id=f"L-{i+1}", lab_name=f"Mega Lab {i+1}", capacity=40) for i in range(10)]

    # 32 faculty members, each handling ~9-12 hrs across sections
    fac_counter = 0
    total_expected_hours = 0
    for sem in semesters:
        for sec in sections:
            courses = [
                (f"{sem} Core Theory 1", f"TH1_{sem}", "Theory", 4),
                (f"{sem} Core Theory 2", f"TH2_{sem}", "Theory", 4),
                (f"{sem} Applied Math", f"MA_{sem}", "Theory", 4),
                (f"{sem} Systems Elective", f"EL_{sem}", "Theory", 4),
                (f"{sem} Intensive Lab", f"LB_{sem}", "Lab", 4),  # Tests 4-hour lab splitting [2, 2]
            ]
            for subj, code, tol, hrs in courses:
                fac_idx = fac_counter % 32
                fac_counter += 1
                unavail = ["Monday Period 1"] if fac_idx % 4 == 0 else []
                faculty_list.append(
                    Faculty(
                        faculty_id=f"MF-{fac_idx+1:03d}",
                        name=f"Prof. Mega Faculty {fac_idx+1:02d}",
                        department="Engineering",
                        subject=subj,
                        course_code=code,
                        semester=sem,
                        section=sec,
                        theory_or_lab=tol,
                        required_hours=hrs,
                        max_weekly_workload=18,
                        unavailable_slots=unavail,
                    )
                )
                total_expected_hours += hrs

    assert len(faculty_list) == 80
    assert total_expected_hours == 320

    with patch("scheduler.timetable_generator.get_settings", return_value=_offline_settings()), \
         patch("scheduler.timetable_repair.get_settings", return_value=_offline_settings()):
        gen = TimetableGenerator(
            faculty_list=faculty_list,
            classrooms=classrooms,
            laboratories=laboratories,
            working_days=working_days,
            periods=periods,
        )
        tt, val, preflight_errors = gen.generate(target_semesters=semesters)

    assert preflight_errors == []
    assert val.is_valid is True, f"Mega schedule validation failed:\n{val.report_text}"
    assert len(tt.entries) == 320
    assert len(val.hard_conflicts) == 0
    # Verify 4-hour labs were scheduled cleanly as 4 total hours in consecutive pairs
    assert len(val.soft_conflicts) == 0


def test_large_excel_ingestion_validation_and_multi_format_export():
    """Verify reading large Excel templates from disk, generating, and exporting Excel/CSV/PDF."""
    df_fac = map_columns(read_excel_file(TEMPLATES_DIR / "large_faculty_sample.xlsx"), "faculty")
    faculty_list, fac_issues = validate_faculty_data(df_fac)
    assert not any(i.is_fatal for i in fac_issues)
    assert len(faculty_list) == 72

    df_cr = map_columns(read_excel_file(TEMPLATES_DIR / "large_classroom_sample.xlsx"), "classroom")
    classrooms, cr_issues = validate_classroom_data(df_cr)
    assert not any(i.is_fatal for i in cr_issues)
    assert len(classrooms) == 12

    df_lab = map_columns(read_excel_file(TEMPLATES_DIR / "large_laboratory_sample.xlsx"), "laboratory")
    laboratories, lab_issues = validate_laboratory_data(df_lab)
    assert not any(i.is_fatal for i in lab_issues)
    assert len(laboratories) == 8

    working_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    with patch("scheduler.timetable_generator.get_settings", return_value=_offline_settings()), \
         patch("scheduler.timetable_repair.get_settings", return_value=_offline_settings()):
        gen = TimetableGenerator(
            faculty_list=faculty_list,
            classrooms=classrooms,
            laboratories=laboratories,
            working_days=working_days,
            periods=_build_5day_periods(),
        )
        tt, val, errs = gen.generate(["1st", "3rd", "5th", "7th"])

    assert errs == []
    assert val.is_valid is True
    assert len(tt.entries) == 207

    # 1. Excel 8-sheet export verification
    xl_bytes = export_timetable_to_excel(tt, val, faculty_list, classrooms, laboratories, working_days, 7)
    xl = pd.ExcelFile(io.BytesIO(xl_bytes), engine="openpyxl")
    assert len(xl.sheet_names) == 8

    df_wl = pd.read_excel(xl, sheet_name="Faculty Workload")
    assert len(df_wl) == 29
    assert (df_wl["Status"] == "Within Limit").all()
    assert int(df_wl["Total Weekly Hours"].sum()) == 207

    df_rooms = pd.read_excel(xl, sheet_name="Room Utilization")
    assert len(df_rooms) == 12

    df_labs = pd.read_excel(xl, sheet_name="Laboratory Utilization")
    assert len(df_labs) == 8

    df_val = pd.read_excel(xl, sheet_name="Validation Report")
    assert df_val.loc[df_val["Metric"] == "Overall Status", "Details"].iloc[0] == "PASS"

    # 2. CSV export verification
    csv_bytes = export_timetable_to_csv(tt)
    df_csv = pd.read_csv(io.BytesIO(csv_bytes))
    assert len(df_csv) == 207

    # 3. PDF export verification
    pdf_bytes = export_timetable_to_pdf(tt)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 10000


def test_large_scale_conflict_detection_stress():
    """Inject multi-category conflicts across a 207-entry schedule and assert all are detected."""
    faculty_list, classrooms, laboratories = get_large_university_dataset()
    with patch("scheduler.timetable_generator.get_settings", return_value=_offline_settings()), \
         patch("scheduler.timetable_repair.get_settings", return_value=_offline_settings()):
        tt, _, _ = TimetableGenerator(
            faculty_list=faculty_list,
            classrooms=classrooms,
            laboratories=laboratories,
            working_days=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
            periods=_build_5day_periods(),
        ).generate(["1st", "3rd", "5th", "7th"])

    corrupted = copy.deepcopy(tt)
    # 1. Inject duplicate entries (triggers DuplicateEntryConflict, Faculty, Section, Room, SubjectHourExcess)
    for i in range(4):
        corrupted.entries.append(copy.deepcopy(corrupted.entries[i]))

    # 2. Inject cross-semester faculty + classroom collision
    corrupted.entries.append(
        TimetableEntry(
            day="Monday", period=1, semester="7th", section="C",
            course_code="CS999", subject="Extra Seminar",
            faculty="Dr. Carl Gauss", room="CR-101", session_type="Theory",
        )
    )
    # 3. Force a collision by matching an existing entry's exact slot + room + faculty
    first_theory = next(e for e in corrupted.entries if e.session_type == "Theory")
    corrupted.entries.append(
        TimetableEntry(
            day=first_theory.day, period=first_theory.period,
            semester="5th", section="C", course_code="CS888", subject="Collision Course",
            faculty=first_theory.faculty, room=first_theory.room, session_type="Theory",
        )
    )
    # 4. Inject laboratory collision
    first_lab = next(e for e in corrupted.entries if e.session_type == "Lab")
    corrupted.entries.append(
        TimetableEntry(
            day=first_lab.day, period=first_lab.period,
            semester="1st", section="B", course_code="LAB999", subject="Collision Lab",
            faculty="Dr. Adi Shamir", room=first_lab.room, session_type="Lab",
        )
    )
    # 5. Inject faculty availability violation (Dr. Marie Curie on Friday)
    corrupted.entries.append(
        TimetableEntry(
            day="Friday", period=3, semester="1st", section="C",
            course_code="PH101", subject="Applied Physics",
            faculty="Dr. Marie Curie", room="CR-304", session_type="Theory",
        )
    )
    # 6. Drop one entry to trigger SubjectHourDiscrepancy (missing hour)
    corrupted.entries.pop(10)

    validator = ConstraintValidator(faculty_list=faculty_list, classrooms=classrooms, laboratories=laboratories)
    val = validator.validate_timetable(corrupted)

    assert val.is_valid is False
    assert "Status: FAIL" in val.report_text
    assert val.summary_counts["Faculty conflicts"] >= 2
    assert val.summary_counts["Room conflicts"] >= 2
    assert val.summary_counts["Laboratory conflicts"] >= 1
    assert val.summary_counts["Class conflicts"] >= 1
    assert val.summary_counts["Availability violations"] >= 1
    assert val.summary_counts["Duplicate allocations"] >= 4
    assert val.summary_counts["Missing subject hours"] >= 1


def test_large_scale_iterative_repair_stress():
    """Corrupt 10 slots across a 207-entry timetable and verify deterministic repair resolves all."""
    faculty_list, classrooms, laboratories = get_large_university_dataset()
    working_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    periods = _build_5day_periods()

    with patch("scheduler.timetable_generator.get_settings", return_value=_offline_settings()), \
         patch("scheduler.timetable_repair.get_settings", return_value=_offline_settings()):
        tt, _, _ = TimetableGenerator(
            faculty_list=faculty_list,
            classrooms=classrooms,
            laboratories=laboratories,
            working_days=working_days,
            periods=periods,
        ).generate(["1st", "3rd", "5th", "7th"])

    # Corrupt 8 theory entries to collide on Monday Period 2 in CR-101
    corrupted = copy.deepcopy(tt)
    theory_indices = [i for i, e in enumerate(corrupted.entries) if e.session_type == "Theory"]
    for idx in theory_indices[:8]:
        corrupted.entries[idx].day = "Monday"
        corrupted.entries[idx].period = 2
        corrupted.entries[idx].room = "CR-101"

    validator = ConstraintValidator(faculty_list=faculty_list, classrooms=classrooms, laboratories=laboratories)
    initial_val = validator.validate_timetable(corrupted)
    assert initial_val.is_valid is False

    repairer = TimetableRepairer(validator=validator, ai_client=None, max_attempts=10)
    repaired_tt, final_val, attempts = repairer.repair_timetable(
        initial_timetable=corrupted,
        initial_validation=initial_val,
        working_days=working_days,
        periods=periods,
    )

    assert attempts >= 1
    assert final_val.is_valid is True, f"Repair did not converge:\n{final_val.report_text}"
    assert "Status: PASS" in final_val.report_text
    assert len(repaired_tt.entries) == 207


def test_large_infeasible_stress_dataset_detection():
    """Verify Section 36 detects all infeasibility categories on the stress dataset."""
    faculty_list, classrooms, laboratories = get_infeasible_stress_dataset()
    courses = [
        Course(
            course_code="CS990",
            course_name="Large Auditorium Course",
            semester="7th",
            section="A",
            required_hours=3,
            target_capacity=120,
        )
    ]

    errors = check_preflight_feasibility(
        faculty_list=faculty_list,
        classrooms=classrooms,
        laboratories=laboratories,
        working_days=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
        periods_per_day=7,
        courses=courses,
    )

    assert len(errors) >= 5
    assert all(err.startswith(SECTION_36_PREFIX) for err in errors)
    joined = "\n".join(errors)
    assert "Dr. Overloaded Faculty" in joined
    assert "Dr. Constrained Availability" in joined
    assert "laboratory" in joined.lower()
    assert "lecture slots" in joined.lower()
    assert "Room capacity is insufficient" in joined


def test_large_scale_qa_and_ui_helpers():
    """Verify QA lookups and UI HTML builders across the 12-section benchmark timetable."""
    faculty_list, classrooms, laboratories = get_large_university_dataset()
    working_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    periods = _build_5day_periods()

    with patch("scheduler.timetable_generator.get_settings", return_value=_offline_settings()), \
         patch("scheduler.timetable_repair.get_settings", return_value=_offline_settings()):
        tt, val, _ = TimetableGenerator(
            faculty_list=faculty_list,
            classrooms=classrooms,
            laboratories=laboratories,
            working_days=working_days,
            periods=periods,
        ).generate(["1st", "3rd", "5th", "7th"])

    # Dataset summary checks
    summary = compute_dataset_summary(faculty_list, classrooms, laboratories)
    assert summary["faculty_count"] == 29
    assert summary["assignment_count"] == 72
    assert summary["total_hours"] == 207
    assert summary["section_count"] == 12

    # QA engine queries on large dataset
    mock_ai = MagicMock()
    qa = TimetableQAEngine(
        timetable=tt,
        faculty_list=faculty_list,
        classrooms=classrooms,
        laboratories=laboratories,
        ai_client=mock_ai,
    )
    assert "Dr. Edgar Codd" in qa.ask("Who is teaching Database Management Systems?")
    assert "11" in qa.ask("How many hours is Dr. Alan Turing teaching?")
    assert "3rd Semester" in qa.ask("Show timetable for 3rd semester")
    assert "Monday Period 2" in qa.ask("Which faculty is free on Monday Period 2?")
    mock_ai.generate_completion.assert_not_called()

    # HTML Grid & Audit rendering checks
    time_slots = [(p["period"], p["start_time"], p["end_time"]) for p in periods]
    sec_entries = [e for e in tt.entries if e.semester == "3rd" and e.section == "B"]
    grid_html = build_timetable_grid_html(sec_entries, working_days, time_slots, lunch_after_period=4, mode="section")
    assert "<table class='tt-table'>" in grid_html
    assert "LUNCH BREAK" in grid_html
    assert "Data Structures &amp; Algorithms" in grid_html

    fac_entries = [e for e in tt.entries if e.faculty == "Dr. Alan Turing"]
    fac_html = build_timetable_grid_html(fac_entries, working_days, time_slots, mode="faculty")
    assert "5th Sem" in fac_html and "7th Sem" in fac_html

    audit_html = build_validation_audit_html(val)
    assert "ALL HARD CONSTRAINTS SATISFIED (PASS)" in audit_html

    # Profile strips and theme CSS checks
    sec_stats = build_section_stats_html(sec_entries, working_days)
    assert "Theory:" in sec_stats and "Lab:" in sec_stats

    fac_profile = build_faculty_profile_html("Dr. Alan Turing", fac_entries, faculty_list)
    assert "Dr." not in fac_profile or "Tuesday Period 5" in fac_profile
    assert "11/18 hrs/wk" in fac_profile

    room_entries = [e for e in tt.entries if e.room == "CR-101"]
    room_profile = build_room_profile_html("CR-101", room_entries, classrooms, laboratories, 35)
    assert "Aryabhata Block" in room_profile

    for theme_name in get_theme_names():
        cfg = get_theme_config(theme_name)
        assert "bg_grad" in cfg
        css = get_custom_css(theme_name)
        assert "linear-gradient" in css


def test_streamlit_ui_large_dataset_end_to_end():
    """Verify Streamlit UI loads large dataset, switches themes, generates 207 entries, and switches views."""
    from streamlit.testing.v1 import AppTest

    with patch("config.settings.get_settings", return_value=_offline_settings()), \
         patch("scheduler.timetable_generator.get_settings", return_value=_offline_settings()), \
         patch("scheduler.timetable_repair.get_settings", return_value=_offline_settings()):
        at = AppTest.from_file(str(ROOT_DIR / "app.py"), default_timeout=20)
        at.run()
        assert not at.exception

        # Switch through all gradient themes
        for theme_name in list(at.selectbox(key="ui_theme_select").options):
            at.selectbox(key="ui_theme_select").set_value(theme_name).run()
            assert not at.exception

        btn_large = [b for b in at.button if "Large University" in b.label][0]
        btn_large.click().run()
        assert not at.exception
        assert len(at.session_state["faculty_list"]) == 72

        btn_gen = [b for b in at.button if "Generate Conflict-Free Timetable" in b.label][0]
        btn_gen.click().run()
        assert not at.exception
        assert len(at.session_state["timetable"].entries) == 207
        assert at.session_state["validation_result"].is_valid is True

        for opt in list(at.radio(key="view_mode_radio").options):
            at.radio(key="view_mode_radio").set_value(opt).run()
            assert not at.exception

        btn_stress = [b for b in at.button if "Stress Case" in b.label][0]
        btn_stress.click().run()
        btn_gen = [b for b in at.button if "Generate Conflict-Free Timetable" in b.label][0]
        btn_gen.click().run()
        assert not at.exception
        assert len(at.session_state["preflight_errors"]) >= 5

        # Also test Campus Enterprise (40 sections, 280 courses, 800 slots)
        btn_ent = [b for b in at.button if "Campus Enterprise" in b.label][0]
        btn_ent.click().run()
        assert not at.exception
        assert len(at.session_state["faculty_list"]) == 280

        btn_gen = [b for b in at.button if "Generate Conflict-Free Timetable" in b.label][0]
        btn_gen.click().run()
        assert not at.exception
        assert len(at.session_state["timetable"].entries) == 800
        assert at.session_state["validation_result"].is_valid is True


def test_mega_university_24_sections_480_slots_generation():
    """Verify Mega Multi-Department University dataset (24 sections, 168 courses, 480 slots)."""
    faculty_list, classrooms, laboratories = get_mega_university_dataset()
    assert len(faculty_list) == 168
    assert len(classrooms) == 20
    assert len(laboratories) == 12

    working_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    with patch("scheduler.timetable_generator.get_settings", return_value=_offline_settings()), \
         patch("scheduler.timetable_repair.get_settings", return_value=_offline_settings()):
        gen = TimetableGenerator(
            faculty_list=faculty_list,
            classrooms=classrooms,
            laboratories=laboratories,
            working_days=working_days,
            periods=_build_5day_periods(),
        )
        tt, val, errs = gen.generate(["1st", "3rd", "5th", "7th"])

    assert errs == []
    assert val.is_valid is True
    assert len(tt.entries) == 480
    assert len({(e.semester, e.section) for e in tt.entries}) == 24
    assert len(val.hard_conflicts) == 0
    assert len(val.soft_conflicts) == 0
    day_counts = Counter(e.day for e in tt.entries)
    assert min(day_counts.values()) >= 90


def test_campus_enterprise_40_sections_800_slots_and_excel_ingestion():
    """Verify Campus Enterprise Excel templates (40 sections, 280 courses, 800 slots) and LLM budget guard."""
    df_fac = map_columns(read_excel_file(TEMPLATES_DIR / "enterprise_faculty_sample.xlsx"), "faculty")
    faculty_list, fac_issues = validate_faculty_data(df_fac)
    assert not any(i.is_fatal for i in fac_issues)
    assert len(faculty_list) == 280

    df_cr = map_columns(read_excel_file(TEMPLATES_DIR / "enterprise_classroom_sample.xlsx"), "classroom")
    classrooms, cr_issues = validate_classroom_data(df_cr)
    assert not any(i.is_fatal for i in cr_issues)
    assert len(classrooms) == 32

    df_lab = map_columns(read_excel_file(TEMPLATES_DIR / "enterprise_laboratory_sample.xlsx"), "laboratory")
    laboratories, lab_issues = validate_laboratory_data(df_lab)
    assert not any(i.is_fatal for i in lab_issues)
    assert len(laboratories) == 18

    # Also verify get_campus_enterprise_dataset matches and skips doomed single-pass LLM call even if key is set
    active_settings = Settings(anthropic_api_key="sk-ant-api03-testkey1234567890abcdef")
    working_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    with patch("scheduler.timetable_generator.get_settings", return_value=active_settings), \
         patch("scheduler.timetable_repair.get_settings", return_value=active_settings):
        gen = TimetableGenerator(
            faculty_list=faculty_list,
            classrooms=classrooms,
            laboratories=laboratories,
            working_days=working_days,
            periods=_build_5day_periods(),
        )
        mock_ai = MagicMock()
        gen.ai_client = mock_ai
        gen.repairer.ai_client = mock_ai

        tt, val, errs = gen.generate(["1st", "3rd", "5th", "7th"])

    mock_ai.generate_completion.assert_not_called()
    assert errs == []
    assert val.is_valid is True
    assert len(tt.entries) == 800
    assert len({(e.semester, e.section) for e in tt.entries}) == 40
    assert len(val.hard_conflicts) == 0
    assert len(val.soft_conflicts) == 0

    xl_bytes = export_timetable_to_excel(tt, val, faculty_list, classrooms, laboratories, working_days, 7)
    xl = pd.ExcelFile(io.BytesIO(xl_bytes), engine="openpyxl")
    assert len(xl.sheet_names) == 8
    df_wl = pd.read_excel(xl, sheet_name="Faculty Workload")
    assert int(df_wl["Total Weekly Hours"].sum()) == 800
