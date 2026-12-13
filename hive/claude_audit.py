"""Manus audits ALL of Claude's work, twice a day (the creator, 2026-12-13).

"A daily two audits from Manus checking all your work, fixing any work you didn't, and sending back to you an audit
of your work and its addresses, and then you document that."

  start    gathers everything since the last audit: every commit (messages and the full diff), the backlog (the
           creator's asks: CLAUDE.md rule 7 keeps every ask there), the decisions, the notices and the design spec,
           and sends it to Manus (free credits only; hive/manus.py's spending guard applies). Never waits.
  collect  takes Manus's audit when it is ready and saves it as docs/audits/<date>-<am|pm>-manus.md, with a
           checklist of every point for Claude to answer. Claude then applies the fixes Manus wrote (Manus cannot
           write to the repository), runs the full test suite, and fills in what was done about each point
           (`answer`), which also posts a notice to the creator's app.

  python -m hive.claude_audit start
  python -m hive.claude_audit collect
  python -m hive.claude_audit answer <file> "what was done about each point"
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDITS = ROOT / "docs" / "audits"
STATE = ROOT / ".memory" / "claude-audit.json"
MAX_DIFF = 4_000_000   # bytes of diff sent as an attachment (Manus takes files up to 20 MB)

PROMPT = """You are Manus, the independent auditor of Claude's work for the You-eye hive. The creator asked for this
audit twice a day: check ALL the work Claude did since the last audit, find anything wrong, and find anything the
creator asked for that Claude did not do or did only partly. Then write the fixes.

Attached: commits.txt (every commit message since the last audit), changes.diff (the full diff), council.txt (every
question the council - Claude - answered since the last audit: the seats' draft, every finding and Claude's review;
check those answers too), BACKLOG.md (the
creator's asks, newest design first: everything the creator asked for is supposed to be there), HIVE-DESIGN.md
(the creator's design; code that disagrees with it is wrong), decisions.md, CLAUDE.md (standing rules for Claude),
notices.json (what Claude told the creator in the app).

Check, with evidence (run what you can):
1. Correctness: bugs, broken edge cases, tests that do not test what they claim, anything claimed but not real.
2. Completeness: every creator ask in the backlog and design that Claude touched or should have touched: done,
   partly done (say what is missing), or not started.
3. Rules: CLAUDE.md's standing rules (free services only, no keys, notices for every finding, plain words, Manus
   checks, never touching the runner's own files, android/ only with its test gate, ...).
4. Honesty: anything told to the creator (commit messages, notices, docs) that the code does not support.

Reply in text, in this form:
VERDICT: good | fixes needed | serious problems
FINDINGS:
F1. [severity high|medium|low] <what is wrong or missing> -- EVIDENCE: <how you know> -- FIX: <the exact change:
    a unified diff against the files shown, or precise steps>
F2. ...
NOT DONE (creator asks with no work yet): one line each.
YOUR OPINION: not just a work check - the creator wants your own view. Is the hive going in the right direction for
what the creator is building? What would you do differently, what is Claude missing or overcomplicating, and what
should come next? Be direct.
"""


def _git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def _state() -> dict:
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {}


def _save_state(st: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, indent=1))


def material(since: str | None) -> dict:
    """Everything since the last audited commit (or the last 24 hours on the first run)."""
    rng = f"{since}..HEAD" if since else None
    log = _git("log", "--stat", rng) if rng else _git("log", "--stat", "--since=24 hours ago")
    if rng:
        diff = _git("diff", rng)
    else:
        first = _git("log", "--since=24 hours ago", "--format=%H").split()
        diff = _git("diff", f"{first[-1]}~1..HEAD") if first else ""
    cut = ""
    if len(diff.encode()) > MAX_DIFF:   # never silently: Manus is told exactly what it did not get
        cut = f"\n\n[changes.diff was cut at {MAX_DIFF} bytes of {len(diff.encode())}; ask for the rest]"
        diff = diff.encode()[:MAX_DIFF].decode(errors="ignore") + cut
    read = lambda p: (ROOT / p).read_bytes() if (ROOT / p).exists() else b""
    files = [("commits.txt", "text/plain", log.encode()), ("changes.diff", "text/plain", diff.encode()),
             ("BACKLOG.md", "text/markdown", read("docs/BACKLOG.md")),
             ("HIVE-DESIGN.md", "text/markdown", read("docs/hive/HIVE-DESIGN.md")),
             ("decisions.md", "text/markdown", read("docs/decisions.md")),
             ("CLAUDE.md", "text/markdown", read("CLAUDE.md")),
             ("notices.json", "application/json", read("registry/notices/notices.json")),
             ("council.txt", "text/plain", _council_since(since).encode())]
    return {"files": files, "head": _git("rev-parse", "HEAD").strip(), "commits": log.count("\ncommit ") + bool(log),
            "cut": bool(cut)}


_seen_cases: list[int] = []


def _council_since(since_commit: str | None) -> str:
    """The council's work since the last audit (its cases live in the ledger, not in git)."""
    try:
        from memory.ledger import default_ledger

        from . import council_cases
        led = default_ledger()
        try:
            last = _state().get("audited_case", 0)
            out = []
            for c in council_cases.cases(led):
                if c["id"] > last and c["reviews"]:
                    _seen_cases.append(c["id"])
                    out.append(f"=== CASE #{c['id']} ({c['state']}) ===\n{c['material']}\n\n"
                               f"{council_cases.findings(c)}\n\nFINAL: {council_cases._final_answer(c)}")
            return "\n\n".join(out) or "(no council answers since the last audit)"
        finally:
            led.close()
    except Exception as e:   # noqa: BLE001 - said, never hidden
        return f"(the council's cases could not be read: {type(e).__name__}: {e})"


def start(manus=None) -> dict:
    st = _state()
    if st.get("pending"):
        return {"status": "an audit is already waiting for Manus", "task": st["pending"]["task_id"]}
    m = material(st.get("audited_head"))
    if not m["commits"]:
        return {"status": "nothing new since the last audit"}
    if manus is None:
        from .manus import Manus
        manus = Manus()
    if not manus.available():
        return {"status": "waiting: Manus is not available now (its free share for today is used, or no key here)"}
    t = manus.start(PROMPT, profile="standard", files=m["files"])
    st["pending"] = {"task_id": t["task_id"], "head": m["head"], "started": time.time(), "commits": m["commits"],
                     "last_case": max(_seen_cases, default=st.get("audited_case", 0))}
    _save_state(st)
    return {"status": "sent to Manus", "task": t["task_id"], "commits": m["commits"]}


def _points(text: str) -> list[str]:
    return re.findall(r"^\s*(F\d+)\.", text or "", re.MULTILINE)


def collect(manus=None) -> dict:
    st = _state()
    p = st.get("pending")
    if not p:
        return {"status": "no audit waiting"}
    if manus is None:
        from .manus import Manus
        manus = Manus()
    r = manus.collect(p["task_id"])
    if r is None:
        return {"status": "Manus is still auditing", "task": p["task_id"]}
    answer = r.get("answer") or ""
    if not re.search(r"VERDICT\W*(good|fixes needed|serious problems)", answer, re.IGNORECASE):
        st["pending"] = None   # unclear or out of credits: the same work goes again at the next start
        _save_state(st)
        return {"status": "Manus's audit did not finish; it will be sent again", "answer": answer[:500]}
    half = "am" if time.gmtime().tm_hour < 12 else "pm"
    AUDITS.mkdir(parents=True, exist_ok=True)
    f = AUDITS / f"{time.strftime('%Y-%m-%d', time.gmtime())}-{half}-manus.md"
    pts = _points(answer)
    f.write_text(f"# Manus audit of Claude's work ({time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())})\n\n"
                 f"Covers {p['commits']} commit(s) up to `{p['head'][:10]}`. Manus task {p['task_id']}, "
                 f"{r.get('credits_used', '?')} free credits.\n\n## Manus's audit\n\n{answer}\n\n"
                 "## What Claude did about each point\n\n"
                 + "".join(f"- {x}: (open)\n" for x in pts or ["(no numbered findings)"]))
    rel = str(f.relative_to(ROOT)) if f.is_relative_to(ROOT) else str(f)
    st.update(pending=None, audited_head=p["head"], audited_case=p.get("last_case", st.get("audited_case", 0)),
              last={"file": rel, "points": pts})
    _save_state(st)
    return {"status": "audit saved", "file": rel, "points": pts}


def answer(file: str, text: str) -> dict:
    """Claude records what was done about every point; the creator hears about it in the app."""
    path = Path(file) if Path(file).is_absolute() else ROOT / file
    body = path.read_text()
    open_pts = re.findall(r"^- (F\d+): \(open\)$", body, re.MULTILINE)
    body = re.sub(r"## What Claude did about each point\n\n.*\Z", "## What Claude did about each point\n\n"
                  + text.strip() + "\n", body, flags=re.DOTALL)
    path.write_text(body)
    missing = [x for x in open_pts if x not in text]
    from . import notices
    verdict = re.search(r"VERDICT\W*(good|fixes needed|serious problems)", body, re.IGNORECASE)
    notices.add("update", f"Manus audited Claude's work ({path.stem[:13]})",
                f"Manus's verdict: {verdict.group(1) if verdict else '?'}; {len(open_pts)} point(s), each answered in "
                f"{file}." + (f" Not yet answered: {', '.join(missing)}." if missing else ""))
    return {"file": file, "answered": len(open_pts) - len(missing), "missing": missing}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m hive.claude_audit")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("start")
    sub.add_parser("collect")
    a = sub.add_parser("answer"); a.add_argument("file"); a.add_argument("text")
    x = ap.parse_args(argv)
    out = start() if x.cmd == "start" else collect() if x.cmd == "collect" else answer(x.file, x.text)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
