"""Tests for Section 6 (Additional Academic Input helpers)."""

from utils.helpers import calculate_time_slots, format_time_slot, sanitize_text


def test_calculate_time_slots_with_lunch():
    """Verify time slot calculation with lunch break after Period 4."""
    slots = calculate_time_slots(
        start_time_str="09:00",
        period_duration_minutes=60,
        num_periods=6,
        lunch_after_period=4,
        lunch_duration_minutes=45,
    )

    assert len(slots) == 6
    # Period 1: 09:00 - 10:00
    assert slots[0] == (1, "09:00", "10:00")
    # Period 4: 12:00 - 13:00
    assert slots[3] == (4, "12:00", "13:00")
    # Lunch: 13:00 - 13:45 -> Period 5 starts at 13:45
    assert slots[4] == (5, "13:45", "14:45")
    # Period 6: 14:45 - 15:45
    assert slots[5] == (6, "14:45", "15:45")


def test_format_time_slot():
    """Verify time slot formatting."""
    label = format_time_slot(1, "09:00", "10:00")
    assert label == "Period 1 (09:00 - 10:00)"


def test_sanitize_text():
    """Verify text trimming and normalization."""
    assert sanitize_text("  hello   world  \n ") == "hello world"
    assert sanitize_text("") == ""
