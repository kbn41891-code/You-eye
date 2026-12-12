"""Shared memory command line.

  python -m memory ingest            # remember specs, docs, registry and README (new versions only)
  python -m memory knowledge [--sources repo ledger council sessions] [--gemini]
                                     # the hive's knowledge base: everything every AI did, labelled (memory/knowledge.py)
  python -m memory search "query"    # unified keyword + semantic retrieval with sources
  python -m memory stats | rebuild
  python -m memory replicate         # bring every original up to full replication (local + Hugging Face)
  python -m memory gemini sync [--domain development]   # index current documents in Gemini File Search
  python -m memory gemini ask "question" [--files a.md b.md]   # long-term search, or read files (short-term)
  python -m memory gemini stage a.md b.md | status | reconcile
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from . import Memory, default_embedder, default_store

REPO = Path(__file__).resolve().parent.parent
KINDS = {"specs": "specification", "docs": "documentation", "registry": "registry"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="memory")
    ap.add_argument("--root", default=str(REPO / ".memory"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ingest")
    kn = sub.add_parser("knowledge")
    kn.add_argument("--sources", nargs="*", default=["repo", "ledger", "council", "sessions"])
    kn.add_argument("--gemini", action="store_true", help="then sync to Gemini File Search (the phone app's memory)")
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("-k", type=int, default=5)
    s.add_argument("--mode", default="hybrid", choices=["hybrid", "keyword", "semantic"])
    sub.add_parser("stats")
    sub.add_parser("rebuild")
    sub.add_parser("replicate")
    g = sub.add_parser("gemini")
    g.add_argument("action", choices=["sync", "ask", "stage", "status", "reconcile"])
    g.add_argument("args", nargs="*")
    g.add_argument("--domain", default="development")
    g.add_argument("--files", nargs="*")
    a = ap.parse_args(argv)
    if a.cmd == "gemini":
        return gemini(a)
    mem = Memory(a.root, default_embedder(), default_store(a.root))
    if a.cmd == "knowledge":
        import json
        from .knowledge import sync
        from .ledger import default_ledger
        print(json.dumps(sync(mem, default_ledger(), tuple(a.sources)), indent=1))
        if a.gemini:
            from .gemini_tiers import GeminiMemory
            print("gemini:", GeminiMemory(Memory(a.root, None, default_store(a.root))).sync("development"))
        return 0
    if a.cmd == "ingest":
        files = sorted([*REPO.glob("specs/*.md"), *REPO.glob("docs/**/*.md"), *REPO.glob("registry/**/*.yaml"),
                        *REPO.glob("registry/*.md"), REPO / "README.md"])
        t0 = time.time()
        for f in files:
            rel = str(f.relative_to(REPO))
            name, ver = mem.remember(rel, f.read_bytes(), kind=KINDS.get(rel.split("/")[0], "documentation"),
                                     source=f"repo:{rel}", agent="ingest")
            print(f"  {rel} v{ver}")
        print(f"ingested {len(files)} files in {time.time() - t0:.1f}s")
    elif a.cmd == "search":
        for h in mem.search(a.query, a.k, mode=a.mode):
            flag = " [CONFLICT]" if h.conflicts else ""
            print(f"\n== {h.name} v{h.version} #{h.chunk} ({'+'.join(h.matched_by)}, {h.score}){flag}")
            print(h.text[:500])
    elif a.cmd == "rebuild":
        print(mem.rebuild_index())
    elif a.cmd == "replicate":
        print("scrub (copies every original to every back end):", mem.store.scrub())
        print("manifest backups written:", mem.store.backup_manifest())
        print(mem.store.usage())
    print(mem.stats())
    return 0


def gemini(a) -> int:
    from .gemini_tiers import GeminiMemory
    gm = GeminiMemory(Memory(a.root, None, default_store(a.root)))
    if a.action == "sync":
        t0 = time.time()
        print(gm.sync(a.domain), f"{time.time() - t0:.1f}s")
    elif a.action == "ask":
        ans = gm.ask(" ".join(a.args), a.domain, a.files)
        print(ans.text)
        for n, v in dict.fromkeys((s["name"], s["version"]) for s in ans.sources):
            print(f"  - {n} v{v}")
    elif a.action == "stage":
        for e in gm.stage(a.args, a.domain):
            print(f"  {e['name']} v{e['version']} until {time.strftime('%Y-%m-%d %H:%M', time.gmtime(e['expires']))} UTC")
    elif a.action == "reconcile":
        print({"short_term": gm.short.reconcile(), "long_term": gm.long.reconcile(a.domain)})
    print(gm.status())
    return 0


if __name__ == "__main__":
    sys.exit(main())
