"""The hive's two compute coordinators (creator's request 2026-12-12).

Their only job: keep track of the computing the hive has (free requests left, rests after rate limits, GitHub
minutes, Kaggle hours, time left in a run) and organise and delegate work to fit it: estimate how long a task will
take, decide whether to split it between members (front / middle / back parts, or several members doing the whole
thing independently and then comparing), and who does what, with backups for when a free limit runs out.

The safeguard: one coordinator drafts the plan; the other checks it against a list of what plans tend to forget and
points out anything missing; the first revises and answers each point; the second confirms. Only a plan both
accept is used. If they do not agree, the safe default is used (no split; the work queue's usual order) and the
disagreement is recorded. Code then checks every plan before anything starts (`enforce`): a member that cannot do
the job (resting, too large a request for its limits, not in the hive) is removed or replaced by its backup, and
the plan may never use more requests than the members have left. Coordinators decide organisation only: they never
change permissions, spending, publishing or what the work is.

Not overdone: small tasks (under SMALL_TOKENS) skip the coordinators (code default, no model calls). The
coordinators themselves are efficient models, not the hive's biggest (see COORDINATORS for why these two).

Records: registry/dispatch/plans/*.json (the facts they saw, both coordinators' words, the final plan, and later
what actually happened), registry/dispatch/accuracy.json (how good each coordinator's estimates turned out).
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "registry" / "dispatch"

# Chosen by Claude on the creator's say-so ("I'll let you make the judge"), 2026-12-12:
#  - capable enough: both scored 96-100 on the hive's own tests where measured (registry/evals);
#  - efficient: fast and on Groq's free tier (about 1,000 requests a day each), so coordinating costs almost nothing;
#  - independent: different model families (OpenAI's gpt-oss and Alibaba's Qwen), so one is likely to catch what
#    the other misses; both Apache-2.0.
# Stand-in when one is resting after a limit: a different provider, so one outage cannot stop both.
COORDINATORS = ["groq:openai/gpt-oss-20b", "groq:qwen/qwen3.8-27b"]
STAND_IN = "gemini-3.1-flash-lite"
SMALL_TOKENS = 3000          # tasks smaller than this are planned by code alone
MAX_ROUNDS = 2
SPLITS = ("none", "parts", "independent-compare")

DRAFT_SYSTEM = """You are a compute coordinator for an AI hive. Your only job is organising and delegating work so it
fits the computing the hive has right now: free requests left, members resting after rate limits, per-request
size limits, time left. You do NOT do the work and you do NOT change what the work is.

Choose ONE way to run the task:
- "none": one member writes it, then the usual review chain checks it (cheapest; best for small or tightly
  connected work).
- "parts": split it into 2-4 parts (e.g. the front, middle and back of a document or program, or separate
  sections), each written by a different member at the same time, then one member joins them and lists any gaps
  or contradictions between parts. Use when the task is large, or one member's request or time limit is too small.
- "independent-compare": 2-3 members each do the WHOLE task independently, then a different member compares the
  versions, keeps the best of each and lists where they disagreed. Use when getting it right matters more than cost
  and the members have requests to spare.

Use only members from the FACTS list that are marked "can": true. Give every assigned member a backup. Do not use
more requests than the members have free (free_requests_per_day; the tests and other work use some too). Prefer members with a good record on this kind of work.

Reply with ONLY a JSON object:
{"split": "none|parts|independent-compare",
 "estimate_minutes": <number>, "estimate_requests": <number>,
 "assign": [{"role": "author|part|version", "part": "<what this part covers, or empty>", "member": "<name>",
             "backup": "<name>"}],
 "combine": {"member": "<name or empty>", "backup": "<name or empty>", "how": "<how parts/versions are joined or compared>"},
 "stop_if": "<when to stop and wait instead of continuing>",
 "risks": ["<risk>", ...],
 "why": "<two or three sentences>"}"""

CHECK_SYSTEM = """You are the second compute coordinator of an AI hive. The first coordinator drafted the plan below for
running a task within the hive's free computing. Check it and point out ANYTHING it forgot or did not take into
account, using this list (and anything else you notice):
1. Does every assigned member appear in FACTS with "can": true? Is any of them resting or near its limit?
2. Are the requests needed within what the members have left today, including reviews afterwards?
3. Will it finish within the time left? Is the time estimate realistic for these members' speed?
4. Is splitting worth its extra cost here? Could the parts contradict each other, and does the plan join them
   with a check for gaps?
5. Does every member have a backup on a DIFFERENT provider where possible, so one rate limit cannot stop it?
6. Is the member who joins or compares different from the authors (independent check)?
7. What happens if a free limit is hit halfway (stop_if)? Is anything paid used? (Nothing paid is allowed.)
8. Anything else the plan did not think through.

Reply with ONLY a JSON object:
{"verdict": "approve|changes", "missing": ["<each thing forgotten or wrong>"], "fixes": ["<what to change>"]}"""

REVISE_SYSTEM = """You are the compute coordinator who drafted this plan. The second coordinator checked it. Answer each
point: fix the plan, or say why it does not apply. Reply with ONLY a JSON object: the complete revised plan in the
same form as before, plus "answers": ["<point>: <fixed how / why not>", ...]."""


def _ts() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _json(text: str) -> dict | None:
    if not text:
        return None
    s = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    m = re.search(r"\{.*\}", s, re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except ValueError:
        return None
    return d if isinstance(d, dict) else None


def provider_of(name: str) -> str:
    from .planner import provider_of as p
    return p(name)


# ---- facts (code, not models) ---------------------------------------------------------------------------------
def facts(task: dict, members: list[str], *, input_tokens: int, output_tokens: int, time_left_s: float,
          status: dict | None = None, lim: dict | None = None, pool: dict | None = None, perf: dict | None = None,
          requests_left: dict | None = None) -> dict:
    """What is true right now, for the coordinators to plan with. Every number comes from records or probes."""
    from . import planner
    status = status if status is not None else planner.live_status(manus=False)
    lim = lim if lim is not None else planner.limits()
    pool = pool if pool is not None else planner._pool_index()
    perf = perf if perf is not None else planner.record()
    left = requests_left if requests_left is not None else requests_left_today(members)
    cat = perf.get("code" if task.get("division") == "code" else "review", {})
    rows = []
    for m in members:
        ok, why = planner.feasibility(m, input_tokens=input_tokens, output_tokens=output_tokens, calls=1,
                                      status=status, lim=lim, pool=pool)
        rows.append({"name": m, "provider": provider_of(m), "can": ok, **({} if ok else {"why_not": why}),
                     "free_requests_per_day": left.get(m), "record": cat.get(m)})
    return {"task": {"title": task.get("title"), "division": task.get("division"),
                     "size_tokens": input_tokens, "expected_output_tokens": output_tokens},
            "time_left_minutes": round(time_left_s / 60, 1), "members": rows, "checked": _ts()}


def requests_left_today(members: list[str]) -> dict:
    """Each member's free requests a day (measured, lowered after it hit a limit, or assumed low when unknown).
    An upper bound on what a plan may give it; members resting after a limit are already marked "can": false."""
    try:
        from .evals import daily_limit
        return {m: daily_limit(m, {}) for m in members if provider_of(m) in ("gemini", "groq", "openrouter")}
    except Exception:  # noqa: BLE001
        return {}


# ---- the two coordinators ---------------------------------------------------------------------------------------
def coordinator_calls(status: dict | None = None):
    """[(name, fn(system, user) -> text)] for the two coordinators, with the stand-in for one that is resting."""
    from . import planner
    from .evals import provider
    status = status if status is not None else planner.live_status(manus=False)
    out = []
    for name in current():
        ok, _ = planner.feasibility(name, input_tokens=4000, output_tokens=1500, calls=1, status=status,
                                    lim=planner.limits(), pool={})
        use = name if ok else stand_in()
        p = provider(use)
        out.append((use, lambda s, u, p=p: p.complete(s, u, max_tokens=2500, role="coordinate").text))
    if out[0][0] == out[1][0]:          # both resting: one stand-in cannot check itself
        return []
    return out


def default_plan(f: dict, order: list[str]) -> dict:
    can = [r["name"] for r in f["members"] if r["can"]]
    first = next((m for m in order if m in can), None)
    backup = next((m for m in order if m in can and m != first and provider_of(m) != provider_of(first or "")), None)
    return {"split": "none", "assign": [{"role": "author", "part": "", "member": first, "backup": backup}] if first else [],
            "combine": {}, "estimate_minutes": None, "estimate_requests": None,
            "why": "code default: one author, then the usual review chain"}


def enforce(plan: dict, f: dict, order: list[str]) -> tuple[dict, list[str]]:
    """Code checks on an agreed plan. Returns (plan, corrections). Never lets a plan use a member that cannot run
    the job, or more of a member's requests than it has left."""
    can = {r["name"]: r for r in f["members"] if r["can"]}
    notes: list[str] = []
    if plan.get("split") not in SPLITS:
        notes.append(f"unknown split {plan.get('split')!r}: no split used")
        return default_plan(f, order), notes
    used: dict[str, int] = {}
    keep = []
    for a in plan.get("assign") or []:
        m, b = a.get("member"), a.get("backup")
        if m not in can:
            notes.append(f"{m} cannot do this job ({_why(f, m)}); " + (f"its backup {b} takes it" if b in can else "dropped"))
            m = b if b in can else None
            b = None
        if b is not None and b not in can:
            notes.append(f"backup {b} for {m} cannot do this job; no backup")
            b = None
        if m:
            used[m] = used.get(m, 0) + 1
            keep.append({**a, "member": m, "backup": b})
    plan["assign"] = keep
    c = plan.get("combine") or {}
    if plan["split"] != "none":
        if c.get("member") not in can:
            alt = c.get("backup") if c.get("backup") in can else next(
                (m for m in order if m in can and m not in used), None)
            notes.append(f"joiner {c.get('member')} cannot do this job; {alt or 'nobody'} joins instead")
            c["member"] = alt
        if c.get("member"):
            used[c["member"]] = used.get(c["member"], 0) + 1
        plan["combine"] = c
        if len(keep) < 2 or not c.get("member"):
            notes.append("fewer than two usable members for a split: no split used")
            return default_plan(f, order) | {"why": "code: split not possible with the members able to run it"}, notes
    for m, n in used.items():
        left = can[m].get("free_requests_per_day")
        if left is not None and n > left:
            notes.append(f"{m} would need {n} requests but has only {left} free a day: no split used")
            return default_plan(f, order), notes
    if not keep:
        return default_plan(f, order), notes + ["no assigned member can run it: code default"]
    return plan, notes


def _why(f: dict, m) -> str:
    r = next((x for x in f["members"] if x["name"] == m), None)
    return r.get("why_not", "not able") if r else "not a member that can run this job"


def coordinate(task: dict, members: list[str], *, input_tokens: int, output_tokens: int = 6000,
               time_left_s: float = 900, calls=None, f: dict | None = None, store: Path = STORE, save: bool = True,
               **fact_kw) -> dict:
    """Plan how to run one task. Returns the saved record; record["plan"] is what the work queue follows."""
    f = f or facts(task, members, input_tokens=input_tokens, output_tokens=output_tokens, time_left_s=time_left_s,
                   **fact_kw)
    rec = {"task": task.get("id"), "title": task.get("title"), "at": _ts(), "facts": f, "talk": [],
           "agreed": False}
    if input_tokens < SMALL_TOKENS:
        rec.update(plan=default_plan(f, members), how="small task: planned by code, no coordinator calls")
        return _save(rec, store, save)
    calls = calls if calls is not None else coordinator_calls()
    if len(calls) < 2:
        rec.update(plan=default_plan(f, members), how="coordinators unavailable (both resting): code default")
        return _save(rec, store, save)
    (a_name, a), (b_name, b) = calls
    rec["coordinators"] = [a_name, b_name]
    facts_text = "FACTS:\n" + json.dumps(f, indent=1)
    brief = f"TASK: {task.get('title')}\n\n{(task.get('brief') or '')[:3000]}"
    try:
        draft_raw = a(DRAFT_SYSTEM, f"{brief}\n\n{facts_text}")
        plan = _json(draft_raw)
        rec["talk"].append({"who": a_name, "step": "draft", "text": draft_raw[:6000]})
        if plan is None:
            rec.update(plan=default_plan(f, members), how="the draft was not readable: code default")
            return _save(rec, store, save)
        for rnd in range(1, MAX_ROUNDS + 1):
            check_raw = b(CHECK_SYSTEM, f"{brief}\n\n{facts_text}\n\nTHE PLAN:\n{json.dumps(plan, indent=1)}")
            check = _json(check_raw) or {"verdict": "changes", "missing": ["the check was not readable"]}
            rec["talk"].append({"who": b_name, "step": f"check {rnd}", "text": check_raw[:6000]})
            if check.get("verdict") == "approve" and not check.get("missing"):
                rec["agreed"] = True
                break
            if rnd == MAX_ROUNDS:
                break
            rev_raw = a(REVISE_SYSTEM, f"{brief}\n\n{facts_text}\n\nYOUR PLAN:\n{json.dumps(plan, indent=1)}\n\n"
                                       f"THE SECOND COORDINATOR'S CHECK:\n{json.dumps(check, indent=1)}")
            rec["talk"].append({"who": a_name, "step": f"revision {rnd}", "text": rev_raw[:6000]})
            plan = _json(rev_raw) or plan
    except Exception as e:  # noqa: BLE001 - a coordinator failing never stops the work
        rec.update(plan=default_plan(f, members), how=f"coordinator error ({type(e).__name__}): code default",
                   error=str(e)[:300])
        return _save(rec, store, save)
    if not rec["agreed"]:
        rec.update(plan=default_plan(f, members), how="the coordinators did not agree: code default",
                   their_last_plan=plan)
        return _save(rec, store, save)
    final, notes = enforce(plan, f, members)
    rec.update(plan=final, code_corrections=notes, how="agreed by both coordinators" + (
        ", then corrected by code" if notes else ""))
    return _save(rec, store, save)


def _save(rec: dict, store: Path, save: bool) -> dict:
    if save:
        d = store / "plans"
        d.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"[^a-z0-9]+", "-", str(rec.get("title") or "task").lower())[:40].strip("-")
        p = d / f"{rec['at'].replace(':', '')}-{rec.get('task') or 0}-{slug}.json"
        rec["file"] = str(p.relative_to(store)) if p.is_relative_to(store) else p.name
        p.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
    return rec


def outcome(rec: dict, *, minutes: float, requests: int, ok: bool, store: Path = STORE):
    """What actually happened, next to the estimate; builds each coordinator's estimate record."""
    rec["actual"] = {"minutes": round(minutes, 2), "requests": requests, "ok": ok, "at": _ts()}
    if rec.get("file"):
        (store / rec["file"]).write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
    est = rec.get("plan", {}).get("estimate_minutes")
    if rec.get("agreed") and isinstance(est, (int, float)) and est > 0:
        acc = _read(store / "accuracy.json") or {}
        for c in rec.get("coordinators", []):
            row = acc.setdefault(c, {"plans": 0, "abs_error_sum": 0.0, "finished_ok": 0})
            row["plans"] += 1
            row["abs_error_sum"] = round(row["abs_error_sum"] + abs(minutes - est) / est, 3)
            row["finished_ok"] += bool(ok)
            row["mean_time_error"] = round(row["abs_error_sum"] / row["plans"], 3)
        store.mkdir(parents=True, exist_ok=True)
        (store / "accuracy.json").write_text(json.dumps(acc, indent=1) + "\n")


def _read(p: Path):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


# ---- prompts for split work (used by hive/work.py) --------------------------------------------------------------
def part_prompt(user: str, part: str, all_parts: list[str]) -> str:
    return (f"{user}\n\nTHIS TASK IS SPLIT BETWEEN SEVERAL MEMBERS. The parts are: "
            + "; ".join(f"({i + 1}) {p}" for i, p in enumerate(all_parts))
            + f".\nWrite ONLY your part: {part}. Make it complete and say at the end what the other parts must "
              "provide for yours to fit.")


def combine_prompt(user: str, pieces: list[tuple[str, str, str]], split: str, how: str) -> str:
    body = "\n\n".join(f"--- {label} (by {who}) ---\n{text}" for label, who, text in pieces)
    if split == "parts":
        ask = ("Join these parts into ONE complete piece of work. Fix any gaps or contradictions between parts. "
               "After the work, add a line 'GAPS FOUND:' listing what you had to fix or what is still missing.")
    else:
        ask = ("These are independent versions of the same task. Compare them and write ONE best version, keeping "
               "the best of each. After the work, add a line 'DISAGREEMENTS:' listing where the versions disagreed "
               "and which you chose and why.")
    return f"{user}\n\n{ask}\nHow the coordinators said to do it: {how}\n\n{body}"


# ---- monitoring (every runner pass; the coordinators review it once a day) -------------------------------------
REVIEW_SYSTEM = """You are a compute coordinator of an AI hive. Below is today's record of the hive's free computing:
who is resting after limits, minutes and hours left, work waiting for quota, how good the coordinators' time
estimates were. Write at most 6 short, concrete recommendations to organise and delegate work better within these
limits (for example: move work away from a member that keeps hitting its limit, split a kind of task that keeps
running out of time, run something at a quieter time). Nothing paid; do not change permissions or what the work is.
Reply with the bullets only."""
REVIEW_CHECK = """You are the second compute coordinator. Check the first coordinator's recommendations against the
record. Point out anything it forgot, got wrong, or did not take into account (each as a bullet starting
'MISSED:' or 'WRONG:'), then 'AGREED:' bullets for the recommendations you support. Bullets only."""


def snapshot(*, store: Path = STORE, work_store: Path | None = None) -> dict:
    """The hive's computing right now, from records and probes (code only)."""
    from . import planner
    snap: dict = {"at": _ts()}
    try:
        snap["resting"] = planner.live_status(manus=False).get("resting", {})
    except Exception as e:  # noqa: BLE001
        snap["resting"] = {"error": str(e)[:200]}
    try:
        from .runner import budget_left
        snap["github_minutes_left_runner"] = round(budget_left(), 1)
    except Exception:  # noqa: BLE001
        pass
    try:
        from .evals import minutes_used
        snap["github_minutes_used_tests"] = minutes_used().get("minutes")
    except Exception:  # noqa: BLE001
        pass
    try:
        from .kaggle_gpu import quota
        snap["kaggle_gpu_hours_left"] = quota().get("gpu_hours_left")
    except Exception:  # noqa: BLE001
        pass
    try:
        from . import work
        ts = work.tasks(work_store or work.STORE)
        snap["work_waiting_for_quota"] = [t["id"] for t in ts if t["state"] == "waiting_for_quota"]
        snap["work_open"] = sum(1 for t in ts if t["state"] == "open")
    except Exception:  # noqa: BLE001
        pass
    plans = sorted((store / "plans").glob("*.json"))[-50:] if (store / "plans").exists() else []
    recs = [_read(p) or {} for p in plans]
    snap["recent_plans"] = {"total": len(recs), "agreed": sum(bool(r.get("agreed")) for r in recs),
                            "split": sum(1 for r in recs if (r.get("plan") or {}).get("split") not in (None, "none")),
                            "code_corrected": sum(1 for r in recs if r.get("code_corrections"))}
    snap["estimate_accuracy"] = _read(store / "accuracy.json") or {}
    store.mkdir(parents=True, exist_ok=True)
    (store / "status.json").write_text(json.dumps(snap, indent=1) + "\n")
    return snap


def daily_review(*, store: Path = STORE, calls=None) -> dict:
    """Once a day: coordinator A recommends, coordinator B checks for anything missed. Advice only (recorded)."""
    day = _ts()[:10]
    out_p = store / "daily" / f"{day}.md"
    snap = snapshot(store=store)          # the status file is refreshed on every runner pass
    if out_p.exists():
        return {"status": "updated", "review": "already done today"}
    calls = calls if calls is not None else coordinator_calls()
    if len(calls) < 2:
        return {"skipped": "coordinators unavailable"}
    (a_name, a), (b_name, b) = calls
    record = json.dumps(snap, indent=1)
    try:
        rec_text = a(REVIEW_SYSTEM, record)
        chk_text = b(REVIEW_CHECK, f"RECORD:\n{record}\n\nRECOMMENDATIONS:\n{rec_text}")
    except Exception as e:  # noqa: BLE001
        return {"error": f"{type(e).__name__}: {str(e)[:200]}"}
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(f"# Compute review {day}\n\n## Recommendations ({a_name})\n\n{rec_text.strip()}\n\n"
                     f"## Check ({b_name})\n\n{chk_text.strip()}\n\n## The record they saw\n\n```json\n{record}\n```\n")
    return {"written": str(out_p.relative_to(store)) if out_p.is_relative_to(store) else out_p.name}


# ---- pre-flight: will a job fit before it starts? (the creator, 2026-12-12) -------------------------------------
# The second teacher tryout planned 40 questions in 45 minutes and finished 23: nothing checked beforehand that the
# job fit the time. Measured afterwards: 16.2 s per model call, 74% of questions wrong, about 10 calls per wrong
# question, so 40 questions needed about 90 minutes. preflight() does that sum BEFORE a job starts, from measured
# speeds (record_job), and gives the largest size that fits with a safety margin, or refuses.
JOBS = STORE / "jobs.jsonl"
MARGIN = 0.8                 # plan to use at most 80% of the time and of the free requests
UNMEASURED_S_PER_CALL = 20.0  # cautious guess until a job kind has been measured
SEED_MEASUREMENTS = {"teacher-tryout": {"s_per_call": 16.2, "wrong_rate": 0.74,
                                        "source": "tryout 2026-12-12T0004: 170 calls in 45.9 min, 17 of 23 wrong"}}


def record_job(kind: str, *, calls: int, seconds: float, planned: int, done: int, path: Path = JOBS, **extra) -> dict:
    row = {"ts": _ts(), "kind": kind, "calls": calls, "seconds": round(seconds, 1), "planned": planned, "done": done,
           "s_per_call": round(seconds / calls, 2) if calls else None, **extra}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(row) + "\n")
    return row


def measured(kind: str, path: Path = JOBS) -> dict:
    rows = [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []
    rows = [r for r in rows if r["kind"] == kind and r.get("s_per_call")][-5:]
    if rows:
        sp = sorted(r["s_per_call"] for r in rows)[len(rows) // 2]
        wr = [r["wrong_rate"] for r in rows if r.get("wrong_rate") is not None]
        return {"s_per_call": sp, "wrong_rate": sum(wr) / len(wr) if wr else None, "runs": len(rows)}
    seed = SEED_MEASUREMENTS.get(kind)
    return {**seed, "runs": 0} if seed else {"s_per_call": UNMEASURED_S_PER_CALL, "wrong_rate": None, "runs": 0,
                                             "source": "not measured yet: cautious guess"}


def preflight(kind: str, *, n: int, calls_for, time_limit_s: float, requests_left: int | None = None,
              min_n: int = 1, path: Path = JOBS) -> dict:
    """calls_for(n, m) -> model calls needed for n units, given the measurements m. Returns the plan: whether n fits,
    the estimate, and the largest n that fits within MARGIN of the time and requests (0 if not even min_n fits)."""
    m = measured(kind, path)

    def cost(k):
        c = calls_for(k, m)
        return c, c * m["s_per_call"]
    budget_s, budget_r = time_limit_s * MARGIN, (requests_left * MARGIN if requests_left is not None else None)
    best = 0
    for k in range(1, n + 1):
        c, t = cost(k)
        if t > budget_s or (budget_r is not None and c > budget_r):
            break
        best = k
    c, t = cost(n)
    out = {"kind": kind, "asked": n, "calls": c, "est_minutes": round(t / 60, 1), "limit_minutes": round(time_limit_s / 60, 1),
           "requests_left": requests_left, "fits": best >= n, "max_n": best if best >= min_n else 0, "measured": m}
    out["decision"] = ("go" if out["fits"] else f"shrink to {best}" if best >= min_n else
                       f"refuse: even {min_n} would need {cost(min_n)[1] / 60:.0f} min of {time_limit_s / 60:.0f}")
    return out


# ---- who coordinates: earned on a known-answer test, not assumed ------------------------------------------------
# The creator: the models in charge of computing did not do their job. They were chosen on general test scores and
# never tested on this job. Now a coordinator must pass a test where the right answer is computed: will this job
# fit, and if not, the largest size that does. Those who fail are replaced by the best candidates that pass.
CURRENT = STORE / "coordinators.json"
COORD_CASES, COORD_PASS = 12, 0.9
COORD_SYSTEM = """You are a compute coordinator for an AI hive. Decide whether a job fits the time and free requests
it has, using only the numbers given. Work it out step by step, then end with exactly two lines:
FITS: yes or no
MAX: the largest number of units that fits (all of them if it fits)"""


def coord_case(r) -> dict:
    s_call = round(r.uniform(2, 30), 1)
    per_unit = r.randint(1, 12)
    n = r.randint(10, 120)
    limit_min = r.randint(10, 120)
    req_left = r.choice([None, r.randint(50, 1500)])
    budget_s, budget_r = limit_min * 60 * MARGIN, (req_left * MARGIN if req_left else None)
    by_time = int(budget_s // (per_unit * s_call))
    by_req = int(budget_r // per_unit) if budget_r is not None else n
    mx = max(0, min(n, by_time, by_req))
    q = (f"The job has {n} units. Each unit needs {per_unit} model calls. Measured speed: {s_call} seconds per call. "
         f"Time limit: {limit_min} minutes." + (f" Free requests left today: {req_left}." if req_left else
                                                " Free requests are not a constraint.")
         + f" Plan to use at most {int(MARGIN * 100)}% of the time and of the requests.")
    return {"question": q, "fits": mx >= n, "max": mx}


def coord_answer(text: str) -> dict:
    f = re.findall(r"FITS:\s*(yes|no)", text or "", re.IGNORECASE)
    m = re.findall(r"MAX:\s*\**\s*(\d+)", text or "", re.IGNORECASE)
    return {"fits": f[-1].lower() == "yes" if f else None, "max": int(m[-1]) if m else None}


def coordinator_test(spec: str, *, fn=None, seed: int | None = None, store: Path = STORE) -> dict:
    import random
    seed = seed if seed is not None else random.SystemRandom().randint(1, 2**31)
    r = random.Random(seed)
    if fn is None:
        from .evals import provider
        p = provider(spec)
        fn = lambda s, u: p.complete(s, u, max_tokens=2000, role="coordinator-test").text  # noqa: E731
    rows = []
    for _ in range(COORD_CASES):
        c = coord_case(r)
        try:
            got = coord_answer(fn(COORD_SYSTEM, c["question"]))
        except Exception as e:  # noqa: BLE001 - unanswered counts as wrong
            got = {"fits": None, "max": None, "error": f"{type(e).__name__}: {str(e)[:150]}"}
        # right = the yes/no is right AND the size is within 1 unit (rounding), never above the true maximum + 1
        ok = got["fits"] == c["fits"] and got["max"] is not None and abs(got["max"] - c["max"]) <= 1
        rows.append({**c, "got": got, "right": ok})
    acc = sum(x["right"] for x in rows) / len(rows)
    over = sum(1 for x in rows if x["got"].get("max") is not None and x["got"]["max"] > x["max"] + 1)
    res = {"spec": spec, "seed": seed, "tested": _ts(), "accuracy": round(acc, 3), "overcommitted": over,
           "passed": acc >= COORD_PASS and over == 0, "cases": rows}
    d = store / "coordinator-tests"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{time.strftime('%Y%m%dT%H%M%S', time.gmtime())}-{re.sub(r'[^a-z0-9]+', '-', spec.lower())}.json").write_text(
        json.dumps(res, indent=1) + "\n")
    return res


def current(path: Path = CURRENT) -> list[str]:
    """The two coordinators in charge: the ones that passed the test (registry), else the original two."""
    if path.exists():
        c = json.loads(path.read_text()).get("coordinators") or []
        if len(c) == 2:
            return c
    return list(COORDINATORS)


def stand_in(path: Path = CURRENT) -> str:
    return (json.loads(path.read_text()).get("stand_in") if path.exists() else None) or STAND_IN


def choose(results: list[dict], *, path: Path = CURRENT, ledger=None) -> dict:
    """The two best that passed, from different providers' model families where possible. Fewer than two passing:
    the coordinators are left as they are and the shortfall is recorded (code checks still apply)."""
    now = current(path)   # ties go to the coordinators already in place, then by name (no churn for nothing)
    ok = sorted([x for x in results if x["passed"]], key=lambda x: (-x["accuracy"], x["spec"] not in now, x["spec"]))
    pick, fams = [], set()
    for x in ok:
        fam = x["spec"].split("/")[-1].split("-")[0].split(":")[-1]
        if fam not in fams:
            pick.append(x["spec"])
            fams.add(fam)
        if len(pick) == 2:
            break
    rec = {"chosen": _ts(), "tested": {x["spec"]: {"accuracy": x["accuracy"], "overcommitted": x["overcommitted"],
                                                  "passed": x["passed"]} for x in results}}
    if len(pick) == 2:
        rec["coordinators"] = pick
        fam = lambda sp: sp.split("/")[-1].split("-")[0].split(":")[-1]  # noqa: E731
        spare = sorted((x["spec"] for x in ok if x["spec"] not in pick), key=lambda sp: fam(sp) in {fam(p) for p in pick})
        rec["stand_in"] = spare[0] if spare else STAND_IN
    else:
        rec["coordinators"] = current(path)
        rec["note"] = f"only {len(pick)} candidate(s) passed; kept {rec['coordinators']}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=1) + "\n")
    if ledger is not None:
        ledger.add("decision", f"Compute coordinators chosen by test: {', '.join(rec['coordinators'])}",
                   body=json.dumps(rec["tested"], indent=1) + ("\n" + rec.get("note", "")), division="infrastructure",
                   actor="dispatch", actor_type="system", data={"coordinators": rec})
    return rec


RETEST_DAYS = 7
CANDIDATES = ["groq:openai/gpt-oss-20b", "groq:openai/gpt-oss-120b", "groq:qwen/qwen3.8-27b", "gemini-3.1-flash-lite",
              "gemini-3.8-flash", "openrouter:nvidia/nemotron-3-ultra-550b-a55b:free"]


def retest_if_due(*, path: Path = CURRENT, ledger=None, now: float | None = None) -> dict | None:
    """Weekly: test the candidates again and re-choose, so a coordinator that has got worse is replaced."""
    now = now or time.time()
    if path.exists():
        last = json.loads(path.read_text()).get("chosen", "")
        if last and now - time.mktime(time.strptime(last, "%Y-%m-%dT%H:%M:%SZ")) < RETEST_DAYS * 86400:
            return None
    results = [coordinator_test(c) for c in CANDIDATES]
    return choose(results, path=path, ledger=ledger)

