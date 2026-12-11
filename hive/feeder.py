"""Keep the hive working on itself: the queue is never left empty, and the most important work goes first.

The creator (2026-12-11): "the system should never stop working on itself" and "always have as many tasks as
possible prioritized and running".

Every run of the hive tops its work queue up to TARGET open tasks, from these sources, best first:
1. Problems: a failure the ledger recorded in the last 72 hours that no task covers yet becomes a task to find
   its cause and propose a fix (priority 8).
2. The backlog (registry/feeder/backlog.json): known improvements, each with a priority from 1 to 10.
3. The hive's own proposals: a member the planner picks reads what happened recently and proposes
   improvements, each with a priority and a reason. Its proposals are recorded as its own work, and are reviewed
   and decided like any other task.

The work queue then runs the open tasks highest priority first (hive/work.py). Nothing here approves anything:
finished work still goes through the hive's reviewers, Claude and Manus's final check, and the creator.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKLOG = ROOT / "registry" / "feeder" / "backlog.json"   # not registry/work: that folder holds only tasks
TARGET = 8
OPEN = ("open", "waiting_for_quota")

PROPOSE_SYSTEM = """You are a member of the You-eye hive, a team of AI models that builds and improves itself on free
resources only (no paid services, no services needing a card). You see what the hive did and what went wrong recently.
Propose improvements the hive itself can carry out as written work (analysis, plans, designs, research, documentation)
that would make it measurably better: more reliable, more capable, faster, better at judging work, or better at
learning. Each must be specific and checkable. Never propose spending money, weakening safety rules, or anything
that needs the creator's accounts or keys.
Answer with JSON only: {"tasks": [{"title": "...", "brief": "what to produce and how it will be judged",
"division": "reasoning" or "writing", "priority": 1-10, "why": "..."}]}. At most 4 tasks."""


def backlog(path: Path = BACKLOG) -> list[dict]:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return []


def _covered(tasks: list[dict]) -> set[str]:
    return {t.get("source") for t in tasks if t.get("source")}


def _open(tasks: list[dict]) -> list[dict]:
    return [t for t in tasks if t["state"] in OPEN]


def candidates(tasks: list[dict], ledger=None, *, path: Path = BACKLOG, now: float | None = None) -> list[dict]:
    """Everything that could be added now, best first. Each has a `source` key so nothing is added twice."""
    covered, out = _covered(tasks), []
    if ledger is not None:
        cutoff = (now or time.time()) - 72 * 3600
        groups = set()
        for e in sorted(ledger.entries("failure"), key=lambda e: -e.id):   # newest first
            if dt.datetime.fromisoformat(e.ts.replace("Z", "+00:00")).timestamp() < cutoff:
                continue
            # One task per kind of failure (e.g. four "BADE #1: integration failure ..." entries are one problem);
            # the two newest kinds go first, older ones wait at lower priority.
            group = re.split(r"[:(]", e.title)[0].strip().lower()
            if group in groups:
                continue
            groups.add(group)
            src = f"failure:{e.id}"
            if src not in covered:
                out.append({"source": src, "priority": 8 if len(groups) <= 2 else 4, "division": "reasoning",
                            "title": f"Find the cause and a fix: {e.title[:90]}",
                            "brief": f"The hive recorded this failure (ledger entry {e.id}):\n{e.title}\n\n{e.body[:2500]}\n\n"
                                     "Find the most likely cause, say how sure you are and why, and propose the smallest "
                                     "change that would prevent it, with how to check that the fix works."})
    for b in backlog(path):
        src = f"backlog:{b['key']}"
        if src not in covered:
            out.append({"source": src, **{k: b[k] for k in ("title", "brief", "division", "priority")}})
    return sorted(out, key=lambda c: -c["priority"])


def propose(tasks: list[dict], ledger, *, n: int = 4) -> list[dict]:
    """Ask one planned member for improvement proposals. Returns candidates (empty if none could answer)."""
    from . import planner
    from .council import default_minds
    recent = [e.title for e in sorted(ledger.entries(), key=lambda e: e.id)[-60:]] if ledger is not None else []
    titles = [t["title"] for t in tasks[-40:]]
    user = ("RECENT HIVE RECORD (newest last):\n" + "\n".join(f"- {t}" for t in recent)
            + "\n\nTASKS ALREADY DONE OR QUEUED (do not repeat):\n" + "\n".join(f"- {t}" for t in titles))
    minds = default_minds(8)
    p = planner.plan("feeder: propose improvement tasks", [m for m, _ in minds], {"proposer": 1},
                     category="review", input_tokens=planner.est_tokens(PROPOSE_SYSTEM + user), output_tokens=2000,
                     ledger=ledger, save=False)
    if not p["feasible"]:
        return []
    who = p["assignments"]["proposer"][0]
    prov = dict(minds)[who]
    try:
        text = prov.complete(PROPOSE_SYSTEM, user, max_tokens=2000, role="feeder").text
        data = json.loads(re.search(r"\{.*\}", text, re.DOTALL).group(0))
    except Exception:   # noqa: BLE001 - no proposals this time; recorded by the caller as zero
        return []
    out = []
    for t in data.get("tasks", [])[:n]:
        if not t.get("title") or t.get("division") not in ("reasoning", "writing"):
            continue
        key = re.sub(r"[^a-z0-9]+", "-", t["title"].lower())[:60]
        out.append({"source": f"proposed:{key}", "priority": max(1, min(7, int(t.get("priority", 5)))),
                    "division": t["division"], "title": t["title"][:120], "proposed_by": who,
                    "brief": f"{t.get('brief', '')}\n\nWhy (from {who}): {t.get('why', '')}"})
    return out


def top_up(*, ledger=None, store: Path | None = None, path: Path = BACKLOG, target: int = TARGET,
           allow_proposals: bool = True) -> dict:
    """Add the best candidates until `target` tasks are open. Returns what was added and from where."""
    from . import work
    store = store or work.STORE
    tasks = work.tasks(store)
    room = target - len(_open(tasks))
    added = []
    if room > 0:
        pool = candidates(tasks, ledger, path=path)
        if len(pool) < room and allow_proposals:
            try:
                covered = _covered(tasks)
                pool += [c for c in propose(tasks, ledger) if c["source"] not in covered]
            except Exception:   # noqa: BLE001, S110 - proposals are optional
                pass
        for c in sorted(pool, key=lambda c: -c["priority"])[:room]:
            t = work.add(c["title"], c["brief"], c["division"], by=c.get("proposed_by", "hive:feeder"),
                         ledger=ledger, store=store)
            t.update(priority=c["priority"], source=c["source"])
            work.save(t, store)
            added.append({"id": t["id"], "priority": c["priority"], "source": c["source"].split(":")[0],
                          "title": t["title"]})
    return {"open_before": len(_open(tasks)), "added": added}


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m hive.feeder", description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=["top-up", "show"])
    ap.add_argument("--no-proposals", action="store_true")
    a = ap.parse_args(argv)
    from memory.ledger import default_ledger
    led = default_ledger(ROOT / ".memory")
    if a.cmd == "show":
        from . import work
        for c in candidates(work.tasks(work.STORE), led):
            print(f"p{c['priority']} [{c['source']}] {c['title']}")
        return 0
    print(json.dumps(top_up(ledger=led, allow_proposals=not a.no_proposals), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
