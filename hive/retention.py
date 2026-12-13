"""Observer retention: every observer actually keeps what it watches and grows measurably — honestly.

The creator (2026-12-13): "everything about being in the observer seat is a lesson that they must be retaining and
growing from. I don't want six months later to have the same observer in the same seat not having grown at all."

An observer holds a non-voting seat. It reads every debate/task it is in and gives input only at the stagnation
point (hive/council.py). This module KEEPS that experience and turns it into growth you can check:

  watch(member, episode, ...)   record (append) one thing the observer was part of. Non-destructive: a later call
                                for the same episode only updates the fields it is actually given, so a bare touch
                                never erases what was stored. Append-only, so concurrent writers never lose data.
  settle(episode, value, ...)   when the real outcome is known, score how valuable the observer's input was. A
                                silent observer (no input) is NEVER credited. Scores are append-only events, so the
                                full judgement history (who, when, why) is kept — a later score cannot erase an
                                earlier one without a trace.
  memory_block(member)          the observer's accumulated lessons, fed into its context every time it takes part:
                                its useful contributions distilled and deduplicated (not just the last few) plus
                                its recent misses with outcomes. For a frozen API model this is the ONLY honest
                                growth; for a trainable model its checked episodes also become training material.
  growth(member)                a measurable, time-aware verdict: improving / flat / declining (noise-robust), or
                                "needs scoring" when it has watched a lot but little was judged. A ghost (watched
                                many, judged none) and a stuck observer are both flagged needs_attention and sort
                                to the FRONT of roster(), so neither can hide.

Honesty rules enforced here (not just documented):
- Growth is counted only from SCORED episodes; unscored watching is kept but never counts as learning.
- No silent credit: an episode with empty observer input is never scored.
- Scores must be finite numbers in [0,1]; a bool, NaN, or out-of-range value is rejected, not clamped to 1.0.
- A trend needs enough judged input AND must survive a permutation test, so alternating noise reads "flat".
- Trainability is resolved from the member's identity (API providers are never trainable), not from the caller,
  so a frozen model can never be handed fake training data.
- memory_block distils ALL useful lessons, so it genuinely accumulates rather than showing only a recent window.

Known follow-ups (honest about scope): the full debate transcript is summarised here, not yet stored whole in an
append-only blob (council passes a short situation line today); the seat VOTE that actually promotes an observer
lives in the council pipeline, not here (this module only reports ready_to_promote). "used" is verified against
the final draft when the council passes it, otherwise it is the caller's claim.

Written by any session (not one of the runner's own files); the ledger keeps a permanent note of each episode.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import re
import time
from pathlib import Path

try:
    import fcntl  # POSIX advisory lock; absent on some platforms (then append is best-effort)
except Exception:  # pragma: no cover
    fcntl = None

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "registry" / "retention"

USEFUL = 0.5          # input scoring at/above this genuinely added value
MEMORY_RECENT = 12    # recent misses kept in the context block
MIN_TREND = 6         # scored episodes needed before any trend is called
TREND_DELTA = 0.15    # smallest earlier->later mean shift that can count as a trend
PERM_ITERS = 300      # permutation iterations to tell a real trend from noise
TRAIN_VALUE = 0.6     # checked value at/above this becomes training material (trainable models only)
STALE_AFTER_DAYS = 30 # no new judged input for this long -> stale
MEMORY_MAX_CHARS = 3000
MAX_WATCHED = 20000
MAX_INPUT = 8000

# Providers the hive only reaches through an API: their weights cannot be changed, so never trainable.
_API_PROVIDERS = {"gemini", "groq", "openrouter", "cerebras", "mistral", "manus", "claude", "openai", "anthropic"}


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _epoch(ts: str | None) -> float | None:
    if not ts:
        return None
    try:
        return time.mktime(time.strptime(ts, "%Y-%m-%dT%H:%M:%SZ"))
    except (ValueError, TypeError):
        return None


def _store(store: Path | None) -> Path:
    return store if store is not None else STORE


def _slug(member: str) -> str:
    s = re.sub(r"[^A-Za-z0-9._-]", "_", member.strip())[:120]
    h = hashlib.sha1(member.encode("utf-8")).hexdigest()[:8]   # keeps distinct names distinct (no slug collisions)
    return f"{s or 'member'}-{h}"


def _file(member: str, store: Path | None = None) -> Path:
    return _store(store) / f"{_slug(member)}.jsonl"


def _is_score(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def _contains(draft: str, text: str) -> bool:
    return bool(text) and _norm(text)[:200] in _norm(draft)


def _read_events_path(p: Path) -> list[dict]:
    out: list[dict] = []
    try:
        raw = p.read_text(encoding="utf-8")
    except OSError:
        return out
    for ln in raw.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            ev = json.loads(ln)
        except ValueError:
            continue  # a torn/partial last line loses only itself, never the whole history
        if isinstance(ev, dict):
            out.append(ev)
    return out


def _read_events(member: str, store: Path | None = None) -> list[dict]:
    return _read_events_path(_file(member, store))


def _append(member: str, ev: dict, store: Path | None = None) -> None:
    p = _file(member, store)
    p.parent.mkdir(parents=True, exist_ok=True)
    line = (json.dumps(ev, sort_keys=True) + "\n").encode("utf-8")
    with open(p, "ab+") as f:
        if fcntl is not None:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        try:
            # A crash mid-write can leave a last line with no newline; start on a fresh line so that torn
            # record loses only itself and never swallows this one.
            f.seek(0, os.SEEK_END)
            if f.tell() > 0:
                f.seek(-1, os.SEEK_END)
                if f.read(1) != b"\n":
                    line = b"\n" + line
            f.seek(0, os.SEEK_END)
            f.write(line)
            f.flush()
            os.fsync(f.fileno())
        finally:
            if fcntl is not None:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)


def _resolve_trainable(member: str) -> bool | None:
    """Authoritative where it can be: a model file the hive holds locally is trainable; an API provider is never
    trainable (whatever the caller claims). Anything else is unknown and falls back to the caller's claim."""
    try:
        from . import seats
        p = seats.model_path(member)
        if p is not None:
            return str(p).endswith(".gguf")
    except Exception:
        pass
    head = re.split(r"[:/\-_.]", member.strip().lower(), maxsplit=1)[0]
    if head in _API_PROVIDERS:
        return False
    return None


def load(member: str, *, store: Path | None = None) -> dict:
    """Reconstruct an observer's state by replaying its append-only event log."""
    eps: dict[str, dict] = {}
    order: list[str] = []
    name = member
    trainable_claim: bool | None = None
    for ev in _read_events(member, store):
        if ev.get("member"):
            name = ev["member"]
        kind = ev.get("ev")
        i = ev.get("id")
        if kind == "watch":
            if not i:
                continue
            e = eps.get(i)
            if e is None:
                e = {"id": i, "at": ev.get("at"), "kind": None, "division": None, "watched": "",
                     "input": "", "reopened": False, "used": False, "used_verified": None, "scores": []}
                eps[i] = e
                order.append(i)
            for fld in ("kind", "division", "watched", "input", "reopened", "used", "used_verified"):
                if ev.get(fld) is not None:
                    e[fld] = ev[fld]
            if ev.get("trainable") is not None:
                trainable_claim = bool(ev["trainable"])
        elif kind == "score":
            if not i:
                continue
            e = eps.get(i)
            if e is None:  # a score before its watch (shouldn't happen): keep a stub so nothing is lost
                e = {"id": i, "at": ev.get("at"), "kind": None, "division": None, "watched": "",
                     "input": "", "reopened": False, "used": False, "used_verified": None, "scores": []}
                eps[i] = e
                order.append(i)
            if _is_score(ev.get("value")):
                e["scores"].append({"value": ev["value"], "outcome": ev.get("outcome", ""),
                                    "at": ev.get("at"), "by": ev.get("by", "")})
    episodes = []
    for i in order:
        e = eps[i]
        cur = e["scores"][-1] if e["scores"] else None
        e["value"] = cur["value"] if cur else None
        e["outcome"] = cur["outcome"] if cur else None
        e["scored_at"] = cur["at"] if cur else None
        e["scored_by"] = cur["by"] if cur else None
        episodes.append(e)
    trainable = _resolve_trainable(name)
    if trainable is None:
        trainable = bool(trainable_claim)
    return {"member": name, "trainable": trainable, "trainable_claimed": trainable_claim, "episodes": episodes}


def watch(member: str, episode: str, *, kind: str | None = None, division: str | None = None,
          watched: str | None = None, input_text: str | None = None, reopened: bool | None = None,
          used: bool | None = None, trainable: bool | None = None, draft: str | None = None,
          ledger=None, store: Path | None = None) -> dict:
    """Append one episode the observer was part of. Only the fields given are written (non-destructive)."""
    if not member or not episode:
        raise ValueError("member and episode id are required")
    ev = {"ev": "watch", "member": member, "id": episode, "at": _now()}
    if kind is not None:
        ev["kind"] = kind
    if division is not None:
        ev["division"] = division
    if watched is not None:
        ev["watched"] = str(watched)[:MAX_WATCHED]
    if input_text is not None:
        ev["input"] = str(input_text)[:MAX_INPUT]
    if reopened is not None:
        ev["reopened"] = bool(reopened)
    if used is not None:
        ev["used"] = bool(used)
    if trainable is not None:
        ev["trainable"] = bool(trainable)
    if draft is not None and input_text:   # verify the contribution really landed in the final draft (H5)
        ev["used_verified"] = _contains(draft, input_text)
    first = not _file(member, store).exists() or not any(
        e.get("ev") == "watch" and e.get("id") == episode for e in _read_events(member, store))
    _append(member, ev, store)
    if ledger is not None and first:
        try:
            ledger.add("note", f"Observer {member} watched episode {episode}",
                       body=(f"watched: {ev.get('watched','')}\ninput: {ev.get('input','')}")[:1500],
                       division=division, actor=member, actor_type="model",
                       data={"retention": True, "episode": episode, "used": bool(ev.get("used"))})
        except Exception:
            pass
    return ev


def settle(episode: str, value, *, outcome: str = "", member: str | None = None, by: str = "hive",
           ledger=None, store: Path | None = None) -> list[dict]:
    """Score the observer's input on an episode now the outcome is known. value: a finite number in [0,1].

    member None scores every member that gave real input on this episode; a member that stayed silent is skipped.
    """
    if isinstance(value, bool):
        raise ValueError("score must be a number, not a bool")
    v = float(value)
    if not math.isfinite(v) or not (0.0 <= v <= 1.0):
        raise ValueError(f"score must be a finite number in [0,1], got {value!r}")
    members = [member] if member else _all_members(store)
    hits = []
    for m in members:
        st = load(m, store=store)
        name = st["member"]
        ep = next((e for e in st["episodes"] if e["id"] == episode), None)
        if ep is None:
            continue
        if not (ep.get("input") or "").strip():   # never credit a silent observer (H1/C6)
            continue
        _append(name, {"ev": "score", "member": name, "id": episode, "at": _now(),
                       "value": v, "outcome": str(outcome)[:800], "by": by}, store)
        hits.append({"member": name, "episode": episode, "value": v})
        if ledger is not None:
            try:
                ledger.add("note", f"Observer {name}'s input on {episode} scored {v:.2f} by {by}",
                           body=str(outcome)[:800], actor=name, actor_type="model",
                           data={"retention": True, "episode": episode, "value": v, "by": by})
            except Exception:
                pass
    return hits


def _all_members(store: Path | None = None) -> list[str]:
    st = _store(store)
    if not st.exists():
        return []
    names = set()
    for p in sorted(st.glob("*.jsonl")):
        for ev in _read_events_path(p):
            if ev.get("member"):
                names.add(ev["member"])
                break
    return sorted(names)


def _scored(st: dict) -> list[dict]:
    return [e for e in st["episodes"] if _is_score(e.get("value"))]


def _trend(values: list[float]) -> tuple[str, float | None]:
    n = len(values)
    if n < MIN_TREND:
        return ("not enough judged input yet to call a trend", None)
    half = n // 2
    earlier, later = values[:half], values[half:]
    delta = sum(later) / len(later) - sum(earlier) / len(earlier)
    if abs(delta) < TREND_DELTA:
        return ("flat", round(delta, 3))
    # Permutation test: could a shift this big come from the same values in a different order (i.e. noise)?
    rnd = random.Random(hash(tuple(round(v, 4) for v in values)) & 0xFFFFFFFF)
    big = 0
    for _ in range(PERM_ITERS):
        s = values[:]
        rnd.shuffle(s)
        d = sum(s[half:]) / len(later) - sum(s[:half]) / len(earlier)
        if abs(d) >= abs(delta):
            big += 1
    p = (big + 1) / (PERM_ITERS + 1)
    if p > 0.1:                      # the shift is not distinguishable from noise
        return ("flat", round(delta, 3))
    return ("improving" if delta > 0 else "declining", round(delta, 3))


def memory_block(member: str, *, limit: int = MEMORY_RECENT, store: Path | None = None) -> str:
    """Accumulated lessons fed into the observer's context when it next takes part. '' if nothing judged yet."""
    st = load(member, store=store)
    scored = _scored(st)
    if not scored:
        return ""
    useful = [e for e in scored if e["value"] >= USEFUL]
    missed = [e for e in scored if e["value"] < USEFUL]
    distilled: dict[str, dict] = {}            # dedupe useful lessons; keep the highest-scored of each
    for e in sorted(useful, key=lambda e: e["value"]):
        key = _norm(e["input"])
        if key:
            distilled[key] = e
    durable = sorted(distilled.values(), key=lambda e: -e["value"])
    lines = [f"WHAT YOU HAVE LEARNED AS AN OBSERVER ({len(scored)} judged; {len(useful)} genuinely useful):"]
    if durable:
        lines.append("Contributions of yours that proved genuinely useful (keep doing this):")
        for e in durable[:10]:
            when = (e.get("watched") or "").strip()[:90]
            lines.append(f"  - [{e.get('division') or 'general'}]"
                         + (f" when: {when}" if when else "") + f" -> you said: {e['input'][:180]}")
    if missed:
        lines.append("Input of yours that did NOT add value (do not repeat this kind):")
        for e in sorted(missed, key=lambda e: e.get("scored_at") or "")[-limit:][-5:]:
            why = f" (outcome: {e['outcome'][:110]})" if e.get("outcome") else ""
            lines.append(f"  - {e['input'][:150]}{why}")
    lines.append("Only speak up at a deadlock, with a concrete, checkable point the seats have not already made.")
    return "\n".join(lines)[:MEMORY_MAX_CHARS]


def growth(member: str, *, store: Path | None = None, now: float | None = None) -> dict:
    """A measurable, time-aware read on whether the observer is getting better. No fabricated trend."""
    st = load(member, store=store)
    eps = st["episodes"]
    scored = _scored(st)
    watched = len(eps)
    n = len(scored)
    useful = sum(1 for e in scored if e["value"] >= USEFUL)
    value_avg = round(sum(e["value"] for e in scored) / n, 3) if n else None
    now = now if now is not None else time.time()
    last_scored = max((_epoch(e.get("scored_at")) for e in scored if e.get("scored_at")), default=None)
    days_since = round((now - last_scored) / 86400, 1) if last_scored else None
    judged_ratio = round(n / watched, 3) if watched else None
    trend, delta = _trend([e["value"] for e in scored])
    recent = scored[-max(1, MIN_TREND // 2):] if scored else []
    recent_value = round(sum(e["value"] for e in recent) / len(recent), 3) if recent else None
    needs_scoring = watched >= 5 and (n == 0 or (judged_ratio is not None and judged_ratio < 0.2))
    stale_flat = n >= MIN_TREND and trend in ("flat", "declining") and recent_value is not None and recent_value < USEFUL
    stale_age = days_since is not None and days_since > STALE_AFTER_DAYS
    out = {"member": st["member"], "trainable": bool(st["trainable"]),
           "watched": watched, "scored": n, "useful": useful, "value_avg": value_avg,
           "recent_value": recent_value, "judged_ratio": judged_ratio,
           "days_since_last_score": days_since, "delta": delta, "trend": trend,
           "needs_scoring": bool(needs_scoring), "stale": bool(stale_flat or stale_age),
           "needs_attention": bool(needs_scoring or stale_flat or stale_age)}
    if n == 0:
        out["trend"] = (f"watched {watched}, none judged yet — needs scoring" if watched
                        else "has not observed anything yet")
    return out


def ready_to_promote(member: str, *, store: Path | None = None) -> bool:
    """True when the observer has a genuinely useful contribution that landed in a final draft, awaiting a vote."""
    st = load(member, store=store)
    for e in st["episodes"]:
        if not _is_score(e.get("value")) or e["value"] < USEFUL:
            continue
        uv = e.get("used_verified")
        landed = uv if uv is not None else bool(e.get("used"))
        if landed and (e.get("input") or "").strip():
            return True
    return False


def lessons_for_training(member: str, *, store: Path | None = None) -> list[dict]:
    """Checked, valuable episodes for training material — only for a model the hive can actually train."""
    st = load(member, store=store)
    if not st["trainable"]:
        return []   # frozen / API model: its growth is memory_block only, never fabricated training data
    out = []
    for e in st["episodes"]:
        landed = e.get("used_verified") if e.get("used_verified") is not None else e.get("used")
        if _is_score(e.get("value")) and e["value"] >= TRAIN_VALUE and landed:
            out.append({"division": e.get("division"), "watched": e.get("watched"),
                        "input": e.get("input"), "outcome": e.get("outcome"), "value": e["value"]})
    return out


def roster(*, store: Path | None = None, now: float | None = None) -> list[dict]:
    """Every observer with its growth, those needing attention (ghosts and stuck) first so none can hide."""
    out = [growth(m, store=store, now=now) for m in _all_members(store)]
    out.sort(key=lambda g: (not g["needs_attention"], not g["stale"],
                            g["value_avg"] if g["value_avg"] is not None else -1.0))
    return out


def _main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Observer retention and growth.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("roster", help="show every observer's growth (attention-needed first)")
    g = sub.add_parser("growth"); g.add_argument("member")
    m = sub.add_parser("memory"); m.add_argument("member")
    a = ap.parse_args(argv)
    if a.cmd == "roster":
        for r in roster():
            tag = " NEEDS-ATTENTION" if r["needs_attention"] else ""
            print(f"{r['trend']:46} avg={r['value_avg']} judged={r['scored']}/{r['watched']}  {r['member']}{tag}")
    elif a.cmd == "growth":
        print(json.dumps(growth(a.member), indent=2))
    elif a.cmd == "memory":
        print(memory_block(a.member) or "(no lessons yet)")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
