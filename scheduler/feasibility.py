"""Pre-flight feasibility checker for academic timetable generation.

Implements Section 36 (Impossible Schedule Detection) with zero-tolerance checks
prior to invoking AI planning. Uses the exact Section 36 reporting standard:
'Timetable cannot be generated because the available resources are insufficient.'
followed by the exact reason and affected entities.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Optional, Set

from data.models import Classroom, Course, Faculty, Laboratory
from utils.logging_config import get_logger

logger = get_logger("feasibility")

SECTION_36_PREFIX = "Timetable cannot be generated because the available resources are insufficient."


class FeasibilityChecker:
    """Evaluates mathematical feasibility of scheduling resources against academic requirements."""

    def __init__(
        self,
        faculty_list: List[Faculty],
        classrooms: List[Classroom],
        laboratories: List[Laboratory],
        working_days: List[str],
        periods_per_day: int,
        courses: Optional[List[Course]] = None,
    ) -> None:
        self.faculty_list = faculty_list
        self.classrooms = classrooms
        self.laboratories = laboratories
        self.working_days = working_days
        self.periods_per_day = periods_per_day
        self.courses = courses or []
        self.total_weekly_slots_per_room = len(self.working_days) * self.periods_per_day

    def check_all(self) -> List[str]:
        """Execute all Section 36 impossibility checks.

        Returns:
            List of error strings formatted according to Section 36 standard.
        """
        errors: List[str] = []

        errors.extend(self.check_faculty_workload_and_slots())
        errors.extend(self.check_faculty_availability_sufficiency())
        errors.extend(self.check_laboratory_slot_capacity())
        errors.extend(self.check_classroom_slot_capacity())
        errors.extend(self.check_room_capacity_vs_section_size())
        errors.extend(self.check_unique_lab_contention())

        if errors:
            logger.warning(f"Feasibility audit failed with {len(errors)} infeasible conditions.")
        else:
            logger.info("Feasibility audit passed: all resource requirements are mathematically feasible.")

        return errors

    def check_faculty_workload_and_slots(self) -> List[str]:
        """Check: 1. Faculty required hours vs total weekly slots. 2. Workload vs max_weekly_workload."""
        errors: List[str] = []
        fac_required_agg: Dict[str, int] = defaultdict(int)
        fac_max_cap: Dict[str, int] = {}

        for f in self.faculty_list:
            fac_required_agg[f.name] += f.required_hours
            fac_max_cap[f.name] = max(fac_max_cap.get(f.name, 0), f.max_weekly_workload)

        for fac_name, total_hrs in fac_required_agg.items():
            max_cap = fac_max_cap.get(fac_name, 18)

            # Check 1: Exceeds total available teaching slots in the week
            if total_hrs > self.total_weekly_slots_per_room:
                errors.append(
                    f"{SECTION_36_PREFIX} "
                    f"Reason: Faculty workload exceeds available slots. "
                    f"Affected entity: Faculty '{fac_name}' requires {total_hrs} hours but only "
                    f"{self.total_weekly_slots_per_room} valid teaching slots are available."
                )
            # Check 2: Exceeds permitted weekly workload
            elif total_hrs > max_cap:
                errors.append(
                    f"{SECTION_36_PREFIX} "
                    f"Reason: Faculty workload exceeds permitted workload limit. "
                    f"Affected entity: Faculty '{fac_name}' requires {total_hrs} weekly teaching hours, "
                    f"exceeding their maximum permitted workload of {max_cap} hours."
                )

        return errors

    def check_faculty_availability_sufficiency(self) -> List[str]:
        """Check: Faculty availability is insufficient after deducting unavailable slots."""
        errors: List[str] = []
        fac_required_agg: Dict[str, int] = defaultdict(int)
        fac_unavail_slots: Dict[str, Set[str]] = defaultdict(set)

        for f in self.faculty_list:
            fac_required_agg[f.name] += f.required_hours
            if f.unavailable_slots:
                for slot in f.unavailable_slots:
                    cleaned = slot.strip().lower()
                    if cleaned:
                        fac_unavail_slots[f.name].add(cleaned)

        for fac_name, unavail_set in fac_unavail_slots.items():
            required_hrs = fac_required_agg.get(fac_name, 0)
            unavail_count = len(unavail_set)
            available_slots = max(0, self.total_weekly_slots_per_room - unavail_count)
            if required_hrs > available_slots:
                errors.append(
                    f"{SECTION_36_PREFIX} "
                    f"Reason: Faculty availability is insufficient. "
                    f"Affected entity: Faculty '{fac_name}' requires {required_hrs} hours but is "
                    f"only available for {available_slots} slots after accounting for unavailable periods."
                )

        return errors

    def check_laboratory_slot_capacity(self) -> List[str]:
        """Check: Total required lab hours across all lab courses vs total lab slots."""
        errors: List[str] = []
        total_lab_hours = sum(
            f.required_hours for f in self.faculty_list if f.theory_or_lab.lower() == "lab"
        )
        total_lab_slots = len(self.laboratories) * self.total_weekly_slots_per_room

        if total_lab_hours > total_lab_slots:
            errors.append(
                f"{SECTION_36_PREFIX} "
                f"Reason: More classes require a laboratory than available lab slots. "
                f"Affected entities: Laboratory courses require {total_lab_hours} slots, but only "
                f"{total_lab_slots} laboratory slots exist across all {len(self.laboratories)} laboratories."
            )

        return errors

    def check_classroom_slot_capacity(self) -> List[str]:
        """Check: Total theory hours vs total lecture classroom slots."""
        errors: List[str] = []
        total_theory_hours = sum(
            f.required_hours for f in self.faculty_list if f.theory_or_lab.lower() != "lab"
        )
        total_classroom_slots = len(self.classrooms) * self.total_weekly_slots_per_room

        if total_theory_hours > total_classroom_slots:
            errors.append(
                f"{SECTION_36_PREFIX} "
                f"Reason: Required weekly hours cannot fit into available periods. "
                f"Affected entities: Theory courses require {total_theory_hours} lecture slots, but only "
                f"{total_classroom_slots} classroom slots exist across all {len(self.classrooms)} lecture rooms."
            )

        return errors

    def check_room_capacity_vs_section_size(self) -> List[str]:
        """Check: Section student count / target capacity exceeds capacity of available lecture halls."""
        errors: List[str] = []
        if not self.classrooms:
            return errors

        max_room_cap = max(c.capacity for c in self.classrooms)

        # Check courses target capacity if provided
        for c in self.courses:
            if c.target_capacity > max_room_cap:
                errors.append(
                    f"{SECTION_36_PREFIX} "
                    f"Reason: Room capacity is insufficient. "
                    f"Affected entities: Course '{c.course_name}' ({c.course_code}) requires capacity of "
                    f"{c.target_capacity} students, but maximum classroom capacity is {max_room_cap}."
                )

        return errors

    def check_unique_lab_contention(self) -> List[str]:
        """Check: Two compulsory courses requiring the same unique laboratory simultaneously beyond capacity."""
        errors: List[str] = []
        # Group lab requirements by preferred lab or lab type
        lab_demands: Dict[str, List[str]] = defaultdict(list)
        lab_demand_hours: Dict[str, int] = defaultdict(int)

        for f in self.faculty_list:
            if f.theory_or_lab.lower() == "lab" and f.subject:
                # Find matching lab or lab type
                matched_lab = None
                for lab in self.laboratories:
                    if lab.lab_name.lower() in f.subject.lower() or f.subject.lower() in lab.lab_name.lower():
                        matched_lab = lab.lab_name
                        break
                if matched_lab:
                    lab_demands[matched_lab].append(f"{f.subject} ({f.semester} Sem)")
                    lab_demand_hours[matched_lab] += f.required_hours

        # Check if single unique lab is over-demanded
        for lab_name, demand_hrs in lab_demand_hours.items():
            matching_labs = [lab for lab in self.laboratories if lab.lab_name == lab_name]
            capacity_slots = len(matching_labs) * self.total_weekly_slots_per_room
            if len(matching_labs) == 1 and demand_hrs > capacity_slots:
                affected_courses = ", ".join(lab_demands[lab_name])
                errors.append(
                    f"{SECTION_36_PREFIX} "
                    f"Reason: Two compulsory courses require the same unique laboratory simultaneously. "
                    f"Affected entities: Unique laboratory '{lab_name}' required for {demand_hrs} slots "
                    f"across courses [{affected_courses}], exceeding its total available slots of {capacity_slots}."
                )

        return errors


def check_preflight_feasibility(
    faculty_list: List[Faculty],
    classrooms: List[Classroom],
    laboratories: List[Laboratory],
    working_days: List[str],
    periods_per_day: int,
    courses: Optional[List[Course]] = None,
) -> List[str]:
    """Convenience functional wrapper for FeasibilityChecker."""
    checker = FeasibilityChecker(
        faculty_list=faculty_list,
        classrooms=classrooms,
        laboratories=laboratories,
        working_days=working_days,
        periods_per_day=periods_per_day,
        courses=courses,
    )
    return checker.check_all()
