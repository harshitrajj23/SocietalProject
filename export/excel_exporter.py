"""Multi-sheet Excel timetable exporter.

Fulfills Section 19 requirements by creating an 8-worksheet Excel workbook:
1. 1st Semester
2. 3rd Semester
3. 5th Semester
4. 7th Semester
5. Faculty Workload
6. Room Utilization
7. Laboratory Utilization
8. Validation Report
"""

from __future__ import annotations

import io
from collections import defaultdict
from typing import Any, Dict, List, Optional
import pandas as pd

from data.models import Classroom, Faculty, Laboratory, Timetable, TimetableEntry, ValidationResult
from utils.logging_config import get_logger

logger = get_logger("excel_exporter")


def export_timetable_to_excel(
    timetable: Timetable,
    validation_result: Optional[ValidationResult] = None,
    faculty_list: Optional[List[Faculty]] = None,
    classrooms: Optional[List[Classroom]] = None,
    laboratories: Optional[List[Laboratory]] = None,
    working_days: Optional[List[str]] = None,
    periods_count: int = 7,
) -> bytes:
    """Generate multi-worksheet Excel workbook binary stream.

    Args:
        timetable: Generated Timetable data.
        validation_result: Timetable validation outcome.
        faculty_list: Faculty metadata list.
        classrooms: Classroom metadata list.
        laboratories: Laboratory metadata list.
        working_days: Active teaching days.
        periods_count: Number of periods per day.

    Returns:
        bytes: Binary content of generated .xlsx file.
    """
    output = io.BytesIO()
    days = working_days or ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    total_slots = len(days) * periods_count

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        entries = timetable.entries

        # Sheets 1 to 4: 1st, 3rd, 5th, 7th Semester
        for sem in ["1st", "3rd", "5th", "7th"]:
            sem_entries = [e for e in entries if e.semester.lower() == sem.lower()]
            if sem_entries:
                df_sem = _create_semester_grid(sem_entries, days, periods_count)
            else:
                df_sem = pd.DataFrame(
                    [{"Note": f"No timetable allocations generated for {sem} Semester."}]
                )
            sheet_title = f"{sem} Semester"
            df_sem.to_excel(writer, sheet_name=sheet_title, index=True)

        # Sheet 5: Faculty Workload
        df_workload = _create_workload_dataframe(entries, faculty_list or [])
        df_workload.to_excel(writer, sheet_name="Faculty Workload", index=False)

        # Sheet 6: Room Utilization
        df_room = _create_room_utilization_df(entries, classrooms or [], total_slots)
        df_room.to_excel(writer, sheet_name="Room Utilization", index=False)

        # Sheet 7: Laboratory Utilization
        df_lab = _create_lab_utilization_df(entries, laboratories or [], total_slots)
        df_lab.to_excel(writer, sheet_name="Laboratory Utilization", index=False)

        # Sheet 8: Validation Report
        df_val = _create_validation_report_df(validation_result)
        df_val.to_excel(writer, sheet_name="Validation Report", index=False)

    logger.info("Successfully generated comprehensive multi-sheet Excel export.")
    return output.getvalue()


def _create_semester_grid(
    entries: List[TimetableEntry], days: List[str], periods_count: int
) -> pd.DataFrame:
    """Convert semester entries into Day x Period matrix with rich cell descriptions."""
    grid: Dict[str, Dict[str, str]] = {day: {f"Period {p}": "-" for p in range(1, periods_count + 1)} for day in days}
    multi_section = len({e.section for e in entries}) > 1

    for e in entries:
        if e.day in grid and f"Period {e.period}" in grid[e.day]:
            sec_prefix = f"[Sec {e.section}] " if multi_section else ""
            cell_desc = f"{sec_prefix}{e.subject} ({e.session_type})\n{e.faculty}\n{e.room}"
            existing = grid[e.day][f"Period {e.period}"]
            if existing == "-":
                grid[e.day][f"Period {e.period}"] = cell_desc
            else:
                grid[e.day][f"Period {e.period}"] += f"\n---\n{cell_desc}"

    df = pd.DataFrame.from_dict(grid, orient="index")
    return df


def _create_workload_dataframe(
    entries: List[TimetableEntry], faculty_list: List[Faculty]
) -> pd.DataFrame:
    """Compile faculty workload analysis table."""
    workload_map: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"Theory Hours": 0, "Lab Hours": 0, "Semesters": set(), "Subjects": set()}
    )

    for e in entries:
        fac = e.faculty.strip()
        if not fac:
            continue
        if e.session_type.lower() == "lab":
            workload_map[fac]["Lab Hours"] += 1
        else:
            workload_map[fac]["Theory Hours"] += 1
        workload_map[fac]["Semesters"].add(e.semester)
        workload_map[fac]["Subjects"].add(e.subject)

    rows = []
    limit_lookup = {f.name: f.max_weekly_workload for f in faculty_list}

    for fac, stats in sorted(workload_map.items()):
        total = stats["Theory Hours"] + stats["Lab Hours"]
        max_limit = limit_lookup.get(fac, 18)
        status = "Within Limit" if total <= max_limit else "VIOLATION: OVERLOAD"
        rows.append(
            {
                "Faculty Name": fac,
                "Semesters": ", ".join(sorted(stats["Semesters"])),
                "Subjects": ", ".join(sorted(stats["Subjects"])),
                "Theory Hours": stats["Theory Hours"],
                "Lab Hours": stats["Lab Hours"],
                "Total Weekly Hours": total,
                "Permitted Max Workload": max_limit,
                "Status": status,
            }
        )

    return pd.DataFrame(rows) if rows else pd.DataFrame([{"Message": "No faculty assignments recorded."}])


def _create_room_utilization_df(
    entries: List[TimetableEntry], classrooms: List[Classroom], total_slots: int
) -> pd.DataFrame:
    """Calculate lecture classroom occupancy percentage."""
    usage: Dict[str, int] = defaultdict(int)
    for e in entries:
        if e.session_type.lower() != "lab" and e.room:
            usage[e.room.strip()] += 1

    rows = []
    cr_map = {c.room_number: c for c in classrooms}
    all_rooms = sorted(list(set(cr_map.keys()) | set(usage.keys())))

    for r in all_rooms:
        cap = cr_map[r].capacity if r in cr_map else "N/A"
        occ = usage.get(r, 0)
        pct = (occ / total_slots * 100) if total_slots > 0 else 0
        rows.append(
            {
                "Room Number": r,
                "Seating Capacity": cap,
                "Total Available Slots": total_slots,
                "Occupied Slots": occ,
                "Free Slots": max(0, total_slots - occ),
                "Utilization Rate (%)": f"{pct:.1f}%",
            }
        )

    return pd.DataFrame(rows) if rows else pd.DataFrame([{"Message": "No classroom data available."}])


def _create_lab_utilization_df(
    entries: List[TimetableEntry], laboratories: List[Laboratory], total_slots: int
) -> pd.DataFrame:
    """Calculate laboratory room occupancy percentage."""
    usage: Dict[str, int] = defaultdict(int)
    for e in entries:
        if e.session_type.lower() == "lab" and e.room:
            usage[e.room.strip()] += 1

    rows = []
    lab_map = {lab.lab_name: lab for lab in laboratories}
    all_labs = sorted(list(set(lab_map.keys()) | set(usage.keys())))

    for l in all_labs:
        cap = lab_map[l].capacity if l in lab_map else "N/A"
        occ = usage.get(l, 0)
        pct = (occ / total_slots * 100) if total_slots > 0 else 0
        rows.append(
            {
                "Laboratory Name": l,
                "Workstation Capacity": cap,
                "Total Available Slots": total_slots,
                "Occupied Slots": occ,
                "Free Slots": max(0, total_slots - occ),
                "Utilization Rate (%)": f"{pct:.1f}%",
            }
        )

    return pd.DataFrame(rows) if rows else pd.DataFrame([{"Message": "No laboratory data available."}])


def _create_validation_report_df(val: Optional[ValidationResult]) -> pd.DataFrame:
    """Format validation outcome into tabular report."""
    if not val:
        return pd.DataFrame([{"Metric": "Validation Status", "Details": "Not Executed"}])

    rows = [
        {"Metric": "Overall Status", "Details": "PASS" if val.is_valid else "FAIL"},
    ]
    for metric, count in val.summary_counts.items():
        rows.append({"Metric": metric, "Details": str(count)})

    if val.hard_conflicts:
        rows.append({"Metric": "--- CONFLICT BREAKDOWN ---", "Details": "---"})
        for idx, c in enumerate(val.hard_conflicts, 1):
            rows.append({"Metric": f"Conflict #{idx} ({c.conflict_type})", "Details": c.description})

    return pd.DataFrame(rows)
