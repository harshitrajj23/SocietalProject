"""AI module package for OpenAI integration, prompts, and timetable parsing."""

from ai.openai_client import OpenAIClientError, TimetableOpenAIClient
from ai.timetable_parser import extract_json_block, parse_timetable_response
from ai.timetable_prompt import (
    SYSTEM_PROMPT,
    build_planning_user_prompt,
    build_repair_user_prompt,
)

__all__ = [
    "TimetableOpenAIClient",
    "OpenAIClientError",
    "SYSTEM_PROMPT",
    "build_planning_user_prompt",
    "build_repair_user_prompt",
    "parse_timetable_response",
    "extract_json_block",
]
