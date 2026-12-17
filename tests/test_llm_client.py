"""Tests for Anthropic Claude client exception mapping, JSON parser, and secret redaction."""

from unittest.mock import MagicMock
import pytest

from ai.llm_client import LLMClientError, TimetableLLMClient
from ai.timetable_parser import parse_timetable_response

DUMMY_KEY = "mock-anthropic-key-valid-12345"


@pytest.fixture
def mock_settings(monkeypatch):
    """Ensure safe testing configuration."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", DUMMY_KEY)
    monkeypatch.setenv("ANTHROPIC_MODEL", "claude-opus-5-5")


def test_anthropic_auth_error_handling(mock_settings):
    """Verify that AuthenticationError maps to user-safe LLMClientError with no secret leak."""
    from anthropic import AuthenticationError

    client = TimetableLLMClient(api_key=DUMMY_KEY)
    mock_inner_client = MagicMock()
    mock_inner_client.messages.create.side_effect = AuthenticationError(
        message=f"Invalid API key provided: {DUMMY_KEY}",
        response=MagicMock(status_code=401),
        body={"error": {"message": "Invalid key"}},
    )
    client._client = mock_inner_client

    with pytest.raises(LLMClientError) as exc_info:
        client.generate_completion(system_prompt="Test", user_prompt="Test")

    err_msg = exc_info.value.user_message
    assert "Anthropic authentication failed" in err_msg
    # Ensure raw secret is not leaked in exception
    assert DUMMY_KEY not in str(exc_info.value)


def test_anthropic_timeout_error_handling(mock_settings):
    """Verify that APITimeoutError maps to friendly connection error."""
    from anthropic import APITimeoutError

    client = TimetableLLMClient(api_key=DUMMY_KEY)
    mock_inner_client = MagicMock()
    mock_inner_client.messages.create.side_effect = APITimeoutError(request=MagicMock())
    client._client = mock_inner_client

    with pytest.raises(LLMClientError) as exc_info:
        client.generate_completion(system_prompt="Test", user_prompt="Test")

    assert "Failed to connect to Anthropic service" in exc_info.value.user_message


def test_anthropic_rate_limit_error_handling(mock_settings):
    """Verify that RateLimitError maps to rate limit notice."""
    from anthropic import RateLimitError

    client = TimetableLLMClient(api_key=DUMMY_KEY)
    mock_inner_client = MagicMock()
    mock_inner_client.messages.create.side_effect = RateLimitError(
        message="Rate limit exceeded",
        response=MagicMock(status_code=429),
        body={},
    )
    client._client = mock_inner_client

    with pytest.raises(LLMClientError) as exc_info:
        client.generate_completion(system_prompt="Test", user_prompt="Test")

    assert "Anthropic rate limit reached" in exc_info.value.user_message


def test_anthropic_connection_error_handling(mock_settings):
    """Verify that APIConnectionError maps to connection failure."""
    from anthropic import APIConnectionError

    client = TimetableLLMClient(api_key=DUMMY_KEY)
    mock_inner_client = MagicMock()
    mock_inner_client.messages.create.side_effect = APIConnectionError(request=MagicMock())
    client._client = mock_inner_client

    with pytest.raises(LLMClientError) as exc_info:
        client.generate_completion(system_prompt="Test", user_prompt="Test")

    assert "Failed to connect to Anthropic service" in exc_info.value.user_message


def test_anthropic_successful_completion_text_blocks(mock_settings):
    """Verify generate_completion calls messages.create with correct args and joins text blocks."""
    client = TimetableLLMClient(api_key=DUMMY_KEY)
    mock_inner_client = MagicMock()

    mock_block1 = MagicMock()
    mock_block1.type = "text"
    mock_block1.text = "Hello "

    mock_block2 = MagicMock()
    mock_block2.type = "text"
    mock_block2.text = "World!"

    mock_response = MagicMock()
    mock_response.content = [mock_block1, mock_block2]
    mock_inner_client.messages.create.return_value = mock_response
    client._client = mock_inner_client

    result = client.generate_completion(system_prompt="Sys", user_prompt="User")
    assert result == "Hello World!"
    mock_inner_client.messages.create.assert_called_once_with(
        model="claude-opus-5-5",
        max_tokens=8000,
        system="Sys",
        temperature=0.1,
        messages=[{"role": "user", "content": "User"}],
    )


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
