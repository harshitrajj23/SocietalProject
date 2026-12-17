"""Tests for Section 26: Environment Configuration."""

from pathlib import Path

from config.settings import get_settings, is_api_key_configured


def test_settings_safe_defaults(monkeypatch):
    """Verify safe fallback defaults when env vars are missing."""
    monkeypatch.setattr("config.settings._ENV_PATH", Path("/nonexistent/.env"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    monkeypatch.delenv("LLM_TEMPERATURE", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    monkeypatch.delenv("OPENAI_TEMPERATURE", raising=False)
    monkeypatch.delenv("MAX_REPAIR_ATTEMPTS", raising=False)

    settings = get_settings(reload=True)
    assert settings.anthropic_model == "claude-opus-5-5"
    assert settings.llm_temperature == 0.1
    assert settings.max_repair_attempts == 5
    assert not settings.is_api_key_valid
    assert not is_api_key_configured()


def test_settings_custom_environment(monkeypatch):
    """Verify reading custom environment variables."""
    monkeypatch.setattr("config.settings._ENV_PATH", Path("/nonexistent/.env"))
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    monkeypatch.delenv("OPENAI_TEMPERATURE", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "custom-valid-key-12345")
    monkeypatch.setenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
    monkeypatch.setenv("LLM_TEMPERATURE", "0.2")
    monkeypatch.setenv("MAX_REPAIR_ATTEMPTS", "7")

    settings = get_settings(reload=True)
    assert settings.anthropic_model == "claude-3-5-sonnet-20241022"
    assert settings.llm_temperature == 0.2
    assert settings.max_repair_attempts == 7
    assert settings.is_api_key_valid
    assert is_api_key_configured()


def test_settings_fallback_temperature(monkeypatch):
    """Verify OPENAI_TEMPERATURE serves as fallback alias for LLM_TEMPERATURE."""
    monkeypatch.setattr("config.settings._ENV_PATH", Path("/nonexistent/.env"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("LLM_TEMPERATURE", raising=False)
    monkeypatch.setenv("OPENAI_TEMPERATURE", "0.25")

    settings = get_settings(reload=True)
    assert settings.llm_temperature == 0.25
