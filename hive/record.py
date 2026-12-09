"""Project record (master concept §12): a permanent, append-only log of everything.

Events (requests, proposals, critiques, decisions, minority opinions, builds, QA results,
bugs, repairs, reviews) go into SQLite. Large artifacts (designs, game files, reports) go
into the storage subsystem's ObjectStore, so they get hashing, versioning and provenance.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path

from storage import LocalBackend, ObjectStore


class ProjectRecord:
    def __init__(self, root: Path, project: str):
        self.root = Path(root)
        self.project = project
        self.root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.db = sqlite3.connect(self.root / "record.sqlite", check_same_thread=False)
        self.db.execute("""CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, kind TEXT, agent TEXT, subject TEXT, data TEXT)""")
        self.db.commit()
        self.store = ObjectStore(self.root / "artifacts.sqlite",
                                 [LocalBackend("project-local", self.root / "artifacts")], replicas=1)

    def log(self, kind: str, agent: str = "controller", subject: str = "", **data) -> None:
        with self._lock:
            self.db.execute("INSERT INTO events (ts, kind, agent, subject, data) VALUES (?,?,?,?,?)",
                            (time.time(), kind, agent, subject, json.dumps(data, default=str)))
            self.db.commit()

    def save(self, name: str, content: str | bytes, agent: str, **provenance) -> str:
        data = content.encode() if isinstance(content, str) else content
        with self._lock:
            rec = self.store.put(name, data, project=self.project, source=f"agent:{agent}",
                                 provenance=provenance, principal=agent)
        self.log("artifact", agent, name, hash=rec.hash, version=rec.version)
        return rec.hash

    def load(self, name: str, version: int | None = None) -> str:
        with self._lock:
            return self.store.get(name, version).decode()

    def events(self, kind: str | None = None) -> list[dict]:
        sql, args = "SELECT ts, kind, agent, subject, data FROM events", []
        if kind:
            sql += " WHERE kind=?"
            args.append(kind)
        with self._lock:
            rows = self.db.execute(sql + " ORDER BY id", args).fetchall()
        return [{"ts": r[0], "kind": r[1], "agent": r[2], "subject": r[3], **json.loads(r[4])} for r in rows]
