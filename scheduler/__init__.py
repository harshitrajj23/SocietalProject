"""Scheduler package for timetable generation, validation, feasibility, and automated repair."""

from scheduler.conflict_detector import ConflictDetector
from scheduler.constraint_validator import ConstraintValidator
from scheduler.feasibility import (
    SECTION_36_PREFIX,
    FeasibilityChecker,
    check_preflight_feasibility,
)
from scheduler.timetable_generator import TimetableGenerator
from scheduler.timetable_repair import TimetableRepairer

__all__ = [
    "ConflictDetector",
    "ConstraintValidator",
    "TimetableGenerator",
    "TimetableRepairer",
    "FeasibilityChecker",
    "check_preflight_feasibility",
    "SECTION_36_PREFIX",
]
