"""Findings for the creator's phone.

Creator, 2026-12-12: "anything you find out that needs to be updated to the app needs to be updated to the app
every time". Claude (or any part of the hive) adds a notice here; it is committed with the work (never a key).

- kind "action": something only the creator can do. Shown in the app as a yellow problem until it is resolved,
  however old it is.
- kind "problem": something wrong that the hive is handling. Yellow until resolved.
- kind "update": something new or changed. Blue for 48 hours.

Two files, so the runner and Claude sessions never edit the same file (a merge conflict there once cost a whole
runner pass, 12 Dec):
- registry/notices/notices.json: written only by Claude sessions and the creator (`add`, `resolve`).
- registry/notices/hive.json: written only by the runner. It holds the notices its own checks own
  (hive/health.py, `owner="hive"`) and its bookkeeping about every notice: ledger entries and automatic resolutions.

Every runner pass (`sync`): new notices go into the permanent ledger once (kind "audit_finding"; the ledger itself
decides what is already recorded); a notice with `resolve_when: {"probe": "<resource>"}` resolves itself when the
runner's probe of that resource says "ok". `for_app()` gives the inbox snapshot the yellow and blue items.

    python -m hive.notices add action "Title" "What to do, in plain words" [--probe kaggle-gpu]
    python -m hive.notices add update "Title" "What changed"
    python -m hive.notices resolve <id> "how it was resolved"
    python -m hive.notices list
"""
from __future__ import annotations

import argparse
import calendar
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "registry" / "notices" / "notices.json"     # Claude sessions and the creator
HIVE_FILE = ROOT / "registry" / "notices" / "hive.json"   # the runner only
KINDS = ("action", "problem", "update")
UPDATE_HOURS = 48
MAX_TITLE, MAX_SUMMARY = 140, 600


def _now_iso(now: float | None = None) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() if now is None else now))


def _ts(iso: str) -> float:
    return calendar.timegm(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ"))


def _read(p: Path, default):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return default


def _write(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")


def load(path: Path | None = None) -> list[dict]:
    """Claude's notices as written (without the runner's bookkeeping)."""
    return _read(path or FILE, [])


def save(items: list[dict], path: Path | None = None) -> None:
    _write(path or FILE, items)


def load_hive() -> dict:
    d = _read(HIVE_FILE, {})
    return {"notices": d.get("notices", []), "state": d.get("state", {})}


def save_hive(d: dict) -> None:
    _write(HIVE_FILE, d)


def all_notices() -> list[dict]:
    """Every notice as the app sees it: Claude's (with the runner's bookkeeping applied) and the runner's own."""
    h = load_hive()
    out = []
    for n in load():
        st = h["state"].get(n["id"], {})
        n = dict(n)
        if st.get("ledger_id") and not n.get("ledger_id"):
            n["ledger_id"] = st["ledger_id"]
        if st.get("resolved") and not n.get("resolved"):
            n["resolved"] = st["resolved"]
        out.append(n)
    return out + [dict(n, owner="hive") for n in h["notices"]]


def add(kind: str, title: str, summary: str, *, by: str = "claude", probe: str | None = None, key: str | None = None,
        owner: str = "claude", path: Path | None = None, now: float | None = None) -> dict:
    """A new notice, or the open one with the same key (or title) brought up to date: no duplicates in the app.
    `key` marks a notice a check owns (hive/health.py, owner "hive"): the check resolves it once it passes."""
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}")
    title, summary = title.strip()[:MAX_TITLE], summary.strip()[:MAX_SUMMARY]
    if not title or not summary:
        raise ValueError("a notice needs a title and a summary")
    hive = owner == "hive"
    h = load_hive() if hive else None
    items = h["notices"] if hive else load(path)
    store = (lambda: save_hive(h)) if hive else (lambda: save(items, path))
    for n in items:
        same = (n.get("key") == key) if key else (n["title"] == title and not n.get("key"))
        if same and not n.get("resolved"):
            if (n["kind"], n["title"], n["summary"]) == (kind, title, summary):
                return n   # unchanged: no new timestamp, no churn in the app or the repository
            n.update(kind=kind, title=title, summary=summary, updated=_now_iso(now), by=by)
            if probe:
                n["resolve_when"] = {"probe": probe}
            store()
            return n
    at = _now_iso(now)
    n = {"id": ("H" if hive else "N") + hashlib.sha256(f"{at}{title}{key}".encode()).hexdigest()[:8], "kind": kind,
         "title": title, "summary": summary, "by": by, "at": at}
    if probe:
        n["resolve_when"] = {"probe": probe}
    if key:
        n["key"] = key
    items.append(n)
    store()
    return n


def resolve(nid: str, how: str, *, path: Path | None = None, now: float | None = None) -> dict:
    """Claude or the creator marks one of Claude's notices resolved."""
    items = load(path)
    for n in items:
        if n["id"] == nid:
            n["resolved"] = {"at": _now_iso(now), "how": how.strip()[:MAX_SUMMARY]}
            save(items, path)
            return n
    raise KeyError(nid)


def reconcile(prefix: str, active: set[str], how: str, *, now: float | None = None) -> list[str]:
    """Runner: resolve its own open notices (key starts with `prefix`) that its check no longer reports."""
    h, done = load_hive(), []
    for n in h["notices"]:
        if n.get("key", "").startswith(prefix) and n["key"] not in active and not n.get("resolved"):
            n["resolved"] = {"at": _now_iso(now), "how": how}
            done.append(n["id"])
    if done:
        save_hive(h)
    return done


def is_open(n: dict) -> bool:
    return not n.get("resolved")


def sync(ledger=None, probe: dict | None = None, *, now: float | None = None) -> dict:
    """Runner pass: resolve notices whose probe now passes; record new notices and resolutions in the ledger.
    Writes only hive.json (Claude's notices.json is never touched by the runner)."""
    h = load_hive()
    out = {"resolved": [], "recorded": 0}
    found = {e.data.get("notice"): e.id for e in ledger.entries("audit_finding")} if ledger is not None else {}
    solved = {e.data.get("notice"): e.id for e in ledger.entries("solution")} if ledger is not None else {}

    def handle(n: dict, st: dict):
        """n: the notice as seen; st: where this pass's bookkeeping goes (the runner's state or its own notice)."""
        rw = n.get("resolve_when") or {}
        if is_open(n) and rw.get("probe") and (probe or {}).get(rw["probe"]) == "ok":
            st["resolved"] = n["resolved"] = {"at": _now_iso(now), "how": f"checked by the runner: {rw['probe']} now works"}
            out["resolved"].append(n["id"])
        if ledger is None:
            return
        lid = n.get("ledger_id") or found.get(n["id"])
        if not lid:
            lid = ledger.add("audit_finding", f"For the creator ({n['kind']}): {n['title']}", body=n["summary"],
                             division="creator", actor=n.get("by", "claude"),
                             actor_type="human" if n.get("by") == "creator" else "ai", data={"notice": n["id"]}).id
            out["recorded"] += 1
        st["ledger_id"] = lid
        res = n.get("resolved")
        if res and not res.get("ledger_id"):
            sid = solved.get(n["id"]) or ledger.add(
                "solution", f"Resolved: {n['title']}", body=res["how"], division="creator", actor="runner",
                actor_type="system", refs=[lid], data={"notice": n["id"]}).id
            st["resolved"] = {**res, "ledger_id": sid}

    for n in load():
        st = h["state"].setdefault(n["id"], {})
        view = dict(n, **({"resolved": st["resolved"]} if st.get("resolved") and not n.get("resolved") else {}))
        handle(view, st)
    for n in h["notices"]:
        handle(n, n)
    h["state"] = {k: v for k, v in h["state"].items() if v}
    save_hive(h)
    return out


def for_app(*, now: float | None = None) -> dict:
    """Items in the app's pop-up format: open actions and problems (yellow, newest first), recent updates (blue)."""
    now = time.time() if now is None else now
    items = all_notices()
    row = lambda n: {"title": ("Your action: " if n["kind"] == "action" else "") + n["title"], "summary": n["summary"],
                     "at": n.get("updated") or n["at"], "by": n.get("by", "claude"), "kind": n["kind"]}
    yellow = [row(n) for n in items if n["kind"] in ("action", "problem") and is_open(n)]
    blue = [row(n) for n in items if n["kind"] == "update" and now - _ts(n["at"]) <= UPDATE_HOURS * 3600]
    order = lambda rows: sorted(rows, key=lambda r: r["at"], reverse=True)
    return {"yellow": order(yellow), "blue": order(blue)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="hive.notices")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("kind", choices=KINDS)
    a.add_argument("title")
    a.add_argument("summary")
    a.add_argument("--probe", help="resolve automatically when the runner's probe of this resource says ok")
    a.add_argument("--by", default="claude")
    r = sub.add_parser("resolve")
    r.add_argument("id")
    r.add_argument("how")
    sub.add_parser("list")
    args = ap.parse_args(argv)
    if args.cmd == "add":
        print(json.dumps(add(args.kind, args.title, args.summary, by=args.by, probe=args.probe), indent=1))
    elif args.cmd == "resolve":
        print(json.dumps(resolve(args.id, args.how), indent=1))
    else:
        for n in all_notices():
            print(f"{n['id']}  {n['kind']:<7} {'open' if is_open(n) else 'resolved':<8} {n['title']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
