"""Helper utilities for formatting, timetable slot calculations, and alerts."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import List, Tuple

from config.settings import get_api_key_missing_message


def get_missing_api_key_alert() -> str:
    """Return the exact section 27 user-facing message when API key is missing.

    Returns:
        str: Section 27 warning message.
    """
    return get_api_key_missing_message()


def sanitize_text(text: str) -> str:
    """Trim whitespace and normalize string for robust matching.

    Args:
        text: Raw input string.

    Returns:
        Cleaned string.
    """
    if not text:
        return ""
    return " ".join(str(text).split()).strip()


def calculate_time_slots(
    start_time_str: str = "09:00",
    period_duration_minutes: int = 60,
    num_periods: int = 7,
    lunch_after_period: int = 4,
    lunch_duration_minutes: int = 60,
) -> List[Tuple[int, str, str]]:
    """Compute period boundaries with optional lunch interval.

    Args:
        start_time_str: Beginning of academic day in 'HH:MM' format.
        period_duration_minutes: Duration of each class period.
        num_periods: Total periods in a day.
        lunch_after_period: Period index after which lunch break occurs (0 for none).
        lunch_duration_minutes: Length of lunch break in minutes.

    Returns:
        List of (period_index, start_time_str, end_time_str) tuples.
    """
    try:
        current_time = datetime.strptime(start_time_str, "%H:%M")
    except ValueError:
        current_time = datetime.strptime("09:00", "%H:%M")

    slots: List[Tuple[int, str, str]] = []

    for p in range(1, num_periods + 1):
        p_start = current_time
        p_end = p_start + timedelta(minutes=period_duration_minutes)
        slots.append((p, p_start.strftime("%H:%M"), p_end.strftime("%H:%M")))

        current_time = p_end
        if lunch_after_period > 0 and p == lunch_after_period:
            current_time += timedelta(minutes=lunch_duration_minutes)

    return slots


def format_time_slot(period: int, start_time: str, end_time: str) -> str:
    """Format period number and time range into a displayable string.

    Args:
        period: Period number.
        start_time: Slot start time.
        end_time: Slot end time.

    Returns:
        Formatted label e.g., 'Period 1 (09:00 - 10:00)'.
    """
    return f"Period {period} ({start_time} - {end_time})"
