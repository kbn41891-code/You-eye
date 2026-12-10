"""Hive divisions: members grouped by what they have PROVEN they do well, and who checks whose work.

The creator (2026-12-10): each section of similar abilities checks its own members' work, then any models
capable of checking that work check it, and so on, across every kind of work, not only images. Tasks go to the
members best at them, but nobody is shut out: members of other divisions may still critique, suggest upgrades
and improve the work. All work is finally approved or denied by Claude (or the creator).

Membership comes from evidence only: verified pool models (hive/pool.py results) and recruits that passed their
activation tests or hold an observer seat (registry/verification/recruits-latest.json + the ledger's seats).
A member is "proven" in a division only with evidence for THAT division: a local recruit by passing its
activation tests there; any member by its track record (council answers that were used count for reasoning and
writing; approved upgrades count for code). Everyone else is on probation: they may still be given work, which
is checked like all work, and a good record moves them up. Being reachable is not proof of skill.

The review chain for a piece of work in division D:
  1. peers       other members of D (never the author) review it and may submit an improved version
  2. checkers    members of the divisions that can check D's output (e.g. vision checks images,
                 speech-to-text checks speech, reasoning checks code), plus automatic checks (tests, CLIP)
  3. open floor  one member from any other division may add critique (no one is shut out)
  4. Claude      approves, denies, or improves the final work
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECRUITS = ROOT / "registry" / "verification" / "recruits-latest.json"

DIVISIONS = {
    "code": "write and fix code, tests and tools",
    "reasoning": "plan, analyse, find flaws, judge answers",
    "writing": "explain, document, write text and dialogue",
    "vision": "look at screenshots and images and say what is there or wrong",
    "image": "make pictures and game art",
    "speech_out": "turn text into speech",
    "speech_in": "turn speech into text",
}
# Who checks a division's output after its own peers (in order). Automatic checks run alongside.
CHECKERS = {
    "code": ["reasoning"],
    "reasoning": ["writing", "code"],
    "writing": ["reasoning"],
    "vision": ["reasoning"],
    "image": ["vision"],
    "speech_out": ["speech_in"],
    "speech_in": ["writing"],
}
AUTOMATIC = {"code": "full test suite in a throwaway copy", "image": "CLIP match against the brief",
             "speech_out": "speech-to-text round trip", "speech_in": "text-to-speech round trip"}


@dataclass
class Member:
    name: str
    where: str                  # "cloud:<pool id>" | "local:<repo>" | "kaggle:<repo>"
    divisions: list[str]
    proven: bool                # passed its tests (False = observer / probation)
    score: float = 0.0          # share of activation tests passed, for ranking within a division
    notes: list[str] = field(default_factory=list)
    proven_in: list[str] = field(default_factory=list)
    record: dict = field(default_factory=dict)


def key(name: str) -> str:
    """One name per model across records: 'gemini/gemini-3.8-flash', 'gemini-3.8-flash', 'hive:...' are the same."""
    n = name.removeprefix("hive:")
    return n.split("/", 1)[1] if n.startswith("gemini/") else n


def track_records(ledger=None, proposals: list[dict] | None = None) -> dict[str, dict]:
    """Per model: council contributions used / total, upgrades approved / denied / failed tests."""
    out: dict[str, dict] = {}
    def rec(name):
        return out.setdefault(key(name), {"used": 0, "answers": 0, "approved": 0, "denied": 0, "failed_tests": 0})
    if ledger is not None:
        for e in ledger.entries("contribution"):
            r = rec(e.actor)
            r["answers"] += 1
            r["used"] += bool(e.data.get("used"))
    for p in proposals or []:
        if str(p.get("author", "")).startswith("hive:"):
            r = rec(p["author"])
            r["approved"] += p["state"] in ("approved",)
            r["denied"] += p["state"] in ("denied", "rolled_back")
            r["failed_tests"] += p.get("tests_passed") is False
    return out


def _record_divisions(r: dict) -> list[str]:
    d = []
    if r.get("used"):
        d += ["reasoning", "writing"]
    if r.get("approved", 0) > r.get("denied", 0):
        d.append("code")
    return d


def _record_score(r: dict) -> float:
    s = r.get("used", 0) / r["answers"] if r.get("answers") else 0.0
    return round(s + 0.5 * r.get("approved", 0) - 0.5 * r.get("denied", 0) - 0.25 * r.get("failed_tests", 0), 3)


def _local_divisions(repo: str, kind: str) -> list[str]:
    r = repo.lower()
    if kind == "image":
        return ["image"]
    if kind == "vision" or re.search(r"-vl-|vision", r):
        return ["vision", "reasoning"]
    if "whisper" in r:
        return ["speech_in"]
    if "piper" in r or "kokoro" in r:
        return ["speech_out"]
    if "coder" in r or "devstral" in r or "code" in r:
        return ["code", "reasoning"]
    if "reasoning" in r or "r1" in r:
        return ["reasoning", "code"]
    return ["writing", "reasoning"]


def _cloud_divisions(pid: str, capability: str) -> list[str]:
    if capability == "speech":
        return ["speech_out"]
    if capability != "text":
        return []
    d = ["reasoning", "writing", "code"]           # verified large cloud models are generalists
    if pid.startswith("gemini") or re.search(r"-vl|vision", pid.lower()):
        d.append("vision")
    return d


def members(pool_results: list[dict] | None = None, activations: dict | None = None,
            seats: dict | None = None, records: dict | None = None) -> list[Member]:
    if pool_results is None:
        from .pool import load
        pool_results = load()
    if activations is None:
        activations = json.loads(RECRUITS.read_text()).get("activations", {}) if RECRUITS.exists() else {}
    if seats is None:
        from memory.ledger import default_ledger
        led = default_ledger()
        seats = led.seats()
        if records is None:
            from .upgrades import all_proposals
            records = track_records(led, all_proposals())
    records = records or {}
    out = []
    for r in pool_results:
        if r.get("status") == "passed":
            divs = _cloud_divisions(r["id"], r.get("capability", ""))
            if divs:
                tr = records.get(key(r["id"]), {})
                proven = [d for d in _record_divisions(tr) if d in divs]
                out.append(Member(r["id"], f"cloud:{r['provider']}:{r['id']}", divs, bool(proven), _record_score(tr),
                                  proven_in=proven, record=tr))
    for repo, a in activations.items():
        seat = seats.get(repo)
        if seat not in ("seat", "observer"):
            continue
        tests = a.get("tests") or []
        score = sum(bool(t.get("passed")) for t in tests) / len(tests) if tests else (1.0 if a.get("passed") else 0.0)
        where = "kaggle" if str(a.get("where", "")).startswith("kaggle") or a.get("kind") in ("image", "vision") else "local"
        divs = _local_divisions(repo, a.get("kind", "text"))
        tr = records.get(key(repo), {})
        proven = divs[:1] if seat == "seat" else []                     # its tests proved its main skill
        proven += [d for d in _record_divisions(tr) if d in divs and d not in proven]
        out.append(Member(repo, f"{where}:{repo}", divs, bool(proven), score + _record_score(tr), [a.get("summary", "")],
                          proven_in=proven, record=tr))
    return out


def roster(ms: list[Member]) -> dict[str, list[Member]]:
    """Division -> members, proven first, then by score."""
    out = {d: [] for d in DIVISIONS}
    for m in ms:
        for d in m.divisions:
            out[d].append(m)
    for d, lst in out.items():
        lst.sort(key=lambda m, d=d: (d not in m.proven_in, -m.score))
    return out


def review_chain(division: str, author: str, ms: list[Member], *, peers: int = 2, checkers: int = 2) -> dict:
    """Who reviews a piece of `division` work written by `author`, in order. Claude always comes last."""
    ros = roster(ms)
    peer = [m.name for m in ros[division] if m.name != author][:peers]
    chk = []
    for d in CHECKERS.get(division, []):
        chk += [m.name for m in ros[d] if m.name != author and m.name not in peer and m.name not in chk][:checkers]
    taken = {author, *peer, *chk}
    floor = next((m.name for d in DIVISIONS if d != division for m in ros[d] if d in m.proven_in and m.name not in taken), None)
    return {"division": division, "author": author, "peers": peer, "checkers": chk, "open_floor": floor,
            "automatic": AUTOMATIC.get(division), "final": "claude"}


def best_for(division: str, ms: list[Member], exclude: set[str] = frozenset()) -> Member | None:
    """The strongest proven member; if none is proven yet, the strongest on probation (its work is checked anyway)."""
    cands = [m for m in roster(ms)[division] if m.name not in exclude]
    return next((m for m in cands if division in m.proven_in), cands[0] if cands else None)


def report(ms: list[Member]) -> dict:
    ros = roster(ms)
    return {d: {"does": DIVISIONS[d], "proven": [m.name for m in ros[d] if d in m.proven_in],
                "probation": [m.name for m in ros[d] if d not in m.proven_in], "checked_by": CHECKERS[d],
                "automatic_check": AUTOMATIC.get(d)} for d in DIVISIONS}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(prog="python -m hive.divisions")
    ap.add_argument("--chain", nargs=2, metavar=("DIVISION", "AUTHOR"))
    a = ap.parse_args(argv)
    ms = members()
    print(json.dumps(review_chain(*a.chain, ms) if a.chain else report(ms), indent=1))


if __name__ == "__main__":
    main()
