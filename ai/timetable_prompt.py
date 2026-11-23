"""Timetable planning prompts for OpenAI models.

Follows Section 32 specifications, strictly distinguishing HARD CONSTRAINTS from
SOFT CONSTRAINTS, and demanding structured JSON outputs with no invented entities.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List

from data.models import Classroom, Conflict, Faculty, Laboratory

SYSTEM_PROMPT = """You are an expert university academic timetable planner.

Your mission is to generate a comprehensive, conflict-free, pedagogically balanced weekly timetable based strictly and solely on the provided academic data.

RULES:
1. USE ONLY SUPPLIED ENTITIES: Never invent faculty names, rooms, laboratories, subjects, course codes, or sections. Every entity in the timetable must originate from the input data.
2. HARD CONSTRAINTS (MANDATORY - ZERO TOLERANCE):
   - Faculty conflict: A faculty member cannot teach two classes at the same time across any semester or section.
   - Classroom conflict: A classroom cannot host two classes at the same time.
   - Laboratory conflict: A laboratory cannot host two laboratory sessions at the same time.
   - Section conflict: A semester section cannot have two classes at the same time.
   - Faculty availability: Never assign a faculty member to their explicitly unavailable slots.
   - Room/Lab availability: Never assign a room or lab outside its designated available slots.
   - Laboratory compatibility: Laboratory courses must be assigned to laboratories, never normal lecture classrooms.
   - Capacity constraint: Room capacity must be greater than or equal to the section student capacity.
   - Workload constraint: Do not exceed any faculty member's maximum weekly workload.
   - Exact hours: Every course must be scheduled for exactly its required weekly hours.

3. SOFT CONSTRAINTS (OPTIMIZATION - Satisfy ONLY AFTER all hard constraints are met):
   - Schedule laboratory sessions in consecutive periods (e.g., Periods 2+3 or 2+3+4).
   - Balance faculty workload evenly across the working days.
   - Distribute theory lectures for the same subject across different days rather than cramming them into one day.
   - Avoid long idle gaps for students within the academic day.
   - Maximize efficient room and laboratory utilization.

4. OUTPUT FORMAT:
   Return ONLY a valid JSON object matching the following schema. Do NOT wrap in markdown explanations:
   {
     "academic_year": "2026-2027",
     "semesters": ["1st", "3rd", "5th", "7th"],
     "entries": [
       {
         "day": "Monday",
         "period": 1,
         "start_time": "09:00",
         "end_time": "10:00",
         "semester": "3rd",
         "section": "A",
         "course_code": "CS301",
         "subject": "DBMS",
         "faculty": "Dr. ABC",
         "room": "CR-101",
         "session_type": "Theory"
       }
     ],
     "unresolved_constraints": []
   }
"""


def build_planning_user_prompt(
    faculty_list: List[Faculty],
    classrooms: List[Classroom],
    laboratories: List[Laboratory],
    working_days: List[str],
    periods: List[Dict[str, Any]],
    target_semesters: List[str],
) -> str:
    """Construct structured context payload for the initial timetable planning prompt."""
    payload = {
        "target_semesters": target_semesters,
        "working_days": working_days,
        "periods": periods,
        "classrooms": [c.model_dump() for c in classrooms],
        "laboratories": [lab.model_dump() for lab in laboratories],
        "teaching_assignments": [f.model_dump() for f in faculty_list],
    }

    return (
        "Generate a complete conflict-free weekly timetable satisfying all HARD CONSTRAINTS "
        "for the specified academic configuration:\n\n"
        f"```json\n{json.dumps(payload, indent=2)}\n```"
    )


def build_repair_user_prompt(
    current_entries: List[Dict[str, Any]],
    conflicts: List[Conflict],
    classrooms: List[Classroom],
    laboratories: List[Laboratory],
    working_days: List[str],
    periods: List[Dict[str, Any]],
) -> str:
    """Construct focused repair prompt detailing exact conflicts to resolve."""
    conflict_summaries = [
        {
            "type": c.conflict_type,
            "description": c.description,
            "day": c.day,
            "period": c.period,
            "semester": c.semester,
            "section": c.section,
            "faculty": c.faculty,
            "room": c.room,
        }
        for c in conflicts
    ]

    payload = {
        "detected_conflicts": conflict_summaries,
        "existing_timetable_entries": current_entries,
        "available_classrooms": [c.room_number for c in classrooms],
        "available_laboratories": [lab.lab_name for lab in laboratories],
        "working_days": working_days,
        "periods": [p.get("period") for p in periods],
    }

    return (
        "The following timetable contains constraint violations that MUST be repaired. "
        "Modify ONLY the conflicting assignments to eliminate all conflicts while keeping valid "
        "assignments intact and preserving total required hours:\n\n"
        f"```json\n{json.dumps(payload, indent=2)}\n```\n\n"
        "Return the complete updated timetable JSON object."
    )
