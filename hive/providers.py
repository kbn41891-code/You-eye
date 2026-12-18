"""Model providers and budget tracking.

Every AI the swarm uses is a `Provider`: give it a system prompt and a user message, get
text back with token usage. Agents never call vendors directly, so any model can be swapped
for any other (master concept §15).

- AnthropicProvider (hive/anthropic_provider.py): Claude via the official SDK.
- OpenAICompatibleProvider: any server speaking the OpenAI chat format (OpenRouter, Groq,
  Gemini's compatible endpoint, Ollama, vLLM, llama.cpp). Plain HTTP, no extra package.
- ScriptedProvider: canned replies for tests and pipeline drills. Its output is never
  presented as AI work.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field


class ProviderError(Exception):
    pass


class BudgetExceeded(Exception):
    pass


@dataclass
class Reply:
    text: str
    input_tokens: int
    output_tokens: int
    model: str
    stop_reason: str = "end_turn"


# Per-million-token prices in USD. Unknown models are tracked in tokens only.
PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-fable-5-2": (8.00, 40.00),
}


@dataclass
class Budget:
    """Hard spending limits for one project run (spec 02 §15: never silently overspend)."""
    max_usd: float | None = 5.0
    max_tokens: int | None = 2_000_000
    spent_usd: float = 0.0
    tokens: int = 0
    calls: int = 0
    unpriced_tokens: int = 0
    by_agent: dict = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def check(self, model: str | None = None) -> None:
        """Free models (no price) only count toward the token limit; paid ones need USD budget left."""
        paid = model is None or model in PRICES
        if paid and self.max_usd is not None and self.spent_usd >= self.max_usd:
            raise BudgetExceeded(f"budget of ${self.max_usd:.2f} reached (spent ${self.spent_usd:.4f})")
        if self.max_tokens is not None and self.tokens >= self.max_tokens:
            raise BudgetExceeded(f"token budget {self.max_tokens} reached")

    def charge(self, agent: str, reply: Reply) -> float:
        cost = 0.0
        price = PRICES.get(reply.model)
        used = reply.input_tokens + reply.output_tokens
        if price:
            cost = (reply.input_tokens * price[0] + reply.output_tokens * price[1]) / 1e6
        with self._lock:
            self.calls += 1
            self.tokens += used
            self.spent_usd += cost
            if not price:
                self.unpriced_tokens += used
            a = self.by_agent.setdefault(agent, {"calls": 0, "tokens": 0, "usd": 0.0})
            a["calls"] += 1
            a["tokens"] += used
            a["usd"] += cost
        return cost

    def summary(self) -> dict:
        return {"spent_usd": round(self.spent_usd, 4), "tokens": self.tokens, "calls": self.calls,
                "unpriced_tokens": self.unpriced_tokens, "max_usd": self.max_usd,
                "by_agent": {k: {**v, "usd": round(v["usd"], 4)} for k, v in self.by_agent.items()}}


class Provider:
    name = "provider"
    model = "unknown"
    simulated = False  # True only for ScriptedProvider

    def complete(self, system: str, user: str, *, max_tokens: int = 16000, role: str = "") -> Reply:
        raise NotImplementedError


class ScriptedProvider(Provider):
    """Test double. `script(role, system, user) -> str` decides the reply."""
    simulated = True

    def __init__(self, name: str, script: Callable[[str, str, str], str]):
        self.name = name
        self.model = f"scripted:{name}"
        self._script = script

    def complete(self, system, user, *, max_tokens=16000, role=""):
        text = self._script(role, system, user)
        return Reply(text, len(system + user) // 4, len(text) // 4, self.model)


def daily_cap(detail: bytes | str, retry_after: str | None = None) -> bool:
    """True when a 429 means the day's allowance is gone (not a burst limit worth a short wait)."""
    text = detail.decode(errors="replace") if isinstance(detail, bytes) else str(detail or "")
    try:
        long_wait = float(retry_after or 0) > 600
    except ValueError:
        long_wait = False
    return long_wait or bool(re.search(r"per day|\(RPD\)|\(TPD\)|daily", text, re.I))


class OpenAICompatibleProvider(Provider):
    """Any OpenAI-format chat endpoint: free tiers (Gemini, Groq, OpenRouter, Cerebras...) and
    local servers (Ollama, llama.cpp, vLLM).

    Keys: if `key_env` is set in the environment it is used; otherwise a placeholder is sent and
    the session's network proxy injects the real key saved in the environment's secure store.
    Free tiers rate-limit hard, so 429/5xx responses are retried with backoff.
    """

    def __init__(self, name: str, base_url: str, model: str, key_env: str | None = None,
                 timeout: float = 900, retries: int = 6, local: bool = False):
        self.name, self.base_url, self.model = name, base_url.rstrip("/"), model
        self.key_env, self.timeout, self.retries, self.local = key_env, timeout, retries, local

    def _post(self, body: bytes) -> dict:
        # Some providers' firewalls (e.g. Groq's) reject Python's default User-Agent with 403.
        headers = {"Content-Type": "application/json", "User-Agent": "youeye-hive/1.0"}
        if not self.local:
            headers["Authorization"] = f"Bearer {os.environ.get(self.key_env or '', '') or 'injected-by-proxy'}"
        delay = 5.0
        for attempt in range(self.retries + 1):
            req = urllib.request.Request(f"{self.base_url}/chat/completions", data=body, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    if r.headers.get("x-ratelimit-limit-tokens"):   # the provider states its real ceiling: keep it
                        try:
                            from .planner import learn_from_headers
                            learn_from_headers(f"{self.name}:{self.model}", r.headers)
                        except Exception:   # noqa: BLE001, S110 - learning a limit must never break a reply
                            pass
                    return json.load(r)
            except urllib.error.HTTPError as e:
                detail = e.read()[:300]
                if e.code == 429 and daily_cap(detail, e.headers.get("Retry-After")):
                    # a DAILY allowance used up (Groq: "requests per day (RPD)"): waiting minutes cannot help, and
                    # retrying stalled What If's whole turn on 18 Dec 2026; the caller moves on to another model
                    raise ProviderError(f"{self.name}: daily limit reached: {detail[:160]!r}") from e
                if e.code in (429, 500, 502, 503, 504) and attempt < self.retries:
                    wait = float(e.headers.get("Retry-After") or delay)
                    time.sleep(min(wait, 120))
                    delay = min(delay * 2, 120)
                    continue
                if e.code in (400, 413):   # too large for this member: remember its ceiling for the planner
                    try:
                        from .planner import learn_from_error
                        learn_from_error(f"{self.name}:{self.model}", detail.decode(errors="replace"))
                    except Exception:   # noqa: BLE001, S110 - learning a limit must never hide the real error
                        pass
                raise ProviderError(f"{self.name}: HTTP {e.code}: {detail!r}") from e
            except urllib.error.URLError as e:
                raise ProviderError(f"{self.name}: connection failed: {e.reason}") from e
        raise ProviderError(f"{self.name}: gave up after {self.retries} retries")

    def complete(self, system, user, *, max_tokens=16000, role=""):
        body = json.dumps({"model": self.model, "max_tokens": max_tokens, "messages": [
            {"role": "system", "content": system}, {"role": "user", "content": user}]}).encode()
        data = self._post(body)
        try:
            choice = data["choices"][0]
        except (KeyError, IndexError, TypeError) as e:
            raise ProviderError(f"{self.name}: unexpected response {str(data)[:300]}") from e
        usage = data.get("usage") or {}
        return Reply(choice["message"].get("content") or "", usage.get("prompt_tokens", 0),
                     usage.get("completion_tokens", 0), self.model, choice.get("finish_reason") or "stop")


# Free hosted tiers and local runtimes (see registry/entries/00-providers.yaml). Default models
# are starting points; free model line-ups change, so every one can be overridden.
FREE_PRESETS = {
    "gemini-openai": ("https://generativelanguage.googleapis.com/v1beta/openai", "gemini-4-hydrogen", "GEMINI_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1", "openai/gpt-oss-120b", "GROQ_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1", "google/gemma-4-31b-it:free", "OPENROUTER_API_KEY"),
    "cerebras": ("https://api.cerebras.ai/v1", "qwen-3-coder-480b", "CEREBRAS_API_KEY"),
    "mistral": ("https://api.mistral.ai/v1", "codestral-latest", "MISTRAL_API_KEY"),
    "ollama": ("http://localhost:11434/v1", "qwen2.5-coder:7b", None),
    "llamacpp": ("http://localhost:8080/v1", "local", None),
}


def make_provider(spec: str) -> Provider:
    """'gemini', 'groq:some-model', 'anthropic:claude-opus-5-5' -> Provider."""
    kind, _, model = spec.partition(":")
    if kind == "anthropic":
        from .anthropic_provider import AnthropicProvider
        return AnthropicProvider(model or "claude-opus-5-5")
    if kind == "gemini":  # native SDK; "gemini-openai" keeps the OpenAI-compatible route
        from .gemini_provider import GeminiProvider
        return GeminiProvider(model.split(",")) if model else GeminiProvider()
    if kind not in FREE_PRESETS:
        raise ProviderError(f"unknown provider {kind!r}; choose from {', '.join(['anthropic', 'gemini', *FREE_PRESETS])}")
    url, default_model, key_env = FREE_PRESETS[kind]
    return OpenAICompatibleProvider(kind, url, model or default_model, key_env, local=key_env is None)


@dataclass
class Agent:
    """One member of the development swarm: a named persona on a provider."""
    name: str
    provider: Provider
    persona: str = ""

    def ask(self, budget: Budget, system: str, user: str, *, role: str, max_tokens: int = 16000) -> Reply:
        budget.check(self.provider.model)
        full_system = f"{system}\n\nYour perspective: {self.persona}" if self.persona else system
        reply = self.provider.complete(full_system, user, max_tokens=max_tokens, role=role)
        budget.charge(self.name, reply)
        if reply.stop_reason == "refusal":
            raise ProviderError(f"{self.name}: model declined the request")
        if reply.stop_reason in ("max_tokens", "length"):
            raise ProviderError(f"{self.name}: reply was cut off at the token limit")
        return reply


def extract_json(text: str):
    """Pull the first JSON object or array out of a model reply (tolerates code fences)."""
    s = text.strip()
    if "```" in s:
        parts = s.split("```")
        for p in parts[1::2]:
            p = p.split("\n", 1)[1] if p.lstrip().startswith(("json", "JSON")) else p
            try:
                return json.loads(p)
            except json.JSONDecodeError:
                continue
    for opener, closer in (("{", "}"), ("[", "]")):
        start, end = s.find(opener), s.rfind(closer)
        if start != -1 and end > start:
            try:
                return json.loads(s[start:end + 1])
            except json.JSONDecodeError:
                continue
    raise ProviderError("reply did not contain valid JSON")


def extract_html(text: str) -> str:
    s = text.strip()
    if "```" in s:
        for p in s.split("```")[1::2]:
            body = p.split("\n", 1)[1] if p.lstrip().lower().startswith("html") else p
            if "<html" in body.lower() or "<!doctype" in body.lower():
                return body.strip()
    low = s.lower()
    start = low.find("<!doctype") if "<!doctype" in low else low.find("<html")
    end = low.rfind("</html>")
    if start == -1 or end == -1:
        raise ProviderError("reply did not contain a complete HTML document")
    return s[start:end + len("</html>")]
