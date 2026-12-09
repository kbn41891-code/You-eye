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
import threading
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Callable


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

    def check(self) -> None:
        if self.max_usd is not None and self.spent_usd >= self.max_usd:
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


class OpenAICompatibleProvider(Provider):
    """Any OpenAI-format chat endpoint. Key read from an environment variable, never stored."""

    def __init__(self, name: str, base_url: str, model: str, key_env: str | None = None, timeout: float = 600):
        self.name, self.base_url, self.model = name, base_url.rstrip("/"), model
        self.key_env, self.timeout = key_env, timeout

    def complete(self, system, user, *, max_tokens=16000, role=""):
        body = json.dumps({"model": self.model, "max_tokens": max_tokens, "messages": [
            {"role": "system", "content": system}, {"role": "user", "content": user}]}).encode()
        headers = {"Content-Type": "application/json"}
        if self.key_env:
            key = os.environ.get(self.key_env)
            if not key:
                raise ProviderError(f"{self.name}: environment variable {self.key_env} is not set")
            headers["Authorization"] = f"Bearer {key}"
        req = urllib.request.Request(f"{self.base_url}/chat/completions", data=body, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                data = json.load(r)
        except urllib.error.HTTPError as e:
            raise ProviderError(f"{self.name}: HTTP {e.code}: {e.read()[:300]!r}") from e
        except urllib.error.URLError as e:
            raise ProviderError(f"{self.name}: connection failed: {e.reason}") from e
        choice = data["choices"][0]
        usage = data.get("usage") or {}
        return Reply(choice["message"].get("content") or "", usage.get("prompt_tokens", 0),
                     usage.get("completion_tokens", 0), self.model, choice.get("finish_reason") or "stop")


@dataclass
class Agent:
    """One member of the development swarm: a named persona on a provider."""
    name: str
    provider: Provider
    persona: str = ""

    def ask(self, budget: Budget, system: str, user: str, *, role: str, max_tokens: int = 16000) -> Reply:
        budget.check()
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
