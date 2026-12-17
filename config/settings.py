"""Application settings and environment configuration.

Loads configuration values from environment variables or .env file using
python-dotenv with safe, production-grade defaults. Ensures API keys and secrets
are never exposed or hardcoded.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# Load .env file if available in the project root
_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH, override=False)

# Exact message required when ANTHROPIC_API_KEY is missing or invalid
API_KEY_MISSING_MESSAGE: str = (
    "Anthropic API key is not configured. Please create a .env file using "
    ".env.example and add your Anthropic API key."
)

# Placeholder values indicating unconfigured key
_PLACEHOLDER_KEYS: set[str] = {
    "",
    "your_api_key_here",
    "your-openai-api-key",
    "your-anthropic-api-key",
    "your_anthropic_api_key_here",
    "your_key_here",
    "placeholder",
    "none",
}


@dataclass(frozen=True)
class Settings:
    """Immutable application settings loaded from environment variables."""

    anthropic_api_key: str = ""
    anthropic_model: str = "claude-opus-5-5"
    llm_temperature: float = 0.1
    max_repair_attempts: int = 5

    def __init__(
        self,
        anthropic_api_key: str = "",
        anthropic_model: str = "claude-opus-5-5",
        llm_temperature: float = 0.1,
        max_repair_attempts: int = 5,
        openai_api_key: Optional[str] = None,
        openai_model: Optional[str] = None,
        openai_temperature: Optional[float] = None,
    ) -> None:
        actual_key = anthropic_api_key or openai_api_key or ""
        actual_model = (
            openai_model
            if openai_model and anthropic_model == "claude-opus-5-5"
            else anthropic_model
        )
        actual_temp = (
            openai_temperature
            if openai_temperature is not None and llm_temperature == 0.1
            else llm_temperature
        )
        object.__setattr__(self, "anthropic_api_key", actual_key)
        object.__setattr__(self, "anthropic_model", actual_model)
        object.__setattr__(self, "llm_temperature", actual_temp)
        object.__setattr__(self, "max_repair_attempts", max_repair_attempts)

    @property
    def openai_api_key(self) -> str:
        """Backward-compatibility alias."""
        return self.anthropic_api_key

    @property
    def openai_model(self) -> str:
        """Backward-compatibility alias."""
        return self.anthropic_model

    @property
    def openai_temperature(self) -> float:
        """Backward-compatibility alias."""
        return self.llm_temperature

    @property
    def is_api_key_valid(self) -> bool:
        """Check whether a non-placeholder API key is configured."""
        if not self.anthropic_api_key:
            return False
        cleaned = self.anthropic_api_key.strip()
        return bool(cleaned and cleaned.lower() not in _PLACEHOLDER_KEYS)

    def get_masked_api_key(self) -> str:
        """Return a safely masked representation of the API key for diagnostics.

        Never returns the actual key.
        """
        if not self.is_api_key_valid:
            return "<UNSET>"
        raw = self.anthropic_api_key.strip()
        if len(raw) <= 8:
            return "sk-****"
        return f"{raw[:3]}...{raw[-4:]}"

    def __repr__(self) -> str:
        """Safe string representation that never reveals the API key."""
        return (
            f"Settings(anthropic_model='{self.anthropic_model}', "
            f"llm_temperature={self.llm_temperature}, "
            f"max_repair_attempts={self.max_repair_attempts}, "
            f"api_key_configured={self.is_api_key_valid})"
        )

    def __str__(self) -> str:
        return self.__repr__()


def _load_settings_from_env() -> Settings:
    """Read environment variables with safe defaults.

    Returns:
        Settings: Configured settings object.
    """
    raw_key = os.getenv("ANTHROPIC_API_KEY", "").strip() or os.getenv("OPENAI_API_KEY", "").strip()
    model = (
        os.getenv("ANTHROPIC_MODEL", "").strip()
        or os.getenv("OPENAI_MODEL", "").strip()
        or "claude-opus-5-5"
    )

    # Temperature parsing with fallback (supports LLM_TEMPERATURE and OPENAI_TEMPERATURE)
    raw_temp = os.getenv("LLM_TEMPERATURE") or os.getenv("OPENAI_TEMPERATURE") or "0.1"
    try:
        temp = float(raw_temp)
    except (ValueError, TypeError):
        temp = 0.1

    # Max repair attempts with fallback
    raw_repair = os.getenv("MAX_REPAIR_ATTEMPTS", "5")
    try:
        repair_attempts = int(raw_repair)
    except (ValueError, TypeError):
        repair_attempts = 5

    return Settings(
        anthropic_api_key=raw_key,
        anthropic_model=model,
        llm_temperature=max(0.0, min(temp, 2.0)),
        max_repair_attempts=max(1, repair_attempts),
    )


# Singleton instance
_cached_settings: Optional[Settings] = None


def get_settings(reload: bool = False) -> Settings:
    """Retrieve the application settings singleton.

    Args:
        reload: If True, reloads settings from environment/.env.

    Returns:
        Settings instance.
    """
    global _cached_settings
    if reload or _cached_settings is None:
        if reload:
            load_dotenv(dotenv_path=_ENV_PATH, override=False)
        _cached_settings = _load_settings_from_env()
    return _cached_settings


def is_api_key_configured() -> bool:
    """Helper to check if the Anthropic API key is properly configured.

    Returns:
        bool: True if a non-placeholder key is set, False otherwise.
    """
    return get_settings().is_api_key_valid


def get_api_key_missing_message() -> str:
    """Return the error message for missing Anthropic API key.

    Returns:
        str: Security notice.
    """
    return API_KEY_MISSING_MESSAGE
