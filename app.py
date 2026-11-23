"""AI Semester Timetable Generator — Streamlit Web Application.

A production-grade, constraint-aware academic timetable scheduling system powered by
OpenAI GPT models and a deterministic Python validation engine.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from chat.timetable_qa import TimetableQAEngine
from config.settings import (
    get_api_key_missing_message,
    get_settings,
    is_api_key_configured,
)
from data.data_normalizer import map_columns
from data.data_validator import (
    validate_classroom_data,
    validate_faculty_data,
    validate_laboratory_data,
)
from data.excel_reader import read_excel_file
from data.models import Classroom, Faculty, Laboratory
from export.csv_exporter import export_timetable_to_csv
from export.excel_exporter import export_timetable_to_excel
from export.pdf_exporter import export_timetable_to_pdf
from scheduler.timetable_generator import TimetableGenerator
from utils.helpers import calculate_time_slots
from utils.logging_config import setup_logging

logger = setup_logging()

# Page configuration
st.set_page_config(
    page_title="AI Semester Timetable Generator",
    page_icon="📅",
    layout="wide",
    initial_sidebar_state="expanded",
)


def init_session_state() -> None:
    """Initialize persistent session variables."""
    if "faculty_list" not in st.session_state:
        st.session_state.faculty_list = []
    if "classrooms" not in st.session_state:
        st.session_state.classrooms = []
    if "laboratories" not in st.session_state:
        st.session_state.laboratories = []
    if "timetable" not in st.session_state:
        st.session_state.timetable = None
    if "validation_result" not in st.session_state:
        st.session_state.validation_result = None
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "qa_engine" not in st.session_state:
        st.session_state.qa_engine = TimetableQAEngine()


def load_demo_dataset() -> None:
    """Populate session state with standard multi-semester academic fixtures."""
    faculty_data = [
        # 1st Semester
        Faculty(faculty_id="F101", name="Dr. Ada Lovelace", department="CSE", designation="Professor", subject="Programming in C", course_code="CS101", semester="1st", section="A", theory_or_lab="Theory", required_hours=3, max_weekly_workload=16),
        Faculty(faculty_id="F101", name="Dr. Ada Lovelace", department="CSE", designation="Professor", subject="Programming Lab", course_code="CS102", semester="1st", section="A", theory_or_lab="Lab", required_hours=2, max_weekly_workload=16),
        Faculty(faculty_id="F102", name="Dr. Carl Gauss", department="Mathematics", designation="Assoc. Prof", subject="Engineering Math I", course_code="MA101", semester="1st", section="A", theory_or_lab="Theory", required_hours=4, max_weekly_workload=18),
        # 3rd Semester
        Faculty(faculty_id="F103", name="Dr. Edgar Codd", department="CSE", designation="Professor", subject="Database Systems", course_code="CS301", semester="3rd", section="A", theory_or_lab="Theory", required_hours=3, max_weekly_workload=18),
        Faculty(faculty_id="F103", name="Dr. Edgar Codd", department="CSE", designation="Professor", subject="DBMS Lab", course_code="CS302", semester="3rd", section="A", theory_or_lab="Lab", required_hours=2, max_weekly_workload=18),
        Faculty(faculty_id="F104", name="Dr. Andrew Tanenbaum", department="CSE", designation="Professor", subject="Operating Systems", course_code="CS303", semester="3rd", section="A", theory_or_lab="Theory", required_hours=3, max_weekly_workload=18),
        # 5th Semester (Multi-semester overlap test: Dr. Edgar Codd also teaches here)
        Faculty(faculty_id="F103", name="Dr. Edgar Codd", department="CSE", designation="Professor", subject="Data Warehousing", course_code="CS501", semester="5th", section="A", theory_or_lab="Theory", required_hours=3, max_weekly_workload=18),
        Faculty(faculty_id="F105", name="Dr. Claude Shannon", department="CSE", designation="Assoc. Prof", subject="Computer Networks", course_code="CS502", semester="5th", section="A", theory_or_lab="Theory", required_hours=3, max_weekly_workload=16),
        # 7th Semester
        Faculty(faculty_id="F106", name="Dr. Alan Turing", department="CSE", designation="Distinguished Prof", subject="Artificial Intelligence", course_code="CS701", semester="7th", section="A", theory_or_lab="Theory", required_hours=3, max_weekly_workload=18),
        Faculty(faculty_id="F106", name="Dr. Alan Turing", department="CSE", designation="Distinguished Prof", subject="AI & Robotics Lab", course_code="CS702", semester="7th", section="A", theory_or_lab="Lab", required_hours=2, max_weekly_workload=18),
        Faculty(faculty_id="F107", name="Dr. John von Neumann", department="CSE", designation="Professor", subject="Cloud Computing", course_code="CS703", semester="7th", section="A", theory_or_lab="Theory", required_hours=3, max_weekly_workload=18),
    ]

    classroom_data = [
        Classroom(room_number="CR-101", room_name="Lecture Hall 1", building="Aryabhata Block", floor="1st", capacity=60),
        Classroom(room_number="CR-102", room_name="Lecture Hall 2", building="Aryabhata Block", floor="1st", capacity=60),
        Classroom(room_number="CR-201", room_name="Lecture Hall 3", building="Babbage Block", floor="2nd", capacity=70),
        Classroom(room_number="CR-202", room_name="Lecture Hall 4", building="Babbage Block", floor="2nd", capacity=70),
    ]

    lab_data = [
        Laboratory(lab_id="LAB-1", lab_name="Advanced Computing Lab", room_number="LAB-101", capacity=35, lab_type="Computer Lab"),
        Laboratory(lab_id="LAB-2", lab_name="Database & Systems Lab", room_number="LAB-102", capacity=35, lab_type="Database Lab"),
        Laboratory(lab_id="LAB-3", lab_name="AI & Networks Lab", room_number="LAB-201", capacity=30, lab_type="AI Lab"),
    ]

    st.session_state.faculty_list = faculty_data
    st.session_state.classrooms = classroom_data
    st.session_state.laboratories = lab_data
    st.toast("Loaded sample academic dataset for 1st, 3rd, 5th, and 7th Semesters!", icon="✅")


def main() -> None:
    """Render main application UI."""
    init_session_state()
    settings = get_settings()

    # Header (Section 15)
    st.title("📅 AI Semester Timetable Generator")
    st.caption("Intelligent, Constraint-Aware Academic Timetable Scheduling System")

    # API Key Warning from Section 27 if unconfigured
    if not is_api_key_configured():
        st.warning(get_api_key_missing_message(), icon="⚠️")

    # Sidebar Controls (Section 15)
    with st.sidebar:
        st.header("⚙️ Academic Parameters")
        academic_year = st.text_input("Academic Year", value="2026-2027")

        st.subheader("Semesters")
        col_sem1, col_sem2 = st.columns(2)
        with col_sem1:
            sem_1 = st.checkbox("1st Sem", value=True)
            sem_5 = st.checkbox("5th Sem", value=True)
        with col_sem2:
            sem_3 = st.checkbox("3rd Sem", value=True)
            sem_7 = st.checkbox("7th Sem", value=True)

        target_semesters = []
        if sem_1: target_semesters.append("1st")
        if sem_3: target_semesters.append("3rd")
        if sem_5: target_semesters.append("5th")
        if sem_7: target_semesters.append("7th")

        st.subheader("Working Days & Periods")
        working_days = st.multiselect(
            "Working Days",
            options=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            default=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
        )

        num_periods = st.slider("Number of Periods per Day", min_value=4, max_value=8, value=7)
        period_duration = st.select_slider("Period Duration (minutes)", options=[45, 50, 60], value=60)
        lunch_break = st.selectbox("Lunch Break After", options=["Period 3", "Period 4", "None"], index=1)
        lunch_after_period = 4 if lunch_break == "Period 4" else (3 if lunch_break == "Period 3" else 0)

        st.markdown("---")
        st.subheader("🤖 AI Generation Engine")
        openai_model = st.text_input("OpenAI Model", value=settings.openai_model)
        openai_temperature = st.slider("Temperature", min_value=0.0, max_value=1.0, value=settings.openai_temperature, step=0.05)
        max_repair_attempts = st.number_input("Max Repair Attempts", min_value=1, max_value=10, value=settings.max_repair_attempts)

        st.markdown("---")
        st.markdown("### 🧪 Quick Start")
        if st.button("Load Demo Academic Data", use_container_width=True):
            load_demo_dataset()

    # File Upload Area (Section 15 & 16)
    with st.expander("📂 File Upload & Dataset Preview", expanded=len(st.session_state.faculty_list) == 0):
        upload_c1, upload_c2, upload_c3 = st.columns(3)
        with upload_c1:
            st.markdown("##### 1. Faculty Details Excel")
            faculty_file = st.file_uploader("Upload Faculty (.xlsx)", type=["xlsx", "xls"], key="up_fac")
        with upload_c2:
            st.markdown("##### 2. Classroom Details Excel")
            classroom_file = st.file_uploader("Upload Classrooms (.xlsx)", type=["xlsx", "xls"], key="up_cr")
        with upload_c3:
            st.markdown("##### 3. Laboratory Details Excel")
            laboratory_file = st.file_uploader("Upload Laboratories (.xlsx)", type=["xlsx", "xls"], key="up_lab")

        if st.button("📥 Parse & Submit Uploaded Files", use_container_width=True):
            if faculty_file:
                try:
                    df_fac = read_excel_file(faculty_file)
                    df_fac_norm = map_columns(df_fac, "faculty")
                    parsed_fac, fac_issues = validate_faculty_data(df_fac_norm)
                    if fac_issues:
                        for issue in fac_issues:
                            if issue.is_fatal:
                                st.error(str(issue))
                            else:
                                st.warning(str(issue))
                    if parsed_fac:
                        st.session_state.faculty_list = parsed_fac
                        st.success(f"Parsed {len(parsed_fac)} faculty entries.")
                except Exception as exc:
                    st.error(f"Error reading faculty Excel: {exc}")

            if classroom_file:
                try:
                    df_cr = read_excel_file(classroom_file)
                    df_cr_norm = map_columns(df_cr, "classroom")
                    parsed_cr, cr_issues = validate_classroom_data(df_cr_norm)
                    if parsed_cr:
                        st.session_state.classrooms = parsed_cr
                        st.success(f"Parsed {len(parsed_cr)} classrooms.")
                except Exception as exc:
                    st.error(f"Error reading classroom Excel: {exc}")

            if laboratory_file:
                try:
                    df_lab = read_excel_file(laboratory_file)
                    df_lab_norm = map_columns(df_lab, "laboratory")
                    parsed_lab, lab_issues = validate_laboratory_data(df_lab_norm)
                    if parsed_lab:
                        st.session_state.laboratories = parsed_lab
                        st.success(f"Parsed {len(parsed_lab)} laboratories.")
                except Exception as exc:
                    st.error(f"Error reading laboratory Excel: {exc}")

        # Data Preview Metrics (Section 16)
        if st.session_state.faculty_list:
            st.markdown("---")
            m1, m2, m3, m4, m5 = st.columns(5)
            fac_count = len({f.name for f in st.session_state.faculty_list})
            cr_count = len(st.session_state.classrooms)
            lab_count = len(st.session_state.laboratories)
            subj_count = len({f.subject for f in st.session_state.faculty_list if f.subject})
            sem_count = len({f.semester for f in st.session_state.faculty_list if f.semester})

            m1.metric("Faculty Members", fac_count)
            m2.metric("Classrooms", cr_count)
            m3.metric("Laboratories", lab_count)
            m4.metric("Subjects / Courses", subj_count)
            m5.metric("Semesters", sem_count)

            with st.container():
                st.markdown("##### 🔍 Normalized Data Tables")
                df_f_preview = pd.DataFrame([f.model_dump() for f in st.session_state.faculty_list])
                st.markdown("**Faculty Assignments**")
                st.dataframe(df_f_preview[["name", "department", "subject", "semester", "section", "theory_or_lab", "required_hours", "max_weekly_workload"]], use_container_width=True)

    # Generate Timetable Action (Section 17)
    st.markdown("### ⚡ Generation Engine")
    can_generate = len(st.session_state.faculty_list) > 0 and len(st.session_state.classrooms) > 0

    if not can_generate:
        st.info("Please upload Excel files or click 'Load Demo Academic Data' in the sidebar to begin.")
    else:
        if st.button("🚀 Generate Conflict-Free Timetable", type="primary", use_container_width=True):
            time_slots = calculate_time_slots(
                start_time_str="09:00",
                period_duration_minutes=period_duration,
                num_periods=num_periods,
                lunch_after_period=lunch_after_period,
                lunch_duration_minutes=45,
            )
            periods_payload = [{"period": p, "start_time": st_time, "end_time": end_time} for p, st_time, end_time in time_slots]

            generator = TimetableGenerator(
                faculty_list=st.session_state.faculty_list,
                classrooms=st.session_state.classrooms,
                laboratories=st.session_state.laboratories,
                working_days=working_days,
                periods=periods_payload,
                academic_year=academic_year,
                openai_model=openai_model,
                openai_temperature=openai_temperature,
                max_repair_attempts=max_repair_attempts,
            )

            progress_bar = st.progress(0.0)
            status_text = st.empty()

            def update_ui_progress(msg: str, val: float) -> None:
                progress_bar.progress(val)
                status_text.info(msg)

            with st.spinner("Executing constraint planning and validation..."):
                timetable, val_result, preflight_errors = generator.generate(
                    target_semesters=target_semesters,
                    progress_callback=update_ui_progress,
                )

            progress_bar.empty()
            status_text.empty()

            if preflight_errors:
                st.error("❌ Pre-flight Infeasibility Check Failed:")
                for err in preflight_errors:
                    st.error(f"• {err}")
            else:
                st.session_state.timetable = timetable
                st.session_state.validation_result = val_result
                st.session_state.qa_engine.update_context(timetable)
                st.session_state.qa_engine.faculty_list = st.session_state.faculty_list
                st.session_state.qa_engine.classrooms = st.session_state.classrooms
                st.session_state.qa_engine.laboratories = st.session_state.laboratories

                if val_result.is_valid:
                    st.success("🎉 Timetable Generated and Verified Successfully (0 Conflicts)!", icon="✅")
                else:
                    st.warning("⚠️ Timetable generated with unresolved constraints.", icon="⚠️")

    # Display Timetable Views and Features (Section 18, 19, 20, 21, 22)
    if st.session_state.timetable and st.session_state.timetable.entries:
        tt = st.session_state.timetable
        val = st.session_state.validation_result

        tab_grid, tab_workload, tab_util, tab_chat, tab_val = st.tabs([
            "📅 Timetable Grid",
            "👨‍🏫 Faculty Workload",
            "🏢 Room & Lab Utilization",
            "💬 Timetable Q&A Chat",
            "📋 Validation Report",
        ])

        with tab_grid:
            col_filter1, col_filter2 = st.columns(2)
            available_semesters = sorted(list({e.semester for e in tt.entries}))
            with col_filter1:
                sel_sem = st.selectbox("Select Semester", options=available_semesters, index=0)
            available_sections = sorted(list({e.section for e in tt.entries if e.semester == sel_sem})) or ["A"]
            with col_filter2:
                sel_sec = st.selectbox("Select Section", options=available_sections, index=0)

            filtered_entries = [e for e in tt.entries if e.semester == sel_sem and e.section == sel_sec]

            # Build visual timetable grid
            periods_list = sorted(list({e.period for e in filtered_entries})) or list(range(1, num_periods + 1))
            grid_data = {}
            for day in working_days:
                grid_data[day] = {}
                for p in periods_list:
                    match = [e for e in filtered_entries if e.day == day and e.period == p]
                    if match:
                        e = match[0]
                        grid_data[day][f"Period {p}"] = f"📚 {e.subject} ({e.session_type})\n👤 {e.faculty}\n📍 {e.room}"
                    else:
                        grid_data[day][f"Period {p}"] = "— Free —"

            df_grid = pd.DataFrame.from_dict(grid_data, orient="index")
            st.dataframe(df_grid, use_container_width=True, height=350)

            # Export actions (Section 19)
            st.markdown("#### 📥 Export Options")
            exp_c1, exp_c2, exp_c3 = st.columns(3)
            with exp_c1:
                excel_bytes = export_timetable_to_excel(
                    timetable=tt,
                    validation_result=val,
                    faculty_list=st.session_state.faculty_list,
                    classrooms=st.session_state.classrooms,
                    laboratories=st.session_state.laboratories,
                    working_days=working_days,
                    periods_count=num_periods,
                )
                st.download_button(
                    label="📊 Download Full Excel (8 Sheets)",
                    data=excel_bytes,
                    file_name=f"Timetable_{academic_year}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )

            with exp_c2:
                csv_bytes = export_timetable_to_csv(tt, semester=sel_sem)
                st.download_button(
                    label=f"📄 Download CSV ({sel_sem} Sem)",
                    data=csv_bytes,
                    file_name=f"Timetable_{sel_sem}_Sem.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

            with exp_c3:
                pdf_bytes = export_timetable_to_pdf(tt, semester=sel_sem)
                st.download_button(
                    label=f"📑 Download PDF ({sel_sem} Sem)",
                    data=pdf_bytes,
                    file_name=f"Timetable_{sel_sem}_Sem.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )

        # Faculty Workload View (Section 20)
        with tab_workload:
            st.subheader("Faculty Weekly Workload Analysis")
            from export.excel_exporter import _create_workload_dataframe
            df_wl = _create_workload_dataframe(tt.entries, st.session_state.faculty_list)
            st.dataframe(df_wl, use_container_width=True)

        # Room & Lab Utilization (Section 21)
        with tab_util:
            st.subheader("Room & Facility Utilization")
            from export.excel_exporter import _create_lab_utilization_df, _create_room_utilization_df
            total_slots = len(working_days) * num_periods

            st.markdown("##### Lecture Classrooms")
            df_cr_util = _create_room_utilization_df(tt.entries, st.session_state.classrooms, total_slots)
            st.dataframe(df_cr_util, use_container_width=True)

            st.markdown("##### Laboratories")
            df_lab_util = _create_lab_utilization_df(tt.entries, st.session_state.laboratories, total_slots)
            st.dataframe(df_lab_util, use_container_width=True)

        # ChatGPT-style Question Answering (Section 22 & 23)
        with tab_chat:
            st.subheader("💬 Timetable Assistant")
            st.caption("Ask questions about course schedules, faculty allocations, room occupancy, and free periods.")

            for msg in st.session_state.chat_history:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

            user_query = st.chat_input("E.g., Who is teaching Database Systems? Which faculty is free on Monday Period 4?")
            if user_query:
                # Add user query
                st.session_state.chat_history.append({"role": "user", "content": user_query})
                with st.chat_message("user"):
                    st.markdown(user_query)

                # Process answer
                with st.chat_message("assistant"):
                    with st.spinner("Analyzing verified timetable..."):
                        reply = st.session_state.qa_engine.ask(
                            question=user_query,
                            chat_history=st.session_state.chat_history,
                        )
                    st.markdown(reply)
                st.session_state.chat_history.append({"role": "assistant", "content": reply})

        # Validation Report (Section 12)
        with tab_val:
            st.subheader("Deterministic Validation Report")
            if val:
                status_color = "green" if val.is_valid else "red"
                st.markdown(f"**Verification Outcome:** :{status_color}[{'PASS' if val.is_valid else 'FAIL'}]")
                st.code(val.report_text, language="text")


if __name__ == "__main__":
    main()
