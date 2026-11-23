"""Global pytest fixtures and configuration."""

import pytest


@pytest.fixture(autouse=True)
def reset_cached_settings(monkeypatch):
    """Ensure config.settings._cached_settings is None before and after each test."""
    monkeypatch.setattr("config.settings._cached_settings", None)
    yield
    monkeypatch.setattr("config.settings._cached_settings", None)
