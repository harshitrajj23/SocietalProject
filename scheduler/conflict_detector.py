"""Deterministic conflict detection engine for academic timetables.

Implements zero-tolerance checks for all HARD CONSTRAINTS (Section 8) and evaluates
optimization criteria for SOFT CONSTRAINTS (Section 9), including multi-semester faculty
non-overlap (Section 34) and redundancy prevention (Section 35).
"""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Optional, Set, Tuple, Union

from data.models import Classroom, Conflict, Faculty, Laboratory, TimetableEntry
from utils.logging_config import get_logger

logger = get_logger("conflict_detector")


def normalize_unavailable_slot(slot: str) -> str:
    """Normalize a slot string for comparison (lowercase, spaces stripped)."""
    return slot.strip().lower().replace(" ", "")


def normalize_unavailable_slots(slots: List[str]) -> Set[str]:
    """Normalize a list of unavailable slot strings into a set."""
    return {normalize_unavailable_slot(s) for s in slots if s and s.strip()}


def is_facility_available(facility: Union[Classroom, Laboratory], day: str, period: int) -> bool:
    """Return True if a classroom or laboratory permits scheduling on (day, period)."""
    avail_days = {d.strip().lower() for d in (facility.available_days or []) if d and d.strip()}
    if avail_days and day.strip().lower() not in avail_days:
        return False
    avail_periods = set(facility.available_periods or [])
    if avail_periods and period not in avail_periods:
        return False
    return True


def is_slot_unavailable(
    day: str,
    period: int,
    unavailable_slots: Union[List[str], Set[str]],
) -> bool:
    """Check if (day, period) matches any unavailable slot for a faculty.

    Matches against:
    - {day}period{period} (e.g. 'mondayperiod1')
    - {day}p{period}      (e.g. 'mondayp1')
    - {day}_{period}      (e.g. 'monday_1')
    - {day}               (e.g. 'monday', whole day)
    """
    if not unavailable_slots:
        return False
    if isinstance(unavailable_slots, set):
        unavail_set = unavailable_slots
    else:
        unavail_set = normalize_unavailable_slots(unavailable_slots)

    d = day.strip().lower()
    slot_keys = [
        f"{d}period{period}",
        f"{d}p{period}",
        f"{d}_{period}",
        d,
    ]
    return any(k in unavail_set for k in slot_keys)


class ConflictDetector:
    """Detects scheduling collisions and constraint violations in academic timetables."""

    def __init__(
        self,
        faculty_list: Optional[List[Faculty]] = None,
        classrooms: Optional[List[Classroom]] = None,
        laboratories: Optional[List[Laboratory]] = None,
    ) -> None:
        self.faculty_map: Dict[str, Faculty] = {f.name.lower(): f for f in (faculty_list or [])}
        self.classroom_map: Dict[str, Classroom] = {c.room_number.lower(): c for c in (classrooms or [])}
        self.lab_map: Dict[str, Laboratory] = {lab.lab_name.lower(): lab for lab in (laboratories or [])}
        # Also map lab room numbers
        for lab in (laboratories or []):
            if lab.room_number:
                self.lab_map[lab.room_number.lower()] = lab

    def detect_faculty_conflicts(self, entries: List[TimetableEntry]) -> List[Conflict]:
        """Detect cross-semester faculty collisions: same faculty scheduled in multiple places at the same time."""
        conflicts: List[Conflict] = []
        # Key: (day.lower(), period, faculty.lower()) -> List[TimetableEntry]
        faculty_slots: Dict[Tuple[str, int, str], List[TimetableEntry]] = defaultdict(list)

        for entry in entries:
            fac = entry.faculty.strip()
            if not fac or fac.lower() in ("tbd", "unassigned", "none", "-"):
                continue
            key = (entry.day.lower(), entry.period, fac.lower())
            faculty_slots[key].append(entry)

        for (day, period, fac_name), slot_entries in faculty_slots.items():
            if len(slot_entries) > 1:
                sem_sections = [f"{e.semester} Sem (Sec {e.section})" for e in slot_entries]
                conflicts.append(
                    Conflict(
                        conflict_type="FacultyConflict",
                        severity="HARD",
                        day=slot_entries[0].day,
                        period=period,
                        faculty=slot_entries[0].faculty,
                        description=(
                            f"Faculty conflict: '{slot_entries[0].faculty}' is simultaneously "
                            f"assigned to multiple classes on {slot_entries[0].day} Period {period}: "
                            f"{', '.join(sem_sections)}."
                        ),
                    )
                )

        return conflicts

    def detect_classroom_conflicts(self, entries: List[TimetableEntry]) -> List[Conflict]:
        """Detect room collisions: classroom assigned to two classes simultaneously."""
        conflicts: List[Conflict] = []
        room_slots: Dict[Tuple[str, int, str], List[TimetableEntry]] = defaultdict(list)

        for entry in entries:
            room = entry.room.strip()
            if not room:
                continue
            # If session is Lab, handled by laboratory detector
            if entry.session_type.lower() == "lab":
                continue

            key = (entry.day.lower(), entry.period, room.lower())
            room_slots[key].append(entry)

        for (day, period, room_name), slot_entries in room_slots.items():
            if len(slot_entries) > 1:
                assignments = [f"{e.subject} ({e.semester} Sem {e.section})" for e in slot_entries]
                conflicts.append(
                    Conflict(
                        conflict_type="ClassroomConflict",
                        severity="HARD",
                        day=slot_entries[0].day,
                        period=period,
                        room=slot_entries[0].room,
                        description=(
                            f"Classroom conflict: Room '{slot_entries[0].room}' is assigned to multiple "
                            f"classes on {slot_entries[0].day} Period {period}: {', '.join(assignments)}."
                        ),
                    )
                )

        return conflicts

    def detect_laboratory_conflicts(self, entries: List[TimetableEntry]) -> List[Conflict]:
        """Detect laboratory collisions: lab assigned to two sessions simultaneously."""
        conflicts: List[Conflict] = []
        lab_slots: Dict[Tuple[str, int, str], List[TimetableEntry]] = defaultdict(list)

        for entry in entries:
            room = entry.room.strip()
            if not room or entry.session_type.lower() != "lab":
                continue

            key = (entry.day.lower(), entry.period, room.lower())
            lab_slots[key].append(entry)

        for (day, period, lab_name), slot_entries in lab_slots.items():
            if len(slot_entries) > 1:
                assignments = [f"{e.subject} ({e.semester} Sem {e.section})" for e in slot_entries]
                conflicts.append(
                    Conflict(
                        conflict_type="LaboratoryConflict",
                        severity="HARD",
                        day=slot_entries[0].day,
                        period=period,
                        room=slot_entries[0].room,
                        description=(
                            f"Laboratory conflict: Laboratory '{slot_entries[0].room}' is assigned to "
                            f"multiple lab sessions on {slot_entries[0].day} Period {period}: {', '.join(assignments)}."
                        ),
                    )
                )

        return conflicts

    def detect_section_conflicts(self, entries: List[TimetableEntry]) -> List[Conflict]:
        """Detect section collisions: same semester and section scheduled for two subjects at once."""
        conflicts: List[Conflict] = []
        section_slots: Dict[Tuple[str, int, str, str], List[TimetableEntry]] = defaultdict(list)

        for entry in entries:
            key = (entry.day.lower(), entry.period, entry.semester.lower(), entry.section.lower())
            section_slots[key].append(entry)

        for (day, period, sem, sec), slot_entries in section_slots.items():
            if len(slot_entries) > 1:
                subjects = [f"'{e.subject}' ({e.faculty})" for e in slot_entries]
                conflicts.append(
                    Conflict(
                        conflict_type="SectionConflict",
                        severity="HARD",
                        day=slot_entries[0].day,
                        period=period,
                        semester=slot_entries[0].semester,
                        section=slot_entries[0].section,
                        description=(
                            f"Section conflict: {slot_entries[0].semester} Semester Section {slot_entries[0].section} "
                            f"is assigned to multiple subjects on {slot_entries[0].day} Period {period}: "
                            f"{', '.join(subjects)}."
                        ),
                    )
                )

        return conflicts

    def detect_duplicate_entries(self, entries: List[TimetableEntry]) -> List[Conflict]:
        """Detect identical timetable entries (Section 35)."""
        conflicts: List[Conflict] = []
        seen: Dict[Tuple[str, int, str, str, str, str], int] = defaultdict(int)

        for entry in entries:
            key = (
                entry.day.lower(),
                entry.period,
                entry.semester.lower(),
                entry.section.lower(),
                entry.subject.lower(),
                entry.faculty.lower(),
            )
            seen[key] += 1
            if seen[key] == 2:
                conflicts.append(
                    Conflict(
                        conflict_type="DuplicateEntryConflict",
                        severity="HARD",
                        day=entry.day,
                        period=entry.period,
                        semester=entry.semester,
                        section=entry.section,
                        faculty=entry.faculty,
                        description=(
                            f"Duplicate timetable allocation detected: {entry.semester} Sem Section {entry.section} "
                            f"for {entry.subject} on {entry.day} Period {entry.period}."
                        ),
                    )
                )

        return conflicts

    def detect_workload_conflicts(
        self, entries: List[TimetableEntry], faculty_list: List[Faculty]
    ) -> List[Conflict]:
        """Detect faculty workload violations exceeding maximum permitted hours (Section 8)."""
        conflicts: List[Conflict] = []
        workload_limits = {f.name.lower(): f.max_weekly_workload for f in faculty_list}
        actual_workload: Dict[str, int] = defaultdict(int)

        for entry in entries:
            fac = entry.faculty.strip()
            if fac:
                actual_workload[fac.lower()] += 1

        for fac_name_lower, hours in actual_workload.items():
            limit = workload_limits.get(fac_name_lower, 18)
            if hours > limit:
                # Find display name
                display_name = next(
                    (f.name for f in faculty_list if f.name.lower() == fac_name_lower),
                    fac_name_lower,
                )
                conflicts.append(
                    Conflict(
                        conflict_type="WorkloadConflict",
                        severity="HARD",
                        faculty=display_name,
                        description=(
                            f"Workload violation: Faculty '{display_name}' is scheduled for {hours} "
                            f"weekly teaching hours, which exceeds their limit of {limit} hours."
                        ),
                    )
                )

        return conflicts

    def detect_availability_conflicts(
        self, entries: List[TimetableEntry], faculty_list: List[Faculty]
    ) -> List[Conflict]:
        """Detect faculty assigned to explicitly unavailable slots."""
        conflicts: List[Conflict] = []
        unavailable_map: Dict[str, Set[str]] = {}

        for f in faculty_list:
            if f.unavailable_slots:
                fac_key = f.name.strip().lower()
                if fac_key not in unavailable_map:
                    unavailable_map[fac_key] = set()
                unavailable_map[fac_key].update(normalize_unavailable_slots(f.unavailable_slots))

        for entry in entries:
            fac_lower = entry.faculty.strip().lower()
            unavail_set = unavailable_map.get(fac_lower, set())
            if not unavail_set:
                continue

            if is_slot_unavailable(entry.day, entry.period, unavail_set):
                conflicts.append(
                    Conflict(
                        conflict_type="FacultyAvailabilityConflict",
                        severity="HARD",
                        day=entry.day,
                        period=entry.period,
                        faculty=entry.faculty,
                        description=(
                            f"Availability conflict: Faculty '{entry.faculty}' is scheduled on "
                            f"{entry.day} Period {entry.period}, which is marked as unavailable."
                        ),
                    )
                )

        return conflicts

    def detect_room_availability_conflicts(self, entries: List[TimetableEntry]) -> List[Conflict]:
        """Detect classrooms or laboratories scheduled outside their configured available windows."""
        conflicts: List[Conflict] = []
        for entry in entries:
            room_key = entry.room.strip().lower()
            if not room_key:
                continue
            is_lab = entry.session_type.lower() == "lab"
            facility = self.lab_map.get(room_key) if is_lab else self.classroom_map.get(room_key)
            if facility and not is_facility_available(facility, entry.day, entry.period):
                conflicts.append(
                    Conflict(
                        conflict_type="RoomAvailabilityConflict",
                        severity="HARD",
                        day=entry.day,
                        period=entry.period,
                        room=entry.room,
                        description=(
                            f"Room availability conflict: '{entry.room}' is not available on "
                            f"{entry.day} Period {entry.period}."
                        ),
                    )
                )
        return conflicts

    def detect_subject_hour_discrepancies(
        self, entries: List[TimetableEntry], faculty_list: List[Faculty]
    ) -> List[Conflict]:
        """Verify that scheduled hours match the exact required hours for each course."""
        conflicts: List[Conflict] = []
        for f in faculty_list:
            if f.subject and f.required_hours > 0:
                if f.semester and f.section:
                    actual = sum(
                        1 for e in entries
                        if e.semester.lower() == f.semester.lower()
                        and e.section.lower() == f.section.lower()
                        and e.subject.lower() == f.subject.lower()
                    )
                    sem_label = f.semester
                    sec_label = f.section
                else:
                    actual = sum(
                        1 for e in entries
                        if e.subject.lower() == f.subject.lower()
                    )
                    sem_label = f.semester or "All"
                    sec_label = f.section or "All"

                if actual > f.required_hours:
                    conflicts.append(
                        Conflict(
                            conflict_type="SubjectHourExcess",
                            severity="HARD",
                            semester=sem_label,
                            section=sec_label,
                            description=(
                                f"Subject hour excess: '{f.subject.upper()}' for {sem_label} Sem "
                                f"Section {sec_label} requires {f.required_hours} hours, but {actual} hours are scheduled "
                                f"(scheduled {actual}, required {f.required_hours})."
                            ),
                        )
                    )
                elif actual < f.required_hours:
                    conflicts.append(
                        Conflict(
                            conflict_type="SubjectHourDiscrepancy",
                            severity="HARD",
                            semester=sem_label,
                            section=sec_label,
                            description=(
                                f"Subject hour discrepancy: '{f.subject.upper()}' for {sem_label} Sem "
                                f"Section {sec_label} requires {f.required_hours} hours, but {actual} hours are scheduled "
                                f"(scheduled {actual}, required {f.required_hours})."
                            ),
                        )
                    )

        return conflicts

    def detect_consecutive_lab_violations(self, entries: List[TimetableEntry]) -> List[Conflict]:
        """Soft constraint check: laboratory sessions should occupy consecutive periods."""
        conflicts: List[Conflict] = []
        # Group labs by (day, semester, section, subject)
        lab_groups: Dict[Tuple[str, str, str, str], List[int]] = defaultdict(list)

        for entry in entries:
            if entry.session_type.lower() == "lab":
                key = (
                    entry.day.lower(),
                    entry.semester.lower(),
                    entry.section.lower(),
                    entry.subject.lower(),
                )
                lab_groups[key].append(entry.period)

        for (day, sem, sec, subj), periods in lab_groups.items():
            if len(periods) > 1:
                sorted_periods = sorted(periods)
                # Check if consecutive
                is_consecutive = all(
                    sorted_periods[i] + 1 == sorted_periods[i + 1]
                    for i in range(len(sorted_periods) - 1)
                )
                if not is_consecutive:
                    conflicts.append(
                        Conflict(
                            conflict_type="LabConsecutivePeriodsViolation",
                            severity="SOFT",
                            day=day.capitalize(),
                            semester=sem.capitalize(),
                            section=sec.upper(),
                            description=(
                                f"Lab consecutive period recommendation: Lab '{subj.upper()}' for {sem.capitalize()} "
                                f"Section {sec.upper()} on {day.capitalize()} is split across non-consecutive periods: "
                                f"{sorted_periods}."
                            ),
                        )
                    )

        return conflicts
