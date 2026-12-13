"""Canonical ledger: the platform's permanent, append-only record (audit 2026-12-09, stage 1).

Holds what must never be lost: creator requirements, decisions, disagreements, experiments, failures,
successful solutions, evidence, approvals, AI contributions, code changes and resource use, each with a
division, a status level and a timestamp.

Guarantees (creator requirements 2, 3, 6, 8, 11):
- Append-only, enforced by the database itself: triggers abort any UPDATE or DELETE.
- Hash chain: every entry stores the hash of the one before it, so a lost, edited or reordered row is
  detected by `verify()`.
- Status changes, corrections and summaries are NEW entries that point to what they change
  (`refs`); the original is never replaced. A summary must cite its sources.
- Five status levels: proposed, implemented, executed, tested, verified. `status_of()` gives the
  latest one recorded for an entry, with the whole history in `history()`.
- AI contributions are scored (used in the final result? endorsed by another model?), which gives
  the leaderboard and the evidence for earning seats: a new module starts as an observer and is
  promoted to a full seat once its input has been used.

SQLite, local, no account (requirement 8). Backups and restore checks: `memory/backup.py`.

  python -m memory.ledger add decision "title" --body "..." --division think_tank
  python -m memory.ledger list [--kind decision] [--limit 20]
  python -m memory.ledger verify | leaderboard | seats | seed
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

KINDS = ("requirement", "decision", "disagreement", "experiment", "failure", "solution", "evidence",
         "approval", "rejection", "contribution", "code_change", "resource_use", "status_change",
         "summary", "correction", "audit_finding", "backup", "restore_check", "permission", "note")
DIVISIONS = ("creator", "think_tank", "swarm_controller", "innovation", "research", "development",
             "training", "infrastructure", "qa", "registry", "memory", "game", "in_game", "app", "platform")
STATUSES = ("proposed", "implemented", "executed", "tested", "verified")
ACTOR_TYPES = ("human", "ai", "system")
SEATS = ("observer", "seat")  # observer: input heard but counted only once it proves useful

GENESIS = "0" * 64
FIELDS = ("ts", "kind", "division", "project", "actor", "actor_type", "title", "body", "status", "refs", "data")

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
  id INTEGER PRIMARY KEY,
  ts TEXT NOT NULL, kind TEXT NOT NULL, division TEXT NOT NULL, project TEXT NOT NULL,
  actor TEXT NOT NULL, actor_type TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL,
  status TEXT, refs TEXT NOT NULL, data TEXT NOT NULL,
  prev_hash TEXT NOT NULL, hash TEXT NOT NULL UNIQUE
);
CREATE INDEX IF NOT EXISTS entries_kind ON entries(kind);
CREATE INDEX IF NOT EXISTS entries_actor ON entries(actor);
CREATE TRIGGER IF NOT EXISTS entries_no_update BEFORE UPDATE ON entries
  BEGIN SELECT RAISE(ABORT, 'ledger is append-only: add a correction entry instead'); END;
CREATE TRIGGER IF NOT EXISTS entries_no_delete BEFORE DELETE ON entries
  BEGIN SELECT RAISE(ABORT, 'ledger is append-only: nothing can be deleted'); END;
"""


class LedgerError(Exception):
    pass


@dataclass
class Entry:
    id: int
    ts: str
    kind: str
    division: str
    project: str
    actor: str
    actor_type: str
    title: str
    body: str
    status: str | None
    refs: list
    data: dict
    prev_hash: str
    hash: str


def _digest(prev: str, fields: dict) -> str:
    payload = json.dumps([prev] + [fields[k] for k in FIELDS], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()


class Ledger:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")  # survive power loss at the cost of speed
        self.db.executescript(SCHEMA)
        self.db.commit()

    def close(self):
        self.db.close()

    # ---- writing -------------------------------------------------------------------------------
    def add(self, kind: str, title: str, *, body: str = "", division: str = "platform", project: str = "platform",
            actor: str = "claude", actor_type: str = "ai", status: str | None = None,
            refs: list[int] | None = None, data: dict | None = None, ts: str | None = None) -> Entry:
        if kind not in KINDS:
            raise LedgerError(f"unknown kind {kind!r}; one of {KINDS}")
        if division not in DIVISIONS:
            raise LedgerError(f"unknown division {division!r}; one of {DIVISIONS}")
        if actor_type not in ACTOR_TYPES:
            raise LedgerError(f"unknown actor type {actor_type!r}")
        if status is not None and status not in STATUSES:
            raise LedgerError(f"unknown status {status!r}; one of {STATUSES}")
        refs = [int(r) for r in (refs or [])]
        if kind in ("summary", "status_change", "correction") and not refs:
            raise LedgerError(f"a {kind} must point to the entries it is about (refs)")
        for r in refs:
            if not self.db.execute("SELECT 1 FROM entries WHERE id=?", (r,)).fetchone():
                raise LedgerError(f"ref {r} does not exist")
        fields = {"ts": ts or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "kind": kind, "division": division,
                  "project": project, "actor": actor, "actor_type": actor_type, "title": title, "body": body,
                  "status": status, "refs": json.dumps(refs), "data": json.dumps(data or {}, ensure_ascii=False, sort_keys=True)}
        with self.db:  # one transaction: read the chain head and append atomically
            row = self.db.execute("SELECT hash FROM entries ORDER BY id DESC LIMIT 1").fetchone()
            prev = row[0] if row else GENESIS
            h = _digest(prev, fields)
            cur = self.db.execute(
                f"INSERT INTO entries ({','.join(FIELDS)}, prev_hash, hash) VALUES ({','.join('?' * len(FIELDS))}, ?, ?)",
                [fields[k] for k in FIELDS] + [prev, h])
        return self.get(cur.lastrowid)

    def set_status(self, entry_id: int, status: str, evidence: str, actor: str = "claude",
                   actor_type: str = "ai") -> Entry:
        """Record a new status for an entry. `verified` needs an actor other than the entry's author."""
        e = self.get(entry_id)
        if status == "verified" and actor == e.actor:
            raise LedgerError("independent verification must come from someone other than the author")
        if not evidence.strip():
            raise LedgerError("a status change needs evidence")
        return self.add("status_change", f"{e.title} -> {status}", body=evidence, division=e.division,
                        project=e.project, actor=actor, actor_type=actor_type, status=status, refs=[entry_id])

    def summarize(self, refs: list[int], title: str, body: str, **kw) -> Entry:
        """Summaries are added alongside their sources, never instead of them."""
        return self.add("summary", title, body=body, refs=refs, **kw)

    def contribution(self, actor: str, question_id: int, *, used: bool, endorsed_by: list[str] = (),
                     seat: str = "seat", detail: str = "", project: str = "platform", division: str = "think_tank") -> Entry:
        """One model's input to one question, and whether it was useful."""
        if seat not in SEATS:
            raise LedgerError(f"seat must be one of {SEATS}")
        endorsed = sorted(set(endorsed_by) - {actor})
        # Observer input counts only once another model backed it or the result used it.
        counted = used or bool(endorsed) if seat == "observer" else True
        score = (1.0 if used else 0.0) + 0.5 * len(endorsed) if counted else 0.0
        return self.add("contribution", f"{actor} on #{question_id}", body=detail, division=division, project=project,
                        actor=actor, actor_type="ai", refs=[question_id],
                        data={"used": used, "endorsed_by": endorsed, "seat": seat, "counted": counted, "score": score})

    def grant_seat(self, module: str, seat: str, reason: str, actor: str = "system") -> Entry:
        if seat not in SEATS:
            raise LedgerError(f"seat must be one of {SEATS}")
        return self.add("permission", f"{module}: {seat}", body=reason, division="training", actor=actor,
                        actor_type="system" if actor == "system" else "human", data={"module": module, "seat": seat})

    # ---- reading -------------------------------------------------------------------------------
    def _row(self, r) -> Entry:
        return Entry(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], json.loads(r[10]), json.loads(r[11]), r[12], r[13])

    def get(self, entry_id: int) -> Entry:
        r = self.db.execute("SELECT * FROM entries WHERE id=?", (entry_id,)).fetchone()
        if not r:
            raise LedgerError(f"no entry {entry_id}")
        return self._row(r)

    def entries(self, kind: str | None = None, limit: int | None = None, **where) -> list[Entry]:
        q, args = "SELECT * FROM entries WHERE 1=1", []
        if kind:
            q, args = q + " AND kind=?", args + [kind]
        for k, v in where.items():
            if k not in FIELDS:
                raise LedgerError(f"cannot filter on {k}")
            q, args = q + f" AND {k}=?", args + [v]
        q += " ORDER BY id DESC" + (f" LIMIT {int(limit)}" if limit else "")
        return [self._row(r) for r in self.db.execute(q, args)]

    def since(self, entry_id: int, limit: int | None = None) -> list[Entry]:
        """Entries after `entry_id`, oldest first (for indexes that follow the ledger: hive/archive.py)."""
        q = "SELECT * FROM entries WHERE id > ? ORDER BY id" + (f" LIMIT {int(limit)}" if limit else "")
        return [self._row(r) for r in self.db.execute(q, (int(entry_id),))]

    def history(self, entry_id: int) -> list[Entry]:
        """The entry and everything that points to it (status changes, corrections, summaries), oldest first."""
        rows = [self.get(entry_id)] + [e for e in reversed(self.entries()) if entry_id in e.refs]
        return rows

    def status_of(self, entry_id: int) -> str | None:
        status = self.get(entry_id).status
        for e in self.history(entry_id)[1:]:
            if e.kind == "status_change":
                status = e.status
        return status

    def count(self) -> int:
        return self.db.execute("SELECT COUNT(*) FROM entries").fetchone()[0]

    def head(self) -> str:
        r = self.db.execute("SELECT hash FROM entries ORDER BY id DESC LIMIT 1").fetchone()
        return r[0] if r else GENESIS

    def verify(self) -> dict:
        """Recompute the whole hash chain. Detects edited, missing or reordered entries."""
        prev, n = GENESIS, 0
        for r in self.db.execute(f"SELECT id, {','.join(FIELDS)}, prev_hash, hash FROM entries ORDER BY id"):
            fields = dict(zip(FIELDS, r[1:1 + len(FIELDS)]))
            if r[-2] != prev or _digest(prev, fields) != r[-1]:
                return {"ok": False, "entries": n, "first_bad_id": r[0]}
            prev, n = r[-1], n + 1
        integrity = self.db.execute("PRAGMA integrity_check").fetchone()[0]
        return {"ok": integrity == "ok", "entries": n, "head": prev, "sqlite_integrity": integrity}

    def leaderboard(self, project: str | None = None) -> list[dict]:
        """Models ranked by useful contributions: used in a final result (1 point), each endorsement by
        another model (0.5). Observer input that nobody used or backed scores 0."""
        board: dict[str, dict] = {}
        for e in self.entries("contribution", **({"project": project} if project else {})):
            b = board.setdefault(e.actor, {"model": e.actor, "score": 0.0, "contributions": 0, "used": 0, "endorsed": 0})
            b["contributions"] += 1
            b["score"] += e.data.get("score", 0.0)
            b["used"] += 1 if e.data.get("used") else 0
            b["endorsed"] += len(e.data.get("endorsed_by", []))
        ranked = sorted(board.values(), key=lambda b: (-b["score"], -b["used"], b["model"]))
        for i, b in enumerate(ranked, 1):
            b["rank"] = i
            b["usefulness"] = round(b["score"] / b["contributions"], 3) if b["contributions"] else 0.0
        return ranked

    def seats(self) -> dict[str, str]:
        """Current seat of every module that has been granted one (latest grant wins)."""
        out = {}
        for e in reversed(self.entries("permission")):
            out[e.data["module"]] = e.data["seat"]
        return out


def fork_point(a: "Ledger", b: "Ledger") -> int:
    """How many entries the two ledgers share from the start (same ids and hashes)."""
    n = 0
    for (i, ha), (j, hb) in zip(a.db.execute("SELECT id, hash FROM entries ORDER BY id"),
                                b.db.execute("SELECT id, hash FROM entries ORDER BY id")):
        if i != j or ha != hb:
            break
        n = i
    return n


def graft(target: "Ledger", source: "Ledger", *, note: str = "") -> list[int]:
    """Two writers extended the same ledger separately (a fork). Copy the source's entries after the shared part
    onto the end of the target, each re-sealed into the target's chain with its original time, content and hash
    recorded, and references to other copied entries renumbered. Nothing is lost and the chain stays valid.
    Returns the new ids (empty when the source adds nothing the target lacks)."""
    common = fork_point(target, source)
    have = set()
    for h, d in target.db.execute("SELECT hash, data FROM entries WHERE id > ?", (common,)):
        have.add(h)
        g = (json.loads(d or "{}").get("grafted") or {}).get("from_hash")
        if g:
            have.add(g)   # copied over by an earlier graft
    remap, new = {}, []
    for row in source.db.execute(f"SELECT id, {','.join(FIELDS)}, hash FROM entries WHERE id > ? ORDER BY id", (common,)):
        old_id, f, old_hash = row[0], dict(zip(FIELDS, row[1:-1])), row[-1]
        if old_hash in have:
            continue
        refs = [remap.get(r, r) for r in json.loads(f["refs"] or "[]") if r <= common or r in remap]
        data = json.loads(f["data"] or "{}")
        data["grafted"] = {"from_id": old_id, "from_hash": old_hash, "fork_after": common, "note": note}
        kind = f["kind"]
        if kind in ("summary", "status_change", "correction") and not refs:
            kind = "note"   # its target entry did not come across; keep it as a plain note
        e = target.add(kind, f["title"], body=f["body"], division=f["division"], project=f["project"], actor=f["actor"],
                       actor_type=f["actor_type"], status=f["status"], refs=refs, data=data, ts=f["ts"])
        remap[old_id] = e.id
        new.append(e.id)
    return new


def default_ledger(root: str | Path | None = None) -> Ledger:
    root = Path(root) if root else Path(__file__).resolve().parent.parent / ".memory"
    return Ledger(root / "ledger.sqlite")


# ---- seeding from existing history -------------------------------------------------------------
def seed_decisions(ledger: Ledger, decisions_md: Path) -> int:
    """Import the decision table from docs/decisions.md once (skips numbers already imported)."""
    have = {e.data.get("decision_no") for e in ledger.entries("decision")}
    n = 0
    for line in decisions_md.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 5 or not cells[0].isdigit() or int(cells[0]) in have:
            continue
        no, date, decision, reason, state = cells
        ledger.add("decision", decision, body=f"Reason: {reason}\nStatus in decisions.md: {state}", division="platform",
                   actor="docs/decisions.md", actor_type="system", ts=f"{date}T00:00:00Z",
                   data={"decision_no": int(no), "source": "docs/decisions.md", "state": state})
        n += 1
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m memory.ledger")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("kind"); a.add_argument("title"); a.add_argument("--body", default="")
    a.add_argument("--division", default="platform"); a.add_argument("--status"); a.add_argument("--actor", default="claude")
    a.add_argument("--refs", default="")
    ls = sub.add_parser("list"); ls.add_argument("--kind"); ls.add_argument("--limit", type=int, default=20)
    for c in ("verify", "leaderboard", "seats", "seed"):
        sub.add_parser(c)
    args = ap.parse_args(argv)
    led = default_ledger()
    if args.cmd == "add":
        refs = [int(x) for x in args.refs.split(",") if x.strip()]
        e = led.add(args.kind, args.title, body=args.body, division=args.division, status=args.status,
                    actor=args.actor, actor_type="human" if args.actor == "creator" else "ai", refs=refs)
        print(f"#{e.id} {e.kind}: {e.title}")
    elif args.cmd == "list":
        for e in led.entries(args.kind, limit=args.limit):
            print(f"#{e.id} {e.ts} {e.kind:<13} {e.division:<12} {led.status_of(e.id) or '-':<11} {e.title[:80]}")
    elif args.cmd == "verify":
        print(json.dumps(led.verify(), indent=1))
    elif args.cmd == "leaderboard":
        for b in led.leaderboard():
            print(f"{b['rank']:>2}. {b['model']:<40} score {b['score']:<6} used {b['used']}/{b['contributions']} endorsed {b['endorsed']}")
    elif args.cmd == "seats":
        print(json.dumps(led.seats(), indent=1))
    elif args.cmd == "seed":
        root = Path(__file__).resolve().parent.parent
        print("decisions imported:", seed_decisions(led, root / "docs" / "decisions.md"))
    led.close()


if __name__ == "__main__":
    main()
