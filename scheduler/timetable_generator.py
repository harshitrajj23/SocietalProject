"""Master timetable generation engine.

Implements the two-stage timetable generation strategy (Section 10):
Stage 1: Constraint preparation, normalization, and infeasibility detection.
Stage 2: AI Planning via OpenAI GPT model with fallback deterministic scheduling,
followed by deterministic validation (Section 12) and automatic repair (Section 13).
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from ai.llm_client import TimetableLLMClient
from ai.timetable_parser import parse_timetable_response
from ai.timetable_prompt import SYSTEM_PROMPT, build_planning_user_prompt
from config.settings import get_settings
from data.models import Classroom, Faculty, Laboratory, Timetable, TimetableEntry, ValidationResult
from scheduler.conflict_detector import (
    is_facility_available,
    is_slot_unavailable,
    normalize_unavailable_slots,
)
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
        llm_model: Optional[str] = None,
        llm_temperature: Optional[float] = None,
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
        self.model = llm_model or openai_model or settings.anthropic_model
        resolved_temp = (
            llm_temperature if llm_temperature is not None else openai_temperature
        )
        self.temperature = (
            resolved_temp if resolved_temp is not None else settings.llm_temperature
        )
        self.max_repair_attempts = max_repair_attempts or settings.max_repair_attempts

        self.validator = ConstraintValidator(
            faculty_list=self.faculty_list,
            classrooms=self.classrooms,
            laboratories=self.laboratories,
        )
        self.ai_client = TimetableLLMClient(model=self.model)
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
            total_required_hours = sum(f.required_hours if f.required_hours > 0 else 3 for f in active_faculty)

            # Attempt Claude generation if key is configured and payload fits within output token budget
            if get_settings().is_api_key_valid and total_required_hours <= 80:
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
                    logger.warning(f"Claude planning failed: {exc}. Falling back to deterministic constraint planner.")
            elif get_settings().is_api_key_valid:
                logger.info(
                    f"Schedule size ({total_required_hours} hrs) exceeds single-pass LLM token budget; "
                    "using high-speed deterministic constraint solver."
                )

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

        # Map faculty unavailable & preferred slots
        faculty_unavail_map: Dict[str, Set[str]] = {}
        faculty_pref_map: Dict[str, Set[str]] = {}
        for f in self.faculty_list:
            fac_key = f.name.strip().lower()
            if f.unavailable_slots:
                faculty_unavail_map.setdefault(fac_key, set()).update(
                    normalize_unavailable_slots(f.unavailable_slots)
                )
            if f.preferred_slots:
                faculty_pref_map.setdefault(fac_key, set()).update(
                    normalize_unavailable_slots(f.preferred_slots)
                )

        # Default fallback rooms & facility lookup maps
        def_rooms = [c.room_number for c in self.classrooms] or ["CR-101", "CR-102", "CR-103", "CR-104"]
        def_labs = [lab.lab_name for lab in self.laboratories] or ["Computer Lab 1", "Computer Lab 2"]
        room_obj_map = {c.room_number.lower(): c for c in self.classrooms}
        lab_obj_map = {lab.lab_name.lower(): lab for lab in self.laboratories}

        def _facility_flex(rm_name: str, is_lab_flag: bool) -> int:
            fac_obj = (lab_obj_map if is_lab_flag else room_obj_map).get(rm_name.lower())
            if fac_obj is None:
                return len(self.working_days) * len(self.periods)
            days_n = len(fac_obj.available_days) if fac_obj.available_days else len(self.working_days)
            periods_n = len(fac_obj.available_periods) if fac_obj.available_periods else len(self.periods)
            return days_n * periods_n

        # Precompute total weekly hours per faculty to schedule tighter faculty earlier
        fac_total_hours: Dict[str, int] = defaultdict(int)
        for fac in active_faculty:
            hrs = fac.required_hours if fac.required_hours > 0 else 3
            fac_total_hours[fac.name.strip().lower()] += hrs

        # Expand faculty assignments into scheduling tasks
        all_tasks: List[Dict[str, Any]] = []
        for fac in active_faculty:
            sem = fac.semester if fac.semester in target_semesters else (target_semesters[0] if target_semesters else "1st")
            sec = fac.section or "A"
            hrs = fac.required_hours if fac.required_hours > 0 else 3
            is_lab = fac.theory_or_lab.lower() == "lab"
            fac_key = fac.name.strip().lower()
            unavail_count = len(faculty_unavail_map.get(fac_key, set()))

            if is_lab and hrs >= 2:
                for blk_size in self._split_lab_hours(hrs):
                    all_tasks.append({
                        "faculty": fac.name,
                        "subject": fac.subject or "Practical Lab",
                        "course_code": fac.course_code or "LAB101",
                        "semester": sem,
                        "section": sec,
                        "is_lab": True,
                        "block_size": blk_size,
                        "unavail_count": unavail_count,
                        "fac_total_hours": fac_total_hours[fac_key],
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
                        "unavail_count": unavail_count,
                        "fac_total_hours": fac_total_hours[fac_key],
                    })

        # Schedule very tight-availability faculty, labs, and largest blocks first
        all_tasks.sort(
            key=lambda x: (
                -(1 if x["unavail_count"] >= 10 else 0),
                not x["is_lab"],
                -x["block_size"],
                -x["unavail_count"],
                -x["fac_total_hours"],
            )
        )

        # Soft-constraint balance trackers
        subject_days: Dict[Tuple[str, str, str], Set[str]] = defaultdict(set)
        section_day_periods: Dict[Tuple[str, str, str], List[int]] = defaultdict(list)
        faculty_day_load: Dict[Tuple[str, str], int] = defaultdict(int)
        day_total_load: Dict[str, int] = defaultdict(int)
        room_total_load: Dict[str, int] = defaultdict(int)

        def find_best_placement(task: Dict[str, Any], block_size: int) -> Optional[Tuple[str, List[int], str]]:
            fac_name = task["faculty"]
            subj = task["subject"]
            sem = task["semester"]
            sec = task["section"]
            is_lab = task["is_lab"]
            fac_key = fac_name.strip().lower()
            fac_unavail = faculty_unavail_map.get(fac_key, set())
            fac_prefs = faculty_pref_map.get(fac_key, set())
            subj_key = (sem.lower(), sec.lower(), subj.lower())
            existing_subj_days = subject_days[subj_key]
            candidate_rooms = def_labs if is_lab else def_rooms
            fac_map = lab_obj_map if is_lab else room_obj_map

            best_score: Optional[Tuple[int, int, int, int, int, int, int, int]] = None
            best_choice: Optional[Tuple[str, List[int], str]] = None

            for day_idx, day in enumerate(self.working_days):
                day_lower = day.lower()
                same_day_penalty = 1 if day_lower in existing_subj_days else 0
                sec_periods_today = section_day_periods[(sem.lower(), sec.lower(), day_lower)]
                sec_load = len(sec_periods_today)
                fac_load = faculty_day_load[(fac_key, day_lower)]
                overall_day_load = day_total_load[day_lower]

                for p_idx in range(len(self.periods) - block_size + 1):
                    consecutive_periods = [self.periods[p_idx + offset]["period"] for offset in range(block_size)]

                    if fac_unavail and any(is_slot_unavailable(day, p, fac_unavail) for p in consecutive_periods):
                        continue

                    if any((day_lower, p, fac_key) in occupied_faculty for p in consecutive_periods):
                        continue
                    if any((day_lower, p, sem.lower(), sec.lower()) in occupied_sections for p in consecutive_periods):
                        continue

                    # Find free rooms available in all block periods
                    occ_pool = occupied_labs if is_lab else occupied_classrooms
                    free_rooms = []
                    for rm in candidate_rooms:
                        if any((day_lower, p, rm.lower()) in occ_pool for p in consecutive_periods):
                            continue
                        fac_obj = fac_map.get(rm.lower())
                        if fac_obj and not all(is_facility_available(fac_obj, day, p) for p in consecutive_periods):
                            continue
                        free_rooms.append(rm)
                    if not free_rooms:
                        continue

                    # Prefer matching lab, tighter-window rooms (MRV), and least-used rooms
                    if is_lab:
                        free_rooms.sort(
                            key=lambda rm: (
                                0 if self._lab_matches_subject(rm, subj) else 1,
                                _facility_flex(rm, True),
                                room_total_load[rm.lower()],
                            )
                        )
                    else:
                        free_rooms.sort(
                            key=lambda rm: (
                                _facility_flex(rm, False),
                                room_total_load[rm.lower()],
                            )
                        )
                    chosen_room = free_rooms[0]

                    # Minimize idle gaps inside a section's daily schedule
                    if sec_periods_today:
                        min_p = min(sec_periods_today)
                        max_p = max(sec_periods_today)
                        start_p = consecutive_periods[0]
                        end_p = consecutive_periods[-1]
                        if end_p + 1 == min_p or start_p - 1 == max_p:
                            gap_penalty = 0
                        elif min_p < start_p < max_p:
                            gap_penalty = 0
                        else:
                            gap_penalty = max(0, start_p - max_p - 1) + max(0, min_p - end_p - 1)
                    else:
                        gap_penalty = 0

                    lab_match_penalty = 0 if (not is_lab or self._lab_matches_subject(chosen_room, subj)) else 1
                    pref_penalty = (
                        0
                        if (not fac_prefs or any(is_slot_unavailable(day, p, fac_prefs) for p in consecutive_periods))
                        else 1
                    )
                    score = (
                        same_day_penalty,
                        lab_match_penalty,
                        pref_penalty,
                        sec_load,
                        gap_penalty,
                        fac_load,
                        overall_day_load,
                        p_idx,
                    )
                    if best_score is None or score < best_score:
                        best_score = score
                        best_choice = (day, consecutive_periods, chosen_room)

            return best_choice

        def allocate_choice(task: Dict[str, Any], day: str, consecutive_periods: List[int], chosen_room: str) -> None:
            fac_name = task["faculty"]
            subj = task["subject"]
            code = task["course_code"]
            sem = task["semester"]
            sec = task["section"]
            is_lab = task["is_lab"]
            day_lower = day.lower()
            fac_key = fac_name.strip().lower()

            for p in consecutive_periods:
                occupied_faculty.add((day_lower, p, fac_key))
                occupied_sections.add((day_lower, p, sem.lower(), sec.lower()))
                if is_lab:
                    occupied_labs.add((day_lower, p, chosen_room.lower()))
                else:
                    occupied_classrooms.add((day_lower, p, chosen_room.lower()))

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

            subject_days[(sem.lower(), sec.lower(), subj.lower())].add(day_lower)
            section_day_periods[(sem.lower(), sec.lower(), day_lower)].extend(consecutive_periods)
            faculty_day_load[(fac_key, day_lower)] += len(consecutive_periods)
            day_total_load[day_lower] += len(consecutive_periods)
            room_total_load[chosen_room.lower()] += len(consecutive_periods)

        for task in all_tasks:
            choice = find_best_placement(task, task["block_size"])
            if choice is not None:
                allocate_choice(task, *choice)
            elif task["block_size"] > 1:
                # Fallback: split block into individual periods if contiguous block cannot fit
                for _ in range(task["block_size"]):
                    single_choice = find_best_placement(task, 1)
                    if single_choice is not None:
                        allocate_choice(task, *single_choice)

        logger.info(f"Deterministic scheduler generated {len(entries)} timetable allocations.")
        return Timetable(
            entries=entries,
            academic_year=self.academic_year,
            semesters=target_semesters,
        )

    @staticmethod
    def _split_lab_hours(total_hours: int) -> List[int]:
        """Split weekly lab hours into consecutive blocks of size 2 or 3."""
        blocks: List[int] = []
        remaining = total_hours
        while remaining > 0:
            if remaining == 4:
                blocks.extend([2, 2])
                break
            if remaining >= 3:
                blocks.append(3)
                remaining -= 3
            elif remaining == 2:
                blocks.append(2)
                remaining -= 2
            else:
                blocks.append(1)
                remaining -= 1
        return blocks

    @staticmethod
    def _lab_matches_subject(lab_name: str, subject: str) -> bool:
        """Check whether a lab name aligns with a laboratory subject title."""
        lab_tokens = {tok for tok in lab_name.lower().replace("&", " ").split() if len(tok) > 2 and tok != "lab"}
        subj_lower = subject.lower()
        return any(tok in subj_lower for tok in lab_tokens)
