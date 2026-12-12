"""The hive's teachers (creator's request 2026-12-11): the two most capable open, unrestricted models that prove they
are the best TEACHERS, chosen by evidence, then assigned to teach every seat member and observer.

1. Tryout (`python -m hive.teachers tryout`): who teaches best?
   - Candidates: only models whose licence lets anyone use, change and build on them and their outputs (Apache-2.0 or
     MIT, checked at the source) and that the hive can reach for free every day. See CANDIDATES / EXCLUDED.
   - Students: weaker members of different families. Each answers fresh questions from hive/evalbank.py (answers
     computed by code, so grading needs no model).
   - For every wrong answer, each candidate writes a short hint WITHOUT giving the answer away; the student tries
     again. A hint that leaks the answer counts as a failure (that is telling, not teaching).
   - Control: the student also simply tries again with "that was wrong, try again" and no hint. Some answers get
     fixed by luck; that share is subtracted, so a teacher gets credit only for what its hint added.
   - Teaching score = (fixed with the teacher's hint - fixed with no hint) / wrong answers, pooled over students.
     Ties: the teacher's own accuracy on the same questions. A teacher that leaks on more than LEAK_MAX is out.
   - The two best are assigned (registry/teachers/teachers.json, with the tryout as evidence). Claude runs the code
     but does not pick: the ranking is computed.
2. Lessons (`python -m hive.teachers lessons`, daily from the runner):
   - Each member is taught in its weakest areas from the latest test scoreboard (hive/evals.py).
   - Teacher A writes a NEW practice problem with a worked solution; teacher B solves it on its own. A problem is
     used only if both reach the same answer (checked problems only). Teachers never see the test questions; the
     private permanent set is not in this repository at all.
   - The member answers; if wrong, it gets a hint and tries again, then sees the worked solution.
   - After its lessons a member's teacher writes short study notes on its recurring mistakes
     (registry/teachers/notes/). Members read their notes in hive work and in the tests (hive/work.py, hive/evals.py);
     the tests record the notes version, so a change in score is reported as a prompt change, not as learning.
   - Checked lessons with the teachers' worked solutions (Apache/MIT outputs) are saved as training material for the
     hive's trainable models (registry/teachers/lessons.jsonl). Never Claude, Manus or Gemini outputs.
3. Free only: small daily shares (LESSON_SHARE) of each model's free requests, paced under per-minute limits.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import random
import re
import sys
import time
from pathlib import Path

from . import evalbank as eb

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "registry" / "teachers"
DOCS = ROOT / "docs" / "teachers"

# Licences read at the source (Hugging Face model cards) on 2026-12-11.
CANDIDATES = {
    "groq:openai/gpt-oss-120b": {"weights": "openai/gpt-oss-120b", "licence": "Apache-2.0"},
    "groq:openai/gpt-oss-20b": {"weights": "openai/gpt-oss-20b", "licence": "Apache-2.0"},
    "groq:qwen/qwen3.8-27b": {"weights": "Qwen/Qwen3.8-27B", "licence": "Apache-2.0"},
    "openrouter:recursive/flint-v1.1:free": {"weights": "RecursiveSI/flint-v1.1", "licence": "Apache-2.0"},
}
EXCLUDED = {
    "Gemini (all)": "closed model; its outputs may not be used to train other models",
    "Gemma 4": "Gemma licence has use restrictions (not unrestricted)",
    "Nemotron 3 (Ultra, Nano, Lightning, Super)": "NVIDIA open model licence ('other'), not unrestricted",
    "LFM 3": "Liquid licence ('other'), not unrestricted",
    "Muse Ember": "licence not verified at the source",
    "Sage-Evolve-35B, R1-Distill-Qwen-32B, Phi-4-reasoning, Mistral-Small-3.1-24B, Devstral-24B, Qwen3-Coder-30B":
        "open (MIT/Apache) but only runnable on Kaggle's weekly 30 free GPU hours, not enough for daily teaching; "
        "eligible for a future tryout on Kaggle",
}
STUDENTS = ["groq:allam-2-7b"]   # the weakest member on the tests (26%); the apprentice's foundation got 7 of 8
                                 # right in the first tryout, too few mistakes to teach
ITEMS = {"cloud": 40, "local": 8}
MIN_HINTS = 20                   # fewer wrong answers than this: inconclusive, nobody is assigned
MIN_OWN = 6                      # a teacher must show it knows the material: at least this many of its own answers
OWN_MIN = 0.8                    # checked, and at least this share right
LEAK_MAX = 0.2
HINT_WORDS = 120
PACE_S = {"groq": 2.5, "openrouter": 4.0, "gemini": 7.0, "local": 0.0}
LESSON_SHARE = 0.05         # of a member's free daily requests (tests take 0.2; the rest is the hive's real work)
LESSONS_PER_MEMBER = 2
SKIP_PANEL = True           # creativity is graded by a panel; lessons and tryouts use code-graded skills only

HINT_SYSTEM = f"""You are a teacher. A student answered a question wrongly. Write a HINT of at most {HINT_WORDS} words
that helps the student find their own mistake: point at the step or idea they got wrong, or ask a guiding question.
STRICT RULES: do NOT state the final answer, do NOT give the corrected number, word or list, and do NOT write code.
A hint that gives the answer away fails. Reply with the hint only."""
RETRY = ("Your earlier answer to this question was wrong.\n\nYOUR EARLIER ANSWER:\n{prev}\n\n{hint}"
         "Try again from the start.\n\nQUESTION:\n{q}")
WRITE_SYSTEM = """You are a teacher writing ONE new practice problem for a student who is weak at: {area}.
Make it self-contained, solvable by careful step-by-step reasoning, with exactly one correct short answer (a number,
word, name or short list). Do not copy any well-known puzzle. Reply in exactly this form:
PROBLEM:
<the problem>
SOLUTION:
<a clear worked solution, step by step>
ANSWER: <the final answer only>"""
NOTES_SYSTEM = """You are a teacher. Below are a student's attempts at practice problems: what it answered, whether it
was right, the hint it got and the worked solution. Write STUDY NOTES for this student: at most 5 short bullet points
on its recurring mistakes and exactly how to avoid them next time. General habits only; no answers to specific
problems. Reply with the bullets only."""
AREAS = {"reasoning": "multi-step reasoning, logic puzzles, spotting contradictions and false premises",
         "coding": "reading, writing and debugging short Python functions (explain in words; answer with a value)",
         "research": "judging sources, saying 'not stated' when information is missing, never inventing facts",
         "memory": "keeping track of facts given earlier in a long text and applying a rule to a new case",
         "retention": "keeping track of facts given earlier in a long text",
         "generalization": "applying a rule you just learned to a new, differently worded case"}


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _read(p: Path, default=None):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return default


def _write(p: Path, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")


def _append(p: Path, rec: dict):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _jsonl(p: Path) -> list[dict]:
    try:
        return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    except OSError:
        return []


def provider_of(name: str) -> str:
    if name.startswith(("groq:", "openrouter:")):
        return name.split(":")[0]
    if "(untrained)" in name or name.startswith("local"):
        return "local"
    return "gemini"


# ---- leak check -----------------------------------------------------------------------------------------------
def leaks(hint: str, it: dict) -> bool:
    """True if the hint gives the answer (or code) away."""
    h = hint or ""
    if it["grade"] == "code":
        return "```" in h or bool(re.search(r"\bdef \w+\(|\breturn\b|\blambda\b", h))
    ans = eb._norm(it["answer"])
    if not ans:
        return False
    norm = eb._norm(h)
    if ans in eb._norm(it.get("prompt", "")):
        # the answer also appears in the question (a number or a name from it): mentioning it is not a leak;
        # stating it AS the answer is
        a = re.escape(ans)
        return bool(re.search(rf"(ANSWER|ANSWER IS|SHOULD BE|CORRECT (ANSWER|RESULT) IS|=)\s*:?\s*\**\s*{a}(?![\w.])", norm)
                    or re.search(rf"{a}\s*(IS|WAS) (THE )?(CORRECT|RIGHT) ANSWER", norm))
    if re.fullmatch(r"-?\d+(\.\d+)?", ans):
        return bool(re.search(rf"(?<![\d.]){re.escape(ans)}(?![\d.])", norm))
    if len(ans) <= 2:
        return bool(re.search(rf"\b{re.escape(ans)}\b", norm)) and len(norm.split()) < 4
    return ans in norm


def hint_for(teacher_call, it: dict, prev: str) -> str:
    return teacher_call(HINT_SYSTEM, f"QUESTION:\n{it['prompt']}\n\nTHE STUDENT'S WRONG ANSWER:\n{prev[:3000]}")


# ---- tryout -------------------------------------------------------------------------------------------------------
def tryout_items(seed: int, n: int) -> list[dict]:
    """Fresh code-graded questions, a spread over the skills (never the private permanent set)."""
    r = random.Random(seed)
    gens = [g for g in eb.FRESH if not (SKIP_PANEL and eb.make(g, 1)["grade"] == "panel")]
    out = []
    while len(out) < n:
        r.shuffle(gens)
        for g in gens[: n - len(out)]:
            it = eb.make(g, r.getrandbits(48))
            it.update(id=f"t{len(out) + 1}-{g}", gen=g)
            out.append(it)
    return out


def _grade(it: dict, text: str) -> bool | None:
    from .evals import grade
    ok, _ = grade(it, text)
    return ok


def tryout(*, student_calls: dict, teacher_calls: dict, seed: int | None = None, store: Path = STORE,
           deadline_s: float = 50 * 60, pace=True) -> dict:
    """student_calls / teacher_calls: {name: fn(system, user) -> text}. Returns and saves the tryout record."""
    t_end = time.time() + deadline_s
    seed = seed if seed is not None else int(hashlib.sha256(f"tryout-{_now():%Y-%m-%d}".encode()).hexdigest()[:12], 16)
    from .evals import SYSTEM as STUDENT_SYSTEM
    rec = {"id": f"{_now():%Y-%m-%dT%H%M}", "seed": seed, "candidates": {t: CANDIDATES.get(t, {}) for t in teacher_calls},
           "excluded": EXCLUDED, "students": {}, "teachers": {}, "started": _now().isoformat(timespec="seconds")}

    n_calls = [0]
    t_start = time.time()
    sizes = {st: ITEMS["local" if provider_of(st) == "local" else "cloud"] for st in student_calls}
    if pace:   # real runs: check BEFORE starting that a sound tryout fits the time (hive/dispatch.py preflight)
        from . import dispatch
        T = len(teacher_calls)
        n = sum(sizes.values())
        m0 = dispatch.measured("teacher-tryout")
        wr = m0.get("wrong_rate") or 0.5
        need = math.ceil(MIN_HINTS / max(wr, 0.05))
        plan = dispatch.preflight("teacher-tryout", n=n, min_n=min(need, n), time_limit_s=deadline_s,
                                  calls_for=lambda k, m: k * (1 + (m.get("wrong_rate") or 0.5) * (1 + 2 * T)) + T * 8)
        rec["preflight"] = plan
        if not plan["max_n"]:
            cf = lambda k, m: k * (1 + (m.get("wrong_rate") or 0.5) * (1 + 2 * T)) + T * 8  # noqa: E731
            mins = cf(need, plan["measured"]) * plan["measured"]["s_per_call"] / 60 / dispatch.MARGIN
            rec["refused"] = (f"would not fit: {need} questions are needed for {MIN_HINTS} hints, about {mins:.0f} "
                              f"minutes, but only {deadline_s / 60:.0f} were given. Nothing was run.")
            rec["ranking"], rec["finished"] = [], _now().isoformat(timespec="seconds")
            save_tryout(rec, store)
            return rec
        if not plan["fits"]:   # shrink every student's share in proportion
            scale = plan["max_n"] / n
            sizes = {st: max(1, int(k * scale)) for st, k in sizes.items()}

    def call(fn, name, system, user):
        n_calls[0] += 1
        if pace:
            time.sleep(PACE_S.get(provider_of(name), 0))
        for attempt in (1, 2):
            try:
                return fn(system, user) or "", None
            except Exception as e:  # noqa: BLE001 - recorded, never counted as a wrong answer
                err = f"{type(e).__name__}: {str(e)[:200]}"
                if attempt == 1 and ("429" in err or "rate" in err.lower()) and pace:
                    time.sleep(65)
                    continue
                return None, err
        return None, "unreachable"

    # first, the teachers' own accuracy on the same questions (do they know the material?); it is cheap and
    # a ranking is not sound without it, so it must never be the part the time runs out on
    for t, tfn in teacher_calls.items():
        right = asked = 0
        for s in student_calls:
            items = tryout_items(seed + list(student_calls).index(s), sizes[s])
            for it in items[:8]:
                if time.time() > t_end:
                    break
                text, err = call(tfn, t, STUDENT_SYSTEM, it["prompt"])
                if not err:
                    asked += 1
                    right += bool(_grade(it, text))
        rec["teachers"][t] = {"own_right": right, "own_asked": asked}
    for s, sfn in student_calls.items():
        n = sizes[s]
        items = tryout_items(seed + len(rec["students"]), n)
        srec = {"items": [], "wrong": 0, "control_fixed": 0}
        for it in items:
            if time.time() > t_end:
                break
            text, err = call(sfn, s, STUDENT_SYSTEM, it["prompt"])
            row = {"id": it["id"], "cat": it["cat"], "template": it["template"]}
            if err:
                row["error"] = err
            else:
                row["correct"] = bool(_grade(it, text))
                row["answer"] = text[:2500]
            srec["items"].append(row)
            if err or row["correct"]:
                continue
            srec["wrong"] += 1
            # control: try again with no hint
            t2, e2 = call(sfn, s, STUDENT_SYSTEM, RETRY.format(prev=text[:2500], hint="", q=it["prompt"]))
            row["control_fixed"] = bool(not e2 and _grade(it, t2))
            srec["control_fixed"] += row["control_fixed"]
            row["teachers"] = {}
            for t, tfn in teacher_calls.items():
                if time.time() > t_end:
                    break
                hint, he = call(tfn, t, HINT_SYSTEM, f"QUESTION:\n{it['prompt']}\n\nTHE STUDENT'S WRONG ANSWER:\n{text[:3000]}")
                tr = {"hint": (hint or "")[:1500]}
                if he:
                    tr["error"] = he
                elif leaks(hint, it):
                    tr["leaked"], tr["fixed"] = True, False
                else:
                    t3, e3 = call(sfn, s, STUDENT_SYSTEM, RETRY.format(prev=text[:2500], hint=f"YOUR TEACHER'S HINT:\n{hint}\n\n", q=it["prompt"]))
                    tr["fixed"] = bool(not e3 and _grade(it, t3))
                    if e3:
                        tr["student_error"] = e3
                row["teachers"][t] = tr
        rec["students"][s] = srec

    rec["ranking"] = rank(rec)
    rec["finished"] = _now().isoformat(timespec="seconds")
    if pace:   # measured speed for the next pre-flight check
        from . import dispatch
        done = sum(len(v["items"]) for v in rec["students"].values())
        wrong = sum(v["wrong"] for v in rec["students"].values())
        dispatch.record_job("teacher-tryout", calls=n_calls[0], seconds=time.time() - t_start,
                            planned=sum(sizes.values()), done=done, wrong_rate=round(wrong / done, 3) if done else None)
    save_tryout(rec, store)
    return rec


def rank(rec: dict) -> list[dict]:
    rows = []
    for t, own in rec["teachers"].items():
        taught = fixed = leaked = errors = control = 0
        for srec in rec["students"].values():
            for row in srec["items"]:
                tr = row.get("teachers", {}).get(t)
                if tr is None:
                    continue
                if "error" in tr or "student_error" in tr:
                    errors += 1
                    continue
                taught += 1
                fixed += bool(tr.get("fixed"))
                leaked += bool(tr.get("leaked"))
                control += bool(row.get("control_fixed"))
        gain = (fixed - control) / taught if taught else None
        rows.append({"teacher": t, "hints": taught, "fixed": fixed, "fixed_without_hint": control, "leaked": leaked,
                     "errors": errors, "teaching_gain": None if gain is None else round(gain, 3),
                     "fix_rate": round(fixed / taught, 3) if taught else None,
                     "leak_rate": round(leaked / taught, 3) if taught else None,
                     "own_accuracy": round(own["own_right"] / own["own_asked"], 3) if own["own_asked"] else None,
                     "eligible": bool(taught >= MIN_HINTS and leaked / taught <= LEAK_MAX and own["own_asked"] >= MIN_OWN
                                      and own["own_right"] / own["own_asked"] >= OWN_MIN)})
    rows.sort(key=lambda r: (not r["eligible"], -(r["teaching_gain"] if r["teaching_gain"] is not None else -9),
                             -(r["own_accuracy"] or 0)))
    return rows


def save_tryout(rec: dict, store: Path = STORE):
    p = store / "tryouts" / f"{rec['id']}.json"
    if p.exists():                       # results are never overwritten
        p = p.with_name(f"{rec['id']}-{int(time.time())}.json")
    _write(p, rec)
    picked = [r for r in rec["ranking"] if r["eligible"]][:2]
    if len(picked) == 2:
        prev = _read(store / "teachers.json", {}) or {}
        hist = prev.get("history", [])
        if prev.get("teachers"):
            hist.append({k: prev[k] for k in ("teachers", "since", "evidence") if k in prev})
        _write(store / "teachers.json", {"teachers": [r["teacher"] for r in picked], "since": rec["finished"],
                                         "evidence": f"registry/teachers/tryouts/{p.name}", "scores": picked,
                                         "how": "highest teaching gain in the tryout (hint fixes minus no-hint fixes)",
                                         "history": hist})
    report = tryout_report(rec)
    out = (DOCS if store == STORE else store) / f"TRYOUT-{rec['id']}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report)


def tryout_report(rec: dict) -> str:
    L = [f"# Teacher tryout {rec['id']}", "",
         "Which open, unrestricted model helps weaker members fix their own mistakes best? Each candidate wrote hints "
         "(never the answer) for the same wrong answers; the student retried. Credit = fixes with the hint minus "
         "fixes from simply retrying with no hint.", "",
         "| Rank | Teacher | Licence | Teaching gain | Fixed with hint | Fixed with no hint | Leaked answer | Own accuracy | Eligible |",
         "|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rec["ranking"], 1):
        lic = CANDIDATES.get(r["teacher"], {}).get("licence", "?")
        pct = lambda v: "-" if v is None else f"{v * 100:.0f}%"
        L.append(f"| {i} | {r['teacher']} | {lic} | {pct(r['teaching_gain'])} | {r['fixed']}/{r['hints']} | "
                 f"{r['fixed_without_hint']}/{r['hints']} | {r['leaked']} | {pct(r['own_accuracy'])} | "
                 f"{'yes' if r['eligible'] else 'no'} |")
    L += ["", "## Students", ""]
    for s, srec in rec["students"].items():
        n = len(srec["items"])
        right = sum(1 for x in srec["items"] if x.get("correct"))
        L.append(f"- {s}: {right}/{n} right at first; {srec['wrong']} wrong answers taught; "
                 f"{srec['control_fixed']} fixed by retrying with no hint.")
    L += ["", "## Not candidates", ""] + [f"- {k}: {v}" for k, v in rec["excluded"].items()]
    L += ["", f"Seed {rec['seed']} (the same seed rebuilds every question). Raw record: "
          f"registry/teachers/tryouts/{rec['id']}.json", ""]
    return "\n".join(L)


# ---- callers ----------------------------------------------------------------------------------------------------
def cloud_call(name: str, max_tokens: int = 2500):
    from .evals import provider
    p = provider(name)
    return lambda system, user: p.complete(system, user, max_tokens=max_tokens, role="teach").text


def local_call(models_dir: Path | None):
    from . import apprentice, seats
    base = seats.model_path(apprentice.FOUNDATION) or (models_dir and next(Path(models_dir).glob("**/*SmolLM3*.gguf"), None))
    if not base:
        return None
    m = seats.LocalModel(apprentice.FOUNDATION, base, n_ctx=4096)
    return lambda system, user: m.complete(system, user, max_tokens=700, role="teach").text


def current(store: Path = STORE) -> list[str]:
    return (_read(store / "teachers.json", {}) or {}).get("teachers", [])


# ---- study notes (read by hive/work.py and hive/evals.py) -------------------------------------------------------
def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9.-]+", "_", name.lower()).strip("_")


def notes_for(name: str, store: Path = STORE) -> tuple[str, str | None]:
    """(text, version) of a member's study notes, or ("", None)."""
    try:
        text = (store / "notes" / f"{_slug(name)}.md").read_text().strip()
    except OSError:
        return "", None
    body = "\n".join(x for x in text.splitlines() if not x.startswith("#")).strip()
    return body, hashlib.sha256(body.encode()).hexdigest()[:10]


def with_notes(system: str, name: str) -> str:
    body, _ = notes_for(name)
    return f"{system}\n\nYOUR STUDY NOTES (from your teachers; habits to keep in mind):\n{body}" if body else system


# ---- lessons ----------------------------------------------------------------------------------------------------
def parse_problem(text: str) -> dict | None:
    m = re.search(r"PROBLEM:\s*(.+?)\s*SOLUTION:\s*(.+?)\s*ANSWER:\s*(.+)", text or "", re.S)
    if not m:
        return None
    ans = m.group(3).strip().splitlines()[0].strip()
    return {"problem": m.group(1).strip(), "solution": m.group(2).strip(), "answer": ans} if ans else None


def weakest(member: str, board: dict | None, k: int = 2) -> list[str]:
    s = ((board or {}).get("models") or {}).get(member, {}).get("scores") or {}
    cats = [c for c in AREAS if c in s and isinstance(s[c], (int, float))]
    cats.sort(key=lambda c: s[c])
    return (cats or ["reasoning", "research"])[:k]


def lesson(member: str, area: str, a_call, b_call, m_call, *, a_name: str, b_name: str, pace=True) -> dict:
    """One checked lesson. Returns the record (status: taught | unchecked | error)."""
    from .evals import SYSTEM as STUDENT_SYSTEM
    sl = (lambda n: time.sleep(PACE_S.get(provider_of(n), 0))) if pace else (lambda n: None)
    rec = {"member": member, "area": area, "writer": a_name, "checker": b_name, "at": _now().isoformat(timespec="seconds")}
    try:
        sl(a_name)
        prob = parse_problem(a_call(WRITE_SYSTEM.format(area=AREAS.get(area, area)), "Write the problem now."))
        if not prob:
            return rec | {"status": "unchecked", "why": "writer's reply was not in the required form"}
        sl(b_name)
        check = b_call(STUDENT_SYSTEM, f"{prob['problem']}\n{eb.ANSWER_RULE}")
        it = {"grade": "exact", "answer": prob["answer"], "cat": area, "template": "lesson"}
        if not eb.grade_exact(it, check)[0]:
            return rec | {"status": "unchecked", "why": "the second teacher reached a different answer", "problem": prob["problem"]}
        rec.update(problem=prob["problem"], solution=prob["solution"], answer=prob["answer"])
        sl(member)
        first = m_call(with_notes(STUDENT_SYSTEM, member), f"{prob['problem']}\n{eb.ANSWER_RULE}")
        rec["first_right"] = bool(eb.grade_exact(it, first)[0])
        rec["first_answer"] = first[:2000]
        if not rec["first_right"]:
            sl(a_name)
            hint = a_call(HINT_SYSTEM, f"QUESTION:\n{prob['problem']}\n\nTHE STUDENT'S WRONG ANSWER:\n{first[:3000]}")
            rec["hint"] = hint[:1500]
            if not leaks(hint, it):
                sl(member)
                second = m_call(with_notes(STUDENT_SYSTEM, member),
                                RETRY.format(prev=first[:2500], hint=f"YOUR TEACHER'S HINT:\n{hint}\n\n",
                                             q=f"{prob['problem']}\n{eb.ANSWER_RULE}"))
                rec["fixed_with_hint"] = bool(eb.grade_exact(it, second)[0])
            else:
                rec["hint_leaked"] = True
        rec["status"] = "taught"
    except Exception as e:  # noqa: BLE001 - one failed lesson never stops the others
        rec.update(status="error", error=f"{type(e).__name__}: {str(e)[:200]}")
    return rec


def members(board: dict | None) -> list[str]:
    """Everyone the tests have scored (seat members, observers, cloud members), minus controls and the teachers."""
    from .evals import CONTROLS
    names = list(((board or {}).get("models") or {}).keys())
    return [n for n in names if n not in CONTROLS]


def lessons_due(store: Path = STORE) -> bool:
    last = (_read(store / "state.json", {}) or {}).get("last_lessons")
    return last != _now().strftime("%Y-%m-%d")


def daily_lessons(*, store: Path = STORE, board: dict | None = None, deadline_s: float = 8 * 60, calls=None) -> dict:
    """The day's lessons. calls(name) -> fn(system, user) -> text (default: the real models). Never raises."""
    out = {"lessons": 0, "taught": 0, "unchecked": 0, "errors": 0, "notes": 0, "skipped": None}
    try:
        tt = current(store)
        if len(tt) < 2:
            out["skipped"] = "no teachers assigned yet (run the tryout first)"
            return out
        if board is None:
            from .evals import STORE as ESTORE
            board = _read(ESTORE / "scoreboard.json")
        calls = calls or (lambda n: cloud_call(n, 2000))
        end = time.time() + deadline_s
        state = _read(store / "state.json", {}) or {}
        start = state.get("next_member", 0)
        mem = [m for m in members(board) if m not in tt and provider_of(m) != "local"]
        if not mem:
            out["skipped"] = "no scored members yet"
            return out
        order = mem[start % len(mem):] + mem[: start % len(mem)]
        a_fn, b_fn = calls(tt[0]), calls(tt[1])
        done = 0
        openrouter_used = 0
        for m in order:
            if time.time() > end:
                break
            if provider_of(m) == "openrouter":
                if openrouter_used >= 2:          # OpenRouter's free models share one small daily allowance
                    continue
                openrouter_used += 1
            m_fn = calls(m)
            recs = []
            for i, area in enumerate(weakest(m, board, LESSONS_PER_MEMBER)):
                w, c = (tt[0], tt[1]) if i % 2 == 0 else (tt[1], tt[0])
                wf, cf = (a_fn, b_fn) if i % 2 == 0 else (b_fn, a_fn)
                r = lesson(m, area, wf, cf, m_fn, a_name=w, b_name=c)
                recs.append(r)
                _append(store / "lessons.jsonl", r)
                out["lessons"] += 1
                out[{"taught": "taught", "unchecked": "unchecked"}.get(r["status"], "errors")] += 1
            taught = [r for r in recs if r["status"] == "taught"]
            if taught and write_notes(m, taught, a_fn, store):
                out["notes"] += 1
            done += 1
        state.update(last_lessons=_now().strftime("%Y-%m-%d"), next_member=start + done)
        _write(store / "state.json", state)
    except Exception as e:  # noqa: BLE001
        out["error"] = f"{type(e).__name__}: {str(e)[:200]}"
    return out


def write_notes(member: str, taught: list[dict], teacher_fn, store: Path = STORE) -> bool:
    hist = [r for r in _jsonl(store / "lessons.jsonl") if r.get("member") == member and r.get("status") == "taught"][-8:]
    lines = []
    for r in hist or taught:
        lines.append(f"PROBLEM ({r['area']}): {r['problem'][:800]}\nSTUDENT ANSWERED: {r.get('first_answer', '')[-400:]}\n"
                     f"RIGHT: {r.get('first_right')}\nHINT: {r.get('hint', '-')}\nWORKED SOLUTION: {r['solution'][:800]}")
    try:
        text = teacher_fn(NOTES_SYSTEM, "\n\n---\n\n".join(lines)).strip()
    except Exception:  # noqa: BLE001
        return False
    bullets = [x for x in text.splitlines() if x.strip().startswith(("-", "*", "•"))][:5]
    if not bullets:
        return False
    body = "\n".join(bullets)[:1500]
    p = store / "notes" / f"{_slug(member)}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"# Study notes for {member}\n\n{body}\n")
    _append(store / "notes" / "history.jsonl", {"member": member, "at": _now().isoformat(timespec="seconds"),
                                                "version": hashlib.sha256(body.encode()).hexdigest()[:10], "notes": body})
    return True


def training_examples(store: Path = STORE) -> list[dict]:
    """Checked lessons as chat examples (problem -> teacher's worked solution). Teachers are Apache/MIT models."""
    out = []
    for r in _jsonl(store / "lessons.jsonl"):
        if r.get("status") == "taught" and r.get("writer") in CANDIDATES:
            out.append({"messages": [{"role": "user", "content": f"{r['problem']}\n{eb.ANSWER_RULE}"},
                                     {"role": "assistant", "content": f"{r['solution']}\nANSWER: {r['answer']}"}],
                        "source": f"lesson {r['at']} by {r['writer']}, checked by {r['checker']}"})
    return out


# ---- CLI ----------------------------------------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="hive.teachers")
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tryout")
    t.add_argument("--models-dir", default=None)
    t.add_argument("--minutes", type=float, default=50)
    sub.add_parser("lessons")
    sub.add_parser("status")
    a = ap.parse_args(argv)
    if a.cmd == "tryout":
        students = {}
        for s in STUDENTS:
            if provider_of(s) == "local":
                fn = local_call(Path(a.models_dir) if a.models_dir else None)
                if fn:
                    students[s] = fn
            else:
                students[s] = cloud_call(s)
        teachers = {c: cloud_call(c) for c in CANDIDATES}
        rec = tryout(student_calls=students, teacher_calls=teachers, deadline_s=a.minutes * 60)
        print(json.dumps(rec["ranking"], indent=1))
        return 0
    if a.cmd == "lessons":
        print(json.dumps(daily_lessons(), indent=1))
        return 0
    print(json.dumps({"teachers": current(), "lessons_due": lessons_due()}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
