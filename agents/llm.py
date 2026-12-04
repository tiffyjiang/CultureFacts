# Group 14
# Connor Ng - 24947750
# Tiffany Yan - 51494306
# Partha Khundrakpam - 12207727
# Sohail Sandhu - 36449639
# Author: Partha Khundrakpam

"""
Shared helper every agent uses to call the Gemini model.
Keeps the API key, retries and usage counting in one place, so each
agent only has to write its prompt.
"""

import asyncio
import json
import os

import httpx
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from usage import tracker

load_dotenv()  # reads GEMINI_API_KEY (and optional GEMINI_MODEL) from .env

# Model used when an agent doesn't ask for a specific one.
# Override it in .env with GEMINI_MODEL=... if your key needs a different model.
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

MAX_RETRIES = 3  # error handling: retry a failed call a few times before giving up

# Error handling: if a model keeps failing (e.g. 503 "high demand"), switch to this backup model
FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash")

TIMEOUT_MS = 180_000  # error handling: give up on a call after 3 minutes instead of hanging forever

_client: genai.Client | None = None


class ModelTimeout(RuntimeError):
    """The model ran out of time. Retrying the same model would likely time out again."""


def _is_timeout(error: Exception) -> bool:
    """True for a 504 DEADLINE_EXCEEDED from Gemini, or a local request timeout."""
    if isinstance(error, errors.APIError) and error.code == 504:
        return True
    return isinstance(error, (httpx.TimeoutException, asyncio.TimeoutError))


def _get_client() -> genai.Client:
    """Create the Gemini client once, the first time an agent needs it."""
    global _client
    if _client is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is missing. Add it to a .env file in the project root.")
        _client = genai.Client(api_key=api_key)
    return _client


def _record_usage(model: str, response) -> None:
    """Send one API call and its real token count (from Gemini's response) to the usage tracker."""
    tokens = 0
    if response.usage_metadata and response.usage_metadata.total_token_count:
        tokens = response.usage_metadata.total_token_count  # reported by the API, not estimated
    tracker.record(model, tokens)


async def ask(
    prompt: str,
    *,
    system: str = "",
    model: str = DEFAULT_MODEL,
    want_json: bool = False,
    thinking: types.ThinkingLevel | None = None,
) -> str:
    """
    Send one prompt to Gemini and return its text reply.
    system: instructions describing the agent's role.
    want_json: ask Gemini to reply with JSON only (used for structured output).
    thinking: how much the model may reason before answering (e.g. ThinkingLevel.LOW).
        Less thinking means a faster reply. None leaves the model's default.
    Tries the requested model first; if every retry fails, tries FALLBACK_MODEL once more.
    """
    # The backup must be a different model; if this call already uses FALLBACK_MODEL, fall back to the default
    backup = FALLBACK_MODEL if model != FALLBACK_MODEL else DEFAULT_MODEL
    try:
        return await _ask_with_retries(prompt, system, model, want_json, thinking)
    except RuntimeError:  # includes ModelTimeout
        if backup == model:
            raise
        print(f"[llm] {model} unavailable, switching to backup model {backup}")
        return await _ask_with_retries(prompt, system, backup, want_json, thinking)


async def _ask_with_retries(
    prompt: str, system: str, model: str, want_json: bool, thinking: types.ThinkingLevel | None
) -> str:
    """
    Call one model, retrying up to MAX_RETRIES times and waiting longer after each failure.
    A timeout is not retried: it raises ModelTimeout straight away so ask() can switch models.
    """
    config = types.GenerateContentConfig(
        system_instruction=system or None,
        response_mime_type="application/json" if want_json else None,
        http_options=types.HttpOptions(timeout=TIMEOUT_MS),
        thinking_config=types.ThinkingConfig(thinking_level=thinking) if thinking else None,
    )

    last_error: Exception | None = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = await _get_client().aio.models.generate_content(
                model=model, contents=prompt, config=config
            )
            _record_usage(model, response)
            if not response.text:
                raise RuntimeError("Gemini returned an empty reply")
            return response.text
        except Exception as error:  # network errors, rate limits, empty replies
            last_error = error
            print(f"[llm] call to {model} failed (attempt {attempt}/{MAX_RETRIES}): {error}")
            if _is_timeout(error):
                # Retrying would likely wait out the whole timeout again, so give up on this model now
                raise ModelTimeout(f"{model} timed out: {error}") from error
            if attempt < MAX_RETRIES:
                await asyncio.sleep(2 * attempt)  # back off: 2s, then 4s

    raise RuntimeError(f"Gemini call failed after {MAX_RETRIES} attempts: {last_error}")


async def ask_json(prompt: str, *, system: str = "", model: str = DEFAULT_MODEL) -> dict:
    """Like ask(), but parses the reply as JSON. Asks once more if the JSON is invalid."""
    reply = await ask(prompt, system=system, model=model, want_json=True)
    try:
        return json.loads(reply)
    except json.JSONDecodeError:
        print("[llm] reply was not valid JSON, asking again")
        retry_prompt = prompt + "\n\nYour last reply was not valid JSON. Reply with valid JSON only."
        return json.loads(await ask(retry_prompt, system=system, model=model, want_json=True))