"""Configuration for Bull & Bear: loads the API key and talks to Gemini."""

import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai

# Load the .env file that sits in the same folder as this file.
load_dotenv(Path(__file__).with_name(".env"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

# You can change the model in .env without editing any code.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "").strip() or "gemini-3.8-flash"


class GeminiError(Exception):
    """A Gemini problem, described in plain language."""


_client = None  # created once, then reused


def get_client():
    """Return the Gemini client, creating it on first use."""
    global _client
    if not GEMINI_API_KEY:
        raise GeminiError("GEMINI_API_KEY is missing. Add it to your .env file.")
    if _client is None:
        _client = genai.Client(api_key=GEMINI_API_KEY)
    return _client


def _explain(error):
    """Turn an SDK error into a helpful message."""
    code = getattr(error, "status_code", None)  # HTTP status, if there is one
    text = str(error)

    if code in (401, 403) or "API key" in text:
        return "Gemini rejected your API key. Check GEMINI_API_KEY in .env."
    if code == 404:
        return f"Model '{GEMINI_MODEL}' was not found. Check GEMINI_MODEL."
    if code == 429:
        return "Gemini quota or rate limit reached. Wait a while and try again."
    if code is not None and code >= 500:
        return "Gemini is temporarily unavailable. Try again shortly."
    if code is not None:
        return f"Gemini request failed (HTTP {code}): {text}"
    return f"Could not reach Gemini. Check your internet connection. ({text})"


def generate_response(prompt, system_instruction=None):
    """Send a prompt to Gemini and return the reply as text.

    prompt: the question or data to send.
    system_instruction: optional role, e.g. "You are a bullish analyst."
    Raises GeminiError if anything goes wrong.
    """
    client = get_client()

    request = {
        "model": GEMINI_MODEL,
        "input": prompt,
        "store": False,   # do not keep the conversation on Google's servers
           # seconds
    }
    if system_instruction:
        request["system_instruction"] = system_instruction

    try:
        interaction = client.interactions.create(**request, timeout=180)
    except Exception as error:
        message = _explain(error).replace(GEMINI_API_KEY, "***")
        raise GeminiError(message) from None

    if interaction.status != "completed" or not interaction.output_text:
        raise GeminiError(
            f"Gemini returned no complete answer (status: {interaction.status})."
        )
    return interaction.output_text.strip()
