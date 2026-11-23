"""Tests for Section 26: Environment Configuration."""

from config.settings import get_settings, is_api_key_configured


def test_settings_safe_defaults(monkeypatch):
    """Verify safe fallback defaults when env vars are missing."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    monkeypatch.delenv("OPENAI_TEMPERATURE", raising=False)
    monkeypatch.delenv("MAX_REPAIR_ATTEMPTS", raising=False)

    settings = get_settings(reload=True)
    assert settings.openai_model == "gpt-5.6-sol"
    assert settings.openai_temperature == 0.1
    assert settings.max_repair_attempts == 5
    assert not settings.is_api_key_valid
    assert not is_api_key_configured()


def test_settings_custom_environment(monkeypatch):
    """Verify reading custom environment variables."""
    monkeypatch.setenv("OPENAI_API_KEY", "custom-valid-key-12345")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-5.6-turbo")
    monkeypatch.setenv("OPENAI_TEMPERATURE", "0.2")
    monkeypatch.setenv("MAX_REPAIR_ATTEMPTS", "7")

    settings = get_settings(reload=True)
    assert settings.openai_model == "gpt-5.6-turbo"
    assert settings.openai_temperature == 0.2
    assert settings.max_repair_attempts == 7
    assert settings.is_api_key_valid
    assert is_api_key_configured()
