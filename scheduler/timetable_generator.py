"""Master timetable generation engine.

Implements the two-stage timetable generation strategy (Section 10):
Stage 1: Constraint preparation, normalization, and infeasibility detection.
Stage 2: AI Planning via OpenAI GPT model with fallback deterministic scheduling,
followed by deterministic validation (Section 12) and automatic repair (Section 13).
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from ai.openai_client import TimetableOpenAIClient
from ai.timetable_parser import parse_timetable_response
from ai.timetable_prompt import SYSTEM_PROMPT, build_planning_user_prompt
from config.settings import get_settings
from data.models import Classroom, Faculty, Laboratory, Timetable, TimetableEntry, ValidationResult
from scheduler.conflict_detector import is_slot_unavailable, normalize_unavailable_slots
from scheduler.constraint_validator import ConstraintValidator
from scheduler.feasibility import check_preflight_feasibility
from scheduler.timetable_repair import TimetableRepairer
from utils.logging_config import get_logger

logger = get_logger("timetable_generator")


class TimetableGenerator:
    """Coordinates data preparation, AI generation, validation, and repair."""

    def __init__(
        self,
        faculty_list: List[Faculty],
        classrooms: List[Classroom],
        laboratories: List[Laboratory],
        working_days: Optional[List[str]] = None,
        periods: Optional[List[Dict[str, Any]]] = None,
        academic_year: str = "2026-2027",
        openai_model: Optional[str] = None,
        openai_temperature: Optional[float] = None,
        max_repair_attempts: Optional[int] = None,
    ) -> None:
        self.faculty_list = faculty_list
        self.classrooms = classrooms
        self.laboratories = laboratories
        self.working_days = working_days or ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
        self.periods = periods or [
            {"period": i, "start_time": f"{8+i:02d}:00", "end_time": f"{9+i:02d}:00"}
            for i in range(1, 8)
        ]
        self.academic_year = academic_year

        settings = get_settings()
        self.model = openai_model or settings.openai_model
        self.temperature = openai_temperature if openai_temperature is not None else settings.openai_temperature
        self.max_repair_attempts = max_repair_attempts or settings.max_repair_attempts

        self.validator = ConstraintValidator(
            faculty_list=self.faculty_list,
            classrooms=self.classrooms,
            laboratories=self.laboratories,
        )
        self.ai_client = TimetableOpenAIClient(model=self.model)
        self.repairer = TimetableRepairer(
            validator=self.validator,
            ai_client=self.ai_client,
            max_attempts=self.max_repair_attempts,
        )

    def generate(
        self,
        target_semesters: Optional[List[str]] = None,
        progress_callback: Optional[Callable[[str, float], None]] = None,
    ) -> Tuple[Timetable, ValidationResult, List[str]]:
        """Execute two-stage generation workflow.

        Args:
            target_semesters: Semesters to schedule (e.g. ['1st', '3rd', '5th', '7th']).
            progress_callback: Optional UI status update hook callback(status_msg, progress_val).

        Returns:
            Tuple of (Timetable, ValidationResult, list_of_preflight_errors).
        """
        def update_progress(msg: str, val: float) -> None:
            if progress_callback:
                progress_callback(msg, val)
            logger.info(f"Progress ({val*100:.0f}%): {msg}")

        # Normalize target semesters
        if not target_semesters:
            target_semesters = ["1st", "3rd", "5th", "7th"]

        update_progress("Stage 1: Validating constraints and checking feasibility...", 0.1)

        # Filter faculty for target semesters if specified
        active_faculty = [
            f for f in self.faculty_list if not f.semester or f.semester in target_semesters
        ]
        if not active_faculty:
            active_faculty = self.faculty_list

        orig_validator_faculty = self.validator.faculty_list
        orig_detector_map = self.validator.detector.faculty_map
        self.validator.faculty_list = active_faculty
        self.validator.detector.faculty_map = {f.name.lower(): f for f in active_faculty}

        try:
            # Check Stage 1 infeasibility
            infeasibility_errors = check_preflight_feasibility(
                faculty_list=active_faculty,
                classrooms=self.classrooms,
                laboratories=self.laboratories,
                working_days=self.working_days,
                periods_per_day=len(self.periods),
            )

            if infeasibility_errors:
                logger.error(f"Stage 1 detected impossible constraints: {infeasibility_errors}")
                empty_tt = Timetable(academic_year=self.academic_year, semesters=target_semesters)
                empty_val = self.validator.validate_timetable(empty_tt)
                return empty_tt, empty_val, infeasibility_errors

            update_progress("Stage 2: Generating timetable via intelligent planning engine...", 0.3)

            timetable: Optional[Timetable] = None

            # Attempt OpenAI generation if key is configured
            if get_settings().is_api_key_valid:
                try:
                    user_prompt = build_planning_user_prompt(
                        faculty_list=active_faculty,
                        classrooms=self.classrooms,
                        laboratories=self.laboratories,
                        working_days=self.working_days,
                        periods=self.periods,
                        target_semesters=target_semesters,
                    )

                    raw_output = self.ai_client.generate_completion(
                        system_prompt=SYSTEM_PROMPT,
                        user_prompt=user_prompt,
                        model=self.model,
                        temperature=self.temperature,
                    )

                    timetable, parse_err = parse_timetable_response(
                        raw_output, default_academic_year=self.academic_year
                    )
                    if parse_err:
                        logger.warning(f"Failed to parse LLM timetable output: {parse_err}. Using fallback planner.")
                except Exception as exc:
                    logger.warning(f"OpenAI planning failed: {exc}. Falling back to deterministic constraint planner.")

            # Fallback or initialization if LLM response unavailable or empty
            if not timetable or not timetable.entries:
                update_progress("Constructing conflict-free timetable using deterministic planner...", 0.5)
                timetable = self._generate_deterministic_timetable(
                    active_faculty=active_faculty,
                    target_semesters=target_semesters,
                )

            update_progress("Validating timetable against hard and soft constraints...", 0.7)
            validation_result = self.validator.validate_timetable(timetable)

            # Automatic repair loop if needed
            if not validation_result.is_valid:
                update_progress("Repairing detected scheduling conflicts...", 0.85)
                timetable, validation_result, attempts = self.repairer.repair_timetable(
                    initial_timetable=timetable,
                    initial_validation=validation_result,
                    working_days=self.working_days,
                    periods=self.periods,
                )
                logger.info(f"Repair process finished after {attempts} attempts.")

            update_progress("Timetable generation completed successfully!", 1.0)
            return timetable, validation_result, []
        finally:
            self.validator.faculty_list = orig_validator_faculty
            self.validator.detector.faculty_map = orig_detector_map

    def _generate_deterministic_timetable(
        self,
        active_faculty: List[Faculty],
        target_semesters: List[str],
    ) -> Timetable:
        """Deterministic constraint-satisfaction heuristic scheduler.

        Ensures that even in offline / unconfigured environments, a mathematically
        valid, conflict-free timetable is generated.
        """
        entries: List[TimetableEntry] = []
        period_lookup = {p["period"]: (p.get("start_time", ""), p.get("end_time", "")) for p in self.periods}

        # Occupancy trackers: sets of normalized keys
        occupied_faculty: Set[Tuple[str, int, str]] = set()
        occupied_classrooms: Set[Tuple[str, int, str]] = set()
        occupied_labs: Set[Tuple[str, int, str]] = set()
        occupied_sections: Set[Tuple[str, int, str, str]] = set()

        # Map faculty unavailable slots
        faculty_unavail_map: Dict[str, Set[str]] = {}
        for f in self.faculty_list:
            if f.unavailable_slots:
                fac_key = f.name.strip().lower()
                if fac_key not in faculty_unavail_map:
                    faculty_unavail_map[fac_key] = set()
                faculty_unavail_map[fac_key].update(normalize_unavailable_slots(f.unavailable_slots))

        # Default fallback rooms
        def_rooms = [c.room_number for c in self.classrooms] or ["CR-101", "CR-102", "CR-103", "CR-104"]
        def_labs = [lab.lab_name for lab in self.laboratories] or ["Computer Lab 1", "Computer Lab 2"]

        # Expand faculty assignments into required slots
        all_tasks: List[Dict[str, Any]] = []
        for fac in active_faculty:
            sem = fac.semester if fac.semester in target_semesters else (target_semesters[0] if target_semesters else "1st")
            sec = fac.section or "A"
            hrs = fac.required_hours if fac.required_hours > 0 else 3
            is_lab = fac.theory_or_lab.lower() == "lab"

            # If lab, group in 2 or 3 consecutive periods if possible
            if is_lab and hrs >= 2:
                # Add as block task
                all_tasks.append({
                    "faculty": fac.name,
                    "subject": fac.subject or "Practical Lab",
                    "course_code": fac.course_code or "LAB101",
                    "semester": sem,
                    "section": sec,
                    "is_lab": True,
                    "block_size": min(hrs, 3),
                    "remaining_hours": hrs,
                })
            else:
                for _ in range(hrs):
                    all_tasks.append({
                        "faculty": fac.name,
                        "subject": fac.subject or "Theory Subject",
                        "course_code": fac.course_code or "SUB101",
                        "semester": sem,
                        "section": sec,
                        "is_lab": False,
                        "block_size": 1,
                        "remaining_hours": 1,
                    })

        # Sort tasks: Labs first, then largest requirements
        all_tasks.sort(key=lambda x: (not x["is_lab"], -x["block_size"]))

        for task in all_tasks:
            fac_name = task["faculty"]
            subj = task["subject"]
            code = task["course_code"]
            sem = task["semester"]
            sec = task["section"]
            is_lab = task["is_lab"]
            block_size = task["block_size"]

            scheduled = False

            # Search available slots across days and periods
            for day in self.working_days:
                if scheduled:
                    break
                for p_idx in range(len(self.periods) - block_size + 1):
                    consecutive_periods = [self.periods[p_idx + offset]["period"] for offset in range(block_size)]

                    # Skip candidate slot if any period in block is unavailable for this faculty
                    fac_unavail = faculty_unavail_map.get(fac_name.strip().lower(), set())
                    if fac_unavail and any(is_slot_unavailable(day, p, fac_unavail) for p in consecutive_periods):
                        continue

                    # Check collision for all periods in block
                    can_schedule = True
                    chosen_room = ""

                    if is_lab:
                        # Find lab free across all block periods
                        for lab_name in def_labs:
                            if all((day.lower(), p, lab_name.lower()) not in occupied_labs for p in consecutive_periods):
                                chosen_room = lab_name
                                break
                    else:
                        for rm in def_rooms:
                            if all((day.lower(), p, rm.lower()) not in occupied_classrooms for p in consecutive_periods):
                                chosen_room = rm
                                break

                    if not chosen_room:
                        continue

                    for p in consecutive_periods:
                        if (day.lower(), p, fac_name.lower()) in occupied_faculty:
                            can_schedule = False
                            break
                        if (day.lower(), p, sem.lower(), sec.lower()) in occupied_sections:
                            can_schedule = False
                            break

                    if can_schedule:
                        # Allocate slot block
                        for p in consecutive_periods:
                            occupied_faculty.add((day.lower(), p, fac_name.lower()))
                            occupied_sections.add((day.lower(), p, sem.lower(), sec.lower()))
                            if is_lab:
                                occupied_labs.add((day.lower(), p, chosen_room.lower()))
                            else:
                                occupied_classrooms.add((day.lower(), p, chosen_room.lower()))

                            st, et = period_lookup.get(p, ("", ""))
                            entries.append(
                                TimetableEntry(
                                    day=day,
                                    period=p,
                                    start_time=st,
                                    end_time=et,
                                    semester=sem,
                                    section=sec,
                                    course_code=code,
                                    subject=subj,
                                    faculty=fac_name,
                                    room=chosen_room,
                                    session_type="Lab" if is_lab else "Theory",
                                )
                            )
                        scheduled = True
                        break

        logger.info(f"Deterministic scheduler generated {len(entries)} timetable allocations.")
        return Timetable(
            entries=entries,
            academic_year=self.academic_year,
            semesters=target_semesters,
        )
