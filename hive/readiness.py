"""How close is the hive to doing most of the work itself? Claude's running rating (the creator, 2026-12-10).

The goal: the hive does most of the work, its members check and improve each other's work, and Claude
approves or denies, checks the final work and improves it where it can. All working on the same project.

After each hive task or deliberation that Claude checks, Claude records a rating (0-10 each):
  hive_share   how much of the real work the hive did (10 = all of it; 0 = Claude did it all)
  quality      how good the hive's work was before Claude touched it (10 = approved unchanged)
  teamwork     how well members checked and improved each other's work (peer reviews that found real issues)
  ready        Claude's overall judgement: could the hive have done this kind of task without Claude doing the work?
Ratings are ledger entries (kind "evidence", actor claude), so the trend is permanent and auditable.

`report()` puts the ratings next to measured facts from the upgrade pipeline: how many hive drafts passed the
safety checks, passed the full test suite, were approved, and were approved without Claude changing them.
The hive is called READY for a kind of work only when the last RECENT ratings all have ready >= THRESHOLD and the
measured approval rate agrees; until then the report says what is holding it back.
"""
from __future__ import annotations

import argparse
import json
from statistics import mean

AXES = ("hive_share", "quality", "teamwork", "ready")
THRESHOLD = 8
RECENT = 5


def rate(ledger, work: str, scores: dict, note: str, *, kind_of_work: str = "general", refs: list[int] | None = None):
    missing = [a for a in AXES if a not in scores]
    if missing:
        raise ValueError(f"missing scores: {missing}")
    bad = {a: scores[a] for a in AXES if not (isinstance(scores[a], (int, float)) and 0 <= scores[a] <= 10)}
    if bad:
        raise ValueError(f"scores must be 0-10: {bad}")
    if not note.strip():
        raise ValueError("a rating needs a note saying why")
    return ledger.add("evidence", f"Readiness rating: {work}", body=note, division="qa", actor="claude",
                      actor_type="ai", refs=refs or [],
                      data={"readiness": {a: scores[a] for a in AXES}, "kind_of_work": kind_of_work, "work": work})


def ratings(ledger, kind_of_work: str | None = None) -> list[dict]:
    out = []
    for e in ledger.entries("evidence"):
        r = e.data.get("readiness") if isinstance(e.data, dict) else None
        if r and (kind_of_work is None or e.data.get("kind_of_work") == kind_of_work):
            out.append({"id": e.id, "ts": e.ts, "work": e.data.get("work"), "kind_of_work": e.data.get("kind_of_work"),
                        "note": e.body, **r})
    return sorted(out, key=lambda r: r["id"])


def upgrade_facts(proposals: list[dict]) -> dict:
    hive = [p for p in proposals if str(p.get("author", "")).startswith("hive:")]
    decided = [p for p in hive if p["state"] in ("approved", "denied", "rolled_back")]
    approved = [p for p in hive if p["state"] in ("approved", "rolled_back")]
    reviews = [r for p in hive for r in p.get("peer_reviews", [])]
    return {"hive_proposals": len(hive),
            "passed_checks": sum(p["state"] != "rejected_by_checks" for p in hive),
            "passed_tests": sum(bool(p.get("tests_passed")) for p in hive),
            "approved": len(approved), "denied": sum(p["state"] == "denied" for p in hive),
            "rolled_back": sum(p["state"] == "rolled_back" for p in hive),
            "approval_rate": round(len(approved) / len(decided), 2) if decided else None,
            "peer_reviews": len(reviews), "improved_versions": sum(bool(r.get("revision")) for r in reviews)}


def report(ledger, proposals: list[dict]) -> dict:
    rs = ratings(ledger)
    facts = upgrade_facts(proposals)
    by_kind = {}
    for k in sorted({r["kind_of_work"] for r in rs}):
        recent = [r for r in rs if r["kind_of_work"] == k][-RECENT:]
        avg = {a: round(mean(r[a] for r in recent), 1) for a in AXES}
        ready = len(recent) >= RECENT and all(r["ready"] >= THRESHOLD for r in recent)
        by_kind[k] = {"ratings": len([r for r in rs if r["kind_of_work"] == k]), "recent_avg": avg,
                      "verdict": "READY" if ready else "not yet",
                      "holding_back": [a for a in AXES if avg[a] < THRESHOLD]}
    if facts["approval_rate"] is not None and facts["approval_rate"] < 0.8:
        for v in by_kind.values():
            if v["verdict"] == "READY":
                v["verdict"] = "not yet (measured approval rate below 80%)"
    return {"by_kind_of_work": by_kind, "upgrade_pipeline": facts, "latest": rs[-3:],
            "overall": ("READY" if by_kind and all(v["verdict"] == "READY" for v in by_kind.values())
                        else "not yet" if rs else "no ratings yet")}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hive.readiness")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rate"); r.add_argument("work"); r.add_argument("--kind", default="general")
    for a in AXES:
        r.add_argument(f"--{a.replace('_', '-')}", type=float, required=True, dest=a)
    r.add_argument("--note", required=True); r.add_argument("--refs", type=int, nargs="*", default=[])
    sub.add_parser("report")
    a = ap.parse_args(argv)
    from memory.ledger import default_ledger

    from .upgrades import all_proposals
    led = default_ledger()
    if a.cmd == "rate":
        e = rate(led, a.work, {x: getattr(a, x) for x in AXES}, a.note, kind_of_work=a.kind, refs=a.refs)
        print(f"recorded #{e.id}")
    print(json.dumps(report(led, all_proposals()), indent=1))


if __name__ == "__main__":
    main()
