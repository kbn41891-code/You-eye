"""The hive's permanent memory: everything since the app was created, searchable by every member, plus the internet.

The creator (2026-12-13): "establish a system so that the hive can access internet for information and retain
information so that they learn from it, not just in that chat app; needs to have access to a permanent memory archive
of everything that has ever happened since the app was created".

Where things are kept (no new place that can be lost):
- The permanent record is the ledger (memory/ledger.py): append-only, hash-chained, backed up to the private Hugging
  Face dataset with restore checks on every runner pass. Every debate, every mind's answer, decision, note, failure,
  work task and resource use is already there.
- New: every chat turn from the phone app, in every mode. Answers the phone worked out on its own never reached the
  hive before; the phone only kept its last 60 messages. The app now sends each turn sealed over the relay (request
  type "log": whole turns, or a long turn in numbered parts) and keeps it in an outbox until the hive's sealed inbox
  lists it as archived, sending it again if a pass missed it. The runner's next pass records each turn once, however
  often it arrives, as a ledger note by "phone-chat".
- New: what the hive finds on the internet is recorded too (evidence by "hive.web", with every source), so a fact found
  once is remembered with where it came from. That is how the hive learns from what it looks up.

Recall (`recall`): a keyword index (SQLite FTS5, BM25 ranking) over every ledger entry, in .memory/archive.sqlite. It
follows the ledger by entry id and is rebuilt from it whenever it is missing or does not match, so the index can never
be the only copy of anything. Used by:
- council answers on the cloud hive (hive/relay.py) as their PROJECT MEMORY, through `LedgerMemory`;
- work tasks (hive/work.py), which get WHAT THE HIVE ALREADY KNOWS with their brief;
- observers' LOOKUP tool (hive/research.py);
- the phone app: `publish_memory` writes the record, one sealed file per month (memory-YYYY-MM.json), into the private
  app Space; the app searches it on the phone before every question.

Internet (`web_brief`): free, keyless sources only, through hive/research.py (whole-web search in Tavily's keyless
mode, Wikipedia, arXiv, OpenAlex, Crossref, Semantic Scholar). Never the hosts that carry the creator's keys.

  python -m hive.archive recall "query"      # what the hive remembers about something
  python -m hive.archive web "query"         # look it up on the internet and remember what was found
  python -m hive.archive status              # turns archived, index size
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import re
import sqlite3
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / ".memory" / "archive.sqlite"

CHAT_ACTOR = "phone-chat"
WEB_ACTOR = "hive.web"
# Bookkeeping the hive keeps for itself; it would only crowd real memories out of a search.
SKIP_KINDS = ("backup", "restore_check", "resource_use")
SKIP_ACTORS = ("runner", "hive.relay", "backup", "restore-check")
BODY_INDEX = 40_000          # characters of each entry's body that are searchable
# The repository's documents (research reports, specs, decisions, plans) are written in Claude sessions, not the ledger:
# they are searchable too, section by section. None switches this off (the test suite).
DOCS_ROOT: Path | None = ROOT
DOC_GLOBS = ("README.md", "CLAUDE.md", "docs/**/*.md", "specs/**/*.md", "registry/**/*.md", "lab/**/*.md")

TURN_ID = re.compile(r"[A-Za-z0-9_-]{6,64}")
B64 = re.compile(r"[A-Za-z0-9+/=]+")
ENCODINGS = ("b64", "deflate-raw+b64")
MAX_PART = 3500              # characters of data in one part (a sealed relay message stays under ntfy's 4 KB)
MAX_PARTS = 400
MAX_TURN_BYTES = 2_000_000
MAX_TURNS_PER_MESSAGE = 30
PART_TTL_S = 7 * 86400       # parts of a turn that never completed are dropped after a week (the phone resends)
ACK_DAYS = 4                 # turns archived this recently are listed in the inbox, so the phone can clear its outbox

STOP = set("""the and for are but not you your with this that have from what which when where who whom how why would
could should will can our out about into than then them they their there these those was were been being its also just
like any all some more most other such only own same very does did doing has had having let lets get got make made want
need please tell give know think yes hey okay hive one two use used using way well much many now new here able""".split())

SCHEMA = """
CREATE VIRTUAL TABLE IF NOT EXISTS idx USING fts5(title, body, kind UNINDEXED, actor UNINDEXED, ts UNINDEXED,
    tokenize='porter unicode61');
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS docs USING fts5(ref UNINDEXED, title, body, tokenize='porter unicode61');
CREATE TABLE IF NOT EXISTS doc_meta (path TEXT PRIMARY KEY, sha TEXT, rows TEXT);
CREATE TABLE IF NOT EXISTS parts (turn TEXT, i INTEGER, n INTEGER, enc TEXT, data TEXT, ts REAL,
    PRIMARY KEY (turn, i));
"""


def path_for(ledger) -> Path:
    """The index lives beside the ledger it follows (so a test ledger never touches the real index)."""
    p = getattr(ledger, "path", None)
    return Path(p).parent / "archive.sqlite" if p else DB


def web_allowed() -> bool:
    import os
    return os.environ.get("YOUEYE_NO_WEB", "") not in ("1", "true", "yes")


def _db(path: Path = DB) -> sqlite3.Connection:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    return db


def _meta(db, k: str, default=None):
    r = db.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
    return r[0] if r else default


def _iso(ms) -> str | None:
    try:
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(float(ms) / 1000))
    except (TypeError, ValueError, OverflowError, OSError):
        return None


# ---- the index over the permanent record ------------------------------------------------------------------------
def _searchable(e) -> str:
    extra = [str(e.data[k]) for k in ("question", "query") if isinstance(e.data, dict) and isinstance(e.data.get(k), str)]
    return "\n".join([e.body[:BODY_INDEX]] + extra)


def refresh(ledger, path: Path | None = None) -> int:
    """Bring the index up to the ledger's last entry; rebuild it if it does not match the ledger. Returns entries added."""
    from memory.ledger import LedgerError
    db = _db(path or path_for(ledger))
    try:
        last, last_hash = int(_meta(db, "last", 0)), _meta(db, "last_hash")
        if last:
            try:
                ok = ledger.get(last).hash == last_hash
            except LedgerError:
                ok = False
            if not ok:   # a different or older ledger: start again from its first entry
                with db:
                    db.execute("DELETE FROM idx")
                last = 0
        added = 0
        while True:
            batch = ledger.since(last, limit=2000)
            if not batch:
                break
            with db:
                db.executemany("INSERT INTO idx(rowid, title, body, kind, actor, ts) VALUES (?,?,?,?,?,?)",
                               [(e.id, e.title, _searchable(e), e.kind, e.actor, e.ts) for e in batch])
                last = batch[-1].id
                db.execute("INSERT OR REPLACE INTO meta VALUES ('last', ?)", (str(last),))
                db.execute("INSERT OR REPLACE INTO meta VALUES ('last_hash', ?)", (batch[-1].hash,))
            added += len(batch)
        return added
    finally:
        db.close()


def doc_sections(text: str, path: str) -> list[tuple[str, str]]:
    """A document cut at its headings: (title, text) for each section, so a search finds the part that matters."""
    out, title, buf = [], path, []
    for line in text.splitlines():
        if re.match(r"#{1,3} ", line) and buf:
            out.append((title, "\n".join(buf).strip()))
            buf = []
        if re.match(r"#{1,3} ", line):
            title = f"{path} — {line.lstrip('#').strip()}"
        buf.append(line)
    if buf:
        out.append((title, "\n".join(buf).strip()))
    return [(t, b) for t, b in out if b]


def refresh_docs(path: Path, root: Path | None = None) -> int:
    """Bring the documents' index up to date with the files (changed files re-indexed, deleted ones dropped)."""
    root = DOCS_ROOT if root is None else root
    if root is None:
        return 0
    files = {}
    for g in DOC_GLOBS:
        for f in Path(root).glob(g):
            if f.is_file() and ".memory" not in f.parts:
                files[f.relative_to(root).as_posix()] = f
    db = _db(path)
    try:
        known = {r[0]: (r[1], json.loads(r[2])) for r in db.execute("SELECT path, sha, rows FROM doc_meta")}
        changed = 0
        with db:
            for rel in set(known) - set(files):
                db.executemany("DELETE FROM docs WHERE rowid=?", [(r,) for r in known[rel][1]])
                db.execute("DELETE FROM doc_meta WHERE path=?", (rel,))
            for rel, f in sorted(files.items()):
                text = f.read_text(errors="replace")
                sha = hashlib.sha256(text.encode()).hexdigest()[:16]
                if rel in known and known[rel][0] == sha:
                    continue
                if rel in known:
                    db.executemany("DELETE FROM docs WHERE rowid=?", [(r,) for r in known[rel][1]])
                rows = [db.execute("INSERT INTO docs(ref, title, body) VALUES (?,?,?)", (rel, t, b[:BODY_INDEX])).lastrowid
                        for t, b in doc_sections(text, rel)]
                db.execute("INSERT OR REPLACE INTO doc_meta VALUES (?,?,?)", (rel, sha, json.dumps(rows)))
                changed += 1
        return changed
    finally:
        db.close()


def terms(text: str, n: int = 24) -> list[str]:
    """The words of a question worth searching for."""
    out = []
    for w in re.findall(r"[a-z0-9]+", (text or "").lower()):
        if (len(w) >= 3 or (w.isdigit() and len(w) >= 2)) and w not in STOP and w not in out:
            out.append(w)
    return out[:n]


def _snippet(body: str, words: list[str], width: int) -> str:
    low = body.lower()
    pos = min((p for p in (low.find(w) for w in words) if p >= 0), default=0)
    start = max(0, pos - width // 5)
    return ("…" if start else "") + body[start:start + width].strip() + ("…" if start + width < len(body) else "")


def recall(query: str, k: int = 6, *, ledger=None, path: Path | None = None, exclude=(), width: int = 700,
           docs: bool = True) -> list[dict]:
    """The k best matches for the query in the permanent record and the repository's documents (BM25 over both;
    titles count five times). A document section's id is "doc:<path>"."""
    path = path or (path_for(ledger) if ledger is not None else DB)
    if ledger is not None:
        refresh(ledger, path)
    if docs and DOCS_ROOT is not None:
        refresh_docs(path)
    words = terms(query)
    if not words or not Path(path).exists():
        return []
    match, n = " OR ".join(f'"{w}"' for w in words), k + len(exclude)
    db = _db(path)
    try:
        marks = ",".join("?" * len(SKIP_KINDS)), ",".join("?" * len(SKIP_ACTORS))
        rows = [(r[6], {"id": r[0], "title": r[1], "kind": r[3], "actor": r[4], "ts": r[5], "body": r[2]}) for r in db.execute(
            f"SELECT rowid, title, body, kind, actor, ts, bm25(idx, 5.0, 1.0) AS s FROM idx WHERE idx MATCH ? "
            f"AND kind NOT IN ({marks[0]}) AND actor NOT IN ({marks[1]}) ORDER BY s LIMIT ?",
            (match, *SKIP_KINDS, *SKIP_ACTORS, n))]
        if docs:
            rows += [(r[3], {"id": f"doc:{r[0]}", "title": r[1], "kind": "doc", "actor": "repository", "ts": "", "body": r[2]})
                     for r in db.execute("SELECT ref, title, body, bm25(docs, 0.0, 5.0, 1.0) AS s FROM docs "
                                         "WHERE docs MATCH ? ORDER BY s LIMIT ?", (match, n))]
    except sqlite3.OperationalError:
        return []
    finally:
        db.close()
    skip, out = set(exclude), []
    for _, h in sorted(rows, key=lambda r: r[0]):
        if h["id"] not in skip:
            out.append({**{k2: v for k2, v in h.items() if k2 != "body"}, "text": _snippet(h["body"], words, width)})
    return out[:k]


def label(h: dict) -> str:
    """Where a memory comes from, in one line: ledger entry number, date, kind and author, or the document."""
    if h["kind"] == "doc":
        return f"[{h['id']}] {h['title'][:160]}"
    return f"[#{h['id']} {h['ts'][:10]} {h['kind']} by {h['actor']}] {h['title'][:160]}"


def context_block(query: str, ledger, k: int = 6, path: Path | None = None, width: int = 700, exclude=()) -> str:
    """Recall, written for a prompt: each memory with its entry number, date, kind and author."""
    try:
        hits = recall(query, k, ledger=ledger, path=path, width=width, exclude=exclude)
    except Exception as e:  # noqa: BLE001 - memory trouble must not stop the work
        return f"(the permanent memory could not be searched: {type(e).__name__})"
    if not hits:
        return "(nothing relevant in the hive's permanent memory)"
    return "\n\n".join(f"{label(h)}\n{h['text']}" for h in hits)


class LedgerMemory:
    """The permanent record as a council's PROJECT MEMORY (hive/council.py calls `search`)."""

    def __init__(self, ledger, path: Path | None = None):
        self.ledger, self.path = ledger, path

    def search(self, query: str, k: int = 5) -> list:
        return [SimpleNamespace(name=label(h)[1:].replace("] ", ": ", 1), version=None, agent=h["actor"], text=h["text"])
                for h in recall(query, k, ledger=self.ledger, path=self.path)]


# ---- chat turns from the phone ----------------------------------------------------------------------------------
def check_turn(t) -> str | None:
    if not isinstance(t, dict):
        return "a turn must be an object"
    if not isinstance(t.get("id"), str) or not TURN_ID.fullmatch(t["id"]):
        return "a turn needs an id"
    if not isinstance(t.get("q"), str) or not isinstance(t.get("a", ""), str):
        return "a turn needs its question and answer as text"
    if len(json.dumps(t, default=str)) > MAX_TURN_BYTES:
        return "turn too large"
    return None


def check_log(req: dict) -> str | None:
    """Why a "log" request is refused, or None (called by hive/relay.py's Worker.check)."""
    if "turns" in req:
        ts = req["turns"]
        if not isinstance(ts, list) or not 0 < len(ts) <= MAX_TURNS_PER_MESSAGE:
            return f"turns must be a list of 1-{MAX_TURNS_PER_MESSAGE} chat turns"
        return next((why for why in map(check_turn, ts) if why), None)
    p = req.get("part")
    if not isinstance(p, dict):
        return "log needs turns or a part"
    if not isinstance(p.get("turn"), str) or not TURN_ID.fullmatch(p["turn"]):
        return "a part needs its turn id"
    n, i = p.get("n"), p.get("i")
    if not (isinstance(n, int) and isinstance(i, int) and 0 <= i < n <= MAX_PARTS):
        return f"a part needs 0 <= i < n <= {MAX_PARTS}"
    if p.get("enc") not in ENCODINGS:
        return "unknown encoding"
    d = p.get("data")
    if not isinstance(d, str) or not 0 < len(d) <= MAX_PART or not B64.fullmatch(d):
        return "bad part data"
    return None


def decode(data: str, enc: str):
    raw = base64.b64decode(data)
    if enc == "deflate-raw+b64":
        d = zlib.decompressobj(-15)
        raw = d.decompress(raw, MAX_TURN_BYTES * 4)
        if d.unconsumed_tail:
            raise ValueError("turn too large")
    return json.loads(raw.decode("utf-8"))


def archived_ids(ledger) -> set[str]:
    return {e.data.get("turn") for e in ledger.entries("note", actor=CHAT_ACTOR)}


def _turn_body(t: dict) -> str:
    when = _iso(t.get("at")) or "time unknown"
    minds = t.get("minds") if isinstance(t.get("minds"), dict) else {}
    head = f"CREATOR (project {t.get('project') or 'General'}, {when}, mode {t.get('mode') or '?'}):\n{t['q']}"
    out = [head, f"HIVE{' (' + ', '.join(map(str, minds)) + ')' if minds else ''}:\n{t.get('a', '')}"]
    for key, label in (("remember", "SAVED TO PROJECT MEMORY"), ("gap", "GAP THE HIVE SHOULD RESEARCH")):
        if t.get(key):
            out.append(f"{label}: {t[key]}")
    src = [s for s in t.get("sources") or [] if isinstance(s, dict)]
    if src:
        out.append("LOOKED UP ON THE INTERNET:\n" + "\n".join(f"- {s.get('title', '')} {s.get('url', '')}" for s in src[:30]))
    for name, text in minds.items():
        out.append(f"--- {name}, own answer ---\n{text}")
    for d in t.get("debate") or []:
        if isinstance(d, dict) and isinstance(d.get("said"), dict):
            out += [f"--- {name}, debate round {d.get('round')} ---\n{text}" for name, text in d["said"].items()]
    if t.get("failed"):
        out.append("COULD NOT ANSWER: " + json.dumps(t["failed"])[:2000])
    return "\n\n".join(out)


def record_turn(t: dict, ledger, known: set | None = None):
    """One chat turn into the permanent record, once. Returns the new entry, or None if it was already there."""
    known = archived_ids(ledger) if known is None else known
    if t["id"] in known:
        return None
    day = (_iso(t.get("at")) or "")[:10]
    src = [{"title": str(s.get("title", ""))[:200], "url": str(s.get("url", ""))[:500]}
           for s in (t.get("sources") or []) if isinstance(s, dict)][:30]
    e = ledger.add("note", f"Chat{' ' + day if day else ''}: {t['q'][:110]}", body=_turn_body(t), division="app",
                   actor=CHAT_ACTOR, actor_type="system",
                   data={"turn": t["id"], "project": str(t.get("project") or "General")[:80], "at": _iso(t.get("at")),
                         "mode": str(t.get("mode") or "")[:20], "minds": [str(m)[:60] for m in (t.get("minds") or {})][:20],
                         "sources": src, "seconds": t.get("seconds"), "via": "phone"})
    known.add(t["id"])
    return e


def handle_log(req: dict, ledger, path: Path | None = None) -> dict:
    """A "log" request from the phone: whole turns, or one part of a long turn (recorded once all parts are in)."""
    turns = req.get("turns")
    if turns is None:
        p = req["part"]
        db = _db(path or path_for(ledger))
        try:
            with db:
                db.execute("DELETE FROM parts WHERE ts < ? OR (turn=? AND n<>?)", (time.time() - PART_TTL_S, p["turn"], p["n"]))
                db.execute("INSERT OR REPLACE INTO parts VALUES (?,?,?,?,?,?)",
                           (p["turn"], p["i"], p["n"], p["enc"], p["data"], time.time()))
            rows = db.execute("SELECT i, enc, data FROM parts WHERE turn=? ORDER BY i", (p["turn"],)).fetchall()
            if [r[0] for r in rows] != list(range(p["n"])):
                return {"ok": True, "waiting": f"{len(rows)} of {p['n']} parts", "quiet": True}
            with db:
                db.execute("DELETE FROM parts WHERE turn=?", (p["turn"],))
        finally:
            db.close()
        try:
            obj = decode("".join(r[2] for r in rows), p["enc"])
        except Exception as e:  # noqa: BLE001
            return {"error": f"turn {p['turn']} could not be read: {type(e).__name__}", "quiet": True}
        turns = obj if isinstance(obj, list) else [obj]
        why = next((w for w in map(check_turn, turns) if w), None)
        if why:
            return {"error": why, "quiet": True}
    known = archived_ids(ledger)
    new = [e.id for t in turns if (e := record_turn(t, ledger, known))]
    return {"ok": True, "recorded": len(new), "entries": new, "quiet": True}


def status(ledger, days: int = ACK_DAYS, state=None) -> dict:
    """For the inbox: how many turns are archived, which recent ones (the phone clears them from its outbox), and the
    monthly memory files the phone can search."""
    notes = ledger.entries("note", actor=CHAT_ACTOR)
    cutoff = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - days * 86400))
    from . import inbox
    return {"turns": len(notes), "recent": [e.data.get("turn") for e in notes if e.ts >= cutoff][:3000],
            "shards": inbox._state(state).get("memory_shards", {})}


# ---- the record for the phone ------------------------------------------------------------------------------------
def digest_records(ledger, *, chat_chars: int = 4000, body_chars: int = 1200, contribution_chars: int = 600) -> dict:
    """Every entry worth remembering, by month: [id, time, kind, author, title, text]."""
    out: dict[str, list] = {}
    for e in ledger.since(0):
        if e.kind in SKIP_KINDS or e.actor in SKIP_ACTORS:
            continue
        n = chat_chars if e.actor == CHAT_ACTOR else contribution_chars if e.kind == "contribution" else body_chars
        out.setdefault(e.ts[:7], []).append([e.id, e.ts[:16], e.kind, e.actor, e.title[:240], e.body[:n]])
    return out


def doc_records(root: Path | None = None, chars: int = 2500) -> list:
    """The repository's documents for the phone, section by section: [ref, "", "doc", "repository", title, text]."""
    root = DOCS_ROOT if root is None else root
    out = []
    for g in DOC_GLOBS if root is not None else ():
        for f in sorted(Path(root).glob(g)):
            if f.is_file() and ".memory" not in f.parts:
                rel = f.relative_to(root).as_posix()
                out += [[f"doc:{rel}", "", "doc", "repository", t[:240], b[:chars]]
                        for t, b in doc_sections(f.read_text(errors="replace"), rel)]
    return out


def publish_memory(secret: str, ledger, *, api=None, state=None, min_hours: float = 20, now: float | None = None) -> dict:
    """Write the record into the private app Space, one sealed file per month, plus one for the repository's
    documents (memory-docs.json). A past month goes as soon as it changes; the current month and the documents at
    most once every `min_hours` (each upload adds to the Space's history)."""
    from . import inbox
    from .relay import SPACE, derive, seal
    now = time.time() if now is None else now
    st = inbox._state(state)
    shards, current = dict(st.get("memory_shards", {})), time.strftime("%Y-%m", time.gmtime(now))
    due = now - st.get("memory_at", 0) >= min_hours * 3600
    files = {}
    shards_now = digest_records(ledger)
    if DOCS_ROOT is not None:
        shards_now["docs"] = doc_records()
    for month, rows in shards_now.items():
        d = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()[:16]
        if rows and shards.get(month) != d and (month not in (current, "docs") or due):
            files[month] = (d, {"type": "memory", "month": month, "records": rows})
    if not files:
        return {"changed": 0}
    if api is None:
        import os

        from huggingface_hub import HfApi
        os.environ.setdefault("HF_TOKEN", "proxy-injected")
        api = HfApi()
    if not api.space_info(SPACE).private:
        raise RuntimeError(f"{SPACE} is not private: refusing to publish the hive's memory there")
    from huggingface_hub import CommitOperationAdd
    keys = derive(secret)
    api.create_commit(repo_id=SPACE, repo_type="space", commit_message="hive memory update",
                      operations=[CommitOperationAdd(path_in_repo=f"memory-{m}.json",
                                                     path_or_fileobj=io.BytesIO(seal(keys, payload).encode()))
                                  for m, (_, payload) in sorted(files.items())])
    st = inbox._state(state)   # read again: nothing else may be lost
    st["memory_shards"] = {**st.get("memory_shards", {}), **{m: d for m, (d, _) in files.items()}}
    if current in files or "docs" in files:
        st["memory_at"] = now
    inbox._save_state(st, state)
    return {"changed": len(files), "months": sorted(files), "records": sum(len(p["records"]) for _, p in files.values())}


# ---- the internet ------------------------------------------------------------------------------------------------
def web_brief(question: str, ledger=None, *, n_web: int = 4, n_wiki: int = 2, n_scholar: int = 2,
              timeout: float = 45, searches=None) -> dict:
    """Look the question up on the free, keyless internet sources and remember what was found (with every source).
    Off when YOUEYE_NO_WEB is set (the test suite), unless the searches are given."""
    from . import research
    if searches is None and not web_allowed():
        return {"text": "(internet lookups are switched off here)", "sources": [], "entry": None}
    q = " ".join((question or "").split())[:300]
    short = " ".join(terms(q, 8)) or q
    searches = searches or {"web": lambda: research.web_search(q, n_web), "wiki": lambda: research.wikipedia(short, n_wiki),
                            "scholar": lambda: research.scholar(short, n_scholar)}
    pool = ThreadPoolExecutor(max_workers=len(searches))
    futs = {k: pool.submit(f) for k, f in searches.items()}
    found, end = [], time.time() + timeout
    for k, f in futs.items():
        try:
            found += [{**s, "via": k} for s in (f.result(timeout=max(0.1, end - time.time())) or [])]
        except (FutureTimeout, Exception):  # noqa: BLE001 - a source that is down is skipped
            continue
    pool.shutdown(wait=False, cancel_futures=True)
    seen, sources = set(), []
    for s in found:
        url = s.get("url") or ""
        if url and url not in seen and (s["via"] != "scholar" or sum(x["via"] == "scholar" for x in sources) < 4):
            seen.add(url)
            sources.append({"title": str(s.get("title", ""))[:200], "url": url[:500], "source": s.get("source", ""),
                            "year": s.get("year", ""), "snippet": " ".join(str(s.get("snippet", "")).split())[:300],
                            "via": s["via"]})
    text = "\n".join(f"[{i}] {s['title']} ({s['source']}{', ' + s['year'] if s['year'] else ''}) {s['url']}\n    {s['snippet']}"
                     for i, s in enumerate(sources, 1))
    entry = None
    if ledger is not None and sources:
        entry = ledger.add("evidence", f"Looked up on the internet: {q[:120]}", body=text, division="research",
                           actor=WEB_ACTOR, actor_type="system", data={"query": q, "sources": sources}).id
    return {"text": text or "(nothing found on the free internet sources just now)", "sources": sources, "entry": entry}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m hive.archive", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("recall").add_argument("query")
    sub.add_parser("web").add_argument("query")
    sub.add_parser("status")
    a = ap.parse_args(argv)
    from memory.ledger import default_ledger
    led = default_ledger()
    try:
        if a.cmd == "recall":
            print(context_block(a.query, led, k=8))
        elif a.cmd == "web":
            print(web_brief(a.query, led)["text"])
        else:
            s = status(led)
            print(json.dumps({"turns": s["turns"], "recent": len(s["recent"]), "indexed": refresh(led) or "up to date",
                              "shards": s["shards"]}, indent=1))
    finally:
        led.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
