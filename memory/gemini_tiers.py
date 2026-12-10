"""Gemini as AI-readable memory tiers (docs/storage/expansion-plan.md).

- Short-term (`GeminiShortTerm`): the Gemini Files API. Files a Gemini model reads directly;
  20 GB per project, 2 GB per file, deleted by Google after 48 hours. A working set, never storage:
  uploaded files cannot be downloaded back.
- Long-term (`GeminiLongTerm`): Gemini File Search stores. Indexed documents that persist until
  deleted; Gemini answers from them with grounded citations. One store per memory domain, so the
  development and game domains stay separate (docs/architecture/swarm-separation.md).

Neither tier is ever the only copy (spec 02 §4). `GeminiMemory` fills both from the shared
`Memory`, whose originals live in the ObjectStore (local disk, plus the GitHub replica when
configured); expired or lost Gemini copies are re-sent from those originals.

Local state (which file or document holds which name and version) is a cache: `reconcile()`
rebuilds it from what Gemini lists, so a new machine with the same key finds the same memory.
"""
from __future__ import annotations

import io
import sqlite3
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from hive.gemini_provider import DEFAULT_CHAIN, generate, with_retries
from hive.providers import ProviderError

DOMAINS = ("development", "game")
EXPIRY_MARGIN = 3600  # re-upload short-term files with less than an hour left

STATE = """
CREATE TABLE IF NOT EXISTS staged (name TEXT, domain TEXT, version INTEGER, sha TEXT, file_name TEXT,
    uri TEXT, mime TEXT, expires REAL, size INTEGER, PRIMARY KEY (name, domain));
CREATE TABLE IF NOT EXISTS stores (domain TEXT PRIMARY KEY, store_name TEXT);
CREATE TABLE IF NOT EXISTS docs (name TEXT, domain TEXT, version INTEGER, sha TEXT, doc_name TEXT,
    size INTEGER, PRIMARY KEY (name, domain));
"""


def wait_op(c, op, timeout: float = 600):
    """Wait for a long-running File Search import; raise if it fails."""
    t = time.time()
    while not op.done:
        if time.time() - t > timeout:
            raise ProviderError("gemini: indexing did not finish in time")
        time.sleep(2)
        op = c.operations.get(op)
    if getattr(op, "error", None):
        raise ProviderError(f"gemini: indexing failed: {op.error}")
    return op


@dataclass
class Answer:
    text: str
    sources: list = field(default_factory=list)  # [{"name", "version", "snippet"}]
    tier: str = ""
    model: str = ""


def _chain(model) -> list[str]:
    if model is None:
        return list(DEFAULT_CHAIN)
    return [model] if isinstance(model, str) else list(model)


class _State:
    def __init__(self, path: str | Path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(STATE)
        self.lock = threading.RLock()

    def q(self, sql, *args):
        with self.lock:
            cur = self.db.execute(sql, args)
            self.db.commit()
            return cur.fetchall()


def _check_domain(domain: str) -> None:
    if domain not in DOMAINS:
        raise ValueError(f"unknown domain {domain!r}")


class GeminiShortTerm:
    """Gemini Files API working set (48 h)."""

    def __init__(self, client, state_path: str | Path, prefix: str = "youeye"):
        self.c, self.s, self.prefix = client, _State(state_path), prefix

    def _display(self, domain, name, version):
        return f"{self.prefix}|{domain}|v{version}|{name}"[:512]

    def stage(self, name: str, data: bytes, *, domain: str, version: int, sha: str,
              mime: str = "text/plain") -> dict:
        """Make `name` readable by Gemini for the next 48 h. Unchanged, unexpired files are reused."""
        _check_domain(domain)
        row = self.s.q("SELECT sha, file_name, expires FROM staged WHERE name=? AND domain=?", name, domain)
        if row and row[0][0] == sha and row[0][2] > time.time() + EXPIRY_MARGIN:
            return self.entry(name, domain)
        from google.genai import types
        f = with_retries(lambda: self.c.files.upload(file=io.BytesIO(data), config=types.UploadFileConfig(
            mime_type=mime, display_name=self._display(domain, name, version))), what="gemini files")
        if row:
            self._delete_file(row[0][1])
        exp = f.expiration_time.timestamp() if f.expiration_time else time.time() + 47 * 3600
        self.s.q("INSERT OR REPLACE INTO staged VALUES (?,?,?,?,?,?,?,?,?)",
                 name, domain, version, sha, f.name, f.uri, mime, exp, len(data))
        return self.entry(name, domain)

    def _delete_file(self, file_name):
        try:
            self.c.files.delete(name=file_name)
        except Exception:
            pass  # already expired or deleted

    def entry(self, name, domain) -> dict | None:
        r = self.s.q("SELECT name, domain, version, sha, file_name, uri, mime, expires, size FROM staged"
                     " WHERE name=? AND domain=?", name, domain)
        return dict(zip(("name", "domain", "version", "sha", "file_name", "uri", "mime", "expires", "size"), r[0])) if r else None

    def is_live(self, name, domain) -> bool:
        e = self.entry(name, domain)
        return bool(e and e["expires"] > time.time() + 60)

    def forget(self, name, domain) -> None:
        e = self.entry(name, domain)
        if e:
            self._delete_file(e["file_name"])
            self.s.q("DELETE FROM staged WHERE name=? AND domain=?", name, domain)

    def sweep(self) -> int:
        """Drop expired entries from the local state."""
        n = len(self.s.q("SELECT 1 FROM staged WHERE expires <= ?", time.time()))
        self.s.q("DELETE FROM staged WHERE expires <= ?", time.time())
        return n

    def reconcile(self) -> int:
        """Rebuild local state from the Files API listing (new machine, lost cache)."""
        self.s.q("DELETE FROM staged")
        n = 0
        for f in self.c.files.list():
            parts = (f.display_name or "").split("|", 3)
            if len(parts) != 4 or parts[0] != self.prefix:
                continue
            exp = f.expiration_time.timestamp() if f.expiration_time else 0
            self.s.q("INSERT OR REPLACE INTO staged VALUES (?,?,?,?,?,?,?,?,?)", parts[3], parts[1],
                     int(parts[2][1:]), "", f.name, f.uri, f.mime_type, exp, f.size_bytes or 0)
            n += 1
        return n

    def ask(self, question: str, names: list[str], *, domain: str, model: str | list[str] | None = None) -> Answer:
        _check_domain(domain)
        from google.genai import types
        parts, sources = [], []
        for n in names:
            e = self.entry(n, domain)
            if not e or e["expires"] <= time.time() + 60:
                raise ProviderError(f"gemini files: {n} is not staged (or expired); stage it first")
            parts.append(types.Part.from_uri(file_uri=e["uri"], mime_type=e["mime"]))
            sources.append({"name": n, "version": e["version"], "snippet": ""})
        r, used = generate(self.c, [*parts, question], None, _chain(model), what="gemini files")
        return Answer(r.text or "", sources, "short-term", used)

    def status(self) -> dict:
        rows = self.s.q("SELECT COUNT(*), COALESCE(SUM(size),0) FROM staged WHERE expires > ?", time.time())[0]
        return {"files": rows[0], "bytes": rows[1], "limit_bytes": 20 * 10**9, "expiry": "48 h"}


class GeminiLongTerm:
    """Gemini File Search stores: persistent, indexed, grounded answers."""

    def __init__(self, client, state_path: str | Path, prefix: str = "youeye"):
        self.c, self.s, self.prefix = client, _State(state_path), prefix

    def store(self, domain: str) -> str:
        _check_domain(domain)
        r = self.s.q("SELECT store_name FROM stores WHERE domain=?", domain)
        if r:
            return r[0][0]
        display = f"{self.prefix}-{domain}"
        found = [s.name for s in self.c.file_search_stores.list() if s.display_name == display]
        name = found[0] if found else with_retries(
            lambda: self.c.file_search_stores.create(config={"display_name": display}), what="gemini file search").name
        self.s.q("INSERT OR REPLACE INTO stores VALUES (?,?)", domain, name)
        return name

    def remember(self, name: str, data: bytes, *, domain: str, version: int, sha: str,
                 kind: str = "", project: str = "", mime: str = "text/plain") -> bool:
        """Index the current version of `name`. Returns False if it was already indexed.
        The previous version's document is removed after the new one is in place."""
        row = self.s.q("SELECT sha, doc_name FROM docs WHERE name=? AND domain=?", name, domain)
        if row and row[0][0] == sha:
            return False
        store = self.store(domain)
        meta = [{"key": "name", "string_value": name[:256]}, {"key": "version", "numeric_value": version},
                {"key": "sha", "string_value": sha}, {"key": "domain", "string_value": domain},
                {"key": "kind", "string_value": kind or "note"}, {"key": "project", "string_value": project or "platform"}]
        op = with_retries(lambda: self.c.file_search_stores.upload_to_file_search_store(
            file_search_store_name=store, file=io.BytesIO(data),
            config={"mime_type": mime, "display_name": name[:512], "custom_metadata": meta}), what="gemini file search")
        op = wait_op(self.c, op)
        doc = op.response.document_name
        if row:
            self._delete_doc(row[0][1])
        self.s.q("INSERT OR REPLACE INTO docs VALUES (?,?,?,?,?,?)", name, domain, version, sha, doc, len(data))
        return True

    def _delete_doc(self, doc_name):
        try:
            self.c.file_search_stores.documents.delete(name=doc_name, config={"force": True})
        except Exception:
            pass

    def forget(self, name: str, domain: str) -> None:
        row = self.s.q("SELECT doc_name FROM docs WHERE name=? AND domain=?", name, domain)
        if row:
            self._delete_doc(row[0][0])
            self.s.q("DELETE FROM docs WHERE name=? AND domain=?", name, domain)

    def indexed(self, domain: str) -> dict:
        return {n: (v, sha) for n, v, sha in self.s.q("SELECT name, version, sha FROM docs WHERE domain=?", domain)}

    def reconcile(self, domain: str) -> int:
        """Rebuild local state for `domain` from the store's document listing."""
        self.s.q("DELETE FROM stores WHERE domain=?", domain)
        self.s.q("DELETE FROM docs WHERE domain=?", domain)
        store, n = self.store(domain), 0
        for d in self.c.file_search_stores.documents.list(parent=store):
            m = {x.key: (x.string_value if x.string_value is not None else x.numeric_value)
                 for x in (d.custom_metadata or [])}
            if "name" not in m:
                continue
            self.s.q("INSERT OR REPLACE INTO docs VALUES (?,?,?,?,?,?)", m["name"], domain,
                     int(m.get("version") or 0), m.get("sha", ""), d.name, d.size_bytes or 0)
            n += 1
        return n

    def ask(self, question: str, *, domain: str, model: str | list[str] | None = None,
            metadata_filter: str | None = None) -> Answer:
        from google.genai import types
        fs = types.FileSearch(file_search_store_names=[self.store(domain)], metadata_filter=metadata_filter)
        r, used = generate(self.c, question, types.GenerateContentConfig(tools=[types.Tool(file_search=fs)]),
                           _chain(model), what="gemini file search")
        versions = self.indexed(domain)
        sources, seen = [], set()
        gm = r.candidates[0].grounding_metadata if r.candidates else None
        for ch in (gm.grounding_chunks if gm and gm.grounding_chunks else []):
            rc = ch.retrieved_context
            if not rc:
                continue
            title = rc.title or ""
            key = (title, (rc.text or "")[:80])
            if key in seen:
                continue
            seen.add(key)
            sources.append({"name": title, "version": versions.get(title, (None,))[0], "snippet": (rc.text or "")[:300]})
        return Answer(r.text or "", sources, "long-term", used)

    def status(self) -> dict:
        out = {}
        for domain, store in self.s.q("SELECT domain, store_name FROM stores"):
            n, b = self.s.q("SELECT COUNT(*), COALESCE(SUM(size),0) FROM docs WHERE domain=?", domain)[0]
            out[domain] = {"store": store, "documents": n, "bytes": b}
        return out


class GeminiMemory:
    """Both Gemini tiers, filled from the shared Memory's canonical originals."""

    def __init__(self, memory, client=None, model: str | list[str] | None = None, prefix: str = "youeye"):
        if client is None:
            from hive.gemini_provider import client as make
            client = make()
        self.m, self.model = memory, model
        state = Path(memory.root) / "gemini-state.sqlite"
        self.short = GeminiShortTerm(client, state, prefix)
        self.long = GeminiLongTerm(client, state, prefix)

    def _current(self, domain: str, names: list[str] | None = None):
        rows = self.m.db.execute("SELECT name, version, hash, kind, project FROM documents WHERE current=1 AND domain=?"
                                 " ORDER BY name", (domain,)).fetchall()
        return [r for r in rows if names is None or r[0] in names]

    def _text(self, domain, name, version) -> bytes:
        from .memory import extract_text
        return extract_text(name, self.m.store.get(f"{domain}/{name}", version)).encode()

    def sync(self, domain: str = "development", names: list[str] | None = None) -> dict:
        """Index every current document of `domain` in long-term memory (only changed ones are sent)."""
        sent = skipped = empty = 0
        failed: dict[str, str] = {}
        indexed = self.long.indexed(domain)
        for name, version, sha, kind, project in self._current(domain, names):
            if indexed.get(name, (None, None))[1] == sha:
                skipped += 1
                continue
            text = self._text(domain, name, version)
            if not text.strip():
                empty += 1
                continue
            try:
                self.long.remember(name, text, domain=domain, version=version, sha=sha, kind=kind or "",
                                   project=project or "")
                sent += 1
            except Exception as e:  # one refused upload must not stop the rest; reported, retried next sync
                failed[name] = f"{type(e).__name__}: {str(e)[:160]}"
        return {"sent": sent, "unchanged": skipped, "no_text": empty, "failed": failed}

    def stage(self, names: list[str], domain: str = "development") -> list[dict]:
        """Put documents in short-term memory (re-sent from the originals when expired or changed)."""
        found = {r[0]: r for r in self._current(domain, names)}
        missing = [n for n in names if n not in found]
        if missing:
            raise KeyError(f"not in {domain} memory: {missing}")
        return [self.short.stage(n, self._text(domain, n, found[n][1]), domain=domain, version=found[n][1], sha=found[n][2])
                for n in names]

    def ask(self, question: str, domain: str = "development", names: list[str] | None = None, **kw) -> Answer:
        """With `names`: Gemini reads those whole documents (short-term). Otherwise it searches
        everything indexed for the domain (long-term)."""
        if names:
            self.stage(names, domain)
            return self.short.ask(question, names, domain=domain, model=self.model)
        return self.long.ask(question, domain=domain, model=self.model, **kw)

    def status(self) -> dict:
        return {"short_term": self.short.status(), "long_term": self.long.status()}
