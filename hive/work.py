"""The hive's work queue: project tasks done by the hive, checked by the hive, approved or denied by Claude.

The creator (2026-12-10): keep the members working as much as their free credits and limits allow, on any work
they are capable of or have proven themselves capable of; the work is split up, checked by each other and
improved, and still approved or denied.

  add      a task goes on the queue with its division (code, reasoning, writing, vision, image, speech_*)
  run      for each open task: the best member of that division with quota left does it (proven first, then
           probation), its division peers and the divisions that can check it review it and may hand in an
           improved version, an open-floor member from elsewhere may critique, then it waits for Claude.
           Code tasks go through hive/upgrades.py (staged, full test suite, peer review). A member that hits a
           free limit is rested until its limit resets; when nobody has quota left, the run stops. Nothing paid.
  approve / deny   Claude (or the creator) decides. Approved work credits the author and the reviewers whose
           improvements were used (ledger contributions), which is what moves members from probation to proven.

Tasks live in registry/work/<id>.json so they survive between sessions; every step is a ledger entry.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

from . import divisions as dv

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "registry" / "work"
COOLDOWN = ROOT / ".memory" / "work_cooldown.json"
TEXT_DIVISIONS = ("reasoning", "writing")
NOW = time.time


def _ts():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# ---- storage -------------------------------------------------------------------------------------
def _path(tid: int, store: Path) -> Path:
    return store / f"{tid:04d}.json"


def load(tid: int, store: Path = STORE) -> dict:
    return json.loads(_path(tid, store).read_text())


def save(task: dict, store: Path = STORE):
    store.mkdir(parents=True, exist_ok=True)
    _path(task["id"], store).write_text(json.dumps(task, indent=1, ensure_ascii=False) + "\n")
    if store == STORE:   # the creator's team memory is refreshed after every saved step (hive/team_memory.py)
        from .team_memory import safe_update
        safe_update()


def tasks(store: Path = STORE) -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(store.glob("*.json"))] if store.exists() else []


TEST_PATHS = ("registry/evals", "hive/evalbank.py", "hive/evals.py", "tests/test_evals.py",
              "apps/identity-vault", "tests/identity_vault", "tests/test_identity_vault.py",
              "registry/teachers/teachers.json", "registry/teachers/tryouts", "hive/teachers.py")


def add(title: str, brief: str, division: str, *, files: list[str] | None = None, by: str = "claude",
        ledger=None, store: Path = STORE) -> dict:
    if division not in dv.DIVISIONS:
        raise ValueError(f"division must be one of {list(dv.DIVISIONS)}")
    if division == "code" and not files:
        raise ValueError("a code task names the files it changes")
    hidden = [f for f in files or [] if f.startswith(TEST_PATHS)]
    if hidden:   # the hive's own tests are kept away from the members they test (hive/evals.py)
        raise ValueError(f"work tasks may not read or change the hive's tests or the owner's private registry: {hidden}")
    tid = max([t["id"] for t in tasks(store)] or [0]) + 1
    task = {"id": tid, "title": title, "brief": brief, "division": division, "files": files or [], "state": "open",
            "added_by": by, "created": _ts(), "attempts": [], "reviews": [], "history": []}
    if ledger is not None:
        task["ledger_id"] = ledger.add("note", f"Work task #{tid} ({division}): {title}", body=brief,
                                       division="development", actor=by, actor_type="human" if by == "creator" else "ai",
                                       data={"work_task": tid, "division": division}).id
    save(task, store)
    return task


# ---- limits --------------------------------------------------------------------------------------
def _cooldowns(path: Path) -> dict:
    try:
        return {k: v for k, v in json.loads(path.read_text()).items() if v > NOW()}
    except (OSError, ValueError):
        return {}


def rest(name: str, error: str, path: Path = COOLDOWN) -> float:
    """Rest a member that hit a free limit until it is likely to reset (per day limits: 12 h; others: 1 h)."""
    s = error.lower()
    secs = 12 * 3600 if "per-day" in s or "per day" in s or "daily" in s else 3600
    cd = _cooldowns(path)
    cd[name] = NOW() + secs
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cd))
    return secs


def available(ms: list[dv.Member], path: Path = COOLDOWN) -> list[dv.Member]:
    cd = _cooldowns(path)
    return [m for m in ms if m.name not in cd]


def fits(ms: list, material: str, output_tokens: int) -> list:
    """Creator's standing rule: only members whose known limits can take this job (hive/planner.py).
    A member left out here is never sent a request it would refuse."""
    from . import planner
    lim, need = planner.limits(), planner.est_tokens(material)
    return [m for m in ms if planner.feasibility(m.name, input_tokens=need, output_tokens=output_tokens, calls=1,
                                                 status={}, lim=lim, pool={})[0]]


def is_limit(e: Exception) -> bool:
    s = str(e)
    return "429" in s or "RESOURCE_EXHAUSTED" in s or "quota" in s.lower() or "rate limit" in s.lower()


# ---- running members -----------------------------------------------------------------------------
def provider_for(m: dv.Member, ledger=None):
    """A Provider for a member that answers text, or None (image/speech members run as Kaggle or CPU jobs)."""
    from .providers import make_provider
    kind, _, rest_ = m.where.partition(":")
    if kind == "cloud":
        prov, _, pid = rest_.partition(":")
        model = pid.split(":", 1)[1] if pid.startswith(prov + ":") else pid
        return make_provider(f"{prov}:{model}")
    if kind == "local" and ledger is not None:
        from . import seats
        return dict(seats.local_members(ledger, "seat") + seats.local_members(ledger, "observer")).get(m.name)
    return None


WORK_SYSTEM = """You are a member of an AI hive doing one task for the hive's project. Do the task fully and well;
your work will be reviewed by other members and then approved or denied. Say plainly if something cannot be done
and why, instead of guessing.\n\n"""

REVIEW_SYSTEM = """You are a reviewer in an AI hive. Check another member's work on a task: is it correct, complete,
does it do what the task asks, what is wrong or missing? Reply:
VERDICT: approve | changes | reject
NOTES: <specific findings>
If you can make it clearly better, add the complete improved work after a line that says IMPROVED:"""


GUIDE = ROOT / "docs" / "hive" / "reviewer-guide.md"


def reviewer_system() -> str:
    """The review instructions plus the hive's own approved reviewer guide (work task #1), when present."""
    return REVIEW_SYSTEM + (f"\n\nTHE HIVE'S REVIEWER GUIDE:\n{GUIDE.read_text()}" if GUIDE.exists() else "")


def ask(m: dv.Member, system: str, user: str, *, ledger=None, max_tokens: int = 6000, cooldown: Path = COOLDOWN):
    """(text, error). A free-limit error rests the member."""
    try:
        p = provider_for(m, ledger)
        if p is None:
            return None, "not a text member here"
        from .policy import CONTENT_RULE
        from .teachers import with_notes
        return p.complete(with_notes(system, m.name) + "\n" + CONTENT_RULE, user, max_tokens=max_tokens, role="work").text, None
    except Exception as e:  # noqa: BLE001 - one member failing must not stop the queue
        if is_limit(e):
            rest(m.name, str(e), cooldown)
        return None, f"{type(e).__name__}: {str(e)[:200]}"


def parse_review(text: str) -> dict:
    v = re.search(r"VERDICT:\s*(approve|changes|reject)", text, re.IGNORECASE)
    imp = re.split(r"^IMPROVED:\s*$", text, maxsplit=1, flags=re.MULTILINE)
    notes = re.search(r"NOTES:\s*(.+?)(?=^IMPROVED:|\Z)", text, re.DOTALL | re.MULTILINE)
    return {"verdict": v.group(1).lower() if v else "unclear",
            "notes": (notes.group(1).strip() if notes else text.strip())[:3000],
            "improved": imp[1].strip() if len(imp) > 1 and imp[1].strip() else None}


def runnable(m: dv.Member) -> bool:
    """Can this member answer text here and now? (Kaggle-only and speech/image members cannot.)"""
    kind = m.where.split(":", 1)[0]
    if kind == "cloud":
        return True
    if kind != "local":
        return False
    from . import seats
    p = seats.model_path(m.name)
    return bool(p) and p.suffix == ".gguf"


def send_back(tid: int, feedback: str, *, by: str = "claude", ledger=None, store: Path = STORE) -> dict:
    """Return finished work to the hive with the final review's required changes; the author revises first,
    then the whole review chain runs again."""
    task = load(tid, store)
    if task["state"] != "awaiting_approval":
        raise ValueError(f"task #{tid} is {task['state']}")
    if task.get("creator_only") and by != "creator":   # e.g. who takes the council seat: the creator's call alone
        raise PermissionError(f"task #{tid} is the creator's decision alone")
    task = anchor(task, ledger=ledger, store=store)
    task.setdefault("feedback", []).append(feedback)
    task.update(previous=task.get("final"), previous_by=task.get("final_by"), state="open",
                round=task.get("round", 1) + 1)
    task["history"].append({"step": "sent_back", "ts": _ts(), "by": by})
    if ledger is not None and task.get("ledger_id"):
        ledger.add("note", f"Work task #{tid} sent back for changes", body=feedback, division="development",
                   actor=by, actor_type="human" if by == "creator" else "ai", refs=[task["ledger_id"]])
    save(task, store)
    return task


def _coordinated(task: dict, order: list, user: str, *, ledger=None, cooldown: Path = COOLDOWN) -> list:
    """Follow the coordinators' agreed plan. A split is run here (parts or independent versions, then one member
    joins or compares them); on success the task moves to review. Returns the author order for the usual path."""
    from concurrent.futures import ThreadPoolExecutor
    from . import dispatch, planner
    t0 = time.time()
    rec = dispatch.coordinate(task, [m.name for m in order], input_tokens=planner.est_tokens(WORK_SYSTEM + user))
    plan = rec["plan"]
    task["coordination"] = {"file": rec.get("file"), "how": rec.get("how"), "split": plan.get("split"),
                            "corrections": rec.get("code_corrections", [])}
    by = {m.name: m for m in order}
    first = [a.get("member") for a in plan.get("assign", [])] + [a.get("backup") for a in plan.get("assign", [])]
    ranked = [by[n] for n in dict.fromkeys(first) if n in by] + [m for m in order if m.name not in first]
    if plan.get("split") not in ("parts", "independent-compare"):
        return ranked
    parts = [a.get("part") or f"version {i + 1}" for i, a in enumerate(plan["assign"])]

    def piece(i, a):
        prompt = dispatch.part_prompt(user, parts[i], parts) if plan["split"] == "parts" else user
        for name in (a.get("member"), a.get("backup")):
            if name in by:
                text, err = ask(by[name], WORK_SYSTEM, prompt, ledger=ledger, cooldown=cooldown)
                task["attempts"].append({"member": name, "ok": bool(text), "error": err, "round": task.get("round", 1),
                                         "ts": _ts(), "piece": parts[i]})
                if text:
                    return parts[i], name, text
        return None
    with ThreadPoolExecutor(max_workers=len(plan["assign"])) as pool:
        pieces = list(pool.map(lambda x: piece(*x), enumerate(plan["assign"])))
    requests = len(task["attempts"])
    if any(p is None for p in pieces):
        dispatch.outcome(rec, minutes=(time.time() - t0) / 60, requests=requests, ok=False)
        task["coordination"]["result"] = "a piece could not be done; one author does the whole task instead"
        return ranked
    joiner = plan["combine"].get("member")
    text, err = (ask(by[joiner], WORK_SYSTEM, dispatch.combine_prompt(user, pieces, plan["split"], plan["combine"].get("how", "")),
                     ledger=ledger, cooldown=cooldown) if joiner in by else (None, "no joiner"))
    dispatch.outcome(rec, minutes=(time.time() - t0) / 60, requests=requests + 1, ok=bool(text))
    if not text:
        task["coordination"]["result"] = f"joining failed ({err}); one author does the whole task instead"
        return ranked
    task["team"] = [{"part": p, "member": n} for p, n, _ in pieces] + [{"part": "joined and checked", "member": joiner}]
    task["coordination"]["result"] = "done as planned"
    task.update(author=joiner, work=text, state="in_review")
    return ranked


def known(task: dict, ledger) -> str:
    """What the hive already knows about the task (its permanent memory, hive/archive.py) and what the internet says,
    looked up once per task and kept with it, so every round and reviewer sees the same material."""
    if ledger is None:
        return ""
    from . import archive
    if "memory" not in task:
        task["memory"] = archive.context_block(f"{task['title']}\n{task['brief'][:1500]}", ledger, k=5, width=500,
                                               exclude=(task.get("ledger_id"),))
        try:
            web = archive.web_brief(task["title"], ledger)
            task["web"] = web["text"] if web["sources"] else ""
        except Exception:   # noqa: BLE001 - the task goes ahead without it
            task["web"] = ""
    out = f"\n\nWHAT THE HIVE ALREADY KNOWS (its permanent memory; check before relying on it):\n{task['memory']}"
    if task.get("web"):
        out += f"\n\nFROM THE INTERNET (looked up for this task; weigh each source, cite what you use):\n{task['web']}"
    return out


def do_text_task(task: dict, ms: list[dv.Member], *, ledger=None, cooldown: Path = COOLDOWN,
                 coordinate: bool = False, deadline: float | None = None) -> dict:
    """Write the work, then run the review chain. Past `deadline` the chain stops between reviews and the task is
    left "in_review" with what is done; the next run carries on from the next reviewer (13 Dec 2026: one task's
    reviews ran 14 minutes, past the runner's time limit, and the pass was stopped before it saved its ledger)."""
    div = task["division"]
    ms = [m for m in ms if runnable(m)]
    user = f"TASK: {task['title']}\n\n{task['brief']}" + known(task, ledger)
    rnd = task.get("round", 1)
    if task.get("feedback"):   # sent back: the same author revises first, with the final reviewers' list
        user += (f"\n\nYOUR PREVIOUS VERSION:\n{task['previous']}\n\nREQUIRED CHANGES FROM THE FINAL REVIEW "
                 f"(Claude and Manus):\n{task['feedback'][-1]}\n\nHand in the complete revised work.")
    tried = {a["member"] for a in task["attempts"] if a.get("round", 1) == rnd}
    resumed = task.get("state") == "in_review" and task.get("work") and task.get("chain")
    order = [] if resumed else fits(dv.roster(available(ms, cooldown))[div], WORK_SYSTEM + user, 6000)
    if resumed:
        pass
    elif task.get("feedback") and task.get("previous_by"):
        order = sorted(order, key=lambda m: m.name != task["previous_by"])
    elif coordinate and order:   # the two compute coordinators plan who does it and whether to split (hive/dispatch.py)
        order = _coordinated(task, order, user, ledger=ledger, cooldown=cooldown)
        if task.get("state") == "in_review":
            order = []
    for m in [m for m in order if m.name not in tried]:
        text, err = ask(m, WORK_SYSTEM, user, ledger=ledger, cooldown=cooldown)
        task["attempts"].append({"member": m.name, "proven": div in m.proven_in, "ok": bool(text), "error": err,
                                 "round": rnd, "ts": _ts()})
        if text:
            task.update(author=m.name, work=text, state="in_review")
            break
    else:
        if task.get("state") != "in_review":
            task["state"] = "waiting_for_quota" if task["attempts"] else "no_member"
            return task
    if not resumed:
        task["chain"] = dv.review_chain(div, task["author"], available(ms, cooldown))
        task["current"], task["current_by"] = task["work"], task["author"]
    chain = task["chain"]
    by = {m.name: m for m in ms}
    current, current_by = task.get("current", task["work"]), task.get("current_by", task["author"])
    done = {(r["stage"], r["reviewer"]) for r in task["reviews"] if r.get("round", 1) == rnd}
    for stage_name in ("peers", "checkers", "open_floor"):
        names = chain[stage_name] if stage_name != "open_floor" else [chain["open_floor"]] if chain["open_floor"] else []
        for name in names:
            if (stage_name, name) in done or name not in by:
                continue
            if deadline is not None and NOW() > deadline:   # out of time: carry on next run
                task.update(state="in_review", current=current, current_by=current_by)
                return task
            text, err = ask(by[name], reviewer_system(), f"{user}\n\nWORK BY {current_by}:\n{current}", ledger=ledger,
                            cooldown=cooldown)
            if not text:
                task["reviews"].append({"reviewer": name, "stage": stage_name, "round": rnd, "verdict": "error", "notes": err})
                continue
            r = {"reviewer": name, "stage": stage_name, "round": rnd, **parse_review(text)}
            if r["improved"] and stage_name != "open_floor":   # the open floor critiques; it does not rewrite
                current, current_by, r["replaced_work"] = r["improved"], name, True
            r.pop("improved")
            task["reviews"].append(r)
            task.update(current=current, current_by=current_by)
    task.update(final=current, final_by=current_by, state="awaiting_approval")
    for k in ("current", "current_by"):
        task.pop(k, None)
    return task


def do_code_task(task: dict, ms: list[dv.Member], *, ledger=None, cooldown: Path = COOLDOWN) -> dict:
    from . import upgrades
    avail = dv.roster(available(ms, cooldown))["code"]
    minds = [(m.name, p) for m in avail if (p := provider_for(m, ledger)) is not None][:4]
    try:
        props = upgrades.cycle(f"{task['title']}: {task['brief']}", task["files"], minds=minds, ledger=ledger)
    except upgrades.UpgradeError as e:
        task["attempts"].append({"member": "code division", "ok": False, "error": str(e)[:500], "ts": _ts()})
        task["state"] = "waiting_for_quota" if "429" in str(e) else "failed"
        return task
    task.update(upgrades=[p["id"] for p in props], author=props[0]["author"], state="awaiting_approval")
    return task


def anchor(task: dict, *, ledger=None, store: Path = STORE) -> dict:
    """Make sure the ledger entry a task points to exists and is this task's own. If not (a copy of the ledger made
    somewhere else was never kept, so the id is missing or now belongs to another entry: 13 Dec 2026, task #37
    pointed at entry 890 of a lost copy and stopped every runner pass), record the task again and point to that."""
    lid = task.get("ledger_id")
    if ledger is None or not lid:
        return task
    try:
        e = ledger.get(lid)
        if (e.data or {}).get("work_task") == task["id"] or e.title.startswith(f"Work task #{task['id']} "):
            return task
    except Exception:   # noqa: BLE001 - missing entry: re-recorded below
        pass
    new = ledger.add("note", f"Work task #{task['id']} ({task['division']}): {task['title']}", body=task.get("brief", ""),
                     division="development", actor="system", actor_type="system",
                     data={"work_task": task["id"], "division": task["division"], "re_recorded_from": lid})
    task.setdefault("history", []).append({"step": "re_recorded", "ts": _ts(), "old_ledger_id": lid,
                                           "new_ledger_id": new.id})
    task["ledger_id"] = new.id
    save(task, store)
    return task


def run(*, ledger=None, store: Path = STORE, cooldown: Path = COOLDOWN, ms: list[dv.Member] | None = None,
        max_tasks: int = 20, max_seconds: float = 3 * 3600, coordinate: bool | None = None) -> list[dict]:
    """Work through open tasks until done, out of quota, or out of time. Image tasks wait for a Kaggle batch."""
    ms = dv.members() if ms is None else ms
    done, t0 = [], NOW()
    # Highest priority first (hive/feeder.py sets it; unset counts as 5), then oldest first.
    for task in sorted(tasks(store), key=lambda t: (-t.get("priority", 5), t["id"])):
        if len(done) >= max_tasks or NOW() - t0 > max_seconds:
            break
        if task["state"] not in ("open", "waiting_for_quota", "in_review"):
            continue
        task = anchor(task, ledger=ledger, store=store)
        if not available(ms, cooldown):
            break                      # everyone is resting until their free limits reset
        div = task["division"]
        if div == "code":
            task = do_code_task(task, ms, ledger=ledger, cooldown=cooldown)
        elif div in TEXT_DIVISIONS or div == "vision" and not task["files"]:
            task = do_text_task(task, ms, ledger=ledger, cooldown=cooldown, deadline=t0 + max_seconds,
                                coordinate=store == STORE if coordinate is None else coordinate)
        else:
            task["state"] = "waiting_for_kaggle"
        task["history"].append({"step": "run", "ts": _ts(), "state": task["state"]})
        if ledger is not None and task.get("ledger_id") and task["state"] == "awaiting_approval":
            ledger.add("evidence", f"Work task #{task['id']} done by the hive, awaiting approval",
                       body=f"author {task.get('author')}; reviews: "
                       + "; ".join(f"{r['reviewer']}={r['verdict']}" for r in task.get("reviews", [])),
                       division="development", actor="system", actor_type="system", refs=[task["ledger_id"]])
        save(task, store)
        done.append(task)
    return done


def decide(tid: int, approve: bool, by: str, note: str, *, final_text: str | None = None, ledger=None,
           store: Path = STORE, without_manus: str = "", reviews_store: Path | None = None) -> dict:
    """Claude or the creator approves (optionally with an improved final text) or denies a finished task. "hive"
    may too, but only on a final review that Manus and verified sources settled without Claude (manus_duty.py)."""
    if by not in ("claude", "creator", "hive"):
        raise ValueError("only Claude, the creator, or a settled review by Manus and verified sources decide hive work")
    if not note.strip():
        raise ValueError("a decision needs a note")
    task = load(tid, store)
    if task["state"] != "awaiting_approval":
        raise ValueError(f"task #{tid} is {task['state']}")
    if task.get("creator_only") and by != "creator":   # e.g. who takes the council seat: the creator's call alone
        raise PermissionError(f"task #{tid} is the creator's decision alone")
    task = anchor(task, ledger=ledger, store=store)
    from . import final_review
    if by == "hive":   # no Claude: only a review settled by Manus and verified sources (either way) counts
        rs = [r for r in final_review.all_reviews(reviews_store or final_review.STORE) if r["subject"] == f"work:{tid}"]
        last = rs[-1] if rs else None
        if not (last and last.get("mode") == "autonomous" and last["state"] == "settled"
                and last["outcome"] == ("approve" if approve else "deny")):
            raise PermissionError(f"task #{tid}: no final review settled {'approve' if approve else 'deny'} by Manus "
                                  "and verified sources")
        task["final_review"] = {"final_review": last["id"], "with": "manus and verified sources",
                                "voices": [t["who"] for t in last["turns"]]}
    elif approve and by != "creator":   # Claude and Manus check the final work together first (hive/final_review.py)
        task["final_review"] = final_review.clearance(f"work:{tid}", without_manus=without_manus,
                                                      store=reviews_store or final_review.STORE)
    elif by == "creator":   # the creator's decision is final; record whether Claude and Manus had checked it
        try:
            task["final_review"] = {**final_review.clearance(f"work:{tid}", store=reviews_store or final_review.STORE),
                                    "decided_by_creator": True}
        except PermissionError as e:
            task["final_review"] = {"decided_by_creator": True, "claude_manus": f"not cleared: {e}"}
    task.update(state="approved" if approve else "denied", decided_by=by, decision_note=note)
    if final_text is not None:
        task.update(final=final_text, improved_by=by)
    if ledger is not None and task.get("ledger_id"):
        ledger.add("approval" if approve else "rejection", f"Work task #{tid} {'approved' if approve else 'denied'}",
                   body=note, division="development", actor=by, actor_type="human" if by == "creator" else "ai",
                   refs=[task["ledger_id"]])
        if task["division"] != "code":   # code credit comes from the upgrade's own approval
            backers = [r["reviewer"] for r in task.get("reviews", []) if r["verdict"] == "approve"
                       and r.get("round", 1) == task.get("round", 1)]
            ledger.contribution(task["author"], task["ledger_id"], used=approve, endorsed_by=backers,
                                detail=f"work task #{tid}", division="development")
            for r in [r for r in task.get("reviews", []) if r.get("round", 1) == task.get("round", 1)]:
                if r.get("replaced_work") or r["verdict"] in ("changes", "reject"):
                    ledger.contribution(r["reviewer"], task["ledger_id"], used=approve and r["reviewer"] == task.get("final_by"),
                                        detail=f"review of work task #{tid}: {r['verdict']}", division="qa")
    task["history"].append({"step": "decide", "ts": _ts(), "by": by, "approved": approve})
    try:   # score the reviewers' calls against this outcome; their recorded verdicts are never changed
        from . import dissent
        dissent.from_work_decision(task, approve, by, ledger=ledger,
                                   store=dissent.STORE if store == STORE else Path(store).parent / "dissent")
    except Exception:   # noqa: BLE001, S110 - learning must never stop a decision
        pass
    save(task, store)
    return task


def summary(t: dict) -> str:
    lines = [f"#{t['id']} [{t['state']}] ({t['division']}) {t['title']}"]
    if t.get("author"):
        lines.append(f"  by {t['author']}" + (f"; final version by {t['final_by']}" if t.get("final_by") not in (None, t["author"]) else ""))
    for r in t.get("reviews", []):
        lines.append(f"  {r['stage']} {r['reviewer']}: {r['verdict']}" + (" (rewrote it)" if r.get("replaced_work") else "")
                     + f" - {str(r['notes'])[:140]}")
    if t.get("upgrades"):
        lines.append(f"  upgrade proposals: {t['upgrades']}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hive.work")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a_ = sub.add_parser("add"); a_.add_argument("title"); a_.add_argument("--brief", required=True)
    a_.add_argument("--division", required=True); a_.add_argument("--files", nargs="*", default=[])
    a_.add_argument("--by", default="claude")
    r = sub.add_parser("run"); r.add_argument("--max-tasks", type=int, default=20); r.add_argument("--hours", type=float, default=3)
    sb = sub.add_parser("send-back"); sb.add_argument("id", type=int); sb.add_argument("--feedback", required=True)
    sub.add_parser("list")
    s = sub.add_parser("show"); s.add_argument("id", type=int)
    for n in ("approve", "deny"):
        d = sub.add_parser(n); d.add_argument("id", type=int); d.add_argument("--note", required=True)
        d.add_argument("--by", default="claude")
        if n == "approve":
            d.add_argument("--final-file")
            d.add_argument("--without-manus", default="")
    a = ap.parse_args(argv)
    from memory.ledger import default_ledger
    led = default_ledger()
    if a.cmd == "add":
        print(summary(add(a.title, a.brief, a.division, files=a.files, by=a.by, ledger=led)))
    elif a.cmd == "run":
        for t in run(ledger=led, max_tasks=a.max_tasks, max_seconds=a.hours * 3600):
            print(summary(t))
    elif a.cmd == "send-back":
        print(summary(send_back(a.id, a.feedback, ledger=led)))
    elif a.cmd == "list":
        for t in tasks():
            print(summary(t))
    elif a.cmd == "show":
        t = load(a.id)
        print(summary(t))
        print("\n---- final work ----\n" + str(t.get("final") or t.get("work") or ""))
    else:
        final = Path(a.final_file).read_text() if getattr(a, "final_file", None) else None
        print(summary(decide(a.id, a.cmd == "approve", a.by, a.note, final_text=final, ledger=led,
                             without_manus=getattr(a, "without_manus", ""))))


if __name__ == "__main__":
    try:
        main()
    finally:   # whatever changed, the phone's counts are updated now, not at the next scheduled run
        from .inbox import refresh
        refresh()
