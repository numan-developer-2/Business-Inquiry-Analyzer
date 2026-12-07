"""Runtime configuration.

Secrets and the model id come from the environment (or a local .env file).
Nothing in this module prints those values. Fixed values that must stay
reproducible — the reference date, retry count, and timeout — live here as
constants. The model id has no default: model ids change, and a stale default
would silently call the wrong model.

HTTP timeout unit (google-genai 3.7.0, installed package):
``google.genai.types.HttpOptions.timeout`` is described as "Timeout for the
request in milliseconds." ``_api_client.get_timeout_in_seconds`` divides that
value by 1000 before passing it to httpx, which expects seconds. This project
therefore stores the timeout as ``TIMEOUT_MS``.

SDK retry (same package):
``HttpRetryOptions.attempts`` says "If 0 or 1, it means no retries. If not
specified, default to 5." Leaving ``retry_options`` unset makes
``retry_args(None)`` stop after 1 HTTP attempt, but the async client can still
do one implicit connection retry when ``retry_options`` is missing. An
``HttpRetryOptions`` object with ``attempts`` left empty uses the 5-attempt
default. ``SDK_RETRY_ATTEMPTS = 1`` turns both of those off so only the
backoff in the extractor runs.

Response handling:
The extractor must parse ``response.text`` and validate it with
``InquiryRecord``. In 3.7.0, ``GenerateContentResponse._from_response`` sets
``response.parsed`` via ``model_validate_json`` and swallows ``ValueError``,
so bad JSON becomes ``parsed is None`` instead of an error this project can
classify. ``response.parsed`` is not used.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from google.genai.types import HttpOptions, HttpRetryOptions

# Project root is the parent of src/. load_dotenv reads .env without printing it.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Relative deadlines in the dataset are resolved against this date, never
# against date.today(). Example: "within 6 weeks" is 42 days after this date,
# and "by end of March" is 31 March of this date's year when the date falls
# before April. Change this only before the expected deadlines are written.
REFERENCE_DATE = date(2026, 2, 1)

# Extra attempts after the first request when the provider returns 429 or 503.
# This is our retry budget. The SDK's own retry is disabled below.
MAX_RETRIES = 3

# Milliseconds. See the module docstring for the installed-source evidence.
TIMEOUT_MS = 60_000

# 1 means the original request only. See the module docstring.
SDK_RETRY_ATTEMPTS = 1


class ConfigError(RuntimeError):
    """Required configuration is missing. The message names variables, not values."""


@dataclass(frozen=True)
class Settings:
    """Values the rest of the program is allowed to use.

    api_key and model_id are required. Callers must not log api_key.
    """

    api_key: str
    model_id: str
    reference_date: date
    max_retries: int
    timeout_ms: int
    sdk_retry_attempts: int


def build_http_options() -> HttpOptions:
    """HTTP options for ``genai.Client``.

    Timeout is milliseconds. ``attempts=1`` disables the SDK retry so a 429
    or 503 is raised to the caller, where the extractor applies its own backoff.
    """
    return HttpOptions(
        timeout=TIMEOUT_MS,
        retry_options=HttpRetryOptions(attempts=SDK_RETRY_ATTEMPTS),
    )


def load_settings() -> Settings:
    """Load settings and fail immediately when a required value is missing.

    A blank string counts as missing. The error names GEMINI_API_KEY and
    MODEL_ID but does not include their contents.
    """
    # Do not override variables already set in the process environment.
    load_dotenv(PROJECT_ROOT / ".env")

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    model_id = os.environ.get("MODEL_ID", "").strip()

    missing: list[str] = []
    if not api_key:
        missing.append("GEMINI_API_KEY")
    if not model_id:
        missing.append("MODEL_ID")
    if missing:
        names = ", ".join(missing)
        raise ConfigError(
            f"Missing required configuration: {names}. "
            "Set each one in the environment or in the local .env file. "
            "This message does not include secret values. "
            "MODEL_ID has no built-in default."
        )

    return Settings(
        api_key=api_key,
        model_id=model_id,
        reference_date=REFERENCE_DATE,
        max_retries=MAX_RETRIES,
        timeout_ms=TIMEOUT_MS,
        sdk_retry_attempts=SDK_RETRY_ATTEMPTS,
    )
