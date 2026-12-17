"""Automatic timetable repair mechanism.

Implements iterative conflict resolution complying with Section 13:
1. Identifies exact conflicts.
2. Identifies alternative valid slots, rooms, and faculty schedules.
3. Invokes LLM repair or executes deterministic local search reassignment.
4. Limits repair cycles to configured MAX_REPAIR_ATTEMPTS.
"""

from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional, Set, Tuple

from ai.llm_client import TimetableLLMClient
from ai.timetable_parser import parse_timetable_response
from ai.timetable_prompt import SYSTEM_PROMPT, build_repair_user_prompt
from config.settings import get_settings
from data.models import Conflict, Timetable, TimetableEntry, ValidationResult
from scheduler.conflict_detector import (
    is_facility_available,
    is_slot_unavailable,
    normalize_unavailable_slots,
)
from scheduler.constraint_validator import ConstraintValidator
from utils.logging_config import get_logger

logger = get_logger("timetable_repair")


class TimetableRepairer:
    """Repairs invalid timetable allocations iteratively."""

    def __init__(
        self,
        validator: ConstraintValidator,
        ai_client: Optional[TimetableLLMClient] = None,
        max_attempts: Optional[int] = None,
    ) -> None:
        self.validator = validator
        self.ai_client = ai_client
        self.max_attempts = max_attempts or get_settings().max_repair_attempts

    def repair_timetable(
        self,
        initial_timetable: Timetable,
        initial_validation: ValidationResult,
        working_days: List[str],
        periods: List[Dict[str, Any]],
    ) -> Tuple[Timetable, ValidationResult, int]:
        """Perform automatic repair loop up to max_attempts.

        Args:
            initial_timetable: Current Timetable with detected conflicts.
            initial_validation: Validation result of initial timetable.
            working_days: List of active days.
            periods: List of period configuration dicts.

        Returns:
            Tuple of (repaired_timetable, final_validation_result, attempts_taken).
        """
        current_timetable = copy.deepcopy(initial_timetable)
        current_validation = initial_validation
        attempts = 0

        while not current_validation.is_valid and attempts < self.max_attempts:
            attempts += 1
            logger.info(f"Initiating repair attempt {attempts}/{self.max_attempts}...")

            # 1. Try LLM-based repair if client available and configured
            if self.ai_client is not None and get_settings().is_api_key_valid:
                try:
                    self._attempt_llm_repair(
                        current_timetable,
                        current_validation.hard_conflicts,
                        working_days,
                        periods,
                    )
                except Exception as exc:
                    logger.warning(f"LLM repair attempt {attempts} failed: {type(exc).__name__}")
                current_validation = self.validator.validate_timetable(current_timetable)

            # 2. Fall back to deterministic heuristic slot repair if still invalid
            if not current_validation.is_valid:
                current_timetable = self._heuristic_slot_repair(
                    current_timetable,
                    current_validation.hard_conflicts,
                    working_days,
                    periods,
                )
                current_validation = self.validator.validate_timetable(current_timetable)

            # 3. Check if timetable is now valid
            if current_validation.is_valid:
                logger.info(f"Timetable successfully repaired on attempt {attempts}!")
                break

        return current_timetable, current_validation, attempts

    def _attempt_llm_repair(
        self,
        timetable: Timetable,
        conflicts: List[Conflict],
        working_days: List[str],
        periods: List[Dict[str, Any]],
    ) -> bool:
        """Send conflict details to OpenAI model for targeted slot repair."""
        if not self.ai_client:
            return False

        entries_json = [e.model_dump() for e in timetable.entries]
        prompt = build_repair_user_prompt(
            current_entries=entries_json,
            conflicts=conflicts,
            classrooms=self.validator.classrooms,
            laboratories=self.validator.laboratories,
            working_days=working_days,
            periods=periods,
        )

        response = self.ai_client.generate_completion(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=prompt,
        )

        repaired_tt, err = parse_timetable_response(response, default_academic_year=timetable.academic_year)
        if repaired_tt and len(repaired_tt.entries) > 0:
            timetable.entries = repaired_tt.entries
            return True
        return False

    def _heuristic_slot_repair(
        self,
        timetable: Timetable,
        conflicts: List[Conflict],
        working_days: List[str],
        periods: List[Dict[str, Any]],
    ) -> Timetable:
        """Deterministic reallocation of conflicting entries to free collision-free slots."""
        entries = timetable.entries

        # Map conflicting entries
        for conflict in conflicts:
            if conflict.day and conflict.period:
                # Find matching entry
                for idx, entry in enumerate(entries):
                    if entry.day == conflict.day and entry.period == conflict.period:
                        if conflict.faculty and entry.faculty.lower() != conflict.faculty.lower():
                            continue
                        if conflict.room and entry.room and entry.room.lower() != conflict.room.lower():
                            continue
                        if (
                            conflict.semester
                            and conflict.section
                            and (
                                entry.semester.lower() != conflict.semester.lower()
                                or entry.section.lower() != conflict.section.lower()
                            )
                        ):
                            continue
                        # Try to find a collision-free slot (day, period, room)
                        free_slot = self._find_free_slot(
                            entry=entry,
                            existing_entries=entries,
                            working_days=working_days,
                            periods=periods,
                        )
                        if free_slot:
                            new_day, new_period, new_room = free_slot
                            logger.info(
                                f"Reassigning conflicting entry '{entry.subject}' from "
                                f"{entry.day} P{entry.period} ({entry.room}) to {new_day} P{new_period} ({new_room})"
                            )
                            entries[idx].day = new_day
                            entries[idx].period = new_period
                            entries[idx].room = new_room
                            # Re-match period start/end time
                            for p_info in periods:
                                if p_info.get("period") == new_period:
                                    entries[idx].start_time = p_info.get("start_time", entries[idx].start_time)
                                    entries[idx].end_time = p_info.get("end_time", entries[idx].end_time)
                            break

        return timetable

    def _find_free_slot(
        self,
        entry: TimetableEntry,
        existing_entries: List[TimetableEntry],
        working_days: List[str],
        periods: List[Dict[str, Any]],
    ) -> Optional[Tuple[str, int, str]]:
        """Identify a day, period, and room where the entry's faculty, section, and room are all free."""
        period_nums = [p.get("period") for p in periods if isinstance(p.get("period"), int)]
        if not period_nums:
            period_nums = list(range(1, 8))

        is_lab = entry.session_type.lower() == "lab"
        candidate_rooms = (
            [lab.lab_name for lab in self.validator.laboratories] if is_lab
            else [c.room_number for c in self.validator.classrooms]
        )
        if entry.room and entry.room not in candidate_rooms:
            candidate_rooms.insert(0, entry.room)
        if not candidate_rooms:
            candidate_rooms = [entry.room or "CR-101"]

        # Collect unavailable slots for entry's faculty
        fac_unavail: Set[str] = set()
        faculty_list = getattr(self.validator, "faculty_list", []) or []
        for f in faculty_list:
            if f.name.strip().lower() == entry.faculty.strip().lower() and f.unavailable_slots:
                fac_unavail.update(normalize_unavailable_slots(f.unavailable_slots))

        occupied_fac: set[Tuple[str, int]] = set()
        occupied_sec: set[Tuple[str, int]] = set()
        occupied_room: set[Tuple[str, int, str]] = set()

        for e in existing_entries:
            if e is entry:
                continue
            if e.faculty.lower() == entry.faculty.lower():
                occupied_fac.add((e.day.lower(), e.period))
            if e.semester.lower() == entry.semester.lower() and e.section.lower() == entry.section.lower():
                occupied_sec.add((e.day.lower(), e.period))
            if e.room:
                occupied_room.add((e.day.lower(), e.period, e.room.lower()))

        fac_obj_map = (
            {lab.lab_name.lower(): lab for lab in self.validator.laboratories}
            if is_lab
            else {c.room_number.lower(): c for c in self.validator.classrooms}
        )

        for day in working_days:
            for p in period_nums:
                # Exclude conflicting entry's current slot so it cannot be moved back into the same slot
                if day.lower() == entry.day.lower() and p == entry.period:
                    continue
                # Skip slot if faculty is unavailable
                if is_slot_unavailable(day, p, fac_unavail):
                    continue
                slot = (day.lower(), p)
                if slot not in occupied_fac and slot not in occupied_sec:
                    for rm in candidate_rooms:
                        if (day.lower(), p, rm.lower()) in occupied_room:
                            continue
                        fac_obj = fac_obj_map.get(rm.lower())
                        if fac_obj and not is_facility_available(fac_obj, day, p):
                            continue
                        return day, p, rm

        return None
