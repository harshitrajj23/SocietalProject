"""Deterministic validation engine for academic timetables.

Executes all constraint checks from conflict_detector, aggregates conflict counts,
and compiles the structured VALIDATION RESULT report as specified in Section 12.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from data.models import Classroom, Conflict, Faculty, Laboratory, Timetable, ValidationResult
from scheduler.conflict_detector import ConflictDetector
from utils.logging_config import get_logger

logger = get_logger("constraint_validator")


class ConstraintValidator:
    """Verifies academic timetables against all institutional scheduling constraints."""

    def __init__(
        self,
        faculty_list: Optional[List[Faculty]] = None,
        classrooms: Optional[List[Classroom]] = None,
        laboratories: Optional[List[Laboratory]] = None,
    ) -> None:
        self.faculty_list = faculty_list or []
        self.classrooms = classrooms or []
        self.laboratories = laboratories or []
        self.detector = ConflictDetector(
            faculty_list=self.faculty_list,
            classrooms=self.classrooms,
            laboratories=self.laboratories,
        )

    def validate_timetable(self, timetable: Timetable) -> ValidationResult:
        """Run complete deterministic validation suite on the timetable.

        Args:
            timetable: Generated Timetable object.

        Returns:
            ValidationResult with detailed conflict breakdowns and status report.
        """
        entries = timetable.entries
        hard_conflicts: List[Conflict] = []
        soft_conflicts: List[Conflict] = []

        # 1. Faculty conflicts
        fac_conflicts = self.detector.detect_faculty_conflicts(entries)
        hard_conflicts.extend(fac_conflicts)

        # 2. Section conflicts
        sec_conflicts = self.detector.detect_section_conflicts(entries)
        hard_conflicts.extend(sec_conflicts)

        # 3. Classroom conflicts
        room_conflicts = self.detector.detect_classroom_conflicts(entries)
        hard_conflicts.extend(room_conflicts)

        # 4. Laboratory conflicts
        lab_conflicts = self.detector.detect_laboratory_conflicts(entries)
        hard_conflicts.extend(lab_conflicts)

        # 5. Workload violations
        workload_conflicts = self.detector.detect_workload_conflicts(entries, self.faculty_list)
        hard_conflicts.extend(workload_conflicts)

        # 6. Faculty and room availability conflicts
        avail_conflicts = self.detector.detect_availability_conflicts(entries, self.faculty_list)
        room_avail_conflicts = self.detector.detect_room_availability_conflicts(entries)
        hard_conflicts.extend(avail_conflicts)
        hard_conflicts.extend(room_avail_conflicts)

        # 7. Duplicate entries
        dup_conflicts = self.detector.detect_duplicate_entries(entries)
        hard_conflicts.extend(dup_conflicts)

        # 8. Missing subject hours
        hour_conflicts = self.detector.detect_subject_hour_discrepancies(entries, self.faculty_list)
        hard_conflicts.extend(hour_conflicts)

        # Soft constraints
        consec_lab = self.detector.detect_consecutive_lab_violations(entries)
        soft_conflicts.extend(consec_lab)

        is_valid = len(hard_conflicts) == 0

        missing_hours = [c for c in hour_conflicts if c.conflict_type != "SubjectHourExcess"]
        excess_hours = [c for c in hour_conflicts if c.conflict_type == "SubjectHourExcess"]

        summary_counts: Dict[str, int] = {
            "Faculty conflicts": len(fac_conflicts),
            "Class conflicts": len(sec_conflicts),
            "Room conflicts": len(room_conflicts),
            "Laboratory conflicts": len(lab_conflicts),
            "Workload violations": len(workload_conflicts),
            "Availability violations": len(avail_conflicts) + len(room_avail_conflicts),
            "Missing subject hours": len(missing_hours),
            "Duplicate allocations": len(dup_conflicts) + len(excess_hours),
        }

        # Build Section 12 compliant report text
        status_text = "PASS" if is_valid else "FAIL"
        report_lines = [
            "VALIDATION RESULT",
            "",
            f"Status: {status_text}",
            "",
            f"Faculty conflicts: {summary_counts['Faculty conflicts']}",
            f"Class conflicts: {summary_counts['Class conflicts']}",
            f"Room conflicts: {summary_counts['Room conflicts']}",
            f"Laboratory conflicts: {summary_counts['Laboratory conflicts']}",
            f"Workload violations: {summary_counts['Workload violations']}",
            f"Availability violations: {summary_counts['Availability violations']}",
            f"Missing subject hours: {summary_counts['Missing subject hours']}",
            f"Duplicate allocations: {summary_counts['Duplicate allocations']}",
        ]

        if not is_valid:
            report_lines.append("")
            report_lines.append("DETAILS OF CONFLICTS:")
            for idx, c in enumerate(hard_conflicts, 1):
                report_lines.append(f"{idx}. [{c.conflict_type}] {c.description}")

        report_text = "\n".join(report_lines)
        logger.info(f"Timetable validation finished with status: {status_text} (Hard conflicts: {len(hard_conflicts)})")

        return ValidationResult(
            is_valid=is_valid,
            hard_conflicts=hard_conflicts,
            soft_conflicts=soft_conflicts,
            summary_counts=summary_counts,
            report_text=report_text,
        )
