"""Tests for Section 27 (Security), Section 28 (.gitignore), and Section 37 (Logging)."""

from pathlib import Path

from config.settings import (
    API_KEY_MISSING_MESSAGE,
    Settings,
    get_api_key_missing_message,
)
from utils.logging_config import SecretRedactingFormatter


def test_section_27_exact_missing_api_key_message():
    """Section 27: Verify the exact user-facing message when API key is missing."""
    expected = (
        "Anthropic API key is not configured. Please create a .env file using "
        ".env.example and add your Anthropic API key."
    )
    assert get_api_key_missing_message() == expected
    assert API_KEY_MISSING_MESSAGE == expected


def test_section_27_masked_api_key():
    """Section 27: Verify Settings never exposes actual API key value."""
    secret = "sk-ant-api03-1234567890abcdef1234567890"
    s = Settings(anthropic_api_key=secret)
    masked = s.get_masked_api_key()
    assert secret not in masked
    assert secret not in str(s)
    assert secret not in repr(s)
    assert masked.startswith("sk-")
    assert masked.endswith("7890")


def test_section_28_gitignore_rules():
    """Section 28: Verify all required patterns are present in .gitignore."""
    gitignore_path = Path(__file__).resolve().parent.parent / ".gitignore"
    assert gitignore_path.exists(), ".gitignore file must exist"

    content = gitignore_path.read_text(encoding="utf-8")
    required_patterns = [
        ".env",
        "__pycache__/",
        ".pytest_cache/",
        ".venv/",
        "venv/",
        "env/",
        ".vscode/",
        ".idea/",
        "*.log",
        "*.pyc",
        "*.pyo",
        "dist/",
        "build/",
        "*.egg-info/",
        ".streamlit/secrets.toml",
        ".DS_Store",
        "Thumbs.db",
    ]
    for pattern in required_patterns:
        assert pattern in content, f"Pattern '{pattern}' missing from .gitignore"


def test_section_37_secret_redaction_in_logging():
    """Section 37: Verify logger automatically redacts API keys and secrets."""
    formatter = SecretRedactingFormatter()
    raw_message = (
        "Error authenticating with key sk-ant-api03-supersecretkey9876543210 and Bearer eyJhbGciOiJIUzI1NiJ9"
    )

    import logging
    record = logging.LogRecord(
        name="test", level=logging.INFO, pathname=__file__, lineno=10,
        msg=raw_message, args=(), exc_info=None
    )
    formatted = formatter.format(record)

    assert "sk-ant-api03-supersecretkey9876543210" not in formatted
    assert "[REDACTED_SECRET]" in formatted
