"""Gemini through Google's official `google-genai` SDK (free tier with the creator's AI Studio key).

The key is read from GEMINI_API_KEY in the environment; it is never written anywhere by the
platform. Free tiers rate-limit hard, so 429 and 5xx responses are retried with backoff.

Model line-ups change quickly (gemini-2.5-flash was withdrawn for new users in late 2026), so
the default is the model verified live on 2026-12-09 and every call can name another.
"""
from __future__ import annotations

import time

from .providers import Provider, ProviderError, Reply

DEFAULT_MODEL = "gemini-4-hydrogen"  # live call PASSED 2026-12-09
RETRY_CODES = {429, 500, 502, 503, 504}


def client():
    """A google-genai client using GEMINI_API_KEY from the environment."""
    try:
        from google import genai
    except ImportError as e:  # pragma: no cover
        raise ProviderError("google-genai is not installed: pip install google-genai") from e
    return genai.Client()


def with_retries(fn, *, retries: int = 6, what: str = "gemini"):
    """Run fn(), retrying Gemini rate limits and server errors with exponential backoff."""
    from google.genai import errors
    delay = 5.0
    for attempt in range(retries + 1):
        try:
            return fn()
        except errors.APIError as e:
            if e.code in RETRY_CODES and attempt < retries:
                time.sleep(delay)
                delay = min(delay * 2, 120)
                continue
            raise ProviderError(f"{what}: HTTP {e.code}: {str(e)[:300]}") from e


class GeminiProvider(Provider):
    def __init__(self, model: str = DEFAULT_MODEL, name: str = "gemini", client_=None, retries: int = 6):
        self.model, self.name, self.retries = model, name, retries
        self._client = client_

    @property
    def client(self):
        if self._client is None:
            self._client = client()
        return self._client

    def complete(self, system, user, *, max_tokens=16000, role=""):
        from google.genai import types
        cfg = types.GenerateContentConfig(system_instruction=system or None, max_output_tokens=max_tokens)
        r = with_retries(lambda: self.client.models.generate_content(model=self.model, contents=user, config=cfg),
                         retries=self.retries, what=self.name)
        cand = (r.candidates or [None])[0]
        finish = getattr(getattr(cand, "finish_reason", None), "name", None) or "STOP"
        stop = {"STOP": "end_turn", "MAX_TOKENS": "max_tokens", "SAFETY": "refusal",
                "PROHIBITED_CONTENT": "refusal", "BLOCKLIST": "refusal"}.get(finish, finish.lower())
        u = r.usage_metadata
        out = (u.candidates_token_count or 0) + (u.thoughts_token_count or 0) if u else 0
        return Reply(r.text or "", (u.prompt_token_count or 0) if u else 0, out, self.model, stop)
