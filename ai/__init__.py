"""AI module package for Claude LLM integration, prompts, and timetable parsing."""

from ai.llm_client import (
    LLMClientError,
    OpenAIClientError,
    TimetableClaudeClient,
    TimetableLLMClient,
    TimetableOpenAIClient,
)
from ai.timetable_parser import extract_json_block, parse_timetable_response
from ai.timetable_prompt import (
    SYSTEM_PROMPT,
    build_planning_user_prompt,
    build_repair_user_prompt,
)

__all__ = [
    "TimetableLLMClient",
    "TimetableClaudeClient",
    "TimetableOpenAIClient",
    "LLMClientError",
    "OpenAIClientError",
    "SYSTEM_PROMPT",
    "build_planning_user_prompt",
    "build_repair_user_prompt",
    "parse_timetable_response",
    "extract_json_block",
]
