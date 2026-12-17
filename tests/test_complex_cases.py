"""Complex combinatorial edge-case tests for scheduling, normalization, repair, and validation."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from unittest.mock import MagicMock, patch

from config.settings import Settings
from data.data_normalizer import map_columns, normalize_semester
from data.data_validator import (
    validate_classroom_data,
    validate_faculty_data,
    validate_laboratory_data,
)
from data.excel_reader import read_excel_file
from data.models import Classroom, Faculty, Laboratory, Timetable, TimetableEntry
from data.sample_datasets import get_complex_constraint_dataset
from scheduler.conflict_detector import ConflictDetector
from scheduler.constraint_validator import ConstraintValidator
from scheduler.feasibility import SECTION_36_PREFIX, check_preflight_feasibility
from scheduler.timetable_generator import TimetableGenerator

ROOT_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = ROOT_DIR / "data" / "sample_templates"


def _offline_settings() -> Settings:
    return Settings(anthropic_api_key="")


def _periods_7():
    return [{"period": p, "start_time": f"{8+p:02d}:00", "end_time": f"{9+p:02d}:00"} for p in range(1, 8)]


def test_complex_constraint_mesh_scheduling_and_room_windows():
    """Verify tight interlocking constraints: room windows, lab maintenance, 4h labs, bridge faculty."""
    faculty_list, classrooms, laboratories = get_complex_constraint_dataset()
    working_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    periods = _periods_7()

    with patch("scheduler.timetable_generator.get_settings", return_value=_offline_settings()), \
         patch("scheduler.timetable_repair.get_settings", return_value=_offline_settings()):
        gen = TimetableGenerator(
            faculty_list=faculty_list,
            classrooms=classrooms,
            laboratories=laboratories,
            working_days=working_days,
            periods=periods,
        )
        tt, val, preflight_errors = gen.generate(["1st", "3rd", "5th", "7th"])

    assert preflight_errors == []
    assert val.is_valid is True, f"Complex schedule failed:\n{val.report_text}"
    assert len(tt.entries) == 128
    assert len(val.hard_conflicts) == 0
    assert len(val.soft_conflicts) == 0

    # Verify strict room/lab availability windows
    for e in tt.entries:
        if e.room == "CR-AUDI":
            assert e.day in ("Monday", "Wednesday", "Friday")
            assert e.period in (1, 2, 3, 4)
        elif e.room == "CR-SEM-1":
            assert e.period in (4, 5, 6, 7)
        elif e.room == "CR-201":
            assert e.day != "Friday"
        elif e.room == "AI & GPU Lab":
            assert e.day in ("Monday", "Wednesday", "Friday")
            assert e.period in (1, 2, 3, 4, 5, 6)
        elif e.room == "Hardware & Networks Lab":
            assert e.day in ("Tuesday", "Thursday", "Friday")
            assert e.period in (2, 3, 4, 5, 6, 7)

    # Verify 4-hour Capstone Project Labs are split into two 2-hour consecutive sessions
    for sec in ("A", "B"):
        cap_entries = [
            e for e in tt.entries
            if e.semester == "7th" and e.section == sec and e.subject == "Capstone Project Lab"
        ]
        assert len(cap_entries) == 4
        by_day = defaultdict(list)
        for e in cap_entries:
            assert e.day != "Friday"  # Dr. Capstone Coordinator is off Fridays
            by_day[e.day].append(e.period)
        assert len(by_day) == 2
        for ps in by_day.values():
            ps_sorted = sorted(ps)
            assert len(ps_sorted) == 2 and ps_sorted[1] == ps_sorted[0] + 1

    # Verify 100% saturated bridge faculty across all 4 semesters has 16 distinct slots and hits preferences
    bridge_slots = [(e.day, e.period) for e in tt.entries if e.faculty == "Prof. Bridge Master"]
    assert len(bridge_slots) == 16
    assert len(set(bridge_slots)) == 16
    assert ("Monday", 1) not in bridge_slots
    assert ("Wednesday", 4) not in bridge_slots
    assert ("Friday", 7) not in bridge_slots

    # Verify narrow-window visiting faculty only teaches Thu P4-7 or Fri
    visiting_slots = [(e.day, e.period) for e in tt.entries if e.faculty == "Dr. Visiting AI Expert"]
    assert len(visiting_slots) == 6
    for day, period in visiting_slots:
        assert day in ("Thursday", "Friday")
        if day == "Thursday":
            assert period >= 4


def test_dirty_messy_excel_alias_normalization_and_end_to_end_pipeline():
    """Ingest non-standard column aliases, mixed semester tokens, and multi-delimiter slots."""
    assert normalize_semester("Semester 1") == "1st"
    assert normalize_semester("Sem-3") == "3rd"
    assert normalize_semester("5th Sem") == "5th"
    assert normalize_semester("7") == "7th"

    df_fac = map_columns(read_excel_file(TEMPLATES_DIR / "complex_dirty_faculty_sample.xlsx"), "faculty")
    faculty_list, fac_issues = validate_faculty_data(df_fac)
    assert not any(i.is_fatal for i in fac_issues)
    assert len(faculty_list) == 42
    assert any(f.theory_or_lab == "Lab" for f in faculty_list)
    assert any(len(f.preferred_slots) > 0 for f in faculty_list)

    df_cr = map_columns(read_excel_file(TEMPLATES_DIR / "complex_classroom_sample.xlsx"), "classroom")
    classrooms, cr_issues = validate_classroom_data(df_cr)
    assert not any(i.is_fatal for i in cr_issues)
    audi = next(c for c in classrooms if c.room_number == "CR-AUDI")
    assert audi.available_periods == [1, 2, 3, 4]

    df_lab = map_columns(read_excel_file(TEMPLATES_DIR / "complex_laboratory_sample.xlsx"), "laboratory")
    laboratories, lab_issues = validate_laboratory_data(df_lab)
    assert not any(i.is_fatal for i in lab_issues)
    gpu_lab = next(l for l in laboratories if l.lab_id == "LAB-GPU")
    assert gpu_lab.available_periods == [1, 2, 3, 4, 5, 6]

    with patch("scheduler.timetable_generator.get_settings", return_value=_offline_settings()), \
         patch("scheduler.timetable_repair.get_settings", return_value=_offline_settings()):
        tt, val, errs = TimetableGenerator(
            faculty_list=faculty_list,
            classrooms=classrooms,
            laboratories=laboratories,
            working_days=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
            periods=_periods_7(),
        ).generate(["1st", "3rd", "5th", "7th"])

    assert errs == []
    assert val.is_valid is True
    assert len(tt.entries) == 128


def test_llm_conflicting_output_triggers_automatic_repair_to_pass():
    """Simulate LLM returning conflicting/unavailable slots and verify repair produces Status: PASS."""
    faculty_list = [
        Faculty(
            faculty_id="F1", name="Dr. Alpha", subject="Algorithms", course_code="CS301",
            semester="3rd", section="A", required_hours=2, max_weekly_workload=16,
            unavailable_slots=["Monday Period 1"],
        ),
        Faculty(
            faculty_id="F2", name="Dr. Beta", subject="Networks", course_code="CS501",
            semester="5th", section="A", required_hours=2, max_weekly_workload=16,
        ),
    ]
    classrooms = [Classroom(room_number="CR-101"), Classroom(room_number="CR-102")]
    active_settings = Settings(anthropic_api_key="sk-ant-api03-mockvalidkey1234567890")

    # LLM returns fenced JSON with BOTH availability violation (Mon P1) and room collision (CR-101)
    flawed_llm_payload = """```json
    {
      "academic_year": "2026-2027",
      "semesters": ["3rd", "5th"],
      "entries": [
        {"day": "Monday", "period": 1, "start_time": "09:00", "end_time": "10:00", "semester": "3rd", "section": "A", "course_code": "CS301", "subject": "Algorithms", "faculty": "Dr. Alpha", "room": "CR-101", "session_type": "Theory"},
        {"day": "Tuesday", "period": 2, "start_time": "10:00", "end_time": "11:00", "semester": "3rd", "section": "A", "course_code": "CS301", "subject": "Algorithms", "faculty": "Dr. Alpha", "room": "CR-101", "session_type": "Theory"},
        {"day": "Monday", "period": 1, "start_time": "09:00", "end_time": "10:00", "semester": "5th", "section": "A", "course_code": "CS501", "subject": "Networks", "faculty": "Dr. Beta", "room": "CR-101", "session_type": "Theory"},
        {"day": "Wednesday", "period": 2, "start_time": "10:00", "end_time": "11:00", "semester": "5th", "section": "A", "course_code": "CS501", "subject": "Networks", "faculty": "Dr. Beta", "room": "CR-102", "session_type": "Theory"}
      ]
    }
    ```"""

    with patch("scheduler.timetable_generator.get_settings", return_value=active_settings), \
         patch("scheduler.timetable_repair.get_settings", return_value=active_settings):
        gen = TimetableGenerator(
            faculty_list=faculty_list,
            classrooms=classrooms,
            laboratories=[],
            working_days=["Monday", "Tuesday", "Wednesday"],
            periods=_periods_7()[:4],
        )
        mock_ai = MagicMock()
        # First call returns flawed plan; repair LLM returns invalid text so heuristic repair runs cleanly
        mock_ai.generate_completion.side_effect = [flawed_llm_payload, "not json"]
        gen.ai_client = mock_ai
        gen.repairer.ai_client = mock_ai

        tt, val, errs = gen.generate(["3rd", "5th"])

    assert errs == []
    assert val.is_valid is True, f"Repair failed:\n{val.report_text}"
    assert "Status: PASS" in val.report_text
    assert len(tt.entries) == 4


def test_llm_truncated_and_empty_responses_fall_back_safely(caplog):
    """Verify truncated JSON or empty LLM entries gracefully fall back to deterministic solver."""
    faculty_list = [
        Faculty(faculty_id="F1", name="Dr. Alpha", subject="Math", course_code="MA101", semester="1st", section="A", required_hours=3),
    ]
    classrooms = [Classroom(room_number="CR-101")]
    active_settings = Settings(anthropic_api_key="sk-ant-api03-mockvalidkey1234567890")

    for bad_output in [
        '{"entries": [{"day": "Monday", "period": 1',
        json.dumps({"academic_year": "2026-2027", "entries": []}),
    ]:
        with patch("scheduler.timetable_generator.get_settings", return_value=active_settings), \
             patch("scheduler.timetable_repair.get_settings", return_value=active_settings):
            gen = TimetableGenerator(
                faculty_list=faculty_list,
                classrooms=classrooms,
                laboratories=[],
                working_days=["Monday", "Tuesday", "Wednesday"],
                periods=_periods_7()[:4],
            )
            mock_ai = MagicMock()
            mock_ai.generate_completion.return_value = bad_output
            gen.ai_client = mock_ai
            gen.repairer.ai_client = mock_ai

            tt, val, errs = gen.generate(["1st"])

        assert errs == []
        assert val.is_valid is True
        assert len(tt.entries) == 3


def test_room_availability_and_soft_nonconsecutive_lab_detection():
    """Verify validator catches room window violations (HARD) and split labs (SOFT)."""
    faculty_list = [
        Faculty(faculty_id="F1", name="Dr. A", subject="Theory X", semester="1st", section="A", required_hours=1),
        Faculty(faculty_id="F2", name="Dr. B", subject="GPU Lab", semester="1st", section="A", theory_or_lab="Lab", required_hours=2),
    ]
    classrooms = [
        Classroom(room_number="CR-AUDI", available_days=["Monday", "Wednesday"], available_periods=[1, 2]),
    ]
    laboratories = [
        Laboratory(lab_id="L1", lab_name="AI & GPU Lab", available_days=["Monday"], available_periods=[1, 2, 3, 4]),
    ]
    entries = [
        # Violates CR-AUDI window (Tuesday P5)
        TimetableEntry(
            day="Tuesday", period=5, semester="1st", section="A",
            course_code="T1", subject="Theory X", faculty="Dr. A", room="CR-AUDI", session_type="Theory",
        ),
        # Lab split into non-consecutive P1 and P4 + P4 violates nothing on Mon, wait let's put P5 on Lab to violate lab period too
        TimetableEntry(
            day="Monday", period=1, semester="1st", section="A",
            course_code="L1", subject="GPU Lab", faculty="Dr. B", room="AI & GPU Lab", session_type="Lab",
        ),
        TimetableEntry(
            day="Monday", period=5, semester="1st", section="A",
            course_code="L1", subject="GPU Lab", faculty="Dr. B", room="AI & GPU Lab", session_type="Lab",
        ),
    ]

    val = ConstraintValidator(faculty_list, classrooms, laboratories).validate_timetable(
        Timetable(entries=entries, semesters=["1st"])
    )
    assert val.is_valid is False
    assert val.summary_counts["Availability violations"] == 2
    assert any(c.conflict_type == "RoomAvailabilityConflict" for c in val.hard_conflicts)
    assert any(c.conflict_type == "LabConsecutivePeriodsViolation" for c in val.soft_conflicts)


def test_zero_slack_boundary_feasibility_and_off_by_one_infeasibility():
    """Verify exact zero-slack schedule passes while 1 hour over fails preflight."""
    unavail_10 = [f"{d} Period {p}" for d in ("Monday", "Tuesday") for p in range(1, 5)] + [
        "Wednesday Period 1", "Wednesday Period 2"
    ]
    # 5 days x 4 periods = 20 slots; 10 unavailable => exactly 10 free slots
    fac_exact = Faculty(
        faculty_id="F1", name="Dr. Exact", subject="Exact Course", semester="1st", section="A",
        required_hours=10, max_weekly_workload=12, unavailable_slots=unavail_10,
    )
    errs_ok = check_preflight_feasibility(
        faculty_list=[fac_exact],
        classrooms=[Classroom(room_number="CR-101")],
        laboratories=[],
        working_days=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
        periods_per_day=4,
    )
    assert errs_ok == []

    # Now require 11 hours with only 10 available slots -> must fail preflight
    fac_over = fac_exact.model_copy(update={"required_hours": 11})
    errs_fail = check_preflight_feasibility(
        faculty_list=[fac_over],
        classrooms=[Classroom(room_number="CR-101")],
        laboratories=[],
        working_days=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
        periods_per_day=4,
    )
    assert len(errs_fail) == 1
    assert errs_fail[0].startswith(SECTION_36_PREFIX)


def test_case_insensitive_and_multi_format_slot_conflict_detection():
    """Verify detector handles case/whitespace mismatches and all unavailable-slot syntaxes."""
    faculty_list = [
        Faculty(
            faculty_id="F1",
            name="Dr. Ada Lovelace",
            subject="Compilers",
            semester="5th",
            section="A",
            required_hours=3,
            unavailable_slots=["monday_1", "TuesdayP3", "Wednesday Period 4", "friday"],
        )
    ]
    entries = [
        TimetableEntry(day="Monday", period=1, semester="5th", section="A", course_code="C1", subject="Compilers", faculty="  dr. ada lovelace ", room="CR-101"),
        TimetableEntry(day="Tuesday", period=3, semester="5th", section="A", course_code="C1", subject="Compilers", faculty="DR. ADA LOVELACE", room="CR-101"),
        TimetableEntry(day="Friday", period=2, semester="5th", section="A", course_code="C1", subject="Compilers", faculty="Dr. Ada Lovelace", room="CR-101"),
    ]
    conflicts = ConflictDetector(faculty_list=faculty_list).detect_availability_conflicts(entries, faculty_list)
    assert len(conflicts) == 3


def test_ui_complex_constraint_mesh_end_to_end():
    """Verify Streamlit UI runs Complex Constraint Mesh cleanly across all view perspectives."""
    from streamlit.testing.v1 import AppTest

    with patch("config.settings.get_settings", return_value=_offline_settings()), \
         patch("scheduler.timetable_generator.get_settings", return_value=_offline_settings()), \
         patch("scheduler.timetable_repair.get_settings", return_value=_offline_settings()):
        at = AppTest.from_file(str(ROOT_DIR / "app.py"), default_timeout=20)
        at.run()
        assert not at.exception

        btn_complex = [b for b in at.button if "Complex Constraint Mesh" in b.label][0]
        btn_complex.click().run()
        assert not at.exception
        assert len(at.session_state["faculty_list"]) == 42

        btn_gen = [b for b in at.button if "Generate Conflict-Free Timetable" in b.label][0]
        btn_gen.click().run()
        assert not at.exception
        assert len(at.session_state["timetable"].entries) == 128
        assert at.session_state["validation_result"].is_valid is True

        for opt in list(at.radio(key="view_mode_radio").options):
            at.radio(key="view_mode_radio").set_value(opt).run()
            assert not at.exception
