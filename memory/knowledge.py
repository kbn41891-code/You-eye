"""The hive's knowledge base: everything every AI in the system has done, in one place (creator, 2026-12-10).

One location: the shared memory (memory/memory.py). It keeps every original whole and versioned (replicated to the
private Hugging Face dataset by default_store), searchable by keyword and meaning, and synced to Gemini File Search
for the phone app. `sync()` brings in, as new versions only (nothing is overwritten):

- repo:     specs, docs, registry records (md/yaml/json), README, all code and tests
- ledger:   every entry of the permanent record: debates, every mind's answer (Manus included), observer notes and
            the members' reviews, decisions, failures, corrections, experiments, resource use
- council:  saved council sessions
- sessions: Claude Code session transcripts (the work as it happened: requests, replies, commands and results),
            cleaned: system text dropped, e-mail addresses and anything that looks like a key redacted

Every document carries who made it (agent) and a training label in its tags:
- "training:allowed"    the hive's own records, the creator's words, open-licence models' output, the apprentice
- "training:read-only"  output of services whose terms restrict training other models on it (Claude, Manus,
                        Gemini): readable by every hive task, never used to change a model's weights.
`training_allowed(doc)` is what training pipelines must check.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TRANSCRIPTS = Path.home() / ".claude" / "projects"

# Output of these may be read by the hive but not trained on (their providers' terms restrict it).
READ_ONLY = re.compile(r"claude|anthropic|manus|gemini|gemma|google", re.I)
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{16,}|hf_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|gsk_[A-Za-z0-9]{20,}"
                    r"|xai-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
                    r"|(?i:bearer)\s+[A-Za-z0-9._-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SYSTEM_TEXT = re.compile(r"<system-reminder>.*?</system-reminder>|<untrusted-[^>]*>|</untrusted-[^>]*>", re.S)


def label(agent: str) -> str:
    return "training:read-only" if READ_ONLY.search(agent or "") else "training:allowed"


def training_allowed(tags) -> bool:
    tags = json.loads(tags) if isinstance(tags, str) else (tags or [])
    return "training:allowed" in tags


def scrub(text: str) -> str:
    text = SECRET.sub("[REDACTED-SECRET]", text)
    return EMAIL.sub(lambda m: m.group(0) if m.group(0).endswith("@anthropic.com") else "[REDACTED-EMAIL]", text)


# ---- sources -----------------------------------------------------------------------------------
REPO_GLOBS = ["specs/*.md", "docs/**/*.md", "registry/**/*.md", "registry/**/*.yaml", "registry/**/*.json", "README.md",
              "hive/*.py", "memory/*.py", "storage/*.py", "tests/*.py", "apps/**/*.html", "apps/**/*.py",
              "apps/**/*.md", "projects/**/*.md", "projects/**/*.py", "projects/**/*.js", "projects/**/*.html"]
REPO_KIND = {"specs": "specification", "docs": "documentation", "registry": "registry", "tests": "test"}


def repo_docs():
    seen = set()
    for g in REPO_GLOBS:
        for f in sorted(REPO.glob(g)):
            rel = str(f.relative_to(REPO))
            if rel in seen or "__pycache__" in rel or f.name == "config.js" or not f.is_file():
                continue
            seen.add(rel)
            kind = REPO_KIND.get(rel.split("/")[0], "code" if f.suffix in (".py", ".js", ".html") else "documentation")
            # Repo text is the work of Claude sessions (and the creator's specs); code and docs are Claude's output.
            agent = "creator" if rel.startswith("specs/") else "claude"
            yield {"name": rel, "content": scrub(f.read_text(errors="replace")), "kind": kind, "source": f"repo:{rel}",
                   "agent": agent}


def ledger_docs(ledger):
    for e in ledger.entries():
        body = (f"# {e.title}\n\nkind: {e.kind} | actor: {e.actor} ({e.actor_type}) | division: {e.division} | "
                f"project: {e.project} | time: {e.ts} | status: {getattr(e, 'status', None)} | refs: {e.refs}\n\n"
                f"{e.body}\n\nDATA: {json.dumps(e.data, ensure_ascii=False)[:20000]}")
        yield {"name": f"ledger/{e.id:06d}-{e.kind}", "content": scrub(body), "kind": f"ledger:{e.kind}",
               "source": f"ledger:#{e.id}", "agent": e.actor or "system",
               "provenance": {"ledger_id": e.id, "hash": getattr(e, "hash", None)}}


def council_docs():
    for f in sorted((REPO / ".memory" / "council").glob("*.json")):
        yield {"name": f"council/{f.name}", "content": scrub(f.read_text(errors="replace")), "kind": "council-session",
               "source": f"council:{f.name}", "agent": "hive.council"}


def _blocks(content):
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return content or []


def transcript_text(path: Path, max_result: int = 2000) -> str:
    """A readable record of a Claude Code session: requests, replies, commands and their results."""
    out = []
    for line in path.open(errors="replace"):
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        role, msg = ev.get("type"), ev.get("message") or {}
        if role not in ("user", "assistant") or not isinstance(msg, dict):
            continue
        ts = ev.get("timestamp", "")
        for b in _blocks(msg.get("content")):
            t = b.get("type")
            if t == "text":
                text = SYSTEM_TEXT.sub("", b.get("text", "")).strip()
                if text:
                    out.append(f"\n## {'Creator' if role == 'user' else 'Claude'} {ts}\n{text}")
            elif t == "tool_use":
                inp = b.get("input", {})
                desc = inp.get("description") or ""
                body = inp.get("command") or inp.get("content") or json.dumps(inp, ensure_ascii=False)
                out.append(f"\n### Claude ran {b.get('name')}{': ' + desc if desc else ''}\n```\n{str(body)[:4000]}\n```")
            elif t == "tool_result":
                c = b.get("content")
                text = c if isinstance(c, str) else "\n".join(x.get("text", "") for x in (c or []) if isinstance(x, dict))
                text = SYSTEM_TEXT.sub("", text).strip()
                if text:
                    out.append(f"\n### Result\n```\n{text[:max_result]}{' [...]' if len(text) > max_result else ''}\n```")
    return scrub("".join(out))


def session_docs(root: Path = TRANSCRIPTS):
    for f in sorted(root.glob("*/*.jsonl")):
        yield {"name": f"sessions/{f.stem}.md", "content": f"# Claude Code session {f.stem}\n" + transcript_text(f),
               "kind": "session-transcript", "source": f"claude-code:{f.name}", "agent": "claude"}


# ---- sync -------------------------------------------------------------------------------------
def sync(mem, ledger, sources=("repo", "ledger", "council", "sessions"), transcripts: Path = TRANSCRIPTS) -> dict:
    """Bring every source into the knowledge base; unchanged documents are skipped (same hash, same version)."""
    gens = {"repo": repo_docs, "ledger": lambda: ledger_docs(ledger), "council": council_docs,
            "sessions": lambda: session_docs(transcripts)}
    t0, counts = time.time(), {}
    for s in sources:
        new = total = 0
        for d in gens[s]():
            before = mem.db.execute("SELECT MAX(version) FROM documents WHERE name=?", (d["name"],)).fetchone()[0]
            _, v = mem.remember(d["name"], d["content"], kind=d["kind"], source=d["source"], agent=d["agent"],
                                provenance=d.get("provenance"), tags=[label(d["agent"]), f"from:{s}"])
            total += 1
            new += v != before
        counts[s] = {"documents": total, "new_or_changed": new}
    return {"sources": counts, "seconds": round(time.time() - t0, 1), **mem.stats()}
