"""AI Semester Timetable Generator — Streamlit Web Application.

A production-grade, constraint-aware academic timetable scheduling system powered by
Anthropic Claude models and a deterministic Python validation engine.
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import List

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
from data.sample_datasets import (
    get_campus_enterprise_dataset,
    get_complex_constraint_dataset,
    get_infeasible_stress_dataset,
    get_large_university_dataset,
    get_mega_university_dataset,
    get_standard_demo_dataset,
)
from export.csv_exporter import export_timetable_to_csv
from export.excel_exporter import (
    _create_lab_utilization_df,
    _create_room_utilization_df,
    _create_workload_dataframe,
    export_timetable_to_excel,
)
from export.pdf_exporter import export_timetable_to_pdf
from scheduler.timetable_generator import TimetableGenerator
from utils.helpers import calculate_time_slots
from utils.logging_config import setup_logging
from utils.ui_helpers import (
    DEFAULT_THEME_NAME,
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

logger = setup_logging()

TEMPLATES_DIR = Path(__file__).resolve().parent / "data" / "sample_templates"

# Page configuration
st.set_page_config(
    page_title="AI Semester Timetable Generator",
    page_icon="📅",
    layout="wide",
    initial_sidebar_state="expanded",
)


def init_session_state() -> None:
    """Initialize persistent session variables."""
    defaults = {
        "faculty_list": [],
        "classrooms": [],
        "laboratories": [],
        "timetable": None,
        "validation_result": None,
        "preflight_errors": [],
        "chat_history": [],
        "qa_engine": TimetableQAEngine(),
        "dataset_label": "No Dataset Loaded",
        "pending_question": None,
        "_export_cache": {},
        "ui_theme": DEFAULT_THEME_NAME,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _apply_dataset(
    faculty_data: List[Faculty],
    classroom_data: List[Classroom],
    lab_data: List[Laboratory],
    label: str,
    toast_msg: str,
) -> None:
    """Apply a preset dataset cleanly and reset stale generated schedules."""
    st.session_state.faculty_list = faculty_data
    st.session_state.classrooms = classroom_data
    st.session_state.laboratories = lab_data
    st.session_state.timetable = None
    st.session_state.validation_result = None
    st.session_state.preflight_errors = []
    st.session_state.chat_history = []
    st.session_state.dataset_label = label
    st.session_state._export_cache = {}
    st.toast(toast_msg, icon="✅")


def load_demo_dataset() -> None:
    """Populate session state with the standard 4-semester Section A fixture."""
    fac, cr, lab = get_standard_demo_dataset()
    _apply_dataset(
        fac,
        cr,
        lab,
        label="Standard Demo · 4 Semesters · 11 Courses",
        toast_msg="Loaded Standard Demo dataset (4 semesters, 11 courses).",
    )


def load_large_dataset() -> None:
    """Populate session state with the large 12-section university benchmark dataset."""
    fac, cr, lab = get_large_dataset_cached()
    _apply_dataset(
        fac,
        cr,
        lab,
        label="Large University · 12 Sections · 72 Courses · 207 hrs",
        toast_msg="Loaded Large University Benchmark (12 sections, 29 faculty, 72 courses)!",
    )


def load_mega_dataset() -> None:
    """Populate session state with the Mega 24-section multi-department dataset."""
    fac, cr, lab = get_mega_university_dataset()
    _apply_dataset(
        fac,
        cr,
        lab,
        label="Mega Multi-Dept · 24 Sections · 168 Courses · 480 hrs",
        toast_msg="Loaded Mega Multi-Dept University dataset (24 sections, 168 courses, 480 hrs)!",
    )


def load_enterprise_dataset() -> None:
    """Populate session state with the Campus Enterprise 40-section dataset."""
    fac, cr, lab = get_campus_enterprise_dataset()
    _apply_dataset(
        fac,
        cr,
        lab,
        label="Campus Enterprise · 40 Sections · 280 Courses · 800 hrs",
        toast_msg="Loaded Campus Enterprise dataset (40 sections, 280 courses, 800 weekly hrs)!",
    )


def load_complex_dataset() -> None:
    """Populate session state with the Complex Constraint Mesh dataset."""
    fac, cr, lab = get_complex_constraint_dataset()
    _apply_dataset(
        fac,
        cr,
        lab,
        label="Complex Constraint Mesh · Tight Windows · 4h Labs · Bridge Faculty",
        toast_msg="Loaded Complex Constraint Mesh (restricted room/lab windows, 4h labs, saturated faculty)!",
    )


def get_large_dataset_cached():
    """Return a fresh copy of the large university benchmark dataset."""
    return get_large_university_dataset()


def load_stress_dataset() -> None:
    """Populate session state with an intentionally infeasible dataset to demo conflict checks."""
    fac, cr, lab = get_infeasible_stress_dataset()
    _apply_dataset(
        fac,
        cr,
        lab,
        label="Infeasibility Stress Test · Conflict & Capacity Demo",
        toast_msg="Loaded Infeasibility Stress Test dataset. Click Generate to view Section 36 diagnostics.",
    )


def reset_workspace() -> None:
    """Clear loaded datasets and generated outputs."""
    _apply_dataset([], [], [], label="No Dataset Loaded", toast_msg="Workspace cleared.")


def _render_hero_banner(settings, selected_theme: str) -> None:
    """Render styled top hero banner with gradient typography and status pills."""
    api_ready = is_api_key_configured()
    model_name = html.escape(getattr(settings, "anthropic_model", "claude-opus-5-5"))
    dataset_label = html.escape(st.session_state.dataset_label)

    if api_ready:
        engine_pill = f"<span class='tt-pill tt-pill-green'>● Claude AI Connected ({model_name})</span>"
    else:
        engine_pill = "<span class='tt-pill tt-pill-amber'>● Deterministic Solver Mode (Offline)</span>"

    dataset_pill = f"<span class='tt-pill tt-pill-indigo'>📚 {dataset_label}</span>"
    theme_pill = f"<span class='tt-pill'>🎨 {html.escape(selected_theme)}</span>"

    tt = st.session_state.timetable
    val = st.session_state.validation_result
    right_badge = ""
    if tt and tt.entries and val:
        badge_cls = "tt-pill-green" if val.is_valid else "tt-pill-amber"
        right_badge = (
            f"<div class='tt-pill {badge_cls}' style='font-size:0.82rem;padding:0.42rem 0.95rem;'>"
            f"{'✅ VERIFIED PASS' if val.is_valid else '⚠️ CONFLICTS FOUND'} · "
            f"{len(tt.entries)} Slots · {len({(e.semester, e.section) for e in tt.entries})} Sections"
            "</div>"
        )

    hero_html = (
        "<div class='tt-hero'>"
        "<div class='tt-hero-top'>"
        "<div>"
        "<div class='tt-hero-eyebrow'>Academic Scheduling &amp; Verification Suite</div>"
        "<div style='display:flex;align-items:center;gap:0.55rem;'>"
        "<span style='font-size:1.85rem;line-height:1;'>📅</span>"
        "<span class='tt-hero-title'>AI Semester Timetable Generator</span>"
        "</div>"
        "</div>"
        f"{right_badge}"
        "</div>"
        "<div class='tt-hero-sub'>"
        "Intelligent, Constraint-Aware Multi-Semester Timetable Planning powered by Claude &amp; Deterministic Auditing"
        "</div>"
        "<div class='tt-pill-row'>"
        f"{engine_pill}{dataset_pill}{theme_pill}"
        "</div>"
        "</div>"
    )
    st.markdown(hero_html, unsafe_allow_html=True)


def _render_section_header(title: str) -> None:
    """Render a sleek section header with a gradient accent bar."""
    st.markdown(
        f"<div class='tt-section-hdr'>"
        f"<div class='tt-section-bar'></div>"
        f"<div class='tt-section-title'>{html.escape(title)}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def _render_kpi_cards(items: List[tuple], theme_cfg: dict) -> None:
    """Render responsive HTML KPI card strip with gradient top stripes."""
    stripes = theme_cfg.get("kpi_stripes", ["#6366f1", "#38bdf8", "#a855f7", "#10b981", "#f59e0b"])
    cards = []
    for idx, (label, value, sub) in enumerate(items):
        c1 = stripes[idx % len(stripes)]
        c2 = stripes[(idx + 1) % len(stripes)]
        cards.append(
            f"<div class='kpi-card'>"
            f"<div class='kpi-stripe' style='background:linear-gradient(90deg,{c1},{c2});'></div>"
            f"<div class='kpi-label'>{html.escape(str(label))}</div>"
            f"<div class='kpi-val'>{html.escape(str(value))}</div>"
            f"<div class='kpi-sub'>{html.escape(str(sub))}</div>"
            f"</div>"
        )
    st.markdown(f"<div class='kpi-grid'>{''.join(cards)}</div>", unsafe_allow_html=True)


def _render_template_downloads() -> None:
    """Provide downloadable Standard, Large, Mega, and Enterprise Excel test templates."""
    st.caption(
        "Download any pre-built Excel dataset pack to inspect the schema or upload manually."
    )
    packs = [
        (
            "📘 Standard Demo (11 Courses)",
            [
                ("faculty_sample.xlsx", "📄 faculty_sample.xlsx"),
                ("classroom_sample.xlsx", "📄 classroom_sample.xlsx"),
                ("laboratory_sample.xlsx", "📄 laboratory_sample.xlsx"),
                ("conflicting_sample.xlsx", "⚠️ conflicting_sample.xlsx"),
            ],
        ),
        (
            "🏛️ Large University (12 Sec · 72 Courses)",
            [
                ("large_faculty_sample.xlsx", "🏛️ large_faculty_sample.xlsx"),
                ("large_classroom_sample.xlsx", "🏛️ large_classroom_sample.xlsx"),
                ("large_laboratory_sample.xlsx", "🏛️ large_laboratory_sample.xlsx"),
                ("large_conflicting_sample.xlsx", "⚠️ large_conflicting_sample.xlsx"),
            ],
        ),
        (
            "🏢 Mega Multi-Dept (24 Sec · 168 Courses)",
            [
                ("mega_faculty_sample.xlsx", "🏢 mega_faculty_sample.xlsx"),
                ("mega_classroom_sample.xlsx", "🏢 mega_classroom_sample.xlsx"),
                ("mega_laboratory_sample.xlsx", "🏢 mega_laboratory_sample.xlsx"),
            ],
        ),
        (
            "🌐 Campus Enterprise (40 Sec · 280 Courses)",
            [
                ("enterprise_faculty_sample.xlsx", "🌐 enterprise_faculty_sample.xlsx"),
                ("enterprise_classroom_sample.xlsx", "🌐 enterprise_classroom_sample.xlsx"),
                ("enterprise_laboratory_sample.xlsx", "🌐 enterprise_laboratory_sample.xlsx"),
            ],
        ),
        (
            "🧩 Complex Constraint Mesh & Dirty Schema",
            [
                ("complex_faculty_sample.xlsx", "🧩 complex_faculty_sample.xlsx"),
                ("complex_dirty_faculty_sample.xlsx", "🧪 complex_dirty_faculty_sample.xlsx"),
                ("complex_classroom_sample.xlsx", "🧩 complex_classroom_sample.xlsx"),
                ("complex_laboratory_sample.xlsx", "🧩 complex_laboratory_sample.xlsx"),
            ],
        ),
    ]

    cols = st.columns(2)
    for idx, (title, files) in enumerate(packs):
        with cols[idx % 2]:
            st.markdown(f"**{title}**")
            for fname, label in files:
                fpath = TEMPLATES_DIR / fname
                if fpath.exists():
                    st.download_button(
                        label=label,
                        data=fpath.read_bytes(),
                        file_name=fname,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True,
                        key=f"dl_{fname}",
                    )


def main() -> None:
    """Render main application UI."""
    init_session_state()
    settings = get_settings(reload=True)

    # Sidebar Controls (Section 15) — Theme Selector placed first so CSS renders cleanly
    with st.sidebar:
        st.markdown("### 🎨 Visual Theme")
        theme_names = get_theme_names()
        default_idx = theme_names.index(st.session_state.ui_theme) if st.session_state.ui_theme in theme_names else 0
        selected_theme = st.selectbox(
            "Gradient Theme",
            options=theme_names,
            index=default_idx,
            key="ui_theme_select",
            label_visibility="collapsed",
        )
        st.session_state.ui_theme = selected_theme
        theme_cfg = get_theme_config(selected_theme)

        st.markdown("---")
        st.markdown("### 🧪 Quick-Load Test Cases")
        st.caption("Load a built-in benchmark dataset in one click:")
        if st.button("🌐 Campus Enterprise (40 Sec · 280 Courses)", type="primary", use_container_width=True):
            load_enterprise_dataset()
        if st.button("🧩 Complex Constraint Mesh (Tight Windows)", use_container_width=True):
            load_complex_dataset()
        if st.button("🏢 Mega Multi-Dept (24 Sec · 168 Courses)", use_container_width=True):
            load_mega_dataset()
        if st.button("🏛️ Load Large University Dataset (12 Sec)", use_container_width=True):
            load_large_dataset()
        if st.button("📘 Load Standard Demo (11 Courses)", use_container_width=True):
            load_demo_dataset()
        if st.button("⚠️ Load Infeasible Stress Case", use_container_width=True):
            load_stress_dataset()
        if st.session_state.faculty_list and st.button("🗑️ Reset Workspace", use_container_width=True):
            reset_workspace()

        st.markdown("---")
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

        start_time_str = st.selectbox("Academic Day Start", options=["08:00", "08:30", "09:00", "09:30"], index=2)
        num_periods = st.slider("Number of Periods per Day", min_value=4, max_value=8, value=7)
        period_duration = st.select_slider("Period Duration (minutes)", options=[45, 50, 60], value=60)
        lunch_break = st.selectbox("Lunch Break After", options=["Period 3", "Period 4", "None"], index=1)
        lunch_after_period = 4 if lunch_break == "Period 4" else (3 if lunch_break == "Period 3" else 0)

        st.markdown("---")
        st.subheader("🤖 AI Generation Engine")
        llm_model = st.text_input("Claude Model", value=getattr(settings, "anthropic_model", "claude-opus-5-5"))
        llm_temperature = st.slider(
            "Temperature",
            min_value=0.0,
            max_value=1.0,
            value=getattr(settings, "llm_temperature", 0.1),
            step=0.05,
        )
        max_repair_attempts = st.number_input(
            "Max Repair Attempts",
            min_value=1,
            max_value=10,
            value=settings.max_repair_attempts,
        )

    # Inject active gradient theme CSS & render Hero Banner
    st.markdown(get_custom_css(selected_theme), unsafe_allow_html=True)
    _render_hero_banner(settings, selected_theme)

    # API Key Warning from Section 27 if unconfigured
    if not is_api_key_configured():
        st.warning(get_api_key_missing_message(), icon="⚠️")

    # Compute current time slots upfront so grid & generator share exact times
    time_slots = calculate_time_slots(
        start_time_str=start_time_str,
        period_duration_minutes=period_duration,
        num_periods=num_periods,
        lunch_after_period=lunch_after_period,
        lunch_duration_minutes=45,
    )
    periods_payload = [
        {"period": p, "start_time": st_time, "end_time": end_time}
        for p, st_time, end_time in time_slots
    ]

    # File Upload & Dataset Preview Area (Section 15 & 16)
    with st.expander("📂 File Upload, Sample Excel Templates & Dataset Preview", expanded=len(st.session_state.faculty_list) == 0):
        up_tab_upload, up_tab_templates = st.tabs([
            "📤 Upload Custom Excel Files",
            "📥 Download Ready-to-Use Excel Test Cases",
        ])

        with up_tab_upload:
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
                uploaded_any = False
                if faculty_file:
                    uploaded_any = True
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
                            st.session_state.dataset_label = f"Custom Upload · {len(parsed_fac)} Courses"
                            st.success(f"Parsed {len(parsed_fac)} faculty assignment entries.")
                    except Exception as exc:
                        st.error(f"Error reading faculty Excel: {exc}")

                if classroom_file:
                    uploaded_any = True
                    try:
                        df_cr = read_excel_file(classroom_file)
                        df_cr_norm = map_columns(df_cr, "classroom")
                        parsed_cr, cr_issues = validate_classroom_data(df_cr_norm)
                        if cr_issues:
                            for issue in cr_issues:
                                if issue.is_fatal:
                                    st.error(str(issue))
                                else:
                                    st.warning(str(issue))
                        if parsed_cr:
                            st.session_state.classrooms = parsed_cr
                            st.success(f"Parsed {len(parsed_cr)} classrooms.")
                    except Exception as exc:
                        st.error(f"Error reading classroom Excel: {exc}")

                if laboratory_file:
                    uploaded_any = True
                    try:
                        df_lab = read_excel_file(laboratory_file)
                        df_lab_norm = map_columns(df_lab, "laboratory")
                        parsed_lab, lab_issues = validate_laboratory_data(df_lab_norm)
                        if lab_issues:
                            for issue in lab_issues:
                                if issue.is_fatal:
                                    st.error(str(issue))
                                else:
                                    st.warning(str(issue))
                        if parsed_lab:
                            st.session_state.laboratories = parsed_lab
                            st.success(f"Parsed {len(parsed_lab)} laboratories.")
                    except Exception as exc:
                        st.error(f"Error reading laboratory Excel: {exc}")

                if not uploaded_any:
                    st.info("Please attach at least one Excel file before clicking Submit.")

        with up_tab_templates:
            _render_template_downloads()

        # Data Preview Metrics & Tables (Section 16)
        if st.session_state.faculty_list:
            st.markdown("---")
            summary = compute_dataset_summary(
                st.session_state.faculty_list,
                st.session_state.classrooms,
                st.session_state.laboratories,
            )
            _render_kpi_cards([
                ("Faculty Members", summary["faculty_count"], "Unique instructors"),
                ("Course Assignments", summary["assignment_count"], f"{summary['semester_count']} semesters"),
                ("Weekly Hours", summary["total_hours"], f"{summary['theory_hours']}h Theory · {summary['lab_hours']}h Lab"),
                ("Classrooms", summary["classroom_count"], "Lecture halls"),
                ("Laboratories", summary["lab_count"], "Specialized labs"),
                ("Class Sections", summary["section_count"], "Semester-Section pairs"),
            ], theme_cfg)

            p_tab_fac, p_tab_cr, p_tab_lab = st.tabs([
                "👨‍🏫 Faculty & Courses",
                "🏫 Classrooms",
                "🧪 Laboratories",
            ])

            with p_tab_fac:
                df_f_preview = pd.DataFrame([f.model_dump() for f in st.session_state.faculty_list])
                df_f_preview["Unavailable"] = df_f_preview["unavailable_slots"].apply(
                    lambda x: ", ".join(x) if x else "—"
                )
                df_f_preview["Preferred"] = df_f_preview["preferred_slots"].apply(
                    lambda x: ", ".join(x) if x else "—"
                )
                pf_c1, pf_c2 = st.columns([1, 2])
                with pf_c1:
                    sem_opts = ["All"] + sorted(df_f_preview["semester"].dropna().unique().tolist())
                    pf_sem = st.selectbox("Filter by Semester", options=sem_opts, key="pf_sem_filter")
                with pf_c2:
                    pf_search = st.text_input("Search Faculty / Subject / Code", placeholder="Type name, course, or code...", key="pf_search")

                df_filtered = df_f_preview
                if pf_sem != "All":
                    df_filtered = df_filtered[df_filtered["semester"] == pf_sem]
                if pf_search.strip():
                    q = pf_search.strip().lower()
                    mask = (
                        df_filtered["name"].str.lower().str.contains(q, na=False)
                        | df_filtered["subject"].str.lower().str.contains(q, na=False)
                        | df_filtered["course_code"].str.lower().str.contains(q, na=False)
                    )
                    df_filtered = df_filtered[mask]

                st.dataframe(
                    df_filtered[
                        ["faculty_id", "name", "department", "course_code", "subject", "semester", "section", "theory_or_lab", "required_hours", "max_weekly_workload", "Preferred", "Unavailable"]
                    ],
                    use_container_width=True,
                    hide_index=True,
                )

            with p_tab_cr:
                if st.session_state.classrooms:
                    df_cr_preview = pd.DataFrame([c.model_dump() for c in st.session_state.classrooms])
                    df_cr_preview["Avail Days"] = df_cr_preview["available_days"].apply(
                        lambda x: ", ".join(x) if x else "All"
                    )
                    df_cr_preview["Avail Periods"] = df_cr_preview["available_periods"].apply(
                        lambda x: ", ".join(str(p) for p in x) if x else "All"
                    )
                    st.dataframe(
                        df_cr_preview[["room_number", "room_name", "building", "floor", "capacity", "Avail Days", "Avail Periods"]],
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.info("No classrooms loaded yet.")

            with p_tab_lab:
                if st.session_state.laboratories:
                    df_lab_preview = pd.DataFrame([l.model_dump() for l in st.session_state.laboratories])
                    df_lab_preview["Avail Days"] = df_lab_preview["available_days"].apply(
                        lambda x: ", ".join(x) if x else "All"
                    )
                    df_lab_preview["Avail Periods"] = df_lab_preview["available_periods"].apply(
                        lambda x: ", ".join(str(p) for p in x) if x else "All"
                    )
                    st.dataframe(
                        df_lab_preview[["lab_id", "lab_name", "room_number", "capacity", "lab_type", "Avail Days", "Avail Periods", "equipment"]],
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.info("No laboratories loaded yet.")

    # Generate Timetable Action (Section 17)
    _render_section_header("⚡ Timetable Generation Engine")
    can_generate = len(st.session_state.faculty_list) > 0 and len(st.session_state.classrooms) > 0

    if not can_generate:
        onboard_html = (
            "<div class='onboard-grid'>"
            "<div class='onboard-card'>"
            "<div class='onboard-step'>STEP 1 · DATA</div>"
            "<div style='font-weight:700;margin-bottom:4px;'>Load Dataset or Upload Excel</div>"
            "<div style='font-size:0.83rem;opacity:0.78;'>"
            "Use 1-click Enterprise (40 sections), Mega (24 sections), or Large (12 sections) datasets, or upload custom Excel files."
            "</div></div>"
            "<div class='onboard-card'>"
            "<div class='onboard-step'>STEP 2 · CONSTRAINTS</div>"
            "<div style='font-weight:700;margin-bottom:4px;'>Customize Academic Grid</div>"
            "<div style='font-size:0.83rem;opacity:0.78;'>"
            "Pick semesters, working days, period durations, lunch breaks, and your preferred gradient theme."
            "</div></div>"
            "<div class='onboard-card'>"
            "<div class='onboard-step'>STEP 3 · AUDIT &amp; EXPORT</div>"
            "<div style='font-weight:700;margin-bottom:4px;'>Generate, Query &amp; Export</div>"
            "<div style='font-size:0.83rem;opacity:0.78;'>"
            "Inspect class/faculty/room matrices, verify 0 hard conflicts, chat with AI Q&amp;A, and export Excel/PDF/CSV."
            "</div></div>"
            "</div>"
        )
        st.markdown(onboard_html, unsafe_allow_html=True)
        ob_c1, ob_c2, ob_c3 = st.columns(3)
        with ob_c1:
            if st.button("🌐 Quick-Start: Enterprise (40 Sec · 800 hrs)", type="primary", use_container_width=True, key="ob_ent"):
                load_enterprise_dataset()
                st.rerun()
        with ob_c2:
            if st.button("🏢 Quick-Start: Mega (24 Sec · 480 hrs)", use_container_width=True, key="ob_mega"):
                load_mega_dataset()
                st.rerun()
        with ob_c3:
            if st.button("🏛️ Quick-Start: Large (12 Sec · 207 hrs)", use_container_width=True, key="ob_large"):
                load_large_dataset()
                st.rerun()
    else:
        gen_c1, gen_c2 = st.columns([4, 1])
        with gen_c1:
            run_generate = st.button("🚀 Generate Conflict-Free Timetable", type="primary", use_container_width=True)
        with gen_c2:
            if st.session_state.timetable is not None and st.button("Clear Output", use_container_width=True):
                st.session_state.timetable = None
                st.session_state.validation_result = None
                st.session_state.preflight_errors = []
                st.rerun()

        if run_generate:
            if not working_days:
                st.error("Please select at least one Working Day in the sidebar.")
            elif not target_semesters:
                st.error("Please select at least one Semester in the sidebar.")
            else:
                generator = TimetableGenerator(
                    faculty_list=st.session_state.faculty_list,
                    classrooms=st.session_state.classrooms,
                    laboratories=st.session_state.laboratories,
                    working_days=working_days,
                    periods=periods_payload,
                    academic_year=academic_year,
                    llm_model=llm_model,
                    llm_temperature=llm_temperature,
                    max_repair_attempts=max_repair_attempts,
                )

                progress_bar = st.progress(0.0)
                status_text = st.empty()

                def update_ui_progress(msg: str, val: float) -> None:
                    progress_bar.progress(val)
                    status_text.info(msg)

                with st.spinner("Executing constraint planning, scheduling, and verification..."):
                    timetable, val_result, preflight_errors = generator.generate(
                        target_semesters=target_semesters,
                        progress_callback=update_ui_progress,
                    )

                progress_bar.empty()
                status_text.empty()

                st.session_state.preflight_errors = preflight_errors
                st.session_state._export_cache = {}
                if preflight_errors:
                    st.session_state.timetable = None
                    st.session_state.validation_result = None
                else:
                    st.session_state.timetable = timetable
                    st.session_state.validation_result = val_result
                    st.session_state.qa_engine.update_context(timetable)
                    st.session_state.qa_engine.faculty_list = st.session_state.faculty_list
                    st.session_state.qa_engine.classrooms = st.session_state.classrooms
                    st.session_state.qa_engine.laboratories = st.session_state.laboratories

                    if val_result.is_valid:
                        st.success(
                            f"🎉 Generated {len(timetable.entries)} verified allocations across "
                            f"{len({(e.semester, e.section) for e in timetable.entries})} sections with 0 hard conflicts!",
                            icon="✅",
                        )
                    else:
                        st.warning("⚠️ Timetable generated with unresolved constraints.", icon="⚠️")

    # Show Section 36 Infeasibility Diagnostics if triggered
    if st.session_state.preflight_errors:
        st.error("❌ Pre-flight Feasibility Audit Detected Impossible Constraints (Section 36):")
        for err in st.session_state.preflight_errors:
            st.error(f"• {err}")

    # Display Timetable Views and Analytics (Sections 18-23)
    if st.session_state.timetable and st.session_state.timetable.entries:
        tt = st.session_state.timetable
        val = st.session_state.validation_result
        total_slots = max(1, len(working_days) * num_periods)

        # Top Outcome KPI Strip
        unique_sections_gen = len({(e.semester, e.section) for e in tt.entries})
        hard_cnt = len(val.hard_conflicts) if val else 0
        soft_cnt = len(val.soft_conflicts) if val else 0
        fac_scheduled = len({e.faculty for e in tt.entries})
        _render_kpi_cards([
            ("Scheduled Slots", len(tt.entries), "Weekly class periods"),
            ("Sections Covered", unique_sections_gen, f"{len({e.semester for e in tt.entries})} semesters"),
            ("Active Faculty", fac_scheduled, "Instructors assigned"),
            ("Hard Conflicts", hard_cnt, "PASS ✅" if hard_cnt == 0 else "Needs Attention ❌"),
            ("Soft Notices", soft_cnt, "Optimization hints"),
        ], theme_cfg)

        tab_grid, tab_workload, tab_util, tab_chat, tab_val = st.tabs([
            "📅 Timetable Viewer",
            "👨‍🏫 Faculty Workload",
            "🏢 Room & Lab Utilization",
            "💬 Timetable Q&A Assistant",
            "📋 Validation Audit",
        ])

        # --- TAB 1: TIMETABLE VIEWER ---
        with tab_grid:
            view_mode = st.radio(
                "View Perspective",
                options=[
                    "🏫 Class Section Grid",
                    "👨‍🏫 Faculty Schedule",
                    "🏢 Room & Lab Schedule",
                    "🔎 Master Searchable Table",
                ],
                horizontal=True,
                key="view_mode_radio",
            )

            available_semesters = sorted({e.semester for e in tt.entries})
            sel_sem = available_semesters[0]

            if view_mode == "🏫 Class Section Grid":
                col_f1, col_f2 = st.columns(2)
                with col_f1:
                    sel_sem = st.selectbox("Select Semester", options=available_semesters, index=0, key="grid_sem")
                available_sections = sorted({e.section for e in tt.entries if e.semester == sel_sem}) or ["A"]
                with col_f2:
                    sel_sec = st.selectbox("Select Section", options=available_sections, index=0, key="grid_sec")

                filtered_entries = [e for e in tt.entries if e.semester == sel_sem and e.section == sel_sec]
                st.markdown(
                    f"#### Weekly Timetable — **{sel_sem} Semester · Section {sel_sec}** "
                    f"({len(filtered_entries)} hrs/week)"
                )
                st.markdown(build_section_stats_html(filtered_entries, working_days), unsafe_allow_html=True)
                st.markdown(
                    f"<div class='legend-bar'>"
                    f"<span><span class='legend-dot' style='background:{theme_cfg['theory_accent']};'></span>Theory Lecture</span>"
                    f"<span><span class='legend-dot' style='background:{theme_cfg['lab_accent']};'></span>Laboratory Session</span>"
                    f"<span><span class='legend-dot' style='background:{theme_cfg['lunch_text']};'></span>Lunch Break</span>"
                    f"<span><span class='legend-dot' style='background:#ef4444;'></span>Conflict Slot</span>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
                grid_html = build_timetable_grid_html(
                    entries=filtered_entries,
                    working_days=working_days,
                    time_slots=time_slots,
                    lunch_after_period=lunch_after_period,
                    mode="section",
                )
                st.markdown(grid_html, unsafe_allow_html=True)

            elif view_mode == "👨‍🏫 Faculty Schedule":
                fac_names = sorted({e.faculty for e in tt.entries if e.faculty})
                sel_fac = st.selectbox("Select Faculty Member", options=fac_names, index=0, key="grid_fac")
                fac_entries = [e for e in tt.entries if e.faculty == sel_fac]
                st.markdown(f"#### Personal Schedule — **{sel_fac}**")
                st.markdown(
                    build_faculty_profile_html(sel_fac, fac_entries, st.session_state.faculty_list),
                    unsafe_allow_html=True,
                )
                grid_html = build_timetable_grid_html(
                    entries=fac_entries,
                    working_days=working_days,
                    time_slots=time_slots,
                    lunch_after_period=lunch_after_period,
                    mode="faculty",
                )
                st.markdown(grid_html, unsafe_allow_html=True)

            elif view_mode == "🏢 Room & Lab Schedule":
                room_names = sorted({e.room for e in tt.entries if e.room})
                sel_room = st.selectbox("Select Classroom / Laboratory", options=room_names, index=0, key="grid_room")
                room_entries = [e for e in tt.entries if e.room == sel_room]
                st.markdown(f"#### Facility Occupancy — **{sel_room}**")
                st.markdown(
                    build_room_profile_html(
                        sel_room,
                        room_entries,
                        st.session_state.classrooms,
                        st.session_state.laboratories,
                        total_slots,
                    ),
                    unsafe_allow_html=True,
                )
                grid_html = build_timetable_grid_html(
                    entries=room_entries,
                    working_days=working_days,
                    time_slots=time_slots,
                    lunch_after_period=lunch_after_period,
                    mode="room",
                )
                st.markdown(grid_html, unsafe_allow_html=True)

            else:
                # Master Searchable Table
                mf_c1, mf_c2, mf_c3, mf_c4 = st.columns(4)
                with mf_c1:
                    m_sem = st.selectbox("Semester", options=["All"] + available_semesters, key="m_sem")
                with mf_c2:
                    m_sec = st.selectbox("Section", options=["All"] + sorted({e.section for e in tt.entries}), key="m_sec")
                with mf_c3:
                    m_day = st.selectbox("Day", options=["All"] + working_days, key="m_day")
                with mf_c4:
                    m_type = st.selectbox("Session Type", options=["All", "Theory", "Lab"], key="m_type")

                m_search = st.text_input("Search subject, faculty, course code, or room", key="m_search")

                rows = []
                for e in tt.entries:
                    if m_sem != "All" and e.semester != m_sem:
                        continue
                    if m_sec != "All" and e.section != m_sec:
                        continue
                    if m_day != "All" and e.day != m_day:
                        continue
                    if m_type != "All" and e.session_type.lower() != m_type.lower():
                        continue
                    if m_search.strip():
                        q = m_search.strip().lower()
                        blob = f"{e.course_code} {e.subject} {e.faculty} {e.room}".lower()
                        if q not in blob:
                            continue
                    rows.append({
                        "Day": e.day,
                        "Period": e.period,
                        "Time": f"{e.start_time}-{e.end_time}" if e.start_time else "-",
                        "Semester": e.semester,
                        "Section": e.section,
                        "Code": e.course_code,
                        "Subject": e.subject,
                        "Faculty": e.faculty,
                        "Room": e.room,
                        "Type": e.session_type,
                    })

                st.caption(f"Showing {len(rows)} of {len(tt.entries)} scheduled classes")
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True, height=420)

            # Export Studio (Section 19)
            st.markdown("---")
            st.markdown("#### 📥 Export Studio")
            exp_scope = st.radio(
                f"CSV / PDF Export Scope (Selected Semester: {sel_sem})",
                options=["Selected Semester", "All Semesters"],
                horizontal=True,
                key="exp_scope",
            )
            export_sem_arg = None if exp_scope == "All Semesters" else sel_sem
            scope_tag = "All_Semesters" if export_sem_arg is None else f"{sel_sem}_Sem"
            cache = st.session_state._export_cache

            exp_c1, exp_c2, exp_c3 = st.columns(3)
            with exp_c1:
                xl_key = ("excel", id(tt), tuple(working_days), num_periods)
                if xl_key not in cache:
                    cache[xl_key] = export_timetable_to_excel(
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
                    data=cache[xl_key],
                    file_name=f"Timetable_{academic_year}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )

            with exp_c2:
                csv_key = ("csv", id(tt), export_sem_arg)
                if csv_key not in cache:
                    cache[csv_key] = export_timetable_to_csv(tt, semester=export_sem_arg)
                st.download_button(
                    label=f"📄 Download CSV ({scope_tag.replace('_', ' ')})",
                    data=cache[csv_key],
                    file_name=f"Timetable_{scope_tag}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

            with exp_c3:
                pdf_key = ("pdf", id(tt), export_sem_arg)
                if pdf_key not in cache:
                    cache[pdf_key] = export_timetable_to_pdf(tt, semester=export_sem_arg)
                st.download_button(
                    label=f"📑 Download PDF ({scope_tag.replace('_', ' ')})",
                    data=cache[pdf_key],
                    file_name=f"Timetable_{scope_tag}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )

        # --- TAB 2: FACULTY WORKLOAD (Section 20) ---
        with tab_workload:
            st.subheader("Faculty Weekly Workload Analytics")
            df_wl = _create_workload_dataframe(tt.entries, st.session_state.faculty_list)

            if "Total Weekly Hours" in df_wl.columns:
                df_wl = df_wl.copy()
                df_wl["Load (%)"] = (
                    df_wl["Total Weekly Hours"] / df_wl["Permitted Max Workload"].replace(0, 18) * 100
                ).round(1)
                avg_load = df_wl["Total Weekly Hours"].mean()
                max_load = df_wl["Total Weekly Hours"].max()
                overloaded = int((df_wl["Status"] != "Within Limit").sum())

                _render_kpi_cards([
                    ("Scheduled Faculty", len(df_wl), "Active instructors"),
                    ("Total Teaching Hours", int(df_wl["Total Weekly Hours"].sum()), "Across all semesters"),
                    ("Average Weekly Load", f"{avg_load:.1f} hrs", "Per faculty member"),
                    ("Peak Weekly Load", f"{int(max_load)} hrs", "Max assigned load"),
                    ("Overload Violations", overloaded, "Within permitted limits ✅" if overloaded == 0 else "Overloaded ❌"),
                ], theme_cfg)

                _render_section_header("📊 Theory vs Laboratory Hours by Faculty")
                dept_map = {f.name: (f.department or "General") for f in st.session_state.faculty_list}
                df_wl["Department"] = df_wl["Faculty Name"].map(lambda n: dept_map.get(n, "General"))
                depts = sorted(df_wl["Department"].unique().tolist())
                chart_source = df_wl
                if len(depts) > 1:
                    sel_dept = st.selectbox(
                        "Filter Chart by Department",
                        options=["All Departments"] + depts,
                        key="wl_dept_filter",
                    )
                    if sel_dept != "All Departments":
                        chart_source = df_wl[df_wl["Department"] == sel_dept]

                chart_df = chart_source.set_index("Faculty Name")[["Theory Hours", "Lab Hours"]]
                st.bar_chart(chart_df, color=theme_cfg["chart_workload"], height=340)

                st.markdown("##### 📋 Detailed Faculty Workload Table")
                st.dataframe(
                    df_wl,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Load (%)": st.column_config.ProgressColumn(
                            "Workload Capacity %",
                            format="%.1f%%",
                            min_value=0,
                            max_value=100,
                        ),
                    },
                )
            else:
                st.dataframe(df_wl, use_container_width=True, hide_index=True)

        # --- TAB 3: ROOM & LAB UTILIZATION (Section 21) ---
        with tab_util:
            st.subheader("Room & Laboratory Utilization Analytics")
            df_cr_util = _create_room_utilization_df(tt.entries, st.session_state.classrooms, total_slots)
            df_lab_util = _create_lab_utilization_df(tt.entries, st.session_state.laboratories, total_slots)

            if "Occupied Slots" in df_cr_util.columns:
                df_cr_util = df_cr_util.copy()
                df_cr_util["Util %"] = (df_cr_util["Occupied Slots"] / total_slots * 100).round(1)
                avg_cr_util = df_cr_util["Util %"].mean()
                total_cr_occ = int(df_cr_util["Occupied Slots"].sum())
            else:
                avg_cr_util, total_cr_occ = 0.0, 0

            if "Occupied Slots" in df_lab_util.columns:
                df_lab_util = df_lab_util.copy()
                df_lab_util["Util %"] = (df_lab_util["Occupied Slots"] / total_slots * 100).round(1)
                avg_lab_util = df_lab_util["Util %"].mean()
                total_lab_occ = int(df_lab_util["Occupied Slots"].sum())
            else:
                avg_lab_util, total_lab_occ = 0.0, 0

            _render_kpi_cards([
                ("Total Classroom Slots Used", total_cr_occ, f"Across {len(st.session_state.classrooms)} rooms"),
                ("Avg Classroom Utilization", f"{avg_cr_util:.1f}%", f"Out of {total_slots} slots/room"),
                ("Total Lab Slots Used", total_lab_occ, f"Across {len(st.session_state.laboratories)} labs"),
                ("Avg Lab Utilization", f"{avg_lab_util:.1f}%", f"Out of {total_slots} slots/lab"),
            ], theme_cfg)

            uc1, uc2 = st.columns(2)
            with uc1:
                st.markdown("##### 🏫 Lecture Classroom Occupancy")
                if "Occupied Slots" in df_cr_util.columns:
                    st.bar_chart(
                        df_cr_util.set_index("Room Number")[["Occupied Slots", "Free Slots"]],
                        color=theme_cfg["chart_util"],
                        height=260,
                    )
                    st.dataframe(
                        df_cr_util.drop(columns=["Utilization Rate (%)"]),
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            "Util %": st.column_config.ProgressColumn("Utilization %", format="%.1f%%", min_value=0, max_value=100),
                        },
                    )
                else:
                    st.dataframe(df_cr_util, use_container_width=True, hide_index=True)

            with uc2:
                st.markdown("##### 🧪 Laboratory Occupancy")
                if "Occupied Slots" in df_lab_util.columns:
                    st.bar_chart(
                        df_lab_util.set_index("Laboratory Name")[["Occupied Slots", "Free Slots"]],
                        color=theme_cfg["chart_util"],
                        height=260,
                    )
                    st.dataframe(
                        df_lab_util.drop(columns=["Utilization Rate (%)"]),
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            "Util %": st.column_config.ProgressColumn("Utilization %", format="%.1f%%", min_value=0, max_value=100),
                        },
                    )
                else:
                    st.dataframe(df_lab_util, use_container_width=True, hide_index=True)

        # --- TAB 4: TIMETABLE Q&A ASSISTANT (Section 22 & 23) ---
        with tab_chat:
            c_head, c_clr = st.columns([5, 1])
            with c_head:
                st.subheader("💬 Timetable Assistant")
                st.caption("Ask questions about course schedules, faculty workloads, room occupancy, and free slots.")
            with c_clr:
                if st.session_state.chat_history and st.button("Clear Chat", use_container_width=True):
                    st.session_state.chat_history = []
                    st.rerun()

            # Dynamic suggested prompt buttons based on active timetable
            sample_fac = tt.entries[0].faculty if tt.entries else "Dr. Edgar Codd"
            sample_subj = tt.entries[0].subject if tt.entries else "Database Systems"
            sample_room = tt.entries[0].room if tt.entries else "CR-101"
            sample_prompts = [
                f"Who is teaching {sample_subj}?",
                f"How many hours is {sample_fac} teaching?",
                "Which faculty is free on Monday Period 4?",
                f"Show classes in {sample_room}",
            ]
            st.markdown("**Quick Prompts:**")
            qp_cols = st.columns(len(sample_prompts))
            for idx, q_text in enumerate(sample_prompts):
                with qp_cols[idx]:
                    if st.button(q_text, key=f"qp_{idx}", use_container_width=True):
                        st.session_state.pending_question = q_text

            for msg in st.session_state.chat_history:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

            typed_query = st.chat_input(
                "E.g., Who is teaching Database Systems? Which faculty is free on Monday Period 4?"
            )
            user_query = typed_query or st.session_state.pop("pending_question", None)

            if user_query:
                st.session_state.chat_history.append({"role": "user", "content": user_query})
                with st.chat_message("user"):
                    st.markdown(user_query)

                with st.chat_message("assistant"):
                    with st.spinner("Analyzing verified timetable..."):
                        reply = st.session_state.qa_engine.ask(
                            question=user_query,
                            chat_history=st.session_state.chat_history,
                        )
                    st.markdown(reply)
                st.session_state.chat_history.append({"role": "assistant", "content": reply})

        # --- TAB 5: VALIDATION AUDIT (Section 12) ---
        with tab_val:
            st.subheader("Deterministic Constraint Compliance Audit")
            if val:
                st.markdown(build_validation_audit_html(val), unsafe_allow_html=True)

                if val.soft_conflicts:
                    with st.expander(f"💡 Soft Optimization Notices ({len(val.soft_conflicts)})", expanded=True):
                        for idx, sc in enumerate(val.soft_conflicts, 1):
                            st.info(f"{idx}. [{sc.conflict_type}] {sc.description}")

                with st.expander("📄 Raw Section 12 Verification Report", expanded=not val.is_valid):
                    st.code(val.report_text, language="text")


if __name__ == "__main__":
    main()
