"""Disagreement is allowed and kept; outcomes decide, over time, whose judgement to trust more.

The creator's rule (2026-12-11): "If models disagree they are allowed to and that doesn't change their opinion,
but the system does monitor which opinion proves more correct over time and learns from those experiences."

- Positions are recorded exactly as given, when given. Nothing here asks a member to change its mind, and a
  member outvoted keeps its recorded position.
- When the real outcome is known, each position is scored right or wrong. The outcome is the creator's decision,
  Claude and Manus's final review, or an upgrade approved or denied after its tests. A position the outcome does
  not settle stays unscored: no one is marked wrong for what was never shown.
- The track record per member and per kind of judgement feeds the planner (hive/planner.py), which then gives
  review and council seats to members whose calls have held up. The score is smoothed, so one lucky call is not
  a reputation: (right + 1) / (right + wrong + 2).
"""
from __future__ import annotations

import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "registry" / "dissent"


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def questions(store: Path = STORE) -> list[dict]:
    out = []
    for f in sorted(store.glob("[0-9]*.json")):
        try:
            out.append(json.loads(f.read_text()))
        except (OSError, ValueError):
            continue
    return out


def find(subject: str, store: Path = STORE) -> dict | None:
    return next((q for q in questions(store) if q["subject"] == subject), None)


def record(subject: str, category: str, positions: dict[str, str], *, about: str = "", store: Path = STORE,
           ledger=None) -> dict:
    """Keep each member's position as given. Recording the same subject again adds new members only:
    a position already recorded is never overwritten."""
    q = find(subject, store)
    if q is None:
        store.mkdir(parents=True, exist_ok=True)
        q = {"id": len(list(store.glob("[0-9]*.json"))) + 1, "subject": subject, "category": category,
             "about": about, "asked": _now(), "positions": {}, "outcome": None}
    for m, pos in positions.items():
        q["positions"].setdefault(m, {"position": str(pos), "at": _now()})
    q["disagreement"] = len({p["position"] for p in q["positions"].values()}) > 1
    _save(q, store)
    if ledger is not None and q["disagreement"] and not q.get("ledger_id"):
        e = ledger.add("evidence", f"Disagreement kept: {subject}"[:200], division="qa", actor="hive:dissent",
                       actor_type="system", body=json.dumps({m: p["position"] for m, p in q["positions"].items()}),
                       data={"dissent": q["id"]})
        q["ledger_id"] = e.id
        _save(q, store)
    return q


def resolve(subject: str, *, correct: set[str], wrong: set[str], outcome: str, by: str, evidence: str = "",
            store: Path = STORE, ledger=None) -> dict | None:
    """Score each recorded position against what really happened. Positions in neither set stay unscored."""
    q = find(subject, store)
    if q is None:
        return None
    q["outcome"] = {"what": outcome, "by": by, "evidence": evidence[:500], "at": _now()}
    for p in q["positions"].values():
        p["result"] = "right" if p["position"] in correct else "wrong" if p["position"] in wrong else "unscored"
    _save(q, store)
    if ledger is not None and q.get("disagreement"):
        right = [m for m, p in q["positions"].items() if p["result"] == "right"]
        ledger.add("evidence", f"Disagreement settled: {subject}: {outcome}"[:200], division="qa",
                   actor="hive:dissent", actor_type="system", refs=[q["ledger_id"]] if q.get("ledger_id") else [],
                   body=f"Proved right: {', '.join(right) or 'nobody'}", data={"dissent": q["id"]})
    return q


def settle(subject: str, category: str, positions: dict[str, str], **kw) -> dict:
    """Record and resolve in one step, for positions already stored elsewhere (e.g. work reviews)."""
    store, ledger = kw.get("store", STORE), kw.get("ledger")
    record(subject, category, positions, store=store, ledger=ledger, about=kw.pop("about", ""))
    return resolve(subject, **kw)


def track_record(store: Path = STORE) -> dict:
    """{category: {member: {"right", "wrong", "score", "disagreements_won"}}} over every settled question."""
    out: dict[str, dict[str, dict]] = {}
    for q in questions(store):
        if not q.get("outcome"):
            continue
        for m, p in q["positions"].items():
            if p.get("result") not in ("right", "wrong"):
                continue
            s = out.setdefault(q["category"], {}).setdefault(m, {"right": 0, "wrong": 0, "disagreements_won": 0})
            s[p["result"]] += 1
            if p["result"] == "right" and q.get("disagreement"):
                s["disagreements_won"] += 1
    for cat in out.values():
        for s in cat.values():
            s["n"] = s["right"] + s["wrong"]
            s["score"] = round((s["right"] + 1) / (s["n"] + 2), 3)
    return out


def _save(q: dict, store: Path) -> None:
    store.mkdir(parents=True, exist_ok=True)
    (store / f"{q['id']:04d}.json").write_text(json.dumps(q, indent=1) + "\n")


# ---- outcomes from the rest of the hive -------------------------------------------------------------
REVIEW_OK = {"approve"}
REVIEW_NO = {"changes", "reject", "deny"}


def from_work_decision(task: dict, approved: bool, by: str, *, store: Path = STORE, ledger=None) -> dict | None:
    """A work task was approved or denied: score the reviewers of its final round."""
    rnd = task.get("round", 1)
    pos = {r["reviewer"]: r["verdict"] for r in task.get("reviews", [])
           if r.get("round", 1) == rnd and r.get("verdict") in REVIEW_OK | REVIEW_NO}
    if not pos:
        return None
    return settle(f"work:{task['id']}:round{rnd}", f"review:{task.get('division', 'general')}", pos,
                  correct=REVIEW_OK if approved else REVIEW_NO, wrong=REVIEW_NO if approved else REVIEW_OK,
                  outcome="approved" if approved else "denied", by=by, about=task.get("title", ""),
                  store=store, ledger=ledger)


def from_upgrade_decision(upgrade_id: int, approved: bool, by: str, *, bade_dir: Path = ROOT / "registry" / "bade",
                          store: Path = STORE, ledger=None) -> dict | None:
    """A BADE result was approved or denied as an upgrade: score the council's votes. Voters for the staged
    candidate were right if it was approved and wrong if it was denied; a "reject all" vote the reverse.
    Votes for other candidates stay unscored (their candidate was never tried)."""
    for f in sorted(bade_dir.glob("[0-9]*.json")):
        t = json.loads(f.read_text())
        if (t.get("integration") or {}).get("upgrade") != upgrade_id:
            continue
        sel = t.get("selection") or {}
        chosen = sel.get("chosen")
        pos = {}
        for v in sel.get("votes", []):
            if v.get("choice"):
                pos[v["by"]] = v["choice"]
            elif "REJECT" in str(v.get("said", "")).upper():
                pos[v["by"]] = "reject_all"
        if not pos or not chosen:
            return None
        return settle(f"upgrade:{upgrade_id}:council", "council", pos,
                      correct={chosen} if approved else {"reject_all"}, wrong={"reject_all"} if approved else {chosen},
                      outcome=f"{chosen} {'approved' if approved else 'denied'}", by=by, about=t.get("title", ""),
                      store=store, ledger=ledger)
    return None


def backfill(*, work_store: Path | None = None, store: Path = STORE, ledger=None) -> int:
    """Learn from decisions made before this existed."""
    from . import upgrades, work
    n = 0
    for t in work.tasks(work_store or work.STORE):
        if t["state"] in ("approved", "denied") and find(f"work:{t['id']}:round{t.get('round', 1)}", store) is None:
            n += bool(from_work_decision(t, t["state"] == "approved", t.get("decided_by", "?"), store=store, ledger=ledger))
    for u in upgrades.all_proposals() if hasattr(upgrades, "all_proposals") else []:
        if u.get("state") in ("approved", "denied") and find(f"upgrade:{u['id']}:council", store) is None:
            n += bool(from_upgrade_decision(u["id"], u["state"] == "approved", u.get("reviewer", "?"), store=store,
                                            ledger=ledger))
    return n


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m hive.dissent", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("record", help="track record per member and kind of judgement")
    sub.add_parser("open", help="disagreements still waiting for an outcome")
    sub.add_parser("backfill", help="learn from decisions made before this existed")
    a = ap.parse_args(argv)
    if a.cmd == "record":
        print(json.dumps(track_record(), indent=1))
    elif a.cmd == "open":
        for q in questions():
            if not q.get("outcome") and q.get("disagreement"):
                print(f"#{q['id']} {q['subject']}: " + "; ".join(f"{m}: {p['position']}" for m, p in q["positions"].items()))
    else:
        from memory.ledger import default_ledger
        print(f"learned from {backfill(ledger=default_ledger(ROOT / '.memory'))} past decision(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
