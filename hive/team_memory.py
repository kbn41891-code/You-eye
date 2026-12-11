"""Team memory: a daily, indexed audit of ALL the hive's work, written so the creator can check it and copy it.

The creator (2026-12-11): "a daily audit of any work done showing all the work, reasoning, programming and coding that
the hive has done as a whole (individuals, the combined council, seat members and observers), saved in an easy copy
and paste format in its own folder labeled team memory ... run after each task is completed ... indexed easily and
organized".

    python -m hive.team_memory            # bring team-memory/ up to date (safe to run any time; it only adds/refreshes)

Folder layout (plain Markdown: open any file, select all, copy):

    team-memory/
      README.md                 how the folder works
      INDEX.md                  every day, newest first, with counts and links
      MEMBERS.md                every member: what they did, by role, with links
      2026-12-11/
        00-DAILY-AUDIT.md       that day: totals, who did what, every record touched that day
        ALL.md                  every record of that day in one file (one copy takes the whole day)
        council-0072-....md     one file per piece of work: the task, each member's full reasoning,
        work-0002-....md        their code (in fenced blocks), the reviews, and the outcome
        build-0001-....md
        upgrade-0002-....md

Records are rebuilt from the permanent sources every time (the ledger, registry/work, registry/bade,
registry/upgrades, docs/debates), so the folder can never drift from what really happened, and nothing here
changes those sources. A record lives in the folder of the day its work started; the daily audit also lists it on
every later day it changed.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "team-memory"
CLAUDE = ("claude",)   # Claude's checks are shown, labeled, but Claude is not a hive member
TYPES = {"council": "Council debate", "work": "Work task", "build": "Team build (two teams, one task)",
         "upgrade": "Code upgrade", "debate": "Council debate (saved transcript)"}


# ---- helpers ------------------------------------------------------------------------------------------------------
def _day(ts: str | None) -> str:
    return (ts or "")[:10] or "undated"


def _slug(s: str, n: int = 48) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:n].strip("-") or "untitled"


def fence(text, lang: str = "") -> str:
    """A fenced block that survives copy and paste even when the text holds ``` itself."""
    text = text if isinstance(text, str) else json.dumps(text, indent=1, ensure_ascii=False)
    ticks = "```"
    while ticks in text:
        ticks += "`"
    return f"{ticks}{lang}\n{text.rstrip()}\n{ticks}"


def _lang(path: str) -> str:
    ext = Path(path).suffix.lower()
    return {".py": "python", ".js": "javascript", ".cjs": "javascript", ".html": "html", ".json": "json",
            ".md": "markdown", ".sh": "bash", ".yml": "yaml", ".yaml": "yaml", ".java": "java", ".css": "css"}.get(ext, "")


SYSTEM_NAMES = {"bade": "the team-build system", "feeder": "the work feeder (hive)", "planner": "the hive planner"}


def _who(name: str) -> str:
    """One name per model across records ('gemini/gemini-3.5-flash' and 'gemini-3.5-flash' are the same member)."""
    n = (name or "").removeprefix("hive:")
    n = n.split("/", 1)[1] if n.startswith("gemini/") else n
    if n.lower() in CLAUDE:
        return "Claude (checker, not a hive member)"
    return SYSTEM_NAMES.get(n, n)


def _load_json(p: Path):
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001 - a damaged record is reported, not fatal
        return None


def _stamps(*objs) -> list[str]:
    """Every timestamp found in these objects (dates of activity)."""
    out = []
    for o in objs:
        for m in re.finditer(r'"(?:ts|created|at|time)":\s*"(\d{4}-\d\d-\d\dT[^"]+)"', json.dumps(o, default=str)):
            out.append(m.group(1))
    return out


class Record:
    """One piece of work, rendered to Markdown."""

    def __init__(self, kind: str, rid: int | str, title: str, started: str, *, outcome: str = ""):
        self.kind, self.rid, self.title, self.started, self.outcome = kind, rid, title, started, outcome
        self.days: set[str] = {_day(started)}
        self.people: list[tuple[str, str]] = []   # (member, role)
        self.parts: list[str] = []

    @property
    def file(self) -> str:
        rid = f"{self.rid:04d}" if isinstance(self.rid, int) else _slug(str(self.rid), 20)
        return f"{self.kind}-{rid}-{_slug(self.title)}.md"

    @property
    def path(self) -> str:
        return f"{_day(self.started)}/{self.file}"

    def person(self, name: str, role: str):
        if name and (name, role) not in self.people:
            self.people.append((name, role))

    def section(self, heading: str, body: str = ""):
        self.parts.append(f"## {heading}\n\n{body.strip()}\n" if body.strip() else f"## {heading}\n")

    def text(self) -> str:
        who = "\n".join(f"| {_who(n)} | {r} |" for n, r in self.people) or "| (none recorded) | |"
        head = (f"# {TYPES[self.kind]} {self.rid}: {self.title}\n\n"
                f"| Field | Value |\n|---|---|\n| Record | {self.kind}-{self.rid} |\n| Type | {TYPES[self.kind]} |\n"
                f"| Started | {self.started or 'unknown'} |\n| Active on | {', '.join(sorted(self.days))} |\n"
                f"| Outcome | {self.outcome or 'not finished'} |\n| File | team-memory/{self.path} |\n\n"
                f"### Who took part\n\n| Member | Role |\n|---|---|\n{who}\n\n")
        toc = "### Contents\n\n" + "".join(f"{i}. {p.splitlines()[0][3:]}\n" for i, p in enumerate(self.parts, 1)) + "\n"
        return head + toc + "\n".join(self.parts)


# ---- sources ------------------------------------------------------------------------------------------------------
def council_records(ledger) -> list[Record]:
    if ledger is None:
        return []
    contribs: dict[int, list] = {}
    for c in ledger.entries("contribution"):
        for r in c.refs:
            contribs.setdefault(r, []).append(c)
    out = []
    for q in ledger.entries("evidence"):
        if not q.title.startswith("Hive question"):
            continue
        d = q.data or {}
        rec = Record("council", q.id, d.get("question", q.title)[:90].replace("\n", " "), q.ts,
                     outcome=f"answered after {d.get('rounds', '?')} round(s) ({d.get('stop') or 'finished'})")
        rec.section("The question", fence(d.get("question", q.title)))
        used = set(d.get("used") or [])
        minds = d.get("minds") or {}
        for c in sorted(contribs.get(q.id, []), key=lambda e: e.id):
            seat = c.data.get("seat", "seat")
            role = "council seat member" if seat == "seat" else "observer"
            rec.person(c.actor, role)
            rec.days.add(_day(c.ts))
            flags = []
            if c.data.get("used"):
                flags.append("used in the final answer")
            if c.data.get("endorsed_by"):
                flags.append("endorsed by " + ", ".join(c.data["endorsed_by"]))
            if seat == "observer":
                flags.append("counted" if c.data.get("counted") else "not counted (not used, not endorsed)")
            rec.section(f"{_who(c.actor)} ({role}){' - ' + '; '.join(flags) if flags else ''}",
                        fence(c.body or "(no text recorded)"))
        if not contribs.get(q.id) and minds:
            for n in minds:
                rec.person(n, "council seat member")
        rec.person("the combined council", "final answer (all seat members together)")
        rec.section("Final answer of the combined council", fence(q.body or "(not recorded)"))
        if used:
            rec.section("Which contributions the final answer used", ", ".join(sorted(used)))
        out.append(rec)
    return out


def work_records(store: Path) -> list[Record]:
    out = []
    for p in sorted(store.glob("*.json")):
        t = _load_json(p)
        if not isinstance(t, dict) or "id" not in t:
            continue
        rec = Record("work", t["id"], t.get("title", ""), t.get("created", ""),
                     outcome=t.get("state", "") + (f" (final version by {_who(t['final_by'])})" if t.get("final_by") else ""))
        rec.days.update(_day(s) for s in _stamps(t.get("attempts"), t.get("reviews"), t.get("history")))
        rec.person(t.get("added_by", ""), "asked for this task")
        rec.section("The task", f"Division: {t.get('division', '')}  |  Priority: {t.get('priority', '-')}"
                                f"  |  Added by: {_who(t.get('added_by', ''))}\n\n" + fence(t.get("brief", "")))
        chain = t.get("chain") or {}
        if chain:
            rec.section("Review chain (who checks whom)", fence(chain, "json"))
        for a in t.get("attempts", []):
            rec.person(a.get("member", ""), "worker (individual)")
        if t.get("previous"):
            rec.section(f"Earlier version (by {_who(t.get('previous_by', ''))})", fence(t["previous"]))
        if t.get("work"):
            rec.person(t.get("author", ""), "author (individual)")
            rec.section(f"The work (by {_who(t.get('author', ''))}, round {t.get('round', 1)})", fence(t["work"]))
        for r in t.get("reviews", []):
            role = {"peers": "peer reviewer", "checkers": "checker"}.get(r.get("stage"), r.get("stage", "reviewer"))
            rec.person(r.get("reviewer", ""), role)
            rec.section(f"Review by {_who(r.get('reviewer', ''))} ({role}, round {r.get('round', 1)}): "
                        f"{r.get('verdict', '?')}", fence(r.get("notes", "")))
        if t.get("final"):
            rec.person(t.get("final_by", ""), "wrote the final version")
            rec.section(f"Final version (by {_who(t.get('final_by', ''))})", fence(t["final"]))
        for f in t.get("feedback") or []:
            rec.section("Feedback sent back", fence(f))
        fails = [a for a in t.get("attempts", []) if a.get("error")]
        if fails:
            rec.section("Attempts that failed", "\n".join(f"- {_who(a['member'])} ({a.get('ts', '')}): {a['error']}"
                                                         for a in fails))
        if t.get("history"):
            rec.section("Timeline", "\n".join(f"- {h.get('ts', '')}: {h.get('step', '')}"
                                              + "".join(f" {k}={v}" for k, v in h.items() if k not in ('ts', 'step'))
                                              for h in t["history"]))
        out.append(rec)
    return out


def _files(files: dict) -> str:
    return "\n\n".join(f"**{path}**\n\n{fence(code, _lang(path))}" for path, code in (files or {}).items())


def build_records(store: Path) -> list[Record]:
    out = []
    for p in sorted(store.glob("*.json")):
        t = _load_json(p)
        if not isinstance(t, dict) or "id" not in t:
            continue
        rec = Record("build", t["id"], t.get("title", ""), t.get("created", ""), outcome=t.get("state", ""))
        rec.days.update(_day(s) for s in _stamps(t.get("history"), t.get("teams")))
        rec.section("The task", fence(t.get("goal", "")) + "\n\nRequirements:\n"
                    + "\n".join(f"- {r}" for r in t.get("requirements", [])))
        for team, info in (t.get("teams") or {}).items():
            for m in info.get("members", []):
                rec.person(m, f"team {team} ({info.get('direction', '')}) member")
            for v in info.get("versions", []):
                label = f"round {v['round']}" if v.get("round") is not None else (v.get("kind") or "extra step")
                body = f"{label.capitalize()} by {_who(v.get('by', ''))}"
                if v.get("error"):
                    body += f"\n\nError: {v['error']}"
                why = v.get("why") or v.get("plan") or v.get("reasoning")
                if why:
                    body += "\n\nReasoning:\n" + fence(why)
                if v.get("reply_head"):
                    body += (f"\n\nStart of the reply ({v.get('reply_chars', '?')} characters; the rest could not be"
                             " used):\n" + fence(v["reply_head"]))
                if v.get("files"):
                    body += "\n\nCode:\n\n" + _files(v["files"])
                if v.get("tests"):
                    body += "\n\nTests:\n" + fence(v["tests"], "json")
                rec.section(f"Team {team} - {label}", body)
            if info.get("learned"):
                rec.section(f"Team {team}: what it learned", "\n".join(f"- {x}" for x in info["learned"]))
            for other, rv in (info.get("reviews_given") or {}).items():
                rec.section(f"Team {team}'s review of team {other} (by {_who(rv.get('by', ''))})", fence(rv, "json"))
        council = t.get("council")
        if council:
            for m in council if isinstance(council, list) else [council]:
                rec.person(m, "integration council")
        for k in ("convergence", "selection", "integration"):
            if t.get(k):
                rec.section(k.capitalize(), fence(t[k], "json"))
        out.append(rec)
    return out


def upgrade_records(store: Path) -> list[Record]:
    out = []
    for p in sorted(store.glob("*.json")):
        u = _load_json(p)
        if not isinstance(u, dict) or "id" not in u:
            continue
        rec = Record("upgrade", u["id"], u.get("title", ""), u.get("created", ""), outcome=u.get("state", ""))
        rec.days.update(_day(s) for s in _stamps(u.get("history")))
        rec.person(u.get("author", ""), "author (individual)")
        rec.section("Why and goal", f"Why:\n{fence(u.get('why', ''))}\n\nGoal:\n{fence(u.get('goal', ''))}")
        if u.get("diff"):
            rec.section("The code change (diff)", fence(u["diff"], "diff"))
        elif u.get("edits"):
            rec.section("The proposed edits", fence(u["edits"], "json"))
        rec.section("Tests", f"Passed: {u.get('tests_passed')}  ({u.get('test_seconds', '?')} s)\n\n"
                             + fence(u.get("test_tail", "") or "(no output recorded)"))
        for r in u.get("peer_reviews") or []:
            if isinstance(r, dict):
                rec.person(r.get("reviewer", r.get("member", "")), "peer reviewer")
                rec.section(f"Peer review by {_who(r.get('reviewer', r.get('member', '')))}", fence(r, "json"))
        if u.get("reviewer"):
            rec.person(u["reviewer"] if isinstance(u["reviewer"], str) else json.dumps(u["reviewer"]), "final reviewer")
        if u.get("denial_reason"):
            rec.section("Why it was denied", fence(u["denial_reason"]))
        if u.get("problems"):
            rec.section("Problems found", fence(u["problems"], "json"))
        out.append(rec)
    return out


def debate_records(folder: Path) -> list[Record]:
    out = []
    for p in sorted(folder.glob("*.md")):
        text = p.read_text()
        m = re.match(r"(\d{4}-\d\d-\d\d)-(.+)\.md", p.name)
        day = m.group(1) if m else ""
        rec = Record("debate", p.stem, (text.splitlines() or [p.stem])[0].lstrip("# ")[:90], day + "T00:00:00Z",
                     outcome="saved transcript")
        for name in sorted(set(re.findall(r"\b((?:groq:|openrouter:|gemini/)?[\w.-]+/[\w.:-]+(?::free)?|gemini-[\d.]+-[\w-]+)",
                                          text)))[:30]:
            if not name.startswith(("http", "docs/", "apps/", "hive/", "registry/")) and "." not in name.split("/")[0][:1]:
                rec.person(name, "council member (named in the transcript)")
        if not rec.people:
            rec.person("the combined council", "council debate (member names are in the matching council record)")
        rec.section("Full transcript", fence(text, "markdown"))
        out.append(rec)
    return out


# ---- writing ------------------------------------------------------------------------------------------------------
README = """# Team memory

Everything the hive has worked on, one file per piece of work, sorted by day. Plain Markdown: open a file,
select all, copy, and paste it anywhere.

- **INDEX.md**: every day, newest first. Start here.
- **MEMBERS.md**: every member (seat members, observers, the combined council) and links to all their work.
- **<day>/00-DAILY-AUDIT.md**: that day's audit: totals, who did what, and every record that changed that day.
- **<day>/ALL.md**: the whole day in one file.
- **<day>/<type>-<number>-<name>.md**: one piece of work: the task, each member's full reasoning and code, the
  reviews, and the outcome.

Types: council (a council debate), work (a work-queue task), build (two teams building the same task), upgrade
(a change to the hive's own code), debate (a saved council transcript).

Who made each work is never written here: the archive is anonymous (archive IDs like work-0002 only). The link
from archive IDs to real people is kept only in the owner's private registry (apps/identity-vault), which the hive
cannot open.

This folder is rebuilt after every finished task and every hive run (`python -m hive.team_memory`) from the hive's
permanent records, so it always matches what really happened. Editing it changes nothing in the hive.
"""


def collect(ledger=None, root: Path = ROOT) -> list[Record]:
    recs = council_records(ledger)
    recs += work_records(root / "registry" / "work")
    recs += build_records(root / "registry" / "bade")
    recs += upgrade_records(root / "registry" / "upgrades")
    recs += debate_records(root / "docs" / "debates")
    for r in recs:
        r.days.discard("undated")
        r.days.discard("")
    return recs


def daily_audit(day: str, recs: list[Record]) -> str:
    started = [r for r in recs if _day(r.started) == day]
    active = [r for r in recs if day in r.days]
    by_member: dict[str, dict[str, int]] = {}
    for r in active:
        for n, role in r.people:
            by_member.setdefault(_who(n), {}).setdefault(role, 0)
            by_member[_who(n)][role] += 1
    kinds = {k: sum(r.kind == k for r in active) for k in TYPES}
    lines = [f"# Daily audit: {day}\n",
             f"Records active this day: **{len(active)}** (started this day: {len(started)})\n",
             "| Type | Count |\n|---|---|\n" + "\n".join(f"| {TYPES[k]} | {v} |" for k, v in kinds.items() if v) + "\n",
             "## Who did what\n", "| Member | Roles (number of records) |\n|---|---|"]
    for n in sorted(by_member):
        lines.append(f"| {n} | " + "; ".join(f"{role}: {c}" for role, c in sorted(by_member[n].items())) + " |")
    lines.append("\n## Every record active this day\n")
    lines.append("| # | Record | Type | Title | Outcome | File |\n|---|---|---|---|---|---|")
    for i, r in enumerate(sorted(active, key=lambda r: (r.kind, str(r.rid))), 1):
        rel = r.file if _day(r.started) == day else f"../{r.path}"
        lines.append(f"| {i} | {r.kind}-{r.rid} | {TYPES[r.kind]} | {r.title.replace('|', '/')} | "
                     f"{(r.outcome or '').replace('|', '/')} | [{r.file}]({rel}) |")
    return "\n".join(lines) + "\n"


def update(ledger=None, root: Path = ROOT, out: Path | None = None) -> dict:
    """Rebuild team-memory/ from the permanent records. Returns what was written."""
    out = out or root / "team-memory"
    own = ledger is None
    if own:
        try:
            from memory.ledger import default_ledger
            ledger = default_ledger(root / ".memory")
        except Exception:  # noqa: BLE001 - without the ledger, the rest is still written
            ledger = None
    try:
        recs = collect(ledger, root)
    finally:
        if own and ledger is not None:
            ledger.close()
    out.mkdir(parents=True, exist_ok=True)
    written = 0
    days = sorted({d for r in recs for d in r.days}, reverse=True)

    def put(p: Path, text: str):
        nonlocal written
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists() or p.read_text() != text:
            p.write_text(text)
            written += 1

    put(out / "README.md", README)
    for r in recs:
        put(out / r.path, r.text())
    for d in days:
        active = [r for r in recs if d in r.days]
        put(out / d / "00-DAILY-AUDIT.md", daily_audit(d, recs))
        put(out / d / "ALL.md", f"# Everything the hive worked on: {d}\n\n"
            + "\n\n---\n\n".join(r.text() for r in sorted(active, key=lambda r: (r.kind, str(r.rid)))) + "\n")
    idx = ["# Team memory index\n", f"Newest activity: {days[0] if days else 'none'}. {len(recs)} records over {len(days)} days.\n", "| Day | Records active | Audit | Whole day |\n|---|---|---|---|"]
    for d in days:
        idx.append(f"| {d} | {sum(d in r.days for r in recs)} | [00-DAILY-AUDIT.md]({d}/00-DAILY-AUDIT.md) | "
                   f"[ALL.md]({d}/ALL.md) |")
    idx.append("\n## All records\n\n| Record | Type | Started | Title | Outcome |\n|---|---|---|---|---|")
    for r in sorted(recs, key=lambda r: r.started or "", reverse=True):
        idx.append(f"| [{r.kind}-{r.rid}]({r.path}) | {TYPES[r.kind]} | {_day(r.started)} | "
                   f"{r.title.replace('|', '/')} | {(r.outcome or '').replace('|', '/')} |")
    put(out / "INDEX.md", "\n".join(idx) + "\n")
    members: dict[str, list[tuple[str, Record]]] = {}
    for r in recs:
        for n, role in r.people:
            members.setdefault(_who(n), []).append((role, r))
    mem = ["# Members and their work\n", "Seat members, observers, workers, reviewers and the combined council. "
           "Each line links to the full record.\n"]
    for n in sorted(members, key=str.lower):
        mem.append(f"\n## {n}\n\n| Role | Record | Title |\n|---|---|---|")
        for role, r in sorted(members[n], key=lambda x: x[1].started or "", reverse=True):
            mem.append(f"| {role} | [{r.kind}-{r.rid}]({r.path}) | {r.title.replace('|', '/')} |")
    put(out / "MEMBERS.md", "\n".join(mem) + "\n")
    # files for records that no longer exist under that name are left alone: history is never deleted
    return {"records": len(recs), "days": len(days), "files_written": written, "folder": str(out)}


def is_real_ledger(ledger) -> bool:
    """The hive's own ledger (not a test's temporary one)."""
    try:
        return Path(ledger.path).resolve() == (ROOT / ".memory" / "ledger.sqlite").resolve()
    except Exception:  # noqa: BLE001
        return False


def safe_update(ledger=None) -> dict | str:
    """For hooks after each task: never raises (a failure here must not stop the hive's work)."""
    try:
        return update(ledger)
    except Exception as e:  # noqa: BLE001
        return f"failed: {type(e).__name__}: {str(e)[:200]}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="hive.team_memory", description=__doc__.split("\n\n")[0])
    ap.parse_args(argv)
    print(json.dumps(update(), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
