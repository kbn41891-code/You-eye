"""Persistent shared AI memory (spec 02 §§5-6, Phase 4).

- Originals: every remembered document is stored whole, versioned and hashed in the storage
  subsystem's ObjectStore. Indexes and summaries never replace the original (§6).
- Structured records: SQLite (documents, chunks, links, access log).
- Keyword search: SQLite FTS5 (BM25).
- Semantic search: vectors from a local embedding model, cosine similarity.
- Unified retrieval: both rankings fused (reciprocal rank fusion), every hit carrying its
  source, version, agent, time and provenance.
- Relationships: a link graph (derived_from, summarizes, supersedes, contradicts, related).
  Contradictions are preserved and surfaced with every hit they touch, never resolved silently.
- Domains: "development" and "game" memories are separate; a handle can only see its domain
  (docs/architecture/swarm-separation.md).
- Index rebuild: indexes can be dropped and rebuilt entirely from the stored originals.
"""
from __future__ import annotations

import html
import json
import os
import re
import sqlite3
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from storage import LocalBackend, ObjectStore

from .embed import Embedder

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, version INTEGER NOT NULL, hash TEXT NOT NULL,
    kind TEXT, project TEXT, domain TEXT NOT NULL, source TEXT, agent TEXT, created REAL,
    provenance TEXT, tags TEXT, current INTEGER NOT NULL DEFAULT 1, UNIQUE(name, version));
CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY, doc_id INTEGER NOT NULL REFERENCES documents(id), ord INTEGER, text TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(text, content='chunks', content_rowid='id');
CREATE TABLE IF NOT EXISTS vectors (chunk_id INTEGER PRIMARY KEY, model TEXT, vec BLOB);
CREATE TABLE IF NOT EXISTS links (
    id INTEGER PRIMARY KEY, src TEXT, dst TEXT, relation TEXT, note TEXT, agent TEXT, created REAL);
CREATE TABLE IF NOT EXISTS access_log (ts REAL, principal TEXT, action TEXT, detail TEXT);
CREATE INDEX IF NOT EXISTS chunks_doc ON chunks(doc_id);
CREATE INDEX IF NOT EXISTS docs_name ON documents(name);
"""
RELATIONS = {"derived_from", "summarizes", "supersedes", "contradicts", "related", "implements", "tests"}
DOMAINS = {"development", "game"}


class MemoryError_(Exception):
    pass


class AccessDenied(MemoryError_):
    pass


@dataclass
class Hit:
    name: str
    version: int
    chunk: int
    text: str
    score: float
    kind: str
    project: str
    source: str
    agent: str
    created: float
    provenance: dict
    current: bool
    matched_by: list = field(default_factory=list)
    conflicts: list = field(default_factory=list)


def extract_text(name: str, data: bytes) -> str:
    """Plain text from common formats. Unknown binary formats yield ''."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return ""
    if name.lower().endswith((".html", ".htm")):
        text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", text)
        text = html.unescape(re.sub(r"(?s)<[^>]+>", " ", text))
        text = re.sub(r"[ \t]+", " ", text)
    return text


def chunk_text(text: str, size: int = 1200, overlap: int = 150) -> list[str]:
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks, cur = [], ""
    for p in paras:
        while len(p) > size:  # split very long paragraphs with overlap
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.append(p[:size])
            p = p[size - overlap:]
        if len(cur) + len(p) + 2 > size and cur:
            chunks.append(cur)
            cur = ""
        cur = f"{cur}\n\n{p}" if cur else p
    if cur:
        chunks.append(cur)
    return chunks


def default_store(root: str | Path, remote: str | None = None) -> ObjectStore:
    """Originals on local disk, plus a second copy on Hugging Face when it is connected
    (`YOUEYE_REMOTE=hf`, or onboarding recorded it as verified). Falls back to local only, saying so."""
    root = Path(root)
    backends = [LocalBackend("memory-local", root / "originals")]
    remote = remote if remote is not None else os.environ.get("YOUEYE_REMOTE") or _onboarded_remote()
    if remote == "hf":
        try:
            from storage.hf_backend import HFDatasetBackend
            backends.append(HFDatasetBackend())
        except Exception as e:  # remote down or refused: keep working locally, never silently
            print(f"memory: Hugging Face replica unavailable ({type(e).__name__}: {str(e)[:120]}); local only")
    return ObjectStore(root / "originals.sqlite", backends, replicas=len(backends))


def _onboarded_remote() -> str | None:
    state = Path(__file__).resolve().parent.parent / "registry" / "verification" / "onboarding.json"
    try:
        hf = json.loads(state.read_text()).get("huggingface", {})
    except (OSError, ValueError):
        return None
    return "hf" if hf.get("verified") else None


class Memory:
    def __init__(self, root: str | Path, embedder: Embedder | None = None, store: ObjectStore | None = None):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.root / "memory.sqlite", check_same_thread=False)
        self.db.executescript(SCHEMA)
        self.store = store or ObjectStore(self.root / "originals.sqlite",
                                          [LocalBackend("memory-local", self.root / "originals")], replicas=1)
        # Callers that want replication pass store=default_store(root) (the CLI does).
        self.embedder = embedder
        self._lock = threading.RLock()
        self._matrix = None  # cached (ids, matrix) for semantic search

    # ------------------------------------------------------------------ writing
    def remember(self, name: str, content: str | bytes, *, kind: str = "note", project: str = "platform",
                 domain: str = "development", source: str = "", agent: str = "system",
                 provenance: dict | None = None, tags: list[str] | None = None) -> tuple[str, int]:
        """Store a document (new version if the content changed) and index it. Returns (name, version)."""
        if domain not in DOMAINS:
            raise MemoryError_(f"unknown domain {domain!r}")
        data = content.encode() if isinstance(content, str) else content
        with self._lock:
            rec = self.store.put(f"{domain}/{name}", data, project=project, source=source or f"agent:{agent}",
                                 provenance=provenance or {}, principal=agent)
            row = self.db.execute("SELECT id FROM documents WHERE name=? AND version=?", (name, rec.version)).fetchone()
            if row:  # identical content already remembered
                return name, rec.version
            self.db.execute("UPDATE documents SET current=0 WHERE name=?", (name,))
            cur = self.db.execute(
                "INSERT INTO documents (name, version, hash, kind, project, domain, source, agent, created, provenance, tags)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (name, rec.version, rec.hash, kind, project, domain, source, agent, time.time(),
                 json.dumps(provenance or {}), json.dumps(tags or [])))
            self._index(cur.lastrowid, name, data)
            self._log(agent, "remember", f"{name} v{rec.version}")
            self.db.commit()
            return name, rec.version

    def _index(self, doc_id: int, name: str, data: bytes) -> None:
        chunks = chunk_text(extract_text(name, data))
        ids = []
        for i, c in enumerate(chunks):
            cid = self.db.execute("INSERT INTO chunks (doc_id, ord, text) VALUES (?,?,?)", (doc_id, i, c)).lastrowid
            self.db.execute("INSERT INTO chunks_fts (rowid, text) VALUES (?,?)", (cid, c))
            ids.append(cid)
        if self.embedder and chunks:
            vecs = self.embedder.embed(chunks)
            self.db.executemany("INSERT INTO vectors VALUES (?,?,?)",
                                [(cid, self.embedder.name, v.astype(np.float32).tobytes()) for cid, v in zip(ids, vecs)])
        self._matrix = None

    def link(self, src: str, dst: str, relation: str, note: str = "", agent: str = "system") -> None:
        if relation not in RELATIONS:
            raise MemoryError_(f"unknown relation {relation!r}; use one of {sorted(RELATIONS)}")
        with self._lock:
            self.db.execute("INSERT INTO links (src, dst, relation, note, agent, created) VALUES (?,?,?,?,?,?)",
                            (src, dst, relation, note, agent, time.time()))
            self._log(agent, "link", f"{src} -{relation}-> {dst}")
            self.db.commit()

    # ------------------------------------------------------------------ reading
    def get(self, name: str, version: int | None = None, domain: str = "development") -> str:
        with self._lock:
            return self.store.get(f"{domain}/{name}", version).decode("utf-8", "replace")

    def versions(self, name: str) -> list[dict]:
        rows = self.db.execute("SELECT version, hash, agent, created, current FROM documents WHERE name=? ORDER BY version",
                               (name,)).fetchall()
        return [dict(zip(("version", "hash", "agent", "created", "current"), r)) for r in rows]

    def links(self, name: str) -> list[dict]:
        rows = self.db.execute("SELECT src, dst, relation, note, agent FROM links WHERE src=? OR dst=?", (name, name))
        return [dict(zip(("src", "dst", "relation", "note", "agent"), r)) for r in rows]

    def _keyword(self, query: str, where: str, args: list, limit: int) -> list[int]:
        words = re.findall(r"\w+", query.lower())
        if not words:
            return []
        fts = " OR ".join(f'"{w}"' for w in words)
        sql = (f"SELECT c.id FROM chunks_fts f JOIN chunks c ON c.id=f.rowid JOIN documents d ON d.id=c.doc_id "
               f"WHERE chunks_fts MATCH ? AND {where} ORDER BY bm25(chunks_fts) LIMIT ?")
        return [r[0] for r in self.db.execute(sql, [fts, *args, limit])]

    def _semantic(self, query: str, where: str, args: list, limit: int) -> list[int]:
        if not self.embedder:
            return []
        if self._matrix is None:
            rows = self.db.execute("SELECT chunk_id, vec FROM vectors WHERE model=?", (self.embedder.name,)).fetchall()
            if not rows:
                return []
            self._matrix = (np.array([r[0] for r in rows]), np.stack([np.frombuffer(r[1], np.float32) for r in rows]))
        ids, mat = self._matrix
        allowed = {r[0] for r in self.db.execute(
            f"SELECT c.id FROM chunks c JOIN documents d ON d.id=c.doc_id WHERE {where}", args)}
        q = self.embedder.embed([query], query=True)[0]
        scores = mat @ q
        order = np.argsort(-scores)
        return [int(ids[i]) for i in order if int(ids[i]) in allowed][:limit]

    def search(self, query: str, k: int = 8, *, domain: str = "development", project: str | None = None,
               kinds: list[str] | None = None, mode: str = "hybrid", include_history: bool = False,
               principal: str = "system") -> list[Hit]:
        where, args = ["d.domain=?"], [domain]
        if project:
            where.append("d.project=?")
            args.append(project)
        if kinds:
            where.append(f"d.kind IN ({','.join('?' * len(kinds))})")
            args += kinds
        if not include_history:
            where.append("d.current=1")
        w = " AND ".join(where)
        with self._lock:
            ranked = {}
            if mode in ("hybrid", "keyword"):
                ranked["keyword"] = self._keyword(query, w, args, k * 4)
            if mode in ("hybrid", "semantic"):
                ranked["semantic"] = self._semantic(query, w, args, k * 4)
            fused: dict[int, float] = {}
            how: dict[int, list] = {}
            for method, ids in ranked.items():
                for rank, cid in enumerate(ids):
                    fused[cid] = fused.get(cid, 0.0) + 1.0 / (60 + rank)
                    how.setdefault(cid, []).append(method)
            top = sorted(fused, key=fused.get, reverse=True)[:k]
            hits = [self._hit(cid, fused[cid], how[cid]) for cid in top]
            self._log(principal, "search", f"{mode}: {query[:200]} -> {len(hits)}")
            self.db.commit()
        return hits

    def _hit(self, cid: int, score: float, how: list) -> Hit:
        r = self.db.execute(
            "SELECT d.name, d.version, c.ord, c.text, d.kind, d.project, d.source, d.agent, d.created, d.provenance, d.current "
            "FROM chunks c JOIN documents d ON d.id=c.doc_id WHERE c.id=?", (cid,)).fetchone()
        conflicts = [l for l in self.links(r[0]) if l["relation"] == "contradicts"]
        return Hit(r[0], r[1], r[2], r[3], round(score, 5), r[4], r[5], r[6], r[7], r[8], json.loads(r[9]),
                   bool(r[10]), how, conflicts)

    # ------------------------------------------------------------------ maintenance
    def rebuild_index(self, principal: str = "system") -> dict:
        """Drop every index and rebuild from the stored originals (spec 02 §6)."""
        with self._lock:
            self.db.executescript("DELETE FROM vectors; DELETE FROM chunks; "
                                  "INSERT INTO chunks_fts(chunks_fts) VALUES('delete-all');")
            docs = self.db.execute("SELECT id, name, version, domain FROM documents").fetchall()
            for doc_id, name, version, domain in docs:
                self._index(doc_id, name, self.store.get(f"{domain}/{name}", version))
            self._log(principal, "rebuild_index", f"{len(docs)} document versions")
            self.db.commit()
            return self.stats()

    def stats(self) -> dict:
        q = lambda sql: self.db.execute(sql).fetchone()[0]  # noqa: E731
        out = {"documents": q("SELECT COUNT(DISTINCT name) FROM documents"),
                "document_versions": q("SELECT COUNT(*) FROM documents"),
                "chunks": q("SELECT COUNT(*) FROM chunks"), "vectors": q("SELECT COUNT(*) FROM vectors"),
                "links": q("SELECT COUNT(*) FROM links"),
                "semantic": self.embedder.name if self.embedder else "unavailable (keyword search only)",
                "index_built_with": dict(self.db.execute("SELECT model, COUNT(*) FROM vectors GROUP BY model").fetchall())}
        if self.embedder and out["index_built_with"] and self.embedder.name not in out["index_built_with"]:
            out["warning"] = f"semantic index was built with another model; run rebuild to use {self.embedder.name}"
        return out

    def _log(self, principal, action, detail):
        self.db.execute("INSERT INTO access_log VALUES (?,?,?,?)", (time.time(), principal, action, detail))

    def handle(self, principal: str, *, domain: str = "development", write: bool = False) -> "MemoryHandle":
        return MemoryHandle(self, principal, domain, write)


class MemoryHandle:
    """What an agent gets: one domain, read-only unless granted write."""

    def __init__(self, mem: Memory, principal: str, domain: str, write: bool):
        if domain not in DOMAINS:
            raise MemoryError_(f"unknown domain {domain!r}")
        self._m, self.principal, self.domain, self.can_write = mem, principal, domain, write

    def search(self, query, k=8, **kw):
        if kw.pop("domain", self.domain) != self.domain:
            raise AccessDenied(f"{self.principal} may only search the {self.domain} domain")
        return self._m.search(query, k, domain=self.domain, principal=self.principal, **kw)

    def get(self, name, version=None):
        return self._m.get(name, version, domain=self.domain)

    def remember(self, name, content, **kw):
        if not self.can_write:
            raise AccessDenied(f"{self.principal} has read-only memory access")
        if kw.pop("domain", self.domain) != self.domain:
            raise AccessDenied(f"{self.principal} may only write to the {self.domain} domain")
        return self._m.remember(name, content, domain=self.domain, agent=self.principal, **kw)
