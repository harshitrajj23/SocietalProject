"""Parser for structured LLM timetable outputs.

Parses raw LLM responses, extracts JSON payloads safely from markdown code fences or
raw text, and validates them against Pydantic models.
"""

from __future__ import annotations

import json
import re
from typing import List, Optional, Tuple
from pydantic import ValidationError

from data.models import Timetable, TimetableEntry
from utils.logging_config import get_logger

logger = get_logger("timetable_parser")


def extract_json_block(text: str) -> Optional[str]:
    """Extract JSON string from raw LLM output, handling markdown blocks or bare text.

    Args:
        text: Raw text string from model.

    Returns:
        Clean JSON substring if found, else None.
    """
    if not text:
        return None

    # Try matching fenced json code block ```json ... ```
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if match:
        return match.group(1).strip()

    # Try finding outermost curly braces
    start_idx = text.find("{")
    end_idx = text.rfind("}")
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        return text[start_idx : end_idx + 1].strip()

    return text.strip()


def parse_timetable_response(
    raw_response: str,
    default_academic_year: str = "2026-2027",
) -> Tuple[Optional[Timetable], Optional[str]]:
    """Parse raw LLM response into a validated Timetable instance.

    Args:
        raw_response: Raw text returned by OpenAI model.
        default_academic_year: Fallback academic year.

    Returns:
        Tuple of (Timetable instance or None, error_message or None).
    """
    cleaned = extract_json_block(raw_response)
    if not cleaned:
        logger.error("No JSON content could be extracted from LLM response.")
        return None, "Model response did not contain a valid JSON payload."

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        logger.error(f"Failed to parse JSON from LLM response: {exc}")
        return None, f"JSON syntax error in model response: {exc}"

    if not isinstance(data, dict):
        return None, "Model returned a JSON value that is not an object."

    raw_entries = data.get("entries", [])
    if not isinstance(raw_entries, list):
        return None, "'entries' field in model response must be a list."

    entries: List[TimetableEntry] = []
    skipped = 0

    for idx, item in enumerate(raw_entries):
        if not isinstance(item, dict):
            skipped += 1
            continue

        try:
            entry = TimetableEntry(
                day=str(item.get("day", "")).strip(),
                period=int(item.get("period", 1)),
                start_time=str(item.get("start_time", "")).strip(),
                end_time=str(item.get("end_time", "")).strip(),
                semester=str(item.get("semester", "")).strip(),
                section=str(item.get("section", "")).strip(),
                course_code=str(item.get("course_code", "")).strip(),
                subject=str(item.get("subject", "")).strip(),
                faculty=str(item.get("faculty", "")).strip(),
                room=str(item.get("room", "")).strip(),
                session_type=str(item.get("session_type", "Theory")).strip(),
            )
            entries.append(entry)
        except (ValidationError, ValueError, TypeError) as val_err:
            logger.warning(f"Skipping invalid timetable entry #{idx}: {val_err}")
            skipped += 1

    semesters = [str(s) for s in data.get("semesters", [])]
    if not semesters:
        semesters = sorted(list({e.semester for e in entries if e.semester}))

    timetable = Timetable(
        entries=entries,
        academic_year=str(data.get("academic_year", default_academic_year)),
        semesters=semesters,
    )

    logger.info(f"Successfully parsed timetable with {len(entries)} entries ({skipped} skipped).")
    return timetable, None
