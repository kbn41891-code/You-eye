"""Shared memory command line.

  python -m memory ingest            # remember specs, docs, registry and README (new versions only)
  python -m memory search "query"    # unified keyword + semantic retrieval with sources
  python -m memory stats | rebuild
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from . import Memory, default_embedder

REPO = Path(__file__).resolve().parent.parent
KINDS = {"specs": "specification", "docs": "documentation", "registry": "registry"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="memory")
    ap.add_argument("--root", default=str(REPO / ".memory"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ingest")
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("-k", type=int, default=5)
    s.add_argument("--mode", default="hybrid", choices=["hybrid", "keyword", "semantic"])
    sub.add_parser("stats")
    sub.add_parser("rebuild")
    a = ap.parse_args(argv)
    mem = Memory(a.root, default_embedder())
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
    print(mem.stats())
    return 0


if __name__ == "__main__":
    sys.exit(main())
