"""The Betterment store: entities, sources, observations, relationships, unknowns, history.

Design: team/round-02-foundation-design/comparison.md.

- Entity IDs are permanent and namespaced (``bt:particle/electron``); never reused or renamed.
- A fact is an *observation*: one value for one property from one source. An AI's answer is
  never an observation. Status is computed from observations (see status.py), never stored.
- Every source names its *independence root*. Copies of one root count once.
- History is append-only: the database refuses to update or delete history rows.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import sqlite3
from pathlib import Path

KINDS = ("type", "individual", "representation")

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS entities (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('type','individual','representation')),
    category TEXT NOT NULL,          -- open-ended; may change as understanding improves
    name TEXT NOT NULL,
    symbol TEXT,
    layer INTEGER NOT NULL,
    description TEXT,
    created_at TEXT NOT NULL,
    created_by TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,              -- compilation | review | experiment | database | ai
    root TEXT NOT NULL,              -- independence root: copies of one root count once
    citation TEXT,
    url TEXT,
    doi TEXT,
    license TEXT,
    notes TEXT
);
CREATE TABLE IF NOT EXISTS observations (
    id INTEGER PRIMARY KEY,
    entity_id TEXT NOT NULL REFERENCES entities(id),
    property TEXT NOT NULL,
    value_text TEXT NOT NULL,        -- the value exactly as the source gives it (after unit conversion)
    unit TEXT,                       -- canonical unit of the property
    unc_minus REAL,                  -- one-sigma uncertainties in the canonical unit; NULL = not given
    unc_plus REAL,
    value_kind TEXT NOT NULL DEFAULT 'value' CHECK (value_kind IN ('value','upper_limit','lower_limit')),
    conditions TEXT NOT NULL DEFAULT '',   -- e.g. renormalisation scheme; values compare only within equal conditions
    source_id TEXT NOT NULL REFERENCES sources(id),
    roots TEXT,                      -- JSON list of independence roots this value derives from; NULL = the source's root
    locator TEXT,                    -- where in the source
    counts_toward_status INTEGER NOT NULL DEFAULT 1,  -- 0 for superseded editions, kept for the record
    compiler_excluded INTEGER NOT NULL DEFAULT 0,     -- 1 if the compiling source left it out of its average
    retrieved_at TEXT NOT NULL,
    added_by TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS relations (
    id INTEGER PRIMARY KEY,
    subject TEXT NOT NULL REFERENCES entities(id),
    predicate TEXT NOT NULL,
    object TEXT NOT NULL REFERENCES entities(id),
    quantity REAL,                   -- e.g. made_of count
    conditions TEXT NOT NULL DEFAULT '',
    source_id TEXT NOT NULL REFERENCES sources(id),
    locator TEXT,
    added_by TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS unknowns (
    id INTEGER PRIMARY KEY,
    entity_id TEXT NOT NULL REFERENCES entities(id),
    question TEXT NOT NULL,
    would_resolve TEXT,              -- what evidence would close it
    hypotheses TEXT NOT NULL DEFAULT '[]',  -- JSON list of proposals; never facts
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','resolved')),
    source_id TEXT REFERENCES sources(id),  -- where the gap is documented, if anywhere
    created_at TEXT NOT NULL,
    added_by TEXT NOT NULL
);
-- Literature watch (betterment/watch.py): papers that name an entity, and what the entity noted from
-- them. Leads are research tasks, never observations: they count toward no status (addendum 1.2 §2).
CREATE TABLE IF NOT EXISTS mentions (
    entity_id TEXT NOT NULL REFERENCES entities(id),
    source TEXT NOT NULL,            -- e.g. inspire
    record_id TEXT NOT NULL,
    title TEXT NOT NULL,
    date TEXT,
    doi TEXT,
    arxiv TEXT,
    collaborations TEXT NOT NULL DEFAULT '[]',
    priority INTEGER NOT NULL DEFAULT 0,  -- title names a property (mass, lifetime, decay ...)
    read_by TEXT,                    -- shared model that read it as this entity, if read
    relevance TEXT,
    first_seen TEXT,
    PRIMARY KEY (entity_id, source, record_id)
);
CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY,
    entity_id TEXT NOT NULL REFERENCES entities(id),
    source TEXT NOT NULL,
    record_id TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('claim','relation')),
    detail TEXT NOT NULL,            -- JSON: property/value/uncertainty/unit/kind/quote or relation/other/quote
    verbatim INTEGER NOT NULL,       -- 1 if the quote was found word for word in the abstract
    differs INTEGER NOT NULL DEFAULT 0,
    reader TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'to verify'
);
CREATE TABLE IF NOT EXISTS history (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    time TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    entity_id TEXT,
    detail TEXT NOT NULL,
    checksum TEXT NOT NULL           -- sha256 over previous checksum + this row: tampering breaks the chain
);
CREATE TRIGGER IF NOT EXISTS history_no_update BEFORE UPDATE ON history
BEGIN SELECT RAISE(ABORT, 'history is append-only'); END;
CREATE TRIGGER IF NOT EXISTS history_no_delete BEFORE DELETE ON history
BEGIN SELECT RAISE(ABORT, 'history is append-only'); END;
CREATE INDEX IF NOT EXISTS obs_entity ON observations(entity_id, property);
CREATE INDEX IF NOT EXISTS rel_subject ON relations(subject, predicate);
CREATE INDEX IF NOT EXISTS rel_object ON relations(object, predicate);
"""


def now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Store:
    def __init__(self, path: str | Path = ":memory:"):
        self.db = sqlite3.connect(str(path))
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    # ---- history -------------------------------------------------------
    def log(self, actor: str, action: str, entity_id: str | None, detail: dict) -> None:
        prev = self.db.execute("SELECT checksum FROM history ORDER BY seq DESC LIMIT 1").fetchone()
        t = now()
        body = json.dumps(detail, sort_keys=True)
        h = hashlib.sha256(f"{prev[0] if prev else ''}|{t}|{actor}|{action}|{entity_id}|{body}".encode()).hexdigest()
        self.db.execute("INSERT INTO history(time,actor,action,entity_id,detail,checksum) VALUES (?,?,?,?,?,?)",
                        (t, actor, action, entity_id, body, h))

    def verify_history(self) -> bool:
        prev = ""
        for r in self.db.execute("SELECT * FROM history ORDER BY seq"):
            h = hashlib.sha256(f"{prev}|{r['time']}|{r['actor']}|{r['action']}|{r['entity_id']}|{r['detail']}".encode()).hexdigest()
            if h != r["checksum"]:
                return False
            prev = h
        return True

    def history(self, entity_id: str | None = None) -> list[sqlite3.Row]:
        if entity_id is None:
            return list(self.db.execute("SELECT * FROM history ORDER BY seq"))
        return list(self.db.execute("SELECT * FROM history WHERE entity_id=? ORDER BY seq", (entity_id,)))

    # ---- writes --------------------------------------------------------
    def add_entity(self, id: str, kind: str, category: str, name: str, layer: int, actor: str,
                   symbol: str | None = None, description: str | None = None) -> None:
        if kind not in KINDS:
            raise ValueError(f"kind must be one of {KINDS}")
        if not id.startswith("bt:"):
            raise ValueError("entity ids are namespaced: bt:<category>/<name>")
        existing = self.entity(id)
        if existing:
            if (existing["kind"], existing["layer"]) != (kind, layer):
                raise ValueError(f"{id} already exists with a different kind or layer")
            return
        self.db.execute("INSERT INTO entities VALUES (?,?,?,?,?,?,?,?,?)",
                        (id, kind, category, name, symbol, layer, description, now(), actor))
        self.log(actor, "create_entity", id, {"kind": kind, "category": category, "name": name, "layer": layer})

    def add_source(self, id: str, name: str, kind: str, root: str, citation: str | None = None,
                   url: str | None = None, doi: str | None = None, license: str | None = None,
                   notes: str | None = None) -> None:
        if kind == "ai" and root != "ai":
            raise ValueError("an AI is never an independent root")
        if self.db.execute("SELECT 1 FROM sources WHERE id=?", (id,)).fetchone():
            return
        self.db.execute("INSERT INTO sources VALUES (?,?,?,?,?,?,?,?,?)",
                        (id, name, kind, root, citation, url, doi, license, notes))
        self.log("store", "add_source", None, {"id": id, "root": root, "kind": kind})

    def observe(self, entity_id: str, prop: str, value_text: str, source_id: str, actor: str, *,
                unit: str | None = None, unc_minus: float | None = None, unc_plus: float | None = None,
                value_kind: str = "value", conditions: str = "", locator: str | None = None,
                counts: bool = True, retrieved_at: str | None = None, roots: list[str] | None = None,
                compiler_excluded: bool = False) -> None:
        src = self.db.execute("SELECT kind FROM sources WHERE id=?", (source_id,)).fetchone()
        if src is None:
            raise ValueError(f"unknown source {source_id}")
        if src["kind"] == "ai":
            raise ValueError("an AI's answer is never an observation (directive D3)")
        if self.entity(entity_id) is None:
            raise ValueError(f"unknown entity {entity_id}")
        self.db.execute(
            "INSERT INTO observations(entity_id,property,value_text,unit,unc_minus,unc_plus,value_kind,conditions,"
            "source_id,roots,locator,counts_toward_status,compiler_excluded,retrieved_at,added_by)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (entity_id, prop, value_text, unit, unc_minus, unc_plus, value_kind, conditions, source_id,
             json.dumps(sorted(set(roots))) if roots else None, locator, 1 if counts else 0, 1 if compiler_excluded else 0,
             retrieved_at or now(), actor))
        self.log(actor, "observe", entity_id, {"property": prop, "value": value_text, "unit": unit,
                                               "unc": [unc_minus, unc_plus], "kind": value_kind,
                                               "conditions": conditions, "source": source_id, "counts": counts,
                                               "roots": roots})

    def relate(self, subject: str, predicate: str, obj: str, source_id: str, actor: str, *,
               quantity: float | None = None, conditions: str = "", locator: str | None = None) -> None:
        for e in (subject, obj):
            if self.entity(e) is None:
                raise ValueError(f"unknown entity {e}")
        if predicate == "made_of" and (subject == obj or obj in self.constituents_closure(subject, reverse=True)):
            raise ValueError(f"made_of cycle: {subject} -> {obj}")
        self.db.execute("INSERT INTO relations(subject,predicate,object,quantity,conditions,source_id,locator,added_by,created_at)"
                        " VALUES (?,?,?,?,?,?,?,?,?)",
                        (subject, predicate, obj, quantity, conditions, source_id, locator, actor, now()))
        self.log(actor, "relate", subject, {"predicate": predicate, "object": obj, "quantity": quantity,
                                            "source": source_id})

    def add_unknown(self, entity_id: str, question: str, actor: str, *, would_resolve: str | None = None,
                    source_id: str | None = None) -> None:
        if self.db.execute("SELECT 1 FROM unknowns WHERE entity_id=? AND question=?", (entity_id, question)).fetchone():
            return
        self.db.execute("INSERT INTO unknowns(entity_id,question,would_resolve,source_id,created_at,added_by)"
                        " VALUES (?,?,?,?,?,?)", (entity_id, question, would_resolve, source_id, now(), actor))
        self.log(actor, "add_unknown", entity_id, {"question": question, "would_resolve": would_resolve})

    def add_hypothesis(self, unknown_id: int, text: str, proposer: str) -> None:
        """Attach a proposal to an unknown. It stays a hypothesis; it never becomes an observation."""
        row = self.db.execute("SELECT entity_id, hypotheses FROM unknowns WHERE id=?", (unknown_id,)).fetchone()
        hs = json.loads(row["hypotheses"]) + [{"text": text, "proposer": proposer, "time": now()}]
        self.db.execute("UPDATE unknowns SET hypotheses=? WHERE id=?", (json.dumps(hs), unknown_id))
        self.log(proposer, "add_hypothesis", row["entity_id"], {"unknown": unknown_id, "text": text})

    def add_mention(self, entity_id: str, source: str, record_id: str, paper: dict, reading: dict | None) -> None:
        self.db.execute("INSERT OR IGNORE INTO mentions VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (entity_id, source, record_id, paper["title"], paper.get("date"), paper.get("doi"),
                         paper.get("arxiv"), json.dumps(paper.get("collaborations", [])), int(paper.get("priority", 0)),
                         (reading or {}).get("reader"), (reading or {}).get("relevance"), paper.get("first_seen")))

    def add_lead(self, entity_id: str, source: str, record_id: str, kind: str, detail: dict, reader: str) -> None:
        """A note an entity made while reading a paper. It is a lead to verify, never an observation."""
        self.db.execute("INSERT INTO leads(entity_id,source,record_id,kind,detail,verbatim,differs,reader)"
                        " VALUES (?,?,?,?,?,?,?,?)",
                        (entity_id, source, record_id, kind, json.dumps(detail, ensure_ascii=False),
                         int(bool(detail.get("verbatim"))), int(bool(detail.get("differs"))), reader))

    def mentions(self, entity_id: str) -> list[sqlite3.Row]:
        return list(self.db.execute("SELECT * FROM mentions WHERE entity_id=? ORDER BY date DESC", (entity_id,)))

    def leads(self, entity_id: str) -> list[sqlite3.Row]:
        return list(self.db.execute(
            "SELECT l.*, m.title, m.date, m.arxiv, m.doi FROM leads l JOIN mentions m ON m.entity_id=l.entity_id"
            " AND m.source=l.source AND m.record_id=l.record_id WHERE l.entity_id=? ORDER BY l.differs DESC,"
            " l.verbatim DESC, m.date DESC", (entity_id,)))

    def commit(self) -> None:
        self.db.commit()

    # ---- reads ---------------------------------------------------------
    def entity(self, id: str):
        return self.db.execute("SELECT * FROM entities WHERE id=?", (id,)).fetchone()

    def entities(self, layer: int | None = None) -> list[sqlite3.Row]:
        if layer is None:
            return list(self.db.execute("SELECT * FROM entities ORDER BY layer, id"))
        return list(self.db.execute("SELECT * FROM entities WHERE layer=? ORDER BY id", (layer,)))

    def observations(self, entity_id: str, prop: str | None = None) -> list[sqlite3.Row]:
        q = ("SELECT o.*, s.root, s.kind AS source_kind, s.name AS source_name FROM observations o "
             "JOIN sources s ON s.id=o.source_id WHERE o.entity_id=?")
        args: list = [entity_id]
        if prop:
            q += " AND o.property=?"
            args.append(prop)
        return list(self.db.execute(q + " ORDER BY o.property, o.id", args))

    def properties(self, entity_id: str) -> list[str]:
        return [r[0] for r in self.db.execute(
            "SELECT DISTINCT property FROM observations WHERE entity_id=? ORDER BY property", (entity_id,))]

    def relations(self, subject: str | None = None, predicate: str | None = None,
                  obj: str | None = None) -> list[sqlite3.Row]:
        q, args = "SELECT r.*, s.root FROM relations r JOIN sources s ON s.id=r.source_id WHERE 1=1", []
        for col, v in (("subject", subject), ("predicate", predicate), ("object", obj)):
            if v is not None:
                q += f" AND r.{col}=?"
                args.append(v)
        return list(self.db.execute(q + " ORDER BY r.id", args))

    def constituents_closure(self, entity_id: str, reverse: bool = False) -> set[str]:
        """Everything an entity is made of, recursively (or, reversed, everything made of it)."""
        a, b = ("object", "subject") if reverse else ("subject", "object")
        seen, todo = set(), [entity_id]
        while todo:
            cur = todo.pop()
            for r in self.db.execute(f"SELECT {b} FROM relations WHERE predicate='made_of' AND {a}=?", (cur,)):
                if r[0] not in seen:
                    seen.add(r[0])
                    todo.append(r[0])
        return seen

    def unknowns(self, entity_id: str | None = None) -> list[sqlite3.Row]:
        if entity_id is None:
            return list(self.db.execute("SELECT * FROM unknowns ORDER BY entity_id, id"))
        return list(self.db.execute("SELECT * FROM unknowns WHERE entity_id=? ORDER BY id", (entity_id,)))
