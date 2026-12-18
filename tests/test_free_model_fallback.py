"""A free model whose DAILY allowance is used up is skipped at once, not waited on (What If stalled on 18 Dec 2026)."""
import io
import time
import urllib.error

import pytest

from hive import entities, providers
from hive.providers import ProviderError, Reply, daily_cap


def test_daily_caps_are_told_apart_from_short_bursts():
    assert daily_cap(b'Rate limit reached ... on requests per day (RPD): Limit 100, Used 100')
    assert daily_cap(b"tokens per day (TPD)")
    assert daily_cap(b"slow down", "900")
    assert not daily_cap(b"Rate limit reached on tokens per minute (TPM)", "7")
    assert not daily_cap(b"", None)


def _http_429(msg: bytes, retry_after: str):
    return urllib.error.HTTPError("https://x/chat/completions", 429, "Too Many Requests",
                                  {"Retry-After": retry_after}, io.BytesIO(msg))


def test_a_daily_cap_is_not_retried(monkeypatch):
    calls = []

    def urlopen(req, timeout=0):
        calls.append(1)
        raise _http_429(b"requests per day (RPD): Limit 100, Used 100", "864")
    monkeypatch.setattr(providers.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(providers.time, "sleep", lambda s: pytest.fail("waited on a daily cap"))
    p = providers.OpenAICompatibleProvider("groq", "https://x", "m")
    t = time.time()
    with pytest.raises(ProviderError, match="daily limit"):
        p.complete("s", "u", max_tokens=5)
    assert calls == [1] and time.time() - t < 2


def test_a_short_burst_is_still_retried(monkeypatch):
    calls, waits = [], []

    def urlopen(req, timeout=0):
        calls.append(1)
        raise _http_429(b"tokens per minute (TPM)", "3")
    monkeypatch.setattr(providers.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(providers.time, "sleep", waits.append)
    p = providers.OpenAICompatibleProvider("groq", "https://x", "m", retries=2)
    with pytest.raises(ProviderError):
        p.complete("s", "u", max_tokens=5)
    assert len(calls) == 3 and waits == [3.0, 3.0]


class _Out:
    def complete(self, *a, **k):
        raise ProviderError("daily limit reached")


class _Ok:
    def __init__(self, name):
        self.name = name

    def complete(self, *a, **k):
        return Reply(text=f"from {self.name}", input_tokens=1, output_tokens=1, model=self.name)


def test_entities_move_on_to_the_next_free_model():
    made = []

    def make(spec):
        made.append(spec)
        return _Out() if spec == "groq:out" else _Ok(spec)
    fb = entities._Fallback(["groq:out", "groq:next", "openrouter:third"], make=make)
    assert fb.complete("s", "u", max_tokens=5).text == "from groq:next"
    assert fb.complete("s", "u").text == "from groq:next"      # stays on the model that answers
    assert made == ["groq:out", "groq:next"]
    with pytest.raises(RuntimeError, match="no free model"):
        entities._Fallback(["groq:out"], make=make).complete("s", "u")
