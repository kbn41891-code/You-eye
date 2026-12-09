"""Gemini through Google's official `google-genai` SDK (free tier with the creator's AI Studio key).

The key is read from GEMINI_API_KEY in the environment; it is never written anywhere by the
platform.

Free-tier quotas are counted per model (measured 2026-12-09: gemini-4-hydrogen allows 20
requests a day), so the provider walks a chain of models: when one hits its daily cap or is
withdrawn, it is benched until its quota resets and the next model takes the request.
Per-minute limits and overload (429/503 with a short retry delay) are waited out with backoff.
"""
from __future__ import annotations

import re
import threading
import time

from .providers import Provider, ProviderError, Reply

DEFAULT_MODEL = "gemini-4-hydrogen"  # live call PASSED 2026-12-09
# Strongest first. Each has its own free daily quota. Line-ups change: override with
# make_provider("gemini:a,b,c").
# Free text models that passed `python -m hive.pool check` on 2026-12-09 (strongest first).
DEFAULT_CHAIN = ["gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash",
                 "gemini-3-flash-preview", "gemini-flash-latest", "gemma-4-31b-it", "gemini-3.5-flash-lite",
                 "gemini-3.1-flash-lite", "gemini-flash-lite-latest"]
RETRY_CODES = {429, 500, 502, 503, 504}
LONG_WAIT = 150  # seconds; a quota that resets later than this benches the model

_benched: dict[str, float] = {}  # model -> time it can be tried again (shared by every provider)
_bench_lock = threading.Lock()


def client():
    """A google-genai client using GEMINI_API_KEY from the environment."""
    try:
        from google import genai
    except ImportError as e:  # pragma: no cover
        raise ProviderError("google-genai is not installed: pip install google-genai") from e
    # v1beta: the SDK's default (v1) hides preview, speech and music models.
    return genai.Client(http_options={"api_version": "v1beta"})


def retry_delay(err) -> float | None:
    """Seconds Google asks us to wait, from the error details (None if not given)."""
    m = re.search(r"retry(?:Delay'?:\s*'|\s+in\s+)(?:(\d+)h)?(?:(\d+)m)?([\d.]+)s", str(err))
    if not m:
        return None
    h, mi, s = m.groups()
    return int(h or 0) * 3600 + int(mi or 0) * 60 + float(s)


def is_daily_cap(err) -> bool:
    text = str(err)
    return "PerDay" in text or "per day" in text or (retry_delay(err) or 0) > LONG_WAIT


def with_retries(fn, *, retries: int = 6, what: str = "gemini"):
    """Run fn(), retrying rate limits and server errors with exponential backoff. A daily cap
    is raised at once (waiting hours helps nobody)."""
    from google.genai import errors
    delay = 5.0
    for attempt in range(retries + 1):
        try:
            return fn()
        except errors.APIError as e:
            if e.code in RETRY_CODES and attempt < retries and not (e.code == 429 and is_daily_cap(e)):
                time.sleep(min(retry_delay(e) or delay, LONG_WAIT))
                delay = min(delay * 2, 120)
                continue
            raise ProviderError(f"{what}: HTTP {e.code}: {str(e)[:600]}") from e


def bench(model: str, seconds: float) -> None:
    with _bench_lock:
        _benched[model] = time.time() + seconds


def available(model: str) -> bool:
    with _bench_lock:
        return _benched.get(model, 0) <= time.time()


def generate(c, contents, config, chain: list[str] | None = None, *, retries: int = 4, what: str = "gemini"):
    """generate_content on the first model in `chain` with free quota left. Returns (response, model)."""
    from google.genai import errors
    tried = []
    for model in chain or DEFAULT_CHAIN:
        if not available(model):
            continue
        tried.append(model)
        try:
            return with_retries(lambda: c.models.generate_content(model=model, contents=contents, config=config),
                                retries=retries, what=f"{what}/{model}"), model
        except ProviderError as e:
            cause = e.__cause__
            if isinstance(cause, errors.APIError):
                if cause.code == 429:
                    bench(model, retry_delay(cause) or 3600)
                    continue
                if cause.code == 404:  # withdrawn for new users
                    bench(model, 30 * 86400)
                    continue
                if cause.code in RETRY_CODES:  # overloaded beyond our retries: try the next model
                    bench(model, 300)
                    continue
            raise
    raise ProviderError(f"{what}: every Gemini model is out of free quota or unavailable "
                        f"(tried {tried or 'none: all benched'})")


class GeminiProvider(Provider):
    def __init__(self, model: str | list[str] = DEFAULT_MODEL, name: str = "gemini", client_=None, retries: int = 4):
        chain = [model] if isinstance(model, str) else list(model)
        if chain == [DEFAULT_MODEL]:
            chain = list(DEFAULT_CHAIN)
        self.chain, self.name, self.retries = chain, name, retries
        self.model = chain[0]
        self._client = client_

    @property
    def client(self):
        if self._client is None:
            self._client = client()
        return self._client

    def complete(self, system, user, *, max_tokens=16000, role=""):
        from google.genai import types
        cfg = types.GenerateContentConfig(system_instruction=system or None, max_output_tokens=max_tokens)
        r, model = generate(self.client, user, cfg, self.chain, retries=self.retries, what=self.name)
        return self._reply(r, model)

    @staticmethod
    def _reply(r, model) -> Reply:
        cand = (r.candidates or [None])[0]
        finish = getattr(getattr(cand, "finish_reason", None), "name", None) or "STOP"
        stop = {"STOP": "end_turn", "MAX_TOKENS": "max_tokens", "SAFETY": "refusal",
                "PROHIBITED_CONTENT": "refusal", "BLOCKLIST": "refusal"}.get(finish, finish.lower())
        u = r.usage_metadata
        out = (u.candidates_token_count or 0) + (u.thoughts_token_count or 0) if u else 0
        return Reply(r.text or "", (u.prompt_token_count or 0) if u else 0, out, model, stop)
