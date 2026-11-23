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

# Exact message required by Section 27 when OPENAI_API_KEY is missing or invalid
API_KEY_MISSING_MESSAGE: str = (
    "OpenAI API key is not configured. Please create a .env file using "
    ".env.example and add your OpenAI API key."
)

# Placeholder values indicating unconfigured key
_PLACEHOLDER_KEYS: set[str] = {
    "",
    "your_api_key_here",
    "your-openai-api-key",
    "your_key_here",
    "placeholder",
    "none",
}


@dataclass(frozen=True)
class Settings:
    """Immutable application settings loaded from environment variables."""

    openai_api_key: str
    openai_model: str = "gpt-5.6-sol"
    openai_temperature: float = 0.1
    max_repair_attempts: int = 5

    @property
    def is_api_key_valid(self) -> bool:
        """Check whether a non-placeholder API key is configured."""
        if not self.openai_api_key:
            return False
        cleaned = self.openai_api_key.strip()
        return bool(cleaned and cleaned.lower() not in _PLACEHOLDER_KEYS)

    def get_masked_api_key(self) -> str:
        """Return a safely masked representation of the API key for diagnostics.

        Never returns the actual key.
        """
        if not self.is_api_key_valid:
            return "<UNSET>"
        raw = self.openai_api_key.strip()
        if len(raw) <= 8:
            return "sk-****"
        return f"{raw[:3]}...{raw[-4:]}"

    def __repr__(self) -> str:
        """Safe string representation that never reveals the API key."""
        return (
            f"Settings(openai_model='{self.openai_model}', "
            f"openai_temperature={self.openai_temperature}, "
            f"max_repair_attempts={self.max_repair_attempts}, "
            f"api_key_configured={self.is_api_key_valid})"
        )


def _load_settings_from_env() -> Settings:
    """Read environment variables with safe defaults.

    Returns:
        Settings: Configured settings object.
    """
    raw_key = os.getenv("OPENAI_API_KEY", "").strip()
    model = os.getenv("OPENAI_MODEL", "gpt-5.6-sol").strip() or "gpt-5.6-sol"

    # Temperature parsing with fallback
    raw_temp = os.getenv("OPENAI_TEMPERATURE", "0.1")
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
        openai_api_key=raw_key,
        openai_model=model,
        openai_temperature=max(0.0, min(temp, 2.0)),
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
    """Helper to check if the OpenAI API key is properly configured.

    Returns:
        bool: True if a non-placeholder key is set, False otherwise.
    """
    return get_settings().is_api_key_valid


def get_api_key_missing_message() -> str:
    """Return the exact section 27 error message for missing OpenAI API key.

    Returns:
        str: Section 27 security notice.
    """
    return API_KEY_MISSING_MESSAGE
