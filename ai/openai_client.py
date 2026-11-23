"""OpenAI client wrapper with robust exception handling and security controls.

Encapsulates OpenAI API interactions, rate limiting, timeouts, and safe error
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

logger = get_logger("openai_client")


class OpenAIClientError(Exception):
    """Safe user-facing exception for OpenAI API failures."""

    def __init__(self, user_message: str, technical_details: Optional[str] = None) -> None:
        super().__init__(user_message)
        self.user_message = user_message
        self.technical_details = technical_details


class TimetableOpenAIClient:
    """Client for generating timetables and answering timetable queries via OpenAI."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.openai_api_key
        self.model = model or settings.openai_model
        self.temperature = settings.openai_temperature
        self._client = None

    def _get_client(self) -> Any:
        """Lazy-initialize and return OpenAI client instance."""
        if not is_api_key_configured():
            logger.warning("Attempted to initialize OpenAI client without configured API key.")
            raise OpenAIClientError(API_KEY_MISSING_MESSAGE)

        if self._client is None:
            try:
                from openai import OpenAI

                self._client = OpenAI(api_key=self.api_key, timeout=90.0, max_retries=2)
            except Exception as exc:
                logger.error(f"Failed to instantiate OpenAI client: {exc}")
                raise OpenAIClientError(
                    "Failed to initialize OpenAI client. Please verify your environment.",
                    str(exc),
                ) from exc
        return self._client

    def generate_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> str:
        """Call OpenAI chat completion API with safe error mapping.

        Args:
            system_prompt: Guiding system instruction.
            user_prompt: User/context message.
            model: Optional model override.
            temperature: Optional sampling temperature override.

        Returns:
            str: Generated text response.

        Raises:
            OpenAIClientError: On missing key, authentication failure, rate limit, or timeout.
        """
        client = self._get_client()
        target_model = model or self.model
        target_temp = self.temperature if temperature is None else temperature

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        logger.info(f"Sending prompt to OpenAI model: {target_model} (temp={target_temp})")

        try:
            from openai import (
                APIConnectionError,
                APITimeoutError,
                AuthenticationError,
                BadRequestError,
                RateLimitError,
            )

            response = client.chat.completions.create(
                model=target_model,
                messages=messages,
                temperature=target_temp,
            )

            output = response.choices[0].message.content or ""
            logger.info("Successfully received completion from OpenAI.")
            return output

        except AuthenticationError as exc:
            logger.error("OpenAI authentication failure: Invalid or expired API key.")
            raise OpenAIClientError(
                "OpenAI authentication failed. Please verify that your OPENAI_API_KEY is valid.",
                str(exc),
            ) from exc

        except RateLimitError as exc:
            logger.error("OpenAI rate limit exceeded.")
            raise OpenAIClientError(
                "OpenAI rate limit reached. Please wait a moment before trying again.",
                str(exc),
            ) from exc

        except (APITimeoutError, APIConnectionError) as exc:
            logger.error(f"OpenAI connection error: {exc}")
            raise OpenAIClientError(
                "Failed to connect to OpenAI service. Please check your network connection.",
                str(exc),
            ) from exc

        except BadRequestError as exc:
            logger.error(f"OpenAI bad request: {exc}")
            raise OpenAIClientError(
                "Invalid request sent to OpenAI API. Please review generation parameters.",
                str(exc),
            ) from exc

        except Exception as exc:
            logger.error(f"Unexpected OpenAI API error: {exc}")
            raise OpenAIClientError(
                "An unexpected error occurred while communicating with the AI model.",
                str(exc),
            ) from exc
