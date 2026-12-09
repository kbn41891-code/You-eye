"""AI module pool: find every AI this platform can reach for free, test each one live, and
record what actually works (spec 04 §7: discovered is not integrated, integrated is not verified).

  python -m hive.pool check            # probe everything reachable, write registry/verification/pool-latest.json
  python -m hive.pool list             # show the last results
  python -m hive.pool check --only gemini-3.5-flash,local

Probes are tiny (one short request each). Paid providers (Anthropic) are listed but never
called by `check` unless --include-paid is given.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .providers import FREE_PRESETS, ProviderError

REPO = Path(__file__).resolve().parent.parent
RESULTS = REPO / "registry" / "verification" / "pool-latest.json"

SPECIALISED = ("deep-research", "antigravity", "computer-use", "decision", "aqa", "genie", "robotics")


def gemini_capability(name: str, methods: list[str]) -> str:
    """Sort a listed Gemini model by what it does, from its name and supported methods."""
    if "embedContent" in methods:
        return "embedding"
    if "generateContent" not in methods:
        return "realtime" if any("bidi" in m for m in methods) else "other"
    if any(k in name for k in SPECIALISED):
        return "agent"
    if "tts" in name:
        return "speech"
    if "lyria" in name:
        return "music"
    if "image" in name or "banana" in name:
        return "image"
    return "text"


@dataclass
class Result:
    id: str
    provider: str
    capability: str
    status: str  # passed / failed / quota / unavailable / skipped
    detail: str = ""
    latency_s: float | None = None
    checked: str = field(default_factory=lambda: time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()))


def _classify(e: Exception) -> str:
    s = str(e)
    if "HTTP 401" in s or "HTTP 403" in s:
        return "no_key"
    if "HTTP 402" in s:
        return "needs_plan"  # the provider wants a (free or paid) plan activated; never activated by us
    if "429" in s or "RESOURCE_EXHAUSTED" in s:
        return "quota"
    if "404" in s or "not found" in s.lower() or "no longer available" in s:
        return "unavailable"
    if "503" in s or "overload" in s.lower() or "high demand" in s:
        return "busy"
    return "failed"


def _quota_detail(s: str) -> str:
    """'free tier: limit 0' (not offered free) or which limit was hit and when it resets."""
    import re
    limits = re.findall(r"metric: [\w./]+?(\w+), limit: (\d+)[^*]*?description: ([^.]+)", s)
    wait = re.search(r"retry in ([\dhms.]+?)\.?\d*s", s)
    if limits and all(lim == "0" for _, lim, _ in limits):
        return "not on the free tier for this key (limit 0)"
    parts = [f"{d.strip()} (limit {lim})" for _, lim, d in limits if lim != "0"][:2]
    return "; ".join(parts or ["quota exceeded"]) + (f"; resets in {wait.group(1)}s" if wait else "")


def _timed(rid, provider, capability, fn) -> Result:
    t = time.time()
    try:
        detail = fn()
        return Result(rid, provider, capability, "passed", str(detail)[:200], round(time.time() - t, 1))
    except Exception as e:  # every failure is a result, not a crash
        status = _classify(e)
        detail = _quota_detail(str(e)) if status == "quota" else f"{type(e).__name__}: {str(e)[:300]}"
        if status == "quota" and "limit 0" in detail:
            status = "not_free"
        return Result(rid, provider, capability, status, detail, round(time.time() - t, 1))


# ---------------------------------------------------------------------- Gemini
def _gemini_listing() -> dict[str, list[str]]:
    """Every model the key can see, with its methods (the REST listing; the SDK's list is shorter)."""
    names, token = {}, ""
    while True:
        req = urllib.request.Request(
            "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000" + (f"&pageToken={token}" if token else ""),
            headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.load(r)
        names.update({m["name"].removeprefix("models/"): m.get("supportedGenerationMethods") or []
                      for m in d.get("models", [])})
        token = d.get("nextPageToken")
        if not token:
            return names


def gemini_probes(c, only=None) -> list[Result]:
    from google.genai import types
    listed = _gemini_listing()
    out = []

    def want(m):
        return only is None or m in only

    def text(m):
        r = c.models.generate_content(model=m, contents="Reply with exactly: PONG",
                                      config=types.GenerateContentConfig(max_output_tokens=400))
        assert "PONG" in (r.text or ""), f"unexpected reply {r.text!r}"
        return "PONG"

    def embed(m):
        r = c.models.embed_content(model=m, contents=["lantern in a dark cave"])
        return f"{len(r.embeddings[0].values)} dimensions"

    def image(m):
        r = c.models.generate_content(model=m, contents="A tiny 8-bit glowing firefly icon on black.")
        for p in r.candidates[0].content.parts:
            if p.inline_data and p.inline_data.data:
                return f"{p.inline_data.mime_type}, {len(p.inline_data.data)} bytes"
        raise ProviderError("no image returned")

    def tts(m):
        r = c.models.generate_content(model=m, contents="Say: welcome to the cave.", config=types.GenerateContentConfig(
            response_modalities=["AUDIO"], speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Kore")))))
        d = r.candidates[0].content.parts[0].inline_data
        return f"{d.mime_type}, {len(d.data)} bytes"

    def music(m):
        r = c.models.generate_content(model=m, contents="Five seconds of calm cave ambience.")
        for p in r.candidates[0].content.parts:
            if p.inline_data and p.inline_data.data:
                return f"{p.inline_data.mime_type}, {len(p.inline_data.data)} bytes"
        raise ProviderError("no audio returned")

    probes = {"text": text, "embedding": embed, "image": image, "speech": tts, "music": music}
    for m, methods in sorted(listed.items()):
        if not want(m):
            continue
        cap = gemini_capability(m, methods)
        if cap in probes:
            out.append(_timed(m, "gemini", cap, lambda m=m, fn=probes[cap]: fn(m)))
        else:
            out.append(Result(m, "gemini", cap, "skipped", f"{cap} model ({', '.join(methods) or 'no methods'}): "
                              "needs a dedicated integration, not probed"))
    return out


# ---------------------------------------------------------------------- others
def local_probe() -> Result:
    url, _, _ = FREE_PRESETS["llamacpp"]

    def fn():
        with urllib.request.urlopen(f"{url}/models", timeout=3) as r:
            names = [m["id"] for m in json.load(r)["data"]]
        from .providers import make_provider
        rep = make_provider("llamacpp").complete("Be terse.", "Reply with exactly: PONG", max_tokens=20)
        assert "PONG" in rep.text
        return f"models {names}"
    r = _timed("local-llamacpp", "local", "text", fn)
    if r.status != "passed" and "Connection refused" in r.detail:
        r.status, r.detail = "unavailable", "server not running (python -m hive.local_server ...)"
    return r


NON_CHAT = ("whisper", "orpheus", "guard", "safeguard", "embed", "tts", "transcribe", "moderation", "rerank",
            "ocr", "fim", "voxtral", "realtime")


def _preset_models(kind) -> list[str] | None:
    """Chat models the provider lists now (None if the listing needs a key we do not have)."""
    url, _, key_env = FREE_PRESETS[kind]
    req = urllib.request.Request(f"{url}/models", headers={"User-Agent": "youeye-hive/1.0",
        "Authorization": f"Bearer {os.environ.get(key_env or '', '') or 'injected-by-proxy'}"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            ids = [m["id"] for m in json.load(r).get("data", [])]
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return None
        raise
    return [i for i in ids if not any(k in i.lower() for k in NON_CHAT)]


def preset_probes(kind, limit: int = 12) -> list[Result]:
    """Every chat model a hosted provider lists, each tested with one real request.
    No key in the environment is fine: a key saved in the environment's secure store is added by
    the network proxy. If the listing is refused, there is no key yet."""
    url, default, _ = FREE_PRESETS[kind]
    try:
        models = _preset_models(kind)
    except Exception as e:
        return [Result(kind, kind, "text", _classify(e), f"listing failed: {str(e)[:200]}")]
    if models is None:
        return [Result(kind, kind, "text", "no_key", "no key yet: run `python -m hive.onboard` for the sign-up steps")]
    if kind == "openrouter":  # hundreds listed: only the free variants
        models = [m for m in models if m.endswith(":free")]
    latest = [m for m in models if m.endswith("-latest")]
    if latest:  # dated snapshots are aliases of these: test each family once
        models = latest
    out = []
    for m in models[:limit]:
        def fn(m=m):
            from .providers import OpenAICompatibleProvider
            _, _, key_env = FREE_PRESETS[kind]
            rep = OpenAICompatibleProvider(kind, url, m, key_env, retries=1).complete(
                "Be terse.", "Reply with exactly: PONG", max_tokens=200)
            assert "PONG" in rep.text, f"unexpected reply {rep.text[:80]!r}"
            return "PONG"
        out.append(_timed(f"{kind}:{m}", kind, "text", fn))
        time.sleep(1.2)  # free tiers allow about one request a second
    return out


def check(only: list[str] | None = None, include_paid: bool = False) -> list[Result]:
    results = []
    if os.environ.get("GEMINI_API_KEY"):
        from .gemini_provider import client
        results += gemini_probes(client(), set(only) if only else None)
    if only is None or "local" in only:
        results.append(local_probe())
    for kind in FREE_PRESETS:
        if kind in ("llamacpp", "gemini-openai", "ollama") or (only and kind not in only
                                                                and not any(o.startswith(kind + ":") for o in only)):
            continue
        results += preset_probes(kind)
    if os.environ.get("ANTHROPIC_API_KEY") and include_paid:
        from .anthropic_provider import AnthropicProvider
        results.append(_timed("anthropic", "anthropic", "text",
                              lambda: AnthropicProvider("claude-haiku-5-5").complete("", "Reply PONG", max_tokens=20).text))
    else:
        results.append(Result("anthropic", "anthropic", "text", "skipped", "paid: only with --include-paid and a budget"))
    return results


def save(results: list[Result], path: Path = RESULTS) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    old = {}
    if path.exists():
        old = {r["id"]: r for r in json.loads(path.read_text())["results"]}
    for r in results:
        if ":" in r.id:  # per-model results replace a provider-level placeholder row
            old.pop(r.id.split(":", 1)[0], None)
        old[r.id] = asdict(r)
    path.write_text(json.dumps({"updated": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
                                "results": sorted(old.values(), key=lambda r: (r["capability"], r["id"]))}, indent=1))


def load(path: Path = RESULTS) -> list[dict]:
    return json.loads(path.read_text())["results"] if path.exists() else []


def verified(capability: str = "text") -> list[str]:
    """Provider specs for `make_provider` that passed their last live check."""
    specs = []
    gem = [r["id"] for r in load() if r["status"] == "passed" and r["provider"] == "gemini" and r["capability"] == capability]
    if gem:
        specs.append("gemini:" + ",".join(gem))
    for r in load():
        if r["status"] == "passed" and r["capability"] == capability and r["provider"] not in ("gemini", "anthropic"):
            specs.append("llamacpp" if r["provider"] == "local" else r["id"])
    return specs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="hive.pool")
    ap.add_argument("cmd", choices=["check", "list"])
    ap.add_argument("--only", help="comma-separated ids")
    ap.add_argument("--include-paid", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        res = check(a.only.split(",") if a.only else None, a.include_paid)
        save(res)
    rows = load()
    for r in rows:
        print(f"{r['status']:<12}{r['capability']:<11}{r['id']:<26}{(r['latency_s'] or ''):>6}  {r['detail'][:90]}")
    by = {}
    for r in rows:
        by[r["status"]] = by.get(r["status"], 0) + 1
    print(by)
    return 0


if __name__ == "__main__":
    sys.exit(main())
