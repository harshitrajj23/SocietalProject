"""Anthropic Claude client wrapper with robust exception handling and security controls.

Encapsulates Anthropic Claude API interactions, rate limiting, timeouts, and safe error
reporting. Ensures API keys and confidential headers are NEVER leaked into error messages.
"""

from __future__ import annotations

from typing import Any, Optional

from config.settings import (
    API_KEY_MISSING_MESSAGE,
    get_settings,
    is_api_key_configured,
)
from utils.logging_config import get_logger

logger = get_logger("llm_client")

# Constant for max output tokens to support full structured timetables
DEFAULT_MAX_TOKENS: int = 8000


class LLMClientError(Exception):
    """Safe user-facing exception for LLM API failures."""

    def __init__(self, user_message: str, technical_details: Optional[str] = None) -> None:
        super().__init__(user_message)
        self.user_message = user_message
        self.technical_details = technical_details


# Backward compatibility alias
OpenAIClientError = LLMClientError


class TimetableLLMClient:
    """Client for generating timetables and answering timetable queries via Anthropic Claude."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.anthropic_api_key
        self.model = model or settings.anthropic_model
        self.temperature = settings.llm_temperature
        self._client = None

    def _get_client(self) -> Any:
        """Lazy-initialize and return Anthropic client instance."""
        if not is_api_key_configured():
            logger.warning("Attempted to initialize LLM client without configured API key.")
            raise LLMClientError(API_KEY_MISSING_MESSAGE)

        if self._client is None:
            try:
                from anthropic import Anthropic

                self._client = Anthropic(api_key=self.api_key, timeout=90.0, max_retries=2)
            except Exception as exc:
                logger.error(f"Failed to instantiate Anthropic client: {type(exc).__name__}")
                raise LLMClientError(
                    "Failed to initialize Anthropic client. Please verify your environment.",
                    type(exc).__name__,
                ) from exc
        return self._client

    def generate_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> str:
        """Call Anthropic Claude messages API with safe error mapping.

        Args:
            system_prompt: Guiding system instruction.
            user_prompt: User/context message.
            model: Optional model override.
            temperature: Optional sampling temperature override.

        Returns:
            str: Generated text response.

        Raises:
            LLMClientError: On missing key, authentication failure, rate limit, or timeout.
        """
        client = self._get_client()
        target_model = model or self.model
        target_temp = self.temperature if temperature is None else temperature

        logger.info(f"Sending prompt to Claude model: {target_model} (temp={target_temp})")

        try:
            from anthropic import (
                APIConnectionError,
                APITimeoutError,
                AuthenticationError,
                BadRequestError,
                RateLimitError,
            )

            response = client.messages.create(
                model=target_model,
                max_tokens=DEFAULT_MAX_TOKENS,
                system=system_prompt,
                temperature=target_temp,
                messages=[{"role": "user", "content": user_prompt}],
            )

            # Read text from response.content blocks of type "text" only; join them
            text_blocks = [
                block.text
                for block in response.content
                if getattr(block, "type", None) == "text"
            ]
            output = "".join(text_blocks)
            logger.info("Successfully received completion from Claude.")
            return output

        except AuthenticationError as exc:
            logger.error("Anthropic authentication failure: Invalid or expired API key.")
            raise LLMClientError(
                "Anthropic authentication failed. Please verify that your ANTHROPIC_API_KEY is valid.",
                type(exc).__name__,
            ) from exc

        except RateLimitError as exc:
            logger.error("Anthropic rate limit exceeded.")
            raise LLMClientError(
                "Anthropic rate limit reached. Please wait a moment before trying again.",
                type(exc).__name__,
            ) from exc

        except (APITimeoutError, APIConnectionError) as exc:
            logger.error(f"Anthropic connection error: {type(exc).__name__}")
            raise LLMClientError(
                "Failed to connect to Anthropic service. Please check your network connection.",
                type(exc).__name__,
            ) from exc

        except BadRequestError as exc:
            logger.error(f"Anthropic bad request: {type(exc).__name__}")
            raise LLMClientError(
                "Invalid request sent to Anthropic API. Please review generation parameters.",
                type(exc).__name__,
            ) from exc

        except Exception as exc:
            logger.error(f"Unexpected Anthropic API error: {type(exc).__name__}")
            raise LLMClientError(
                "An unexpected error occurred while communicating with the AI model.",
                type(exc).__name__,
            ) from exc


# Backward compatibility aliases
TimetableOpenAIClient = TimetableLLMClient
TimetableClaudeClient = TimetableLLMClient
