"""Service onboarding: everything after the creator's sign-up is automatic.

Creating an account cannot be automated (each provider verifies a real person by email or phone
and a CAPTCHA, and their terms forbid automated sign-ups). This module automates the rest:

  python -m hive.onboard            # status of every service, and the next one to sign up for
  python -m hive.onboard connect    # test every service that now has a key, live; record and enable it

How a key arrives: the creator saves it through the session's secure credential form (Claude
sends it). The network proxy then adds it to requests for that host, so no key is ever in the
environment, chat, files or repository. A service counts as connected only after a live call
succeeds; AI services are then verified with a real request (hive.pool) and `--providers auto`
starts using them.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .pool import RESULTS, check, load, save

STATE = RESULTS.parent / "onboarding.json"


@dataclass
class Service:
    id: str
    name: str
    kind: str        # "ai" or "storage"
    unlocks: str
    signup: str
    key_page: str
    host: str
    auth_check: str  # URL that needs a valid key (401/403 without one)
    key_env: str | None = None
    google_signin: bool = False
    steps: str = ""
    free: str = ""   # "renewing" or "permanent"; how the free allowance works (creator's rule below)
    free_basis: str = ""


# Creator's rules (2026-12-09): never suggest a service whose free use is a one-time credit pool
# that does not renew, or one that asks for card details to sign up. Only renewing free tiers
# (limits that reset per minute/day/month) or permanently free allowances, with no card, qualify;
# anything else ("one_time_credit", "card_required", ...) is filtered out of every suggestion.
ALLOWED_FREE = ("renewing", "permanent")


# Ordered by value for this project (free-first). URLs checked 2026-12-09; providers move pages.
CATALOG = [
    Service("groq", "Groq", "ai", "fast free open models (GPT-OSS 120B, Qwen 3.8)", "https://console.groq.com/login",
            "https://console.groq.com/keys", "api.groq.com", "https://api.groq.com/openai/v1/models",
            "GROQ_API_KEY", True, "Sign in with Google, then API Keys > Create API Key.",
            "renewing", "free tier with per-minute and per-day request limits that reset"),
    Service("openrouter", "OpenRouter", "ai", "one key for dozens of free models (':free' variants)",
            "https://openrouter.ai/sign-up", "https://openrouter.ai/settings/keys", "openrouter.ai",
            "https://openrouter.ai/api/v1/key", "OPENROUTER_API_KEY", True,
            "Sign in with Google, then Keys > Create Key (leave the credit limit empty or 0).",
            "renewing", "':free' models with a daily request limit that resets; key capped at $0 credit"),
    Service("huggingface", "Hugging Face", "storage", "100 GB private storage, open models, datasets",
            "https://huggingface.co/join", "https://huggingface.co/settings/tokens", "huggingface.co",
            "https://huggingface.co/api/whoami-v2", "HF_TOKEN", False,
            "Sign up with email and confirm it, then Settings > Access Tokens > Create new token, type 'Write'.",
            "permanent", "free account storage quota; no credits involved (account checked: cannot pay)"),
    Service("cerebras", "Cerebras", "ai", "very fast free coding model (Qwen3 Coder 480B)",
            "https://cloud.cerebras.ai", "https://cloud.cerebras.ai/platform", "api.cerebras.ai",
            "https://api.cerebras.ai/v1/models", "CEREBRAS_API_KEY", True, "Sign in with Google, then API Keys.",
            "card_required", "sign-up asked for card details first (creator, 2026-12-09): excluded"),
    Service("mistral", "Mistral", "ai", "free Codestral coding model", "https://console.mistral.ai",
            "https://console.mistral.ai/api-keys", "api.mistral.ai", "https://api.mistral.ai/v1/models",
            "MISTRAL_API_KEY", True, "Sign in with Google, then Admin > Billing (Subscriptions) > activate the free Experiment plan (phone check, no card), then API Keys > Create new key.",
            "renewing", "free Experiment plan, rate-limited, no expiry and no credit pool"),
]


def _authorized(svc: Service) -> tuple[bool, str]:
    """True if a live authenticated call succeeds (key from env, or added by the network proxy)."""
    key = os.environ.get(svc.key_env or "", "") or "injected-by-proxy"
    req = urllib.request.Request(svc.auth_check, headers={"Authorization": f"Bearer {key}",
                                                          "User-Agent": "youeye-onboard"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return True, f"HTTP {r.status}"
    except urllib.error.HTTPError as e:
        return False, "no key yet" if e.code in (401, 403) else f"HTTP {e.code}"
    except urllib.error.URLError as e:
        return False, f"unreachable: {e.reason}"


def _load_state() -> dict:
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def status() -> list[dict]:
    state, out = _load_state(), []
    for svc in CATALOG:
        ok, why = _authorized(svc)
        prev = state.get(svc.id, {})
        out.append({"id": svc.id, "name": svc.name, "kind": svc.kind, "unlocks": svc.unlocks,
                    "key": "present" if ok else why, "connected_at": prev.get("connected_at")})
    return out


def connect() -> list[dict]:
    """Verify and enable every service whose key has arrived."""
    state = _load_state()
    rows = status()
    ai = [r["id"] for r in rows if r["key"] == "present" and r["kind"] == "ai"]
    if ai:
        save(check(ai))  # real model request per provider; --providers auto picks up the passes
    passed = {r["provider"] for r in load() if r["status"] == "passed"}
    for r in rows:
        if r["key"] != "present":
            continue
        ok = r["id"] in passed if r["kind"] == "ai" else _storage_roundtrip(r["id"])
        if ok and not r["connected_at"]:
            r["connected_at"] = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
        state[r["id"]] = {"connected_at": r["connected_at"], "verified": ok}
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=1))
    return rows


def _storage_roundtrip(sid: str) -> bool:
    """Write, read back from a fresh connection and delete a probe object (free-only check included)."""
    if sid != "huggingface":
        return False
    from storage.hf_backend import HFDatasetBackend
    try:
        b = HFDatasetBackend()
        b.put("selftest/onboard.txt", b"youeye onboarding probe")
        ok = HFDatasetBackend().get("selftest/onboard.txt") == b"youeye onboarding probe"
        b.delete("selftest/onboard.txt")
        return ok
    except Exception as e:
        print(f"{sid}: round trip failed: {type(e).__name__}: {str(e)[:200]}")
        return False


def suggestable(svc: Service) -> bool:
    return svc.free in ALLOWED_FREE


def next_steps(rows: list[dict]) -> str:
    state = _load_state()
    unusable = [s for s in CATALOG if suggestable(s) and next(r for r in rows if r["id"] == s.id)["key"] == "present"
                and not state.get(s.id, {}).get("verified", True)]
    todo = [s for s in CATALOG if suggestable(s) and next(r for r in rows if r["id"] == s.id)["key"] != "present"]
    notes = "".join(f"{s.name}: key works but its models are refused; {s.steps}\n" for s in unusable)
    if not todo:
        return notes + ("Every suggested service has a key." if notes else "Every suggested service is connected.")
    s = todo[0]
    return notes + (f"Next: {s.name} ({s.unlocks})\n  1. Sign up: {s.signup}\n  2. Create a key: {s.key_page}\n"
            f"     {s.steps}\n  3. Paste the key into the secure form Claude sends for host {s.host}.\n"
            f"  Then: python -m hive.onboard connect\n  Still to do after this: {', '.join(t.name for t in todo[1:]) or 'none'}")


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    rows = connect() if argv[:1] == ["connect"] else status()
    for r in rows:
        st = _load_state().get(r["id"], {})
        svc = next(s for s in CATALOG if s.id == r["id"])
        if not suggestable(svc):
            mark = "excluded"
        elif r["key"] != "present":
            mark = r["key"]
        else:
            mark = "connected" if st.get("verified", True) else "key ok, not usable yet"
        print(f"{r['name']:<14}{r['kind']:<9}{mark:<24}{r['unlocks']}")
    print()
    print(next_steps(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
