"""Live readiness of the hive, for the home screen, the What-If picker and the widget.

Returns ONE combined percentage (how much of the hive is actually awake and how much free
capacity it has), plus, for every agent the creator can pick, whether it is reachable right now
and how much free capacity is left.

Honesty rules (standing rule 5 — never fabricate a number):
  * Groq agents: a real "percent of today's free requests left", read live from the provider's
    `x-ratelimit-remaining-requests` header. Read ONLY on an explicit refresh (live=True), so
    merely opening the screen never spends quota; the last read is cached in the registry.
  * Gemini / OpenRouter free tiers report NO remaining count, so we show a true STATE
    (ready / cooling down + reset / offline), never an invented percentage.
  * Local GPU seats: state from whether the runner has run successfully lately; the free GPU
    budget is shared and weekly, so it is shown as a note, not a fake per-agent percent.

The combined percentage is the average per-agent availability (0..1), and its make-up is
returned so the app can show exactly how it was figured — no black box.
"""
from __future__ import annotations

import json
import os
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "registry" / "runner" / "liveness-cache.json"   # written only on a live refresh

# How a stored last-check status maps to a 0..1 availability when no live number is known.
_STATE_AVAIL = {"ready": 1.0, "cooling": 0.2, "offline": 0.0, "unknown": 0.6}

# Names that are clearly image / sound / vision / speech specialists: they sit out a TEXT debate.
_SPECIALIST = ("flux", "z-image", "kokoro", "piper", "whisper", "-vl", "stable-audio", "musicgen", "sd-")


def _provider(name: str) -> str:
    if name.startswith("gemini/") or name.startswith("gemini:"):
        return "gemini"
    if name.startswith("local"):
        return "local"
    if ":" in name:
        return name.split(":", 1)[0]
    if "/" in name:   # a bare HF repo id -> a local (GPU) model
        return "local"
    return name


def _model_of(name: str) -> str:
    """The provider's own model id inside an agent name (for a live header read)."""
    if ":" in name:
        return name.split(":", 1)[1]
    if name.startswith("gemini/"):
        return name.split("/", 1)[1]
    return name


def _pool_status() -> dict[str, str]:
    """id/name -> 'ready' | 'cooling' | 'offline', from the last pool verification (no network)."""
    try:
        from .pool import load
        rows = load()
    except Exception:
        return {}
    out: dict[str, str] = {}
    for r in rows:
        if r.get("capability") != "text":
            continue
        st = r.get("status")
        state = "ready" if st == "passed" else "cooling" if st in ("quota", "busy") else "offline" if st in ("unavailable", "failed") else None
        if state is None:
            continue
        rid = r.get("id") or ""
        out[rid] = state
        out[f"{r.get('provider')}:{rid}"] = state
        out[f"{r.get('provider')}/{rid}"] = state
    return out


def _groq_remaining(model: str, timeout: float = 12.0) -> dict | None:
    """One tiny live request to Groq; returns {'pct', 'remaining', 'limit'} from the daily
    request headers, or None if it could not be read. Costs one free request."""
    url = "https://api.groq.com/openai/v1/chat/completions"
    body = json.dumps({"model": model, "max_tokens": 1,
                       "messages": [{"role": "user", "content": "."}]}).encode()
    key = os.environ.get("GROQ_API_KEY", "") or "injected-by-proxy"
    req = urllib.request.Request(url, data=body, headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {key}",
        "User-Agent": "youeye-hive/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            h = r.headers
            r.read()
    except urllib.error.HTTPError as e:   # headers are present on a 429 too
        h = e.headers
    except Exception:
        return None
    rem, lim = h.get("x-ratelimit-remaining-requests"), h.get("x-ratelimit-limit-requests")
    if rem is None or lim is None or not str(lim).isdigit() or int(lim) <= 0:
        return None
    rem_i, lim_i = int(float(rem)), int(lim)
    return {"pct": max(0, min(100, round(100 * rem_i / lim_i))), "remaining": rem_i, "limit": lim_i}


def _load_cache() -> dict:
    try:
        return json.loads(CACHE.read_text())
    except (OSError, ValueError):
        return {}


def _runner_recent(hours: float = 6.0) -> bool:
    """True if the GPU runner finished a pass OK within `hours` — the signal local seats are alive."""
    try:
        d = json.loads((HERE.parent / "registry" / "runner" / "usage.json").read_text())
        for month in d.values():
            last = month.get("last") or {}
            if last.get("outcome") == "ok" and last.get("at"):
                t = time.mktime(time.strptime(last["at"], "%Y-%m-%dT%H:%M:%SZ")) - time.timezone
                if (time.time() - t) <= hours * 3600:
                    return True
    except (OSError, ValueError, KeyError):
        pass
    return False


def agents(led=None, live: bool = False) -> list[dict]:
    """Every pickable agent with its honest availability.

    Each: {name, label, role, provider, state, pct (int|None), detail, avail (0..1)}.
    `pct` is a real number only where the provider reports one (Groq, on a live refresh);
    elsewhere it is None and `state` carries the truth.
    """
    from .council import default_minds
    from . import seats
    close = False
    if led is None:
        from memory.ledger import default_ledger
        led = default_ledger()
        close = True
    try:
        status = _pool_status()
        cache = _load_cache().get("groq", {})
        out: list[dict] = []
        seen: set[str] = set()

        def add(name: str, role: str):
            if name in seen:
                return
            seen.add(name)
            prov = _provider(name)
            st = status.get(name) or status.get(_model_of(name)) or "unknown"
            pct, detail = None, ""
            if prov == "groq":
                model = _model_of(name)
                info = _groq_remaining(model) if live else cache.get(model)
                if info:
                    pct = info["pct"]
                    st = "ready" if pct > 5 else "cooling"
                    detail = f"{info['remaining']}/{info['limit']} free requests left today"
                    if live:
                        cache[model] = {**info, "at": int(time.time())}
                else:
                    detail = "free tier; remaining not read yet — pull to refresh"
            elif prov in ("gemini", "openrouter"):
                detail = {"ready": "ready (free tier; provider reports no remaining count)",
                          "cooling": "cooling down — temporarily rate-limited",
                          "offline": "not reachable at last check",
                          "unknown": "not checked yet"}[st]
            elif prov == "local":
                alive = _runner_recent()
                st = "ready" if alive else "offline"
                detail = ("runs on the free weekly GPU (shared budget)" if alive
                          else "GPU runner not active right now")
            avail = (pct / 100.0) if pct is not None else _STATE_AVAIL.get(st, 0.6)
            # Will this agent actually take part in the NEXT debate? (the hive's real selection)
            low = name.lower()
            if role == "seat" and name in council_names:
                part, why = True, "cloud seat — debates every question"
            elif role == "observer":
                part, why = "observer", "reviews the debate (doesn't vote)"
            elif name in live_names:
                part, why = True, "in the debate this round"
            elif any(s in low for s in _SPECIALIST):
                part, why = False, "specialist (images / sound / vision) — sits out text questions"
            elif st == "offline":
                part, why = False, "offline right now"
            else:
                part, why = False, f"ready, but the hive uses {_per_q} local seat(s) per question — tap to add"
            sk = skills.get(_key(name)) or {}
            out.append({"name": name, "label": _model_of(name), "role": role, "provider": prov,
                        "state": st, "pct": pct, "detail": detail, "avail": round(avail, 3),
                        "participating": part, "why": why,
                        "proven": sk.get("proven", []), "probation": sk.get("probation", [])})

        from .council import default_minds
        from . import seats as _seats
        _per_q = getattr(_seats, "LOCAL_SEATS_PER_QUESTION", 1)
        council_names = [m[0] for m in default_minds(4)]   # the cloud minds: SEATS in the creator's design
        skills = _skills()
        out.extend(council_members(led, live=live))                    # the council: Claude and Manus (HIVE-DESIGN.md)
        seen.update(a["name"] for a in out)
        live_names = {m[0] for m in _seats.pick_live_members(led)}
        obs_names = {m[0] for m in _seats.pick_observers(led)}
        for name in council_names:
            add(name, "seat")
        groups = seats.members(led)
        for repo in groups.get("seat", []):
            add(repo, "observer" if repo in obs_names else "seat")
        for repo in groups.get("observer", []):
            add(repo, "observer")

        if live:
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            CACHE.write_text(json.dumps({**_load_cache(), "groq": cache, "at": int(time.time())}, indent=1) + "\n")
        return out
    finally:
        if close:
            led.close()


def _key(name: str) -> str:
    return _model_of(name).lower()


def _skills() -> dict:
    """What each member has PROVEN it does well (hive/divisions.py: evidence only), and what it is on probation for."""
    try:
        from . import divisions
        return {_key(m.name): {"proven": list(m.proven_in),
                               "probation": [d for d in m.divisions if d not in m.proven_in]}
                for m in divisions.members()}
    except Exception:   # noqa: BLE001 - no evidence readable: show none rather than guess
        return {}


def council_members(led=None, live: bool = False) -> list[dict]:
    """Claude, who runs the council, and Manus, the auditor (decision 53). Neither debates as a seat, so neither
    changes the readiness number of the debate."""
    out = []
    waiting = {}
    try:
        from . import council_cases
        if led is not None:
            for c in council_cases.cases(led):
                if c["state"].startswith("waiting_for_"):
                    who = c["state"].split("_")[-1]
                    waiting[who] = waiting.get(who, 0) + 1
    except Exception:   # noqa: BLE001
        pass
    # Manus: a real number - today's share of its FREE credits left (hive/manus.py pacing; never paid credits)
    # Read live only on an explicit refresh (like Groq); otherwise the last reading, with its age.
    pct, st, detail = None, "unknown", "free credits not read yet — pull to refresh"
    reading = None
    if live:
        try:
            from .manus import Manus, allowance, free_credits
            m = Manus()
            c = m.credits()
            reading = {"allow": allowance(c), "spent": m.spent_today(), "free": free_credits(c), "at": int(time.time())}
            cache = _load_cache()
            cache["manus"] = reading
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            CACHE.write_text(json.dumps(cache, indent=1) + "\n")
        except Exception as e:   # noqa: BLE001 - say what actually went wrong, not a guess
            import os
            detail = ("free credits not read: no Manus key on this machine" if not os.environ.get("MANUS_API_KEY")
                      else f"free credits could not be read just now ({type(e).__name__}); pull to refresh again")
    else:
        reading = _load_cache().get("manus")
    if reading and time.strftime("%Y-%m-%d", time.gmtime(reading["at"])) == time.strftime("%Y-%m-%d", time.gmtime()):
        allow, spent = reading["allow"], reading["spent"]
        pct = max(0, min(100, round(100 * (allow - spent) / allow))) if allow else 0
        st = "ready" if pct > 0 else "cooling"
        detail = (f"{max(0, allow - spent)} of today's {allow} free credits left ({reading['free']} free in the "
                  f"account; read {max(0, int(time.time()) - reading['at']) // 60} min ago)")
    out.append({"name": "manus/max", "label": "Manus", "role": "auditor", "provider": "manus", "state": st,
                "pct": pct, "detail": detail,
                "avail": round((pct or 0) / 100, 3), "participating": "auditor",
                "why": "auditor — checks ALL of Claude's work twice a day, fixes what is wrong or left undone, gives its opinion",
                "proven": [], "probation": [], "known_for": ["reasoning", "research", "code"]})
    out.append({"name": "claude", "label": "Claude", "role": "council", "provider": "anthropic", "state": "unknown",
                "pct": None, "avail": 0.6, "participating": "council",
                "detail": ("reviews in Claude sessions; its plan's usage is not visible to the hive"
                           + (f"; {waiting['claude']} case(s) waiting for it" if waiting.get("claude") else "")),
                "why": "council — runs the final review of every answer, with every finding",
                "proven": [], "probation": [], "known_for": ["reasoning", "code", "writing"]})
    return out


def combined(ags: list[dict]) -> dict:
    """One home-screen percentage, measured over the agents that WILL actually answer this question
    (participating is True) — NOT a roster average, which would read high while most members sit out.
    A benched or specialist member does not inflate the number; if nothing would answer, it reads 0.
    The denominator and make-up are returned so the app can show the formula on tap."""
    total = len(ags)
    parts = [a for a in ags if a["participating"] is True]   # output reaches the final answer
    observing = sum(1 for a in ags if a["participating"] == "observer")
    denom = len(parts)
    pct = round(100 * sum(a["avail"] for a in parts) / denom) if denom else 0
    ready = sum(1 for a in parts if a["state"] == "ready")
    metered = sum(1 for a in parts if a["pct"] is not None)
    return {"percent": pct, "counted": denom, "ready": ready, "metered": metered,
            "total_members": total, "debating": denom, "observing": observing,
            "participation": f"{denom} of {total} members in the next debate"
                             + (f" (+{observing} reviewing)" if observing else ""),
            "formula": (f"average free capacity of the {denom} member(s) that actually answer this "
                        f"question" + (f"; {metered} read from a live credit count" if metered else
                        "; none expose a live credit count, so this is their up/down state")
                        if denom else "nothing is set to answer right now — the hive would be silent"),
            "note": (f"{denom} of {total} members answer this question ({ready} ready now); "
                     f"the other {total - denom - observing} sit out and do not change this number")}


def report(led=None, live: bool = False) -> dict:
    """Everything the home screen, the picker and the widget need, in one call."""
    ags = agents(led, live=live)
    comb = combined(ags)
    return {"as_of": int(time.time()), "live": live, "percent": comb["percent"],
            "summary": comb, "agents": ags}


def _cli() -> None:
    import argparse
    p = argparse.ArgumentParser(description="Hive readiness: combined % and per-agent capacity.")
    p.add_argument("--live", action="store_true", help="read live remaining from providers that report it (spends 1 free request each)")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    rep = report(live=a.live)
    if a.json:
        print(json.dumps(rep, indent=1))
        return
    print(f"HIVE READINESS: {rep['percent']}%  —  {rep['summary']['participation']}")
    print(f"  {rep['summary']['note']}")
    print(f"{'agent':40s} {'role':9s} {'in?':4s} {'cap':>5s}  why / detail")
    print("-" * 100)
    for ag in rep["agents"]:
        cap = f"{ag['pct']}%" if ag["pct"] is not None else "  · "
        mark = "IN" if ag["participating"] is True else "rev" if ag["participating"] == "observer" else "out"
        print(f"{ag['name'][:40]:40s} {ag['role']:9s} {mark:4s} {cap:>5s}  {ag['why']}")


if __name__ == "__main__":
    _cli()
