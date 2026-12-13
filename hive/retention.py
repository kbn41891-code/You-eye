"""Observer retention: every observer actually learns from what it watches, and the growth is a number.

The creator (2026-12-13): "everything about being in the observer seat is a lesson that they must be retaining and
growing from. I don't want six months later to have the same observer in the same seat not having grown at all."

An observer holds a non-voting seat. It reads every debate and task it is in and gives its input only at the
stagnation point (hive/council.py). This module is where that experience is KEPT and turned into growth:

  watch(member, episode)   record one thing the observer was part of: what happened, what it gave as input, and
                           whether its input reopened the debate or landed in the final draft. Idempotent per
                           (member, episode id): recording the same episode twice updates it, never duplicates.
  settle(episode, value)   when the real outcome is known (the creator's decision, the council's final review, a
                           seat vote on the observer's input), each episode is scored 0..1 for how valuable the
                           observer's input actually was. An unsettled episode stays unscored: no one is credited
                           or blamed for what was never judged (same rule as hive/dissent.py).
  memory_block(member)     the accumulated lessons, fed into the observer's context every time it takes part: its
                           recurring mistakes and what has actually worked. For a frozen API model this is the ONLY
                           honest form of growth (its weights cannot change); for a trainable model it is carried
                           as context AND the checked episodes become training material (lessons_for_training).
  growth(member)           a measurable verdict: is the observer's input getting more valuable over time
                           (improving / flat / declining), or is there not enough judged input yet to say? This is
                           what makes a static observer impossible to hide.

Honesty rules kept here:
- Growth is only ever claimed from SCORED episodes. Unscored watching is recorded but never counted as learning.
- "improving/declining" needs at least MIN_TREND scored episodes split into two windows; below that it reads
  "not enough judged input yet" rather than inventing a trend.
- For a model whose weights the hive cannot change (frozen API), memory_block is explicitly memory growth, not the
  model getting smarter; lessons_for_training yields nothing for it.

Written by any session (it is not one of the runner's own files); the ledger keeps the permanent copy.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "registry" / "retention"

# A genuinely useful contribution scores at or above this; below it the input did not add value.
USEFUL = 0.5
# Episodes kept in the context block and used to measure the recent trend.
MEMORY_RECENT = 12
# Need at least this many scored episodes, split into an earlier and a recent half, to call a trend.
MIN_TREND = 6
# Checked episodes at or above this value become training material for trainable models.
TRAIN_VALUE = 0.6


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _slug(member: str) -> str:
    """A safe file name for a member whose name may hold / : @ etc. Kept reversible enough to stay unique."""
    s = re.sub(r"[^A-Za-z0-9._-]", "_", member.strip())
    return (s or "unnamed")[:150]


def _file(member: str, store: Path = STORE) -> Path:
    return store / f"{_slug(member)}.json"


def load(member: str, store: Path = STORE) -> dict:
    try:
        d = json.loads(_file(member, store).read_text())
    except (OSError, ValueError):
        return {"member": member, "episodes": [], "trainable": False}
    d.setdefault("member", member)
    d.setdefault("episodes", [])
    d.setdefault("trainable", bool(d.get("trainable")))
    return d


def _save(d: dict, store: Path = STORE) -> None:
    p = _file(d["member"], store)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")


def watch(member: str, episode: str, *, kind: str = "debate", division: str | None = None,
          watched: str = "", input_text: str = "", reopened: bool = False, used: bool = False,
          trainable: bool | None = None, ledger=None, store: Path = STORE) -> dict:
    """Record (or update) one episode the observer was part of. Idempotent per (member, episode)."""
    if not member or not episode:
        raise ValueError("member and episode id are required")
    d = load(member, store)
    if trainable is not None:
        d["trainable"] = bool(trainable)
    ep = next((e for e in d["episodes"] if e.get("id") == episode), None)
    first = ep is None
    if first:
        ep = {"id": episode, "at": _now()}
        d["episodes"].append(ep)
    ep.update({"kind": kind, "division": division,
               "watched": (watched or "")[:4000], "input": (input_text or "")[:4000],
               "reopened": bool(reopened), "used": bool(used)})
    ep.setdefault("value", None)
    ep.setdefault("outcome", None)
    _save(d, store)
    if ledger is not None and first:
        try:
            ledger.add("note", f"Observer {member} watched episode {episode}",
                       body=(watched or "")[:800], division=division, actor=member, actor_type="model",
                       data={"retention": True, "episode": episode, "used": bool(used)})
        except Exception:
            pass
    return ep


def settle(episode: str, value: float, *, outcome: str = "", member: str | None = None,
           ledger=None, store: Path = STORE) -> list[dict]:
    """Score the observer's input on an episode now that the outcome is known. value in [0,1].

    member None scores the episode for every member that has it recorded (a shared debate); otherwise just that one.
    """
    value = max(0.0, min(1.0, float(value)))
    hit = []
    members = [member] if member else [p.stem for p in store.glob("*.json")] if store.exists() else []
    for m in members:
        d = load(m, store) if member is None else load(member, store)
        name = d["member"]
        ep = next((e for e in d["episodes"] if e.get("id") == episode), None)
        if ep is None:
            continue
        ep["value"] = value
        ep["outcome"] = (outcome or "")[:800]
        ep["scored_at"] = _now()
        _save(d, store)
        hit.append({"member": name, "episode": episode, "value": value})
        if ledger is not None:
            try:
                ledger.add("note", f"Observer {name}'s input on {episode} scored {value:.2f}",
                           body=outcome[:800], actor=name, actor_type="model",
                           data={"retention": True, "episode": episode, "value": value})
            except Exception:
                pass
        if member:
            break
    return hit


def _scored(d: dict) -> list[dict]:
    return [e for e in d["episodes"] if isinstance(e.get("value"), (int, float))]


def memory_block(member: str, limit: int = MEMORY_RECENT, store: Path = STORE) -> str:
    """The accumulated lessons fed into the observer's context when it next takes part. '' if it has none yet."""
    d = load(member, store)
    scored = _scored(d)
    if not scored:
        return ""
    recent = scored[-limit:]
    worked = [e for e in recent if e["value"] >= USEFUL]
    missed = [e for e in recent if e["value"] < USEFUL]
    lines = [f"WHAT YOU HAVE LEARNED AS AN OBSERVER ({len(scored)} judged contribution(s) on record):"]
    if worked:
        lines.append("Input of yours that proved genuinely useful:")
        for e in worked[-5:]:
            lines.append(f"  - ({e.get('division') or 'general'}) {e['input'][:200]}")
    if missed:
        lines.append("Input of yours that did NOT add value (do not repeat this kind):")
        for e in missed[-5:]:
            why = f" — outcome: {e['outcome'][:120]}" if e.get("outcome") else ""
            lines.append(f"  - {e['input'][:160]}{why}")
    lines.append("Only speak up with a concrete, checkable point the seats have not already made.")
    return "\n".join(lines)


def growth(member: str, store: Path = STORE) -> dict:
    """A measurable read on whether the observer is getting better. No fabricated trend."""
    d = load(member, store)
    scored = _scored(d)
    episodes = len(d["episodes"])
    n = len(scored)
    useful = sum(1 for e in scored if e["value"] >= USEFUL)
    value_avg = round(sum(e["value"] for e in scored) / n, 3) if n else None
    out = {"member": d["member"], "trainable": bool(d.get("trainable")),
           "episodes": episodes, "scored": n, "useful": useful,
           "value_avg": value_avg, "recent_value": None, "trend": "no judged input yet",
           "stale": False}
    if n == 0:
        out["trend"] = ("watching, nothing judged yet" if episodes else "has not observed anything yet")
        return out
    recent = scored[-max(1, MIN_TREND // 2):]
    out["recent_value"] = round(sum(e["value"] for e in recent) / len(recent), 3)
    if n < MIN_TREND:
        out["trend"] = "not enough judged input yet to call a trend"
        return out
    half = n // 2
    earlier = scored[:half]
    later = scored[half:]
    ea = sum(e["value"] for e in earlier) / len(earlier)
    la = sum(e["value"] for e in later) / len(later)
    delta = la - ea
    out["delta"] = round(delta, 3)
    if delta > 0.05:
        out["trend"] = "improving"
    elif delta < -0.05:
        out["trend"] = "declining"
    else:
        out["trend"] = "flat"
    # Stale: judged plenty, but flat-and-weak with nothing useful recently — the six-month-unchanged case.
    out["stale"] = (out["trend"] in ("flat", "declining") and out["recent_value"] < USEFUL and n >= MIN_TREND)
    return out


def ready_to_promote(member: str, store: Path = STORE) -> bool:
    """True when the observer has a landed, genuinely useful contribution waiting for a seat vote."""
    d = load(member, store)
    return any(e.get("used") and isinstance(e.get("value"), (int, float)) and e["value"] >= USEFUL
               for e in d["episodes"])


def lessons_for_training(member: str, store: Path = STORE) -> list[dict]:
    """Checked, valuable episodes to use as training material — ONLY for a model the hive can actually train."""
    d = load(member, store)
    if not d.get("trainable"):
        return []  # a frozen API model cannot be trained; its growth is memory_block only
    return [{"division": e.get("division"), "watched": e.get("watched"), "input": e.get("input"),
             "outcome": e.get("outcome"), "value": e["value"]}
            for e in _scored(d) if e["value"] >= TRAIN_VALUE and e.get("used")]


def roster(store: Path = STORE) -> list[dict]:
    """Every observer on record with its growth read, worst (most stale) first — so a stuck one is obvious."""
    if not store.exists():
        return []
    out = [growth(p.stem, store) for p in sorted(store.glob("*.json"))]
    out.sort(key=lambda g: (not g["stale"], g.get("value_avg") if g.get("value_avg") is not None else 1.0))
    return out


def _main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Observer retention and growth.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("roster", help="show every observer's growth")
    g = sub.add_parser("growth", help="one observer's growth"); g.add_argument("member")
    m = sub.add_parser("memory", help="the lessons block fed to one observer"); m.add_argument("member")
    a = ap.parse_args(argv)
    if a.cmd == "roster":
        for r in roster():
            star = " STALE" if r["stale"] else ""
            print(f"{r['trend']:36} avg={r['value_avg']} scored={r['scored']}/{r['episodes']}  {r['member']}{star}")
    elif a.cmd == "growth":
        print(json.dumps(growth(a.member), indent=2))
    elif a.cmd == "memory":
        print(memory_block(a.member) or "(no lessons yet)")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
