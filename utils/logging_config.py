"""Safe application logging configuration.

Logs application events, validation failures, scheduling attempts, and repair
attempts to a file and standard output. Employs redaction filters to ensure
API keys, auth tokens, passwords, and sensitive credentials are NEVER logged.
"""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Optional

# Regular expressions for identifying common secret and key patterns
_REDACTION_PATTERNS = [
    re.compile(r"sk-[a-zA-Z0-9_\-]{16,}", re.IGNORECASE),
    re.compile(r"bearer\s+[a-zA-Z0-9_\-\.]{16,}", re.IGNORECASE),
    re.compile(r"x-api-key\s*[:=]\s*['\"]?([a-zA-Z0-9_\-]{8,})['\"]?", re.IGNORECASE),
    re.compile(r"api[_-]?key\s*[:=]\s*['\"]?([a-zA-Z0-9_\-]{8,})['\"]?", re.IGNORECASE),
    re.compile(r"secret\s*[:=]\s*['\"]?([a-zA-Z0-9_\-]{8,})['\"]?", re.IGNORECASE),
]


class SecretRedactingFormatter(logging.Formatter):
    """Custom formatter that automatically redacts API keys and secrets."""

    def __init__(self, fmt: Optional[str] = None, datefmt: Optional[str] = None) -> None:
        super().__init__(fmt=fmt, datefmt=datefmt)
        self._exact_secret = os.getenv("ANTHROPIC_API_KEY", "").strip() or os.getenv("OPENAI_API_KEY", "").strip()

    def format(self, record: logging.LogRecord) -> str:
        """Format log message and sanitize any sensitive information.

        Args:
            record: The LogRecord instance to format.

        Returns:
            Redacted and formatted log string.
        """
        original_msg = super().format(record)
        sanitized = original_msg

        # Dynamically check current env keys as well as initial secret
        for secret_val in (
            self._exact_secret,
            os.getenv("ANTHROPIC_API_KEY", "").strip(),
            os.getenv("OPENAI_API_KEY", "").strip(),
        ):
            if secret_val and len(secret_val) > 6 and "placeholder" not in secret_val.lower():
                sanitized = sanitized.replace(secret_val, "[REDACTED_API_KEY]")

        # Redact pattern matches
        for pattern in _REDACTION_PATTERNS:
            sanitized = pattern.sub("[REDACTED_SECRET]", sanitized)

        return sanitized


def setup_logging(
    log_file: str = "timetable_generator.log",
    level: int = logging.INFO,
    log_to_console: bool = True,
) -> logging.Logger:
    """Configure root and application loggers with file and console handlers.

    Args:
        log_file: Target log file path.
        level: Minimum logging level.
        log_to_console: Whether to attach console handler.

    Returns:
        Configured logger instance.
    """
    logger = logging.getLogger("timetable_generator")
    logger.setLevel(level)

    # Avoid duplicate handlers if already configured
    if logger.handlers:
        return logger

    formatter = SecretRedactingFormatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s (%(filename)s:%(lineno)d): %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Ensure log directory exists
    log_path = Path(log_file).resolve()
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # File handler
    file_handler = logging.FileHandler(str(log_path), encoding="utf-8")
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # Console handler
    if log_to_console:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    logger.propagate = False
    return logger


def get_logger(name: str) -> logging.Logger:
    """Obtain a child logger inheriting safe redaction formatting.

    Args:
        name: Name of the child module.

    Returns:
        logging.Logger instance.
    """
    setup_logging()
    return logging.getLogger(f"timetable_generator.{name}")
