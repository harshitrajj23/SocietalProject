"""Tests for OpenAI client exception mapping, JSON parser, and secret redaction."""

from unittest.mock import MagicMock
import pytest

from ai.openai_client import OpenAIClientError, TimetableOpenAIClient
from ai.timetable_parser import parse_timetable_response

DUMMY_KEY = "mock-openai-key-valid-12345"


@pytest.fixture
def mock_settings(monkeypatch):
    """Ensure safe testing configuration."""
    monkeypatch.setenv("OPENAI_API_KEY", DUMMY_KEY)
    monkeypatch.setenv("OPENAI_MODEL", "gpt-5.6-sol")


def test_openai_auth_error_handling(mock_settings):
    """Verify that AuthenticationError maps to user-safe OpenAIClientError with no secret leak."""
    from openai import AuthenticationError

    client = TimetableOpenAIClient(api_key=DUMMY_KEY)
    mock_inner_client = MagicMock()
    mock_inner_client.chat.completions.create.side_effect = AuthenticationError(
        message=f"Incorrect API key provided: {DUMMY_KEY}",
        response=MagicMock(status_code=401),
        body={"error": {"message": "Invalid key"}},
    )
    client._client = mock_inner_client

    with pytest.raises(OpenAIClientError) as exc_info:
        client.generate_completion(system_prompt="Test", user_prompt="Test")

    err_msg = exc_info.value.user_message
    assert "OpenAI authentication failed" in err_msg
    # Ensure raw secret is not leaked in exception
    assert DUMMY_KEY not in str(exc_info.value)


def test_openai_timeout_error_handling(mock_settings):
    """Verify that APITimeoutError maps to friendly connection error."""
    from openai import APITimeoutError

    client = TimetableOpenAIClient(api_key=DUMMY_KEY)
    mock_inner_client = MagicMock()
    mock_inner_client.chat.completions.create.side_effect = APITimeoutError(request=MagicMock())
    client._client = mock_inner_client

    with pytest.raises(OpenAIClientError) as exc_info:
        client.generate_completion(system_prompt="Test", user_prompt="Test")

    assert "Failed to connect to OpenAI service" in exc_info.value.user_message


def test_openai_rate_limit_error_handling(mock_settings):
    """Verify that RateLimitError maps to rate limit notice."""
    from openai import RateLimitError

    client = TimetableOpenAIClient(api_key=DUMMY_KEY)
    mock_inner_client = MagicMock()
    mock_inner_client.chat.completions.create.side_effect = RateLimitError(
        message="Rate limit exceeded",
        response=MagicMock(status_code=429),
        body={},
    )
    client._client = mock_inner_client

    with pytest.raises(OpenAIClientError) as exc_info:
        client.generate_completion(system_prompt="Test", user_prompt="Test")

    assert "OpenAI rate limit reached" in exc_info.value.user_message


def test_openai_connection_error_handling(mock_settings):
    """Verify that APIConnectionError maps to connection failure."""
    from openai import APIConnectionError

    client = TimetableOpenAIClient(api_key=DUMMY_KEY)
    mock_inner_client = MagicMock()
    mock_inner_client.chat.completions.create.side_effect = APIConnectionError(request=MagicMock())
    client._client = mock_inner_client

    with pytest.raises(OpenAIClientError) as exc_info:
        client.generate_completion(system_prompt="Test", user_prompt="Test")

    assert "Failed to connect to OpenAI service" in exc_info.value.user_message


def test_malformed_json_response_handling():
    """Verify parser returns clear error on malformed JSON payload."""
    raw = "Here is your timetable: ```json\n{'entries': [missing brackets\n```"
    timetable, err = parse_timetable_response(raw)
    assert timetable is None
    assert err is not None
    assert "JSON syntax error" in err or "did not contain a valid JSON" in err


def test_fenced_json_response_parsing():
    """Verify parser extracts and parses valid markdown-fenced JSON block."""
    raw = """Here is your planned academic schedule:
```json
{
  "academic_year": "2026-2027",
  "semesters": ["3rd"],
  "entries": [
    {
      "day": "Monday",
      "period": 1,
      "start_time": "09:00",
      "end_time": "10:00",
      "semester": "3rd",
      "section": "A",
      "course_code": "CS301",
      "subject": "DBMS",
      "faculty": "Dr. Codd",
      "room": "CR-101",
      "session_type": "Theory"
    }
  ]
}
```
Let me know if any adjustments are needed!"""

    timetable, err = parse_timetable_response(raw)
    assert err is None
    assert timetable is not None
    assert len(timetable.entries) == 1
    assert timetable.entries[0].subject == "DBMS"
    assert timetable.entries[0].faculty == "Dr. Codd"
