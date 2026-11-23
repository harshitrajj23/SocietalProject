"""Configuration package for AI Semester Timetable Generator."""

from config.settings import (
    API_KEY_MISSING_MESSAGE,
    Settings,
    get_api_key_missing_message,
    get_settings,
    is_api_key_configured,
)

__all__ = [
    "Settings",
    "get_settings",
    "is_api_key_configured",
    "get_api_key_missing_message",
    "API_KEY_MISSING_MESSAGE",
]
