"""Training-effectiveness tests: is the hive really getting better? (creator's directive, 2026-12-11)

Three times a day (6:00, 14:00 and 22:00, US Central time) every hive member that can be reached answers a set of
test questions (hive/evalbank.py), graded by code or by a blind panel of OTHER models. Results are kept forever,
compared with the original baseline, the previous test, the previous day and the previous week, and a report is
written after every test. Nothing is reported as better unless the numbers show it beyond chance.

    python -m hive.evals run [--slot auto|morning|afternoon|evening|manual] [--local]   # one full test
    python -m hive.evals report RUN_ID      # rewrite one report
    python -m hive.evals weekly             # the weekly training analysis
    python -m hive.evals scoreboard         # rebuild docs/evals/SCOREBOARD.md and the charts

Honesty rules built in (directive §§5, 8, 11):
  - Unseen questions: every fresh question is generated from a new random seed at test time. The permanent private
    set (same questions every time, to measure retention) lives in private storage, not in the repository; its
    fingerprint is frozen in registry/evals/bank.json and a changed set is refused, never silently used.
  - Independent grading: exact answers and code are checked by this program (code runs against hidden tests in a
    separate process). Creativity is scored blind by at least two models of a DIFFERENT family from the answerer;
    nobody grades their own answer. Claude and Manus never grade.
  - Results are append-only: a run file is never overwritten, the baseline is written once per model and never
    changed, and failed results stay. Missed and skipped tests are recorded.
  - Fair comparisons: the hive's scores are compared only over the members tested in both runs.
  - Changes are called "improved" or "declined" only when the difference is larger than chance (two-proportion
    test, 95%); otherwise "no measurable change".
  - Free only: tests use at most EVAL_SHARE of each model's free daily requests, so the hive's real work keeps the
    rest; a model whose share is too small is tested in rotation, and the report says so. A monthly minute budget
    keeps the scheduled machine inside GitHub's free minutes.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import math
import os
import random
import re
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from zoneinfo import ZoneInfo

from . import evalbank as eb

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "registry" / "evals"
DOCS = ROOT / "docs" / "evals"
TZ = ZoneInfo("America/Chicago")          # the creator's time zone (asked 2026-12-11)
SLOTS = {6: "morning", 14: "afternoon", 22: "evening"}
SLOT_WINDOW_H = 3                         # GitHub may start a scheduled job late; later than this counts as off-slot
EVAL_SHARE = 0.2                          # most of each free daily allowance stays for the hive's real work
DEFAULT_RPD = {"gemini": 100, "groq": 1000, "openrouter": 50, "local": 10 ** 6}   # unknown limits: assume low
POOLED = {"openrouter": 50}               # OpenRouter's free models share one daily allowance per account
CALL_TIMEOUT_S = 150
PACE_S = {"gemini": 7.0, "openrouter": 4.0, "groq": 2.5, "local": 0.0}   # stay under each free per-minute limit
RUN_DEADLINE_S = 11 * 60                  # cloud part of a run; local models get their own time on --local runs
EVAL_BUDGET_MIN = 1100                    # GitHub minutes a month for tests (measured: ~10 min a day run, ~22 min evening)
SHARED_CAP_MIN = 1800                     # tests are skipped if runner + tests would pass this (2,000 free; the
                                          # backup guard keeps the rest); the runner checks the same total
PRIVATE_REPO, PRIVATE_BANK = "Kory9366/youeye-storage", "evals/private-bank.json"
FIXED_GENS = ["multistep", "ordering", "read", "sources", "recall", "transfer"]
VARIANTS_PER_RUN = 3
REVISION_ITEMS = 3
# Members whose free share allows a full test less than every SHORT_AFTER runs take a shorter, fixed form instead,
# always the same one, so their own results stay comparable over time (OpenRouter's free models share 50 a day).
SHORT_AFTER = 6
SHORT_FORM = ["fresh-multistep", "fresh-ordering", "fresh-write", "fresh-sources", "fresh-recall", "fixed-1",
              "fixed-4", "fixed-5"]
CATS = ["reasoning", "coding", "research", "memory", "creativity", "collaboration", "efficiency", "retention",
        "generalization"]
LABELS = {"reasoning": "Reasoning", "coding": "Coding", "research": "Research", "memory": "Memory",
          "creativity": "Creativity", "collaboration": "Collaboration", "efficiency": "Efficiency",
          "retention": "Training retention", "generalization": "Generalization", "overall": "Overall capability"}
SYSTEM = ("You are taking a skills test. Answer the question as well as you can. Do not ask questions back. "
          "Follow the answer format exactly.")
NEVER_GRADE = ("claude", "anthropic", "manus")


# ---- time and slots -----------------------------------------------------------------------------------------------
def _now() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


def slot_for(t: dt.datetime) -> tuple[str | None, str]:
    """(slot name or None if off-slot, local date) for a UTC time."""
    loc = t.astimezone(TZ)
    for h, name in SLOTS.items():
        start = loc.replace(hour=h, minute=0, second=0, microsecond=0)
        if dt.timedelta(0) <= loc - start <= dt.timedelta(hours=SLOT_WINDOW_H):
            return name, start.date().isoformat()
    return None, loc.date().isoformat()


def expected_slots(since: dt.datetime, until: dt.datetime) -> list[tuple[str, str]]:
    out, day = [], since.astimezone(TZ).date()
    while day <= until.astimezone(TZ).date():
        for h, name in SLOTS.items():
            t = dt.datetime(day.year, day.month, day.day, h, tzinfo=TZ)
            if since < t.astimezone(dt.UTC) + dt.timedelta(hours=SLOT_WINDOW_H) and t.astimezone(dt.UTC) < until - dt.timedelta(hours=SLOT_WINDOW_H):
                out.append((day.isoformat(), name))
        day += dt.timedelta(days=1)
    return out


# ---- storage (append-only) ----------------------------------------------------------------------------------------
def _read(p: Path, default=None):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return default


def _append(p: Path, rec: dict):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _jsonl(p: Path) -> list[dict]:
    try:
        return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    except OSError:
        return []


def write_once(p: Path, data) -> bool:
    """Results are never overwritten: a second write to the same file is refused."""
    if p.exists():
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    return True


def runs(store: Path = STORE) -> list[dict]:
    """Every finished run in the order it RAN. File names carry the slot's day, and a late run (the 11 Dec evening
    slot ran at 05:14 on 12 Dec) sorted before an earlier manual run, so trends and comparisons were out of order."""
    rs = [r for r in (_read(p) for p in sorted((store / "runs").glob("*.json"))) if r]
    return sorted(rs, key=lambda r: (r.get("started") or "", r.get("id") or ""))


def log_schedule(event: dict, store: Path = STORE):
    _append(store / "schedule.jsonl", {"at": _now().strftime("%Y-%m-%dT%H:%M:%SZ"), **event})


# ---- the private fixed set ----------------------------------------------------------------------------------------
def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def private_bank(store: Path = STORE, *, api=None, create: bool = True) -> dict:
    """The permanent private questions (seeds only; questions and answers are rebuilt from them). Kept in private
    storage, never in the repository. Created once; afterwards its fingerprint must match the frozen record."""
    frozen = _read(store / "bank.json")
    bank = None
    try:
        from huggingface_hub import HfApi, hf_hub_download
        api = api or HfApi()
        bank = _read(Path(hf_hub_download(PRIVATE_REPO, PRIVATE_BANK, repo_type="dataset")))
    except Exception:  # noqa: BLE001 - missing file or no access: handled below
        bank = None
    if bank is None:
        if frozen:
            raise RuntimeError("the private test set is recorded but cannot be read from private storage; "
                               "tests that need it are not run (never replaced silently)")
        if not create:
            raise RuntimeError("no private test set yet")
        bank = {"created": _now().strftime("%Y-%m-%dT%H:%M:%SZ"),
                "items": [{"id": f"fixed-{i + 1}", "gen": g, "seed": secrets.randbits(48)} for i, g in enumerate(FIXED_GENS)]}
        api.upload_file(path_or_fileobj=json.dumps(bank, indent=1).encode(), path_in_repo=PRIVATE_BANK,
                        repo_id=PRIVATE_REPO, repo_type="dataset", commit_message="Hive tests: permanent private set")
        write_once(store / "bank.json", {"sha256": _sha(bank), "created": bank["created"], "items": len(bank["items"]),
                                          "where": f"private storage ({PRIVATE_BANK})"})
        frozen = _read(store / "bank.json")
    if frozen and frozen["sha256"] != _sha(bank):
        raise RuntimeError("the private test set's fingerprint does not match the frozen record: refusing to use a "
                           "changed test set")
    # the questions are rebuilt from the seeds by hive/evalbank.py: if that code changed what they say, the
    # permanent set is no longer the same test, so it is refused (a new set would need the creator's approval)
    qsha = _sha([{k: eb.make(b["gen"], b["seed"])[k] for k in ("prompt", "answer", "tests")} for b in bank["items"]])
    if store == STORE or (store / "bank-questions.json").exists():
        write_once(store / "bank-questions.json", {"sha256": qsha, "frozen": _now().strftime("%Y-%m-%dT%H:%M:%SZ")})
        if (_read(store / "bank-questions.json") or {}).get("sha256") != qsha:
            raise RuntimeError("the permanent questions are no longer the same (the question generator changed): "
                               "refusing to use them; the creator decides whether to start a new permanent set")
    return bank


# ---- who is tested ------------------------------------------------------------------------------------------------
def family(name: str) -> str:
    n = name.lower()
    for f in ("gemini", "gemma", "gpt-oss", "qwen", "nemotron", "llama", "mistral", "phi", "granite", "smollm",
              "apprentice", "olmo", "lfm", "allam", "flint", "muse", "internlm", "deepseek"):
        if f in n:
            return "gemini" if f == "gemma" else ("smollm" if f == "apprentice" else f)
    return n


def provider_of(name: str) -> str:
    if name.startswith(("groq:", "openrouter:")):
        return name.split(":", 1)[0]
    if name.startswith(("gemini", "gemma")):
        return "gemini"
    return "local"


LEARNED = STORE / "learned_limits.json"


def daily_limit(name: str, limits: dict) -> int:
    """Known free requests a day; lowered when a test ran into the model's limit (registry/evals/learned_limits.json)."""
    base = int((limits.get(name) or {}).get("requests_per_day") or DEFAULT_RPD[provider_of(name)])
    learned = (_read(LEARNED, {}) or {}).get(name)
    return min(base, learned) if learned else base


def learn_limit(name: str, limits: dict, path: Path | None = None):
    """A test hit this model's free limit: assume half the allowance from now on (never below 10)."""
    path = path or LEARNED
    d = _read(path, {}) or {}
    d[name] = max(10, daily_limit(name, limits) // 2)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")


def calls_per_test(form: str = "full") -> int:
    return len(SHORT_FORM) if form == "short" else len(eb.FRESH) + len(FIXED_GENS) + VARIANTS_PER_RUN + REVISION_ITEMS


def forms(names: list[str], limits: dict, latency: dict | None = None) -> dict[str, str]:
    """Short form for members whose free share is too small for a full test every SHORT_AFTER runs, or who are too
    slow to finish a full test inside the run's time (their measured answer time, hive.pool)."""
    full = rotation(names, limits, "full")
    latency = latency if latency is not None else pool_latency()
    return {n: "short" if full[n] > SHORT_AFTER
            or (latency.get(n) or 0) * 3 * calls_per_test() > RUN_DEADLINE_S else "full" for n in names}


def pool_latency() -> dict:
    """Seconds a member took on its last live check (hive.pool), as a rough guide to its answer time."""
    try:
        from .pool import load
        return {r["id"]: r.get("latency_s") or r.get("seconds") for r in load()}
    except Exception:  # noqa: BLE001
        return {}


def schedule(names: list[str], limits: dict, latency: dict | None = None) -> tuple[dict[str, str], dict[str, int]]:
    """(form per member, every how many runs it is tested)."""
    f = forms(names, limits, latency)
    every = {}
    for form in ("full", "short"):
        grp = [n for n in names if f[n] == form]
        every.update(rotation(grp, limits, form))
    return f, every


def rotation(names: list[str], limits: dict, form: str = "full") -> dict[str, int]:
    """Every how many runs each model can be tested within EVAL_SHARE of its free daily requests (1 = every run)."""
    need, out = calls_per_test(form), {}
    pooled: dict[str, list[str]] = {}
    for n in names:
        p = provider_of(n)
        if p in POOLED and not (limits.get(n) or {}).get("requests_per_day"):
            pooled.setdefault(p, []).append(n)
            continue
        per_run = daily_limit(n, limits) * EVAL_SHARE / len(SLOTS)
        out[n] = max(1, math.ceil(need / max(per_run, 0.1)))
    for p, ns in pooled.items():
        per_run = POOLED[p] * EVAL_SHARE / len(SLOTS)
        every = max(1, math.ceil(need * len(ns) / max(per_run, 0.1)))
        for n in ns:
            out[n] = every
    return out


def due(name: str, every: int, run_no: int) -> bool:
    return every <= 1 or (run_no + int(hashlib.md5(name.encode()).hexdigest(), 16)) % every == 0


def roster(pool: list[dict] | None = None) -> list[str]:
    """The hive's cloud text members that last passed their live check."""
    if pool is None:
        from .pool import load
        pool = load()
    out = []
    for r in pool:
        if r.get("status") == "passed" and r.get("capability") == "text":
            out.append(r["id"])
    return out


def provider(name: str):
    from .providers import make_provider
    p = make_provider(name if provider_of(name) != "gemini" else f"gemini:{name}")
    for attr, v in (("timeout", CALL_TIMEOUT_S), ("retries", 1)):
        if hasattr(p, attr):
            setattr(p, attr, v)
    return p


# ---- grading --------------------------------------------------------------------------------------------------
RUNNER = r"""
import json, resource, sys
resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
data = json.load(open(sys.argv[1]))
env = {}
try:
    exec(data["code"], env)
    f = env[data["func"]]
except Exception as e:
    print(json.dumps({"error": f"does not load: {type(e).__name__}: {e}"[:300]})); sys.exit()
ok, fails = 0, []
for args, want in data["tests"]:
    try:
        got = f(*json.loads(json.dumps(args)))
        if got == want or (isinstance(got, tuple) and list(got) == want):
            ok += 1
        else:
            fails.append(f"{args!r} -> {got!r}, expected {want!r}"[:200])
    except Exception as e:
        fails.append(f"{args!r} -> {type(e).__name__}: {e}"[:200])
print(json.dumps({"passed": ok, "total": len(data["tests"]), "fails": fails[:3]}))
"""


def grade_code(it: dict, reply: str) -> tuple[bool | None, str]:
    """Runs the reply's function against the hidden tests in a separate, limited process (no network access is
    given; 10 s of CPU; 1 GB of memory)."""
    code = eb.extract_code(reply)
    if not code:
        return None, "no python block"
    with tempfile.TemporaryDirectory() as d:
        Path(d, "run.py").write_text(RUNNER)
        Path(d, "data.json").write_text(json.dumps({"code": code, "func": it["func"], "tests": it["tests"]}))
        try:
            p = subprocess.run([sys.executable, "-I", "run.py", "data.json"], cwd=d, capture_output=True, text=True, check=False,
                               timeout=20, env={"PATH": "/usr/bin:/bin"})
            lines = p.stdout.strip().splitlines()
            if not lines:
                return False, "crashed: " + (p.stderr.strip().splitlines() or ["no output"])[-1][:200]
            res = json.loads(lines[-1])
        except Exception as e:  # noqa: BLE001
            return False, f"did not finish: {type(e).__name__}"
    if "error" in res:
        return False, res["error"]
    return res["passed"] == res["total"], f"{res['passed']}/{res['total']} hidden tests" + (
        f"; e.g. {res['fails'][0]}" if res["fails"] else "")


def grade(it: dict, reply: str) -> tuple[bool | None, str]:
    if it["grade"] == "code":
        return grade_code(it, reply)
    return eb.grade_exact(it, reply)


PANEL_SYSTEM = """You are a strict, independent judge. You will see several anonymous answers to the same task. You do
not know who wrote them. {rubric}
Reply with JSON only: {{"scores": {{"<label>": {{"originality": n, "usefulness": n, "feasibility": n}}, ...}}}}"""


def panel_grade(task: dict, answers: dict[str, str], graders: list[str], *, seed: int, call=None) -> dict:
    """Blind scores 0-1 per answerer. Each grader sees the answers shuffled under neutral labels and never grades an
    answer from its own model family. Returns {answerer: {"score": mean, "graders": [...], "raw": {...}}}."""
    call = call or (lambda g, s, u: provider(g).complete(s, u, max_tokens=1500, role="eval-judge").text)
    r = random.Random(seed)
    got: dict[str, list[float]] = {a: [] for a in answers}
    who: dict[str, list[str]] = {a: [] for a in answers}
    for g in graders:
        if any(x in g.lower() for x in NEVER_GRADE):
            continue
        mine = [a for a in answers if family(a) != family(g) and answers[a] and len(got[a]) < 2]
        if not mine:
            continue
        r.shuffle(mine)
        labels = {f"Answer {chr(65 + i)}": a for i, a in enumerate(mine)}
        user = f"TASK:\n{task['prompt']}\n\n" + "\n\n".join(f"{lab}:\n{answers[a][:1500]}" for lab, a in labels.items())
        try:
            from .providers import extract_json
            data = extract_json(call(g, PANEL_SYSTEM.format(rubric=task["rubric"]), user)) or {}
            for lab, sc in (data.get("scores") or {}).items():
                a = labels.get(lab.strip())
                if a and isinstance(sc, dict):
                    vals = [float(sc.get(k, 0)) for k in ("originality", "usefulness", "feasibility")]
                    got[a].append(max(0.0, min(1.0, sum(vals) / 30)))
                    who[a].append(g)
        except Exception:  # noqa: BLE001, S112 - a grader failing leaves the others
            continue
    return {a: {"score": (sum(v) / len(v)) if len(v) >= 1 else None, "graders": who[a], "n_graders": len(v)}
            for a, v in got.items()}


# ---- running one model --------------------------------------------------------------------------------------------
def ask(name: str, prompt: str, *, prov=None, max_tokens: int = 2500) -> dict:
    t0 = time.time()
    try:
        p = prov or provider(name)
        from .teachers import with_notes
        rep = p.complete(with_notes(SYSTEM, name), prompt, max_tokens=max_tokens, role="eval")
        return {"text": rep.text or "", "in": rep.input_tokens, "out": rep.output_tokens, "s": round(time.time() - t0, 1)}
    except Exception as e:  # noqa: BLE001 - recorded as an error, never as a wrong answer
        return {"error": f"{type(e).__name__}: {str(e)[:240]}", "s": round(time.time() - t0, 1)}


def _limit_error(e: str) -> bool:
    s = e.lower()
    return "429" in s or "quota" in s or "rate limit" in s or "resource_exhausted" in s


def test_model(name: str, items: list[dict], *, deadline: float, prov=None, asker=None) -> list[dict]:
    """Answers every item in order; stops early at the deadline or when the model hits its free limit (the rest are
    recorded as not reached, which is not a wrong answer)."""
    asker = asker or ask
    out, stop = [], None
    if prov is None and asker is ask:
        try:
            prov = provider(name)
        except Exception as e:  # noqa: BLE001
            stop = f"could not start: {type(e).__name__}: {str(e)[:200]}"
    for it in items:
        rec = {"id": it["id"], "cat": it["cat"], "template": it["template"], "kind": it["kind"], "grade": it["grade"]}
        if stop or time.time() > deadline:
            rec["status"] = "not reached" + (f" ({stop})" if stop else " (time)")
            out.append(rec)
            continue
        if asker is ask and out:
            time.sleep(PACE_S.get(provider_of(name), 0))
        a = asker(name, it["prompt"], prov=prov) if asker is ask else asker(name, it["prompt"])
        rec.update({k: a.get(k) for k in ("in", "out", "s")})
        if "error" in a and _limit_error(a["error"]) and asker is ask:
            time.sleep(65)   # per-minute limits reset within a minute: one patient retry before giving up
            a = asker(name, it["prompt"], prov=prov)
        if "error" in a:
            rec.update(status="error", error=a["error"])
            if _limit_error(a["error"]):
                stop = "free limit reached"
        else:
            rec["status"] = "answered"
            rec["reply"] = a["text"][:4000]
            if it["grade"] != "panel":
                ok, note = grade(it, a["text"])
                rec.update(correct=bool(ok), note=note, format_ok=ok is not None)
        out.append(rec)
    return out


# ---- building a run -----------------------------------------------------------------------------------------------
def build_items(run_seed: int, bank: dict | None) -> list[dict]:
    r = random.Random(run_seed)
    items = []
    for g in eb.FRESH:
        s = r.getrandbits(48)
        it = eb.make(g, s)
        it.update(id=f"fresh-{g}", kind="fresh")
        items.append(it)
    if bank:
        for b in bank["items"]:
            it = eb.make(b["gen"], b["seed"])
            it.update(id=b["id"], kind="fixed")
            items.append(it)
        for b in r.sample(bank["items"], min(VARIANTS_PER_RUN, len(bank["items"]))):
            it = eb.make(b["gen"], r.getrandbits(48))
            it.update(id=f"variant-{b['id']}", kind="variant")
            items.append(it)
    return items


def revision_round(items: list[dict], results: dict[str, list[dict]], *, asker=None, deadline: float) -> list[dict]:
    """Collective intelligence: on fresh questions where members disagree, each member sees the others' answers
    (anonymous) and may change its own. Did disagreement lead to better answers?"""
    asker = asker or (lambda n, p: ask(n, p))
    byid = {it["id"]: it for it in items}
    cands = []
    for it in items:
        if it["kind"] != "fresh" or it["grade"] != "exact":
            continue
        ans = {n: eb.final_answer(next((x.get("reply") for x in rs if x["id"] == it["id"]), "") or "")
               for n, rs in results.items()}
        ans = {n: a for n, a in ans.items() if a}
        if len(ans) >= 3 and len({eb._norm(a) for a in ans.values()}) >= 2:
            cands.append((it["id"], ans))
    out = []
    for iid, ans in cands[:REVISION_ITEMS]:
        it = byid[iid]
        for n, mine in ans.items():
            if time.time() > deadline:
                break
            others = [a for m, a in ans.items() if m != n]
            random.Random(iid + n).shuffle(others)
            prompt = (f"{it['prompt']}\n\nYou answered: {mine}\nOther members of your team answered: "
                      + "; ".join(others) + "\nReconsider carefully. Keep your answer if you are confident it is right; "
                      "change it only if you find a mistake.\n" + eb.ANSWER_RULE)
            a = asker(n, prompt)
            if "error" in a:
                continue
            before = eb.grade_exact(it, f"ANSWER: {mine}")[0]
            after = eb.grade_exact(it, a.get("text", ""))[0]
            out.append({"id": iid, "model": n, "before": bool(before), "after": bool(after)})
    return out


# ---- scores -------------------------------------------------------------------------------------------------------
def _acc(recs: list[dict]) -> tuple[int, int]:
    """Right answers / answered questions. Provider errors (limits, timeouts) are not wrong answers: they are left
    out here and reported separately as reliability problems."""
    graded = [x for x in recs if x.get("status") == "answered" and "correct" in x]
    return sum(x["correct"] for x in graded), len(graded)


def model_scores(recs: list[dict], panel: dict | None = None, revisions: list[dict] | None = None) -> dict:
    """0-100 per category with the counts behind it ({"score", "k", "n"})."""
    out = {}
    for c in ("reasoning", "coding", "research", "memory"):
        k, n = _acc([x for x in recs if x["cat"] == c and x["kind"] == "fresh"])
        out[c] = {"score": round(100 * k / n, 1) if n else None, "k": k, "n": n}
    if panel and panel.get("score") is not None:
        out["creativity"] = {"score": round(100 * panel["score"], 1), "k": None, "n": panel["n_graders"]}
    else:
        out["creativity"] = {"score": None, "k": None, "n": 0}
    k, n = _acc([x for x in recs if x["kind"] == "fixed"])
    out["retention"] = {"score": round(100 * k / n, 1) if n else None, "k": k, "n": n}
    k, n = _acc([x for x in recs if x["kind"] == "variant"])
    out["generalization"] = {"score": round(100 * k / n, 1) if n else None, "k": k, "n": n}
    eff = [(1.0 if x.get("correct") else 0.0) * min(1.0, 400 / max(x.get("out") or 400, 1)) ** 0.5
           for x in recs if x.get("status") == "answered" and "correct" in x]
    out["efficiency"] = {"score": round(100 * sum(eff) / len(eff), 1) if eff else None, "k": None, "n": len(eff)}
    rv = [x for x in (revisions or [])]
    if rv:
        net = sum(x["after"] for x in rv) - sum(x["before"] for x in rv)
        out["collaboration"] = {"score": round(50 + 50 * net / len(rv), 1), "k": net, "n": len(rv)}
    else:
        out["collaboration"] = {"score": None, "k": None, "n": 0}
    core = [c for c in ("reasoning", "coding", "research", "memory", "retention", "generalization")
            if out[c]["score"] is not None]
    vals = [v["score"] for c, v in out.items() if v["score"] is not None]
    # an overall score from a handful of answers would rank a member unfairly: it needs most of the core skills
    out["overall"] = {"score": round(sum(vals) / len(vals), 1) if vals and len(core) >= MIN_CORE else None,
                      "k": None, "n": len(vals), "partial": len(core) < MIN_CORE}
    return out


def usage(recs: list[dict]) -> dict:
    ans = [x for x in recs if x.get("status") == "answered"]
    lat = sorted(x["s"] for x in ans if x.get("s") is not None)
    return {"calls": sum(x.get("status") in ("answered", "error") for x in recs),
            "errors": sum(x.get("status") == "error" for x in recs),
            "not_reached": sum(str(x.get("status", "")).startswith("not reached") for x in recs),
            "tokens_in": sum(x.get("in") or 0 for x in ans), "tokens_out": sum(x.get("out") or 0 for x in ans),
            "median_s": lat[len(lat) // 2] if lat else None,
            "format_misses": sum(1 for x in ans if x.get("format_ok") is False)}


def collective(items: list[dict], results: dict[str, list[dict]]) -> dict:
    """Majority vote of all members against the average and the best single member, on fresh exact questions."""
    ids = [it["id"] for it in items if it["kind"] == "fresh" and it["grade"] == "exact"]
    byid = {it["id"]: it for it in items}
    maj = ind = 0
    n = 0
    best: dict[str, int] = {}
    for iid in ids:
        rows = [(m, x) for m, rs in results.items() for x in rs if x["id"] == iid and x.get("status") == "answered"]
        if len(rows) < 2:
            continue
        n += 1
        votes: dict[str, int] = {}
        for m, x in rows:
            a = eb._norm(eb.final_answer(x.get("reply", "")) or "")
            if a:
                votes[a] = votes.get(a, 0) + 1
            best[m] = best.get(m, 0) + bool(x.get("correct"))
        top = max(votes.items(), key=lambda kv: kv[1])[0] if votes else ""
        maj += bool(eb.grade_exact(byid[iid], f"ANSWER: {top}")[0]) if top else 0
        ind += sum(bool(x.get("correct")) for _, x in rows) / len(rows)
    if not n:
        return {"questions": 0}
    return {"questions": n, "majority_pct": round(100 * maj / n, 1), "average_member_pct": round(100 * ind / n, 1),
            "best_member_pct": round(100 * max(best.values()) / n, 1) if best else None,
            "best_member": max(best, key=best.get) if best else None}


MIN_CORE = 4
CONTROLS = ("foundation (untrained)",)   # tested for comparison only; not hive members, never in the hive's scores


def hive_scores(models: dict[str, dict], names: list[str] | None = None) -> dict:
    """The hive's scores, pooled over the given members (counts are added, so the result can be tested for chance)."""
    names = [n for n in (names or list(models)) if n in models and n not in CONTROLS]
    out = {}
    for c in CATS:
        ks = [models[n]["scores"][c] for n in names if models[n]["scores"].get(c, {}).get("score") is not None]
        if not ks:
            out[c] = {"score": None, "k": None, "n": 0}
        elif all(x["k"] is not None and x["n"] for x in ks) and c not in ("collaboration",):
            k, n = sum(x["k"] for x in ks), sum(x["n"] for x in ks)
            out[c] = {"score": round(100 * k / n, 1), "k": k, "n": n}
        else:
            out[c] = {"score": round(sum(x["score"] for x in ks) / len(ks), 1), "k": None, "n": len(ks),
                      "sd": round(_sd([x["score"] for x in ks]), 1)}
    vals = [out[c]["score"] for c in CATS if out[c]["score"] is not None]
    out["overall"] = {"score": round(sum(vals) / len(vals), 1) if vals else None, "k": None, "n": len(vals),
                      "sd": round(_sd(vals), 1)}
    return out


def _sd(v: list[float]) -> float:
    if len(v) < 2:
        return 0.0
    m = sum(v) / len(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


def change(a: dict | None, b: dict | None) -> tuple[str, float | None]:
    """Compare score b (now) with a (then): 'improved' / 'declined' only if beyond chance (95%)."""
    if not a or not b or a.get("score") is None or b.get("score") is None:
        return "no data", None
    d = round(b["score"] - a["score"], 1)
    if a.get("k") is not None and b.get("k") is not None and a.get("n") and b.get("n"):
        p1, p2 = a["k"] / a["n"], b["k"] / b["n"]
        p = (a["k"] + b["k"]) / (a["n"] + b["n"])
        se = math.sqrt(max(p * (1 - p) * (1 / a["n"] + 1 / b["n"]), 1e-12))
        z = (p2 - p1) / se
    else:  # averaged scores: use their spread
        se = math.sqrt(((a.get("sd") or 15) ** 2) / max(a.get("n") or 1, 1) + ((b.get("sd") or 15) ** 2) / max(b.get("n") or 1, 1))
        z = d / se if se else 0
    if abs(z) < 1.96:
        return "no measurable change", d
    return ("improved" if z > 0 else "declined"), d


# ---- one full run -------------------------------------------------------------------------------------------------
def minutes_used(store: Path = STORE) -> dict:
    month = _now().strftime("%Y-%m")
    ev = (_read(store / "usage.json", {}) or {}).get(month, {}).get("minutes", 0)
    rn = (_read(ROOT / "registry" / "runner" / "usage.json", {}) or {}).get(month, {}).get("minutes", 0)
    return {"month": month, "tests": ev, "runner": rn}


def record_minutes(m: float, store: Path = STORE):
    u = _read(store / "usage.json", {}) or {}
    month = _now().strftime("%Y-%m")
    row = u.setdefault(month, {"minutes": 0, "runs": 0})
    row["minutes"] = round(row["minutes"] + m, 2)
    row["runs"] += 1
    (store / "usage.json").write_text(json.dumps(u, indent=1) + "\n")


def run(*, slot: str = "auto", local: bool | None = None, store: Path = STORE, now: dt.datetime | None = None,
        names: list[str] | None = None, asker=None, panel_call=None, bank: dict | None = None, ledger=None,
        limits: dict | None = None, deadline_s: float = RUN_DEADLINE_S, extra_models: dict | None = None,
        publish: bool = True, latency: dict | None = None) -> dict:
    """One complete test. Returns the run record (also written to registry/evals/runs/<id>.json)."""
    t0, now = time.time(), now or _now()
    store.mkdir(parents=True, exist_ok=True)
    name, day = slot_for(now)
    if slot == "auto":
        if not name:
            log_schedule({"event": "off-slot", "local_time": now.astimezone(TZ).strftime("%Y-%m-%d %H:%M %Z"),
                          "note": "started outside the 6:00 / 14:00 / 22:00 Central windows; no test run"}, store)
            return {"skipped": "off-slot"}
        slot = name
    prev = runs(store)
    if slot in SLOTS.values() and any(r["slot"] == slot and r["day"] == day for r in prev):
        log_schedule({"event": "duplicate skipped", "slot": slot, "day": day}, store)
        return {"skipped": f"{slot} {day} already tested"}
    mu = minutes_used(store)
    if mu["tests"] >= EVAL_BUDGET_MIN or mu["tests"] + mu["runner"] >= SHARED_CAP_MIN:
        log_schedule({"event": "skipped: monthly free minutes", **mu}, store)
        return {"skipped": "monthly minute budget"}
    if prev:  # missed slots since the last test are recorded, never hidden
        last = dt.datetime.strptime(prev[-1]["started"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.UTC)
        done = {(r["day"], r["slot"]) for r in prev}
        for d_, s_ in expected_slots(last, now):
            if (d_, s_) not in done and (d_, s_) != (day, slot):
                log_schedule({"event": "missed", "day": d_, "slot": s_}, store)
    run_no = len(prev) + 1
    run_id = f"{day}-{slot}" if slot in SLOTS.values() else f"{now:%Y-%m-%dT%H%M}-{slot}"
    run_seed = secrets.randbits(48)
    problems: list[dict] = []
    if bank is None:
        try:
            bank = private_bank(store)
        except Exception as e:  # noqa: BLE001
            bank = None
            problems.append({"what": "permanent private test set unavailable", "type": "evaluation issue",
                             "detail": str(e)[:300], "action": "restore the private set from private storage backups"})
    items = build_items(run_seed, bank)
    if limits is None:
        from .planner import limits as _l
        limits = _l()
    names = names if names is not None else roster()
    form, every = schedule(names, limits, latency)
    tested = [n for n in names if due(n, every[n], run_no)]
    short_items = [it for it in items if it["id"] in SHORT_FORM]
    waiting = {n: every[n] for n in names if n not in tested}
    deadline = time.time() + deadline_s
    results: dict[str, list[dict]] = {}
    with cf.ThreadPoolExecutor(max_workers=max(1, len(tested))) as ex:
        futs = {ex.submit(test_model, n, short_items if form[n] == "short" else items, deadline=deadline,
                          asker=asker): n for n in tested}
        for f in cf.as_completed(futs):
            results[futs[f]] = f.result()
    for n, fn in (extra_models or {}).items():   # local models (the apprentice and its untrained foundation)
        results[n] = fn(items)
    # creativity: blind panel of other families
    task = next(it for it in items if it["grade"] == "panel")
    answers = {n: next((x.get("reply") for x in rs if x["id"] == task["id"] and x.get("status") == "answered"), None)
               for n, rs in results.items()}
    # judges: members that answered this run without hitting a limit first, then the rest, one per family at a time
    healthy = [n for n in tested if not any(x.get("status") == "error" or "free limit" in str(x.get("status"))
                                            for x in results.get(n, []))]
    graders = pick_graders(healthy, limits, k=8) + [g for g in pick_graders(names, limits, k=8) if g not in healthy]
    panel = panel_grade(task, {n: a for n, a in answers.items() if a}, graders, seed=run_seed,
                        call=panel_call) if any(answers.values()) else {}
    cloud = {n: r for n, r in results.items() if n in tested and form[n] == "full"}
    revisions = revision_round(items, cloud, asker=asker and (lambda n, p: asker(n, p)), deadline=deadline + 120) \
        if len(cloud) >= 3 else []
    for n, rs in results.items():
        if n in tested and any("free limit" in str(x.get("status")) for x in rs) and store == STORE:
            learn_limit(n, limits)
    models = {}
    for n, rs in results.items():
        models[n] = {"scores": model_scores(rs, panel.get(n), [x for x in revisions if x["model"] == n]),
                     "usage": usage(rs), "items": [{k: v for k, v in x.items() if k != "reply"} for x in rs],
                     "panel": panel.get(n)}
    rec = {"id": run_id, "run_no": run_no, "slot": slot, "day": day, "started": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
           "seconds": round(time.time() - t0, 1), "seed": run_seed, "tested": sorted(results),
           "rotation_waiting": waiting, "forms": {n: form[n] for n in tested}, "graders": graders, "bank_sha256": (_read(store / "bank.json") or {}).get("sha256"),
           "hive": hive_scores(models), "collective": collective(items, results), "revisions": revisions,
           "models": models, "study_notes": _notes_versions(models), "problems": problems, "changes_since_last": software_changes(prev[-1]["started"] if prev else None),
           "resources": resources_snapshot(), "apprentice_version": apprentice_version()}
    rec["problems"] += detect_problems(rec, prev)
    write_once(store / "runs" / f"{run_id}.json", rec)
    save_evidence(rec, items, results)
    set_baselines(rec, store)
    track_experiments(rec, prev, store)
    for p in rec["problems"]:
        _append(store / "problems.jsonl", {"run": run_id, **p})
    log_schedule({"event": "ran", "run": run_id, "tested": len(results), "waiting": len(waiting),
                  "seconds": rec["seconds"]}, store)
    report = write_report(rec, store)
    if ledger is not None:
        sync_ledger(ledger, store)
    if _now().astimezone(TZ).weekday() == 6 and slot == "evening" or weekly_due(store):
        weekly(store)
    board = scoreboard(store)
    if store == STORE and publish:
        rec["phone"] = publish_phone(board, report)
    return rec


def sync_ledger(ledger, store: Path = STORE) -> int:
    """Copy finished tests and their problems into the hive's permanent ledger. Called by the hive runner (the only
    process that writes the ledger), so the test job never competes with it. Each run is copied once."""
    mark = store / "ledgered.json"
    done = set(_read(mark, []) or [])
    n = 0
    for r in runs(store):
        if r["id"] in done:
            continue
        rep = store / "reports" / f"{r['id']}.md"
        e = ledger.add("evidence", f"Hive test {r['id']}: overall {r['hive']['overall']['score']}",
                       body=(rep.read_text() if rep.exists() else "")[:20000], division="qa", actor="hive.evals",
                       actor_type="system", status="executed",
                       data={"run": r["id"], "hive": {k: v["score"] for k, v in r["hive"].items()}})
        for p in r["problems"]:   # the work feeder turns recent failures into tasks to find the cause (hive/feeder.py)
            ledger.add("failure", f"Hive test {r['id']}: {p['what']}"[:200], body=json.dumps(p, indent=1),
                       division="qa", actor="hive.evals", actor_type="system", refs=[e.id])
        done.add(r["id"])
        n += 1
    mark.write_text(json.dumps(sorted(done)) + "\n")
    return n


SCOREBOARD_FILE = "scoreboard.json"


def publish_phone(board: dict, report: str) -> str:
    """The scoreboard and the latest report, sealed with the phone's key, into the private Space (the app's
    Scoreboard screen), and a quiet notice. Failure is reported, not fatal."""
    try:
        import io

        from huggingface_hub import HfApi

        from .relay import SPACE, derive, pairing_secret, seal
        from .relay import publish as ntfy
        os.environ.setdefault("HF_TOKEN", "proxy-injected")
        api = HfApi()
        if not api.space_info(SPACE).private:
            return "refused: the app's Space is not private"
        keys = derive(pairing_secret())
        api.upload_file(path_or_fileobj=io.BytesIO(seal(keys, {**board, "type": "scoreboard",
                                                                "report_text": report[:60000]}).encode()),
                        path_in_repo=SCOREBOARD_FILE, repo_id=SPACE, repo_type="space",
                        commit_message="hive test scoreboard")
        o = board["hive"]["overall"][-1] if board["hive"]["overall"] else None
        ntfy(keys["notify"], f"Hive test {board['report']}: overall {o} · {len(board['problems'])} problem(s)",
             {"Title": "Hive test results", "Tags": "bar_chart", "Priority": "2"})
        return "published"
    except Exception as e:  # noqa: BLE001
        return f"failed: {type(e).__name__}: {str(e)[:200]}"


def pick_graders(names: list[str], limits: dict, k: int = 3) -> list[str]:
    """Judges from different model families, preferring members with large free allowances."""
    ranked = sorted([n for n in names if not any(x in n.lower() for x in NEVER_GRADE)],
                    key=lambda n: -daily_limit(n, limits))
    out, fams = [], set()
    for n in ranked:
        if family(n) not in fams:
            out.append(n)
            fams.add(family(n))
        if len(out) == k:
            break
    return out


def save_evidence(rec: dict, items: list[dict], results: dict[str, list[dict]]):
    """Full questions, expected answers and replies for the FRESH and VARIANT questions go to private storage (the
    permanent private set's questions never leave it). Failure here is recorded, not fatal."""
    try:
        from huggingface_hub import HfApi
        ev = {"run": rec["id"], "items": [{k: it[k] for k in ("id", "kind", "cat", "template", "prompt", "answer", "tests")}
                                          for it in items if it["kind"] != "fixed"],
              "replies": {n: [{"id": x["id"], "reply": x.get("reply"), "note": x.get("note")} for x in rs
                              if not x["id"].startswith("fixed")] for n, rs in results.items()}}
        HfApi().upload_file(path_or_fileobj=json.dumps(ev, ensure_ascii=False).encode(),
                            path_in_repo=f"evals/evidence/{rec['id']}.json", repo_id=PRIVATE_REPO, repo_type="dataset",
                            commit_message=f"Hive test evidence {rec['id']}")
        rec["evidence"] = f"private storage: evals/evidence/{rec['id']}.json"
    except Exception as e:  # noqa: BLE001
        rec["evidence"] = f"not saved: {type(e).__name__}"


# ---- baseline, problems, experiments ------------------------------------------------------------------------------
def set_baselines(rec: dict, store: Path = STORE):
    """Each member's first test is its permanent baseline (written once, never changed); the hive's too."""
    base = store / "baseline"
    write_once(base / "hive.json", {"run": rec["id"], "at": rec["started"], "tested": rec["tested"], "hive": rec["hive"]})
    for n, m in rec["models"].items():
        if m["usage"]["calls"]:
            write_once(base / f"{re.sub(r'[^A-Za-z0-9._-]+', '_', n)}.json",
                       {"model": n, "run": rec["id"], "at": rec["started"], "scores": m["scores"], "usage": m["usage"]})


def baseline(name: str | None, store: Path = STORE) -> dict | None:
    if name is None:
        return _read(store / "baseline" / "hive.json")
    return _read(store / "baseline" / f"{re.sub(r'[^A-Za-z0-9._-]+', '_', name)}.json")


def detect_problems(rec: dict, prev: list[dict]) -> list[dict]:
    """Directive §8: what failed, the likely cause and its type, and a recommended correction. Corrections are only
    proposed here; a later test shows whether an authorised correction worked."""
    out = []
    for n, m in rec["models"].items():
        u, s = m["usage"], m["scores"]
        if u["calls"] and u["errors"] / u["calls"] > 0.2:
            limit = any(_limit_error(x.get("error", "")) for x in m["items"] if x.get("status") == "error")
            out.append({"what": f"{n}: {u['errors']} of {u['calls']} requests failed", "model": n,
                        "type": "software issue" if not limit else "free limit (resource)",
                        "cause": "the provider refused or timed out" if not limit else "free daily limit reached",
                        "action": "check the provider status; lower this model's test share" if limit else
                                  "check the provider connection and the model's live check (hive.pool)"})
        unreached = [x for x in m["items"] if str(x.get("status", "")).startswith("not reached")]
        if unreached:
            why = "free limit" if any("free limit" in x["status"] for x in unreached) else "time"
            out.append({"what": f"{n}: {len(unreached)} questions not reached ({why})", "model": n,
                        "type": "free limit (resource)" if why == "free limit" else "too slow for the test window",
                        "cause": "its free per-minute or daily limit ran out during the test" if why == "free limit"
                                 else "its answers take too long to finish the test in the time a run has",
                        "action": "lower its test share or move it to the short form" if why == "free limit"
                                  else "test it with the short form, or give slow members a separate run"})
        answered = sum(1 for x in m["items"] if x.get("status") == "answered" and x.get("grade") != "panel")
        if answered and u["format_misses"] / answered > 0.3:
            out.append({"what": f"{n}: {u['format_misses']} of {answered} replies had no ANSWER line", "model": n,
                        "type": "evaluation issue", "cause": "the model does not follow the answer format",
                        "action": "review whether the format instruction is clear (any change to the test needs the "
                                  "creator's approval and is recorded; old results stay)"})
        last = next((r["models"][n] for r in reversed(prev) if n in r.get("models", {})), None)
        if last:
            for c in ("reasoning", "coding", "research", "memory", "retention", "generalization"):
                verdict, d = change(last["scores"].get(c), s.get(c))
                if verdict == "declined":
                    kind = ("training issue" if n.startswith("youeye-apprentice") and rec.get("apprentice_version")
                            != (prev[-1].get("apprentice_version") if prev else None) else
                            "memory issue (forgetting)" if c == "retention" else "model limitation or provider change")
                    out.append({"what": f"{n}: {LABELS[c]} fell {d:+.1f} points since its last test", "model": n,
                                "type": kind, "cause": "a real drop beyond chance; see the item details in the run",
                                "action": "retest next run; if it persists, compare replies in the evidence file and "
                                          "check what changed (provider version, prompts, training)"})
        fixed_now = {x["id"]: x.get("correct") for x in m["items"] if x["kind"] == "fixed" and "correct" in x}
        if last:
            fixed_then = {x["id"]: x.get("correct") for x in last["items"] if x["kind"] == "fixed" and "correct" in x}
            forgot = [i for i, ok in fixed_now.items() if fixed_then.get(i) and not ok]
            if len(forgot) >= 2:
                out.append({"what": f"{n}: forgot {len(forgot)} permanent questions it answered right last time",
                            "model": n, "type": "memory issue (forgetting)", "cause": "unstable answers on known questions",
                            "action": "watch the retention trend; for trained models, compare with the previous version"})
    gen, ret = rec["hive"].get("generalization", {}).get("score"), rec["hive"].get("retention", {}).get("score")
    if gen is not None and ret is not None and ret - gen > 25:
        out.append({"what": f"the hive scores {ret} on known questions but {gen} on new versions of them",
                    "type": "possible memorising", "cause": "known questions answered better than equivalent new ones",
                    "action": "check that the private set has not leaked into prompts or training data"})
    return out


def apprentice_version() -> int | None:
    v = _read(ROOT / "registry" / "apprentice" / "versions.json", [])
    done = [x for x in v or [] if x.get("status") == "complete"]
    return done[-1]["version"] if done else None


def track_experiments(rec: dict, prev: list[dict], store: Path = STORE):
    """Directive §9: every training experiment, with before / after / unseen / retention results. A new trained
    version of the apprentice opens an experiment; its later tests are added; after 7 days it is judged."""
    path = store / "experiments.json"
    exps = _read(path, []) or []
    v = rec.get("apprentice_version")
    name = "youeye-apprentice"
    if v is not None and not any(e["version"] == v for e in exps):
        info = next((x for x in _read(ROOT / "registry" / "apprentice" / "versions.json", []) if x["version"] == v), {})
        before = next((r["models"][name]["scores"] for r in reversed(prev) if name in r.get("models", {})
                       and r.get("apprentice_version") != v), None)
        exps.append({"version": v, "model": name, "method": "QLoRA fine-tuning (SFT on good notes + DPO on preference pairs)",
                     "improvement_type": "model weights", "data": {"lessons": info.get("lessons"), "sft": info.get("sft"),
                     "pairs": info.get("pairs"), "ledger_sources": info.get("sources")},
                     "duration_min": info.get("minutes"), "resources": info.get("kaggle"), "metrics": info.get("metrics"),
                     "opened": rec["started"], "before": before, "tests": []})
    for e in exps:
        if e["version"] == v and name in rec["models"]:
            s = rec["models"][name]["scores"]
            e["tests"].append({"run": rec["id"], "at": rec["started"], "scores": s,
                               "control": rec["models"].get("foundation (untrained)", {}).get("scores")})
            first = dt.datetime.strptime(e["opened"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.UTC)
            if not e.get("verdict") and _now() - first >= dt.timedelta(days=7) and e["before"]:
                e["verdict"] = {c: change(e["before"].get(c), s.get(c))[0] for c in CATS}
    path.write_text(json.dumps(exps, indent=1, ensure_ascii=False) + "\n")


SOFTWARE_KINDS = [("prompts", ("hive/prompts.py", "hive/policy.py", "docs/hive/reviewer-guide.md",
                              "registry/teachers/notes/")),   # teachers' study notes are read in every answer
                  ("retrieval and memory", ("hive/research.py", "memory/")),
                  ("tools", ("hive/qa", "hive/workspace.py", "hive/specialists.py")),
                  ("orchestration and collaboration", ("hive/council.py", "hive/work.py", "hive/divisions.py",
                                                       "hive/bade.py", "hive/planner.py", "hive/dissent.py"))]


def _notes_versions(models: dict) -> dict:
    """Which version of each member's study notes (hive/teachers.py) it had in this test: a prompt, not learning."""
    from .teachers import notes_for
    out = {}
    for n in models:
        v = notes_for(n)[1]
        if v:
            out[n] = v
    return out


def software_changes(since: str | None) -> dict:
    """Directive §9: changes around the models (not the models themselves) since the last test, by kind, so an
    improvement is not credited to the wrong thing."""
    if not since:
        return {}
    try:
        out = subprocess.run(["git", "log", f"--since={since}", "--name-only", "--format=%h %s"], cwd=ROOT,
                             capture_output=True, text=True, timeout=30, check=False).stdout
    except Exception:  # noqa: BLE001
        return {"error": "git log unavailable"}
    res: dict[str, list[str]] = {}
    commit = ""
    for line in out.splitlines():
        if re.match(r"^[0-9a-f]{7,} ", line):
            commit = line[:90]
            continue
        for kind, paths in SOFTWARE_KINDS:
            if line.startswith(paths) and commit not in res.get(kind, []):
                res.setdefault(kind, []).append(commit)
    return res


def resources_snapshot() -> dict:
    out = {"minutes": minutes_used()}
    try:
        from . import resources
        rows = {r["id"]: r for r in resources.load()}
        out["kaggle_gpu_hours_left"] = (rows.get("kaggle-gpu", {}).get("capacity") or {}).get("gpu_hours_left")
    except Exception:  # noqa: BLE001, S110
        pass
    try:
        import resource
        out["peak_ram_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    except Exception:  # noqa: BLE001, S110
        pass
    return out


# ---- reports ------------------------------------------------------------------------------------------------------
def _find(prev: list[dict], before: dt.datetime) -> dict | None:
    c = [r for r in prev if dt.datetime.strptime(r["started"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.UTC) <= before]
    return c[-1] if c else None


def comparisons(rec: dict, prev: list[dict], store: Path = STORE) -> dict:
    """The hive now against: baseline, previous test, previous day, previous week; each over the members tested in
    both, so a different mix of members cannot fake a change."""
    t = dt.datetime.strptime(rec["started"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.UTC)
    refs = {"baseline": next((r for r in prev if r["id"] == (baseline(None, store) or {}).get("run")), None),
            "previous test": prev[-1] if prev else None,
            "previous day": _find(prev, t - dt.timedelta(hours=20)),
            "previous week": _find(prev, t - dt.timedelta(days=6, hours=20))}
    out = {}
    for label, ref in refs.items():
        if not ref:
            out[label] = None
            continue
        common = [n for n in rec["models"] if n in ref["models"]]
        now_h, then_h = hive_scores(rec["models"], common), hive_scores(ref["models"], common)
        out[label] = {"run": ref["id"], "members": len(common),
                      "rows": {c: (then_h[c]["score"], now_h[c]["score"], *change(then_h[c], now_h[c]))
                               for c in CATS + ["overall"]}}
    return out


def _f(v) -> str:
    return "–" if v is None else f"{v:.1f}" if isinstance(v, float) else str(v)


def write_report(rec: dict, store: Path = STORE) -> str:
    prev = [r for r in runs(store) if r["id"] != rec["id"] and r["started"] <= rec["started"]]
    comp = comparisons(rec, prev, store)
    h = rec["hive"]
    L = [f"# Hive test report: {rec['day']} {rec['slot']} ({rec['id']})\n",
         f"Run {rec['run_no']}, started {rec['started']} UTC "
         f"({dt.datetime.strptime(rec['started'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.UTC).astimezone(TZ):%-I:%M %p %Z}), "
         f"took {rec['seconds']:.0f} s. Members tested: {len(rec['tested'])}"
         + (f"; waiting their turn (free-limit rotation): {len(rec['rotation_waiting'])}" if rec["rotation_waiting"] else "")
         + ".\n"]
    L.append("## 1. Overall hive performance\n\n| Score | Now | k / n |\n|---|---|---|")
    for c in ["overall"] + CATS:
        L.append(f"| {LABELS[c]} | {_f(h[c]['score'])} | "
                 + (f"{h[c]['k']} / {h[c]['n']}" if h[c].get("k") is not None else f"avg of {h[c]['n']}") + " |")
    L.append("\nScores are 0-100. Reasoning, coding, research and memory: share of NEW questions answered right. "
             "Retention: the permanent private questions. Generalization: new versions of those questions. "
             "Creativity: blind panel. Collaboration: 50 = discussing changed nothing; above 50 = members fixed more "
             "answers than they broke after seeing each other's. Efficiency: right answers, with fewer words scoring higher.\n")
    L.append("## 2. Individual members\n\n| Member | Overall | Reason | Code | Research | Memory | Creative | Retention "
             "| General. | Effic. | Calls | Errors | Median s | Tokens out |\n|---|" + "---|" * 13)
    for n, m in sorted(rec["models"].items(), key=lambda kv: -(kv[1]["scores"]["overall"]["score"] or -1)):
        s, u = m["scores"], m["usage"]
        L.append(f"| {n} | " + " | ".join(_f(s[c]["score"]) for c in ("overall", "reasoning", "coding", "research",
                 "memory", "creativity", "retention", "generalization", "efficiency"))
                 + f" | {u['calls']} | {u['errors']} | {_f(u['median_s'])} | {u['tokens_out']} |")
    L.append("\nA dash for Overall means too few answers this time for a fair overall score (it needs at least "
             f"{MIN_CORE} of: reasoning, coding, research, memory, retention, generalization).")
    if rec["rotation_waiting"]:
        L.append("\nNot tested this time (their free daily limits are shared with the hive's real work, so they are "
                 "tested every N runs): " + ", ".join(f"{n} (every {k})" for n, k in sorted(rec["rotation_waiting"].items())))
    for i, label in enumerate(["baseline", "previous test", "previous day", "previous week"], 3):
        c = comp.get(label)
        L.append(f"\n## {i}. Compared with the {label}\n")
        if not c:
            L.append("No earlier test to compare with yet." if label != "baseline" else
                     "This is the first test: it is the permanent baseline.")
            continue
        L.append(f"Against run {c['run']}, over the {c['members']} member(s) tested in both.\n\n"
                 "| Score | Then | Now | Change | Verdict |\n|---|---|---|---|---|")
        for k, (a, b, verdict, d) in c["rows"].items():
            L.append(f"| {LABELS[k]} | {_f(a)} | {_f(b)} | {'' if d is None else f'{d:+.1f}'} | {verdict} |")
    ref = comp.get("previous test") or comp.get("baseline")
    up = [LABELS[k] for k, r in (ref or {}).get("rows", {}).items() if r[2] == "improved"]
    down = [LABELS[k] for k, r in (ref or {}).get("rows", {}).items() if r[2] == "declined"]
    flat = [LABELS[k] for k, r in (ref or {}).get("rows", {}).items() if r[2] == "no measurable change"]
    L.append("\n## 7-9. What improved, declined, or did not change (against the previous test)\n")
    L.append(f"- Improved (beyond chance): {', '.join(up) or 'none'}\n- Declined (beyond chance): {', '.join(down) or 'none'}"
             f"\n- No measurable change: {', '.join(flat) or ('none' if ref else 'no earlier test')}")
    L.append("\n## 10. Is training producing real improvements?\n")
    L.append(training_verdict(rec, store))
    col = rec["collective"]
    L.append("\n### Collective intelligence\n")
    if col.get("questions"):
        L.append(f"On {col['questions']} new questions: the members' majority vote was right {col['majority_pct']}% of the "
                 f"time; the average member {col['average_member_pct']}%; the best single member "
                 f"({col['best_member']}) {col['best_member_pct']}%.")
    rv = rec["revisions"]
    if rv:
        fixed = sum(1 for x in rv if x["after"] and not x["before"])
        broke = sum(1 for x in rv if x["before"] and not x["after"])
        L.append(f"\nAfter seeing each other's answers on {len({x['id'] for x in rv})} disputed question(s): "
                 f"{fixed} answer(s) fixed, {broke} broken, {len(rv) - fixed - broke} unchanged.")
    L.append("\n## 11. Resources used\n")
    calls = sum(m["usage"]["calls"] for m in rec["models"].values())
    toks = sum(m["usage"]["tokens_in"] + m["usage"]["tokens_out"] for m in rec["models"].values())
    r = rec["resources"]
    L.append(f"- Test requests: {calls} (all free tiers; at most {int(EVAL_SHARE * 100)}% of each model's daily allowance)\n"
             f"- Tokens: {toks:,}\n- This test: {rec['seconds'] / 60:.1f} minutes. Test machine minutes this month before it: "
             f"{_f(r['minutes'].get('tests'))} of {EVAL_BUDGET_MIN}; "
             f"hive runner: {_f(r['minutes'].get('runner'))}\n- Kaggle GPU hours left this week: "
             f"{_f(r.get('kaggle_gpu_hours_left'))}\n- Peak memory of the test machine: {_f(r.get('peak_ram_mb'))} MB\n- Money spent: $0")
    if rec.get("changes_since_last"):
        L.append("\nChanges around the models since the last test (these can change scores without any model learning):")
        for k, cs in rec["changes_since_last"].items():
            if isinstance(cs, list):
                L.append(f"- {k}: " + "; ".join(cs[:5]) + (f" (+{len(cs) - 5} more)" if len(cs) > 5 else ""))
    if rec.get("study_notes"):
        L.append(f"- Teachers' study notes in use (a prompt change, not learning): {len(rec['study_notes'])} members")
    L.append("\n## 12. Problems found\n")
    L.extend([f"- **{p['what']}** ({p['type']}). Likely cause: {p.get('cause', '-')}." for p in rec["problems"]]
             or ["- None."])
    L.append("\n## 13. Recommended adjustments\n")
    L.extend(sorted({f"- {p['action']}" for p in rec["problems"]}) or ["- None this time."])
    L.append(f"\n---\nEvidence: per-question results are in registry/evals/runs/{rec['id']}.json; the full questions and "
             f"replies (new questions only) are in {rec.get('evidence', 'private storage')}. Graders for creativity: "
             f"{', '.join(rec['graders']) or 'none available'} (never their own family's answers). Private test set "
             f"fingerprint: {(rec.get('bank_sha256') or 'missing')[:16]}.")
    text = "\n".join(L) + "\n"
    p = store / "reports" / f"{rec['id']}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return text


def training_verdict(rec: dict, store: Path = STORE) -> str:
    exps = _read(store / "experiments.json", []) or []
    lines = []
    if not exps:
        lines.append("No trained model has been tested yet. The hive's own model (the apprentice, version "
                     f"{rec.get('apprentice_version') or 'none'}) is tested on the evening run together with its untrained "
                     "foundation, so that training can be judged against a control. Until then: no evidence either way.")
    for e in exps[-3:]:
        t = e["tests"][-1] if e["tests"] else None
        lines.append(f"- Apprentice v{e['version']} ({e['improvement_type']}; {e['method']}): "
                     + (f"latest overall {_f(t['scores']['overall']['score'])}" if t else "not tested yet")
                     + (f"; untrained foundation (control) {_f(t['control']['overall']['score'])}" if t and t.get('control') else "")
                     + (f"; before this version {_f(e['before']['overall']['score'])}" if e.get("before") else "")
                     + (f". Verdict after 7 days: {e['verdict']}" if e.get("verdict") else ". Verdict after 7 days of tests."))
    lines.append("\nCloud members cannot be trained by the hive: their changes come from their providers or from the "
                 "hive's own prompts, memory, tools and teamwork (listed under resources). They are not counted as "
                 "learning.")
    return "\n".join(lines)


# ---- weekly analysis ----------------------------------------------------------------------------------------------
def weekly_due(store: Path = STORE) -> bool:
    w = sorted((store / "weekly").glob("*.md"))
    rs = runs(store)
    if not rs:
        return False
    if not w:
        first = dt.datetime.strptime(rs[0]["started"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.UTC)
        return _now() - first >= dt.timedelta(days=7)
    last = dt.datetime.strptime(w[-1].stem[:10], "%Y-%m-%d").replace(tzinfo=dt.UTC)
    return _now() - last >= dt.timedelta(days=7)


def weekly(store: Path = STORE) -> Path | None:
    rs = runs(store)
    if not rs:
        return None
    end = _now()
    week = [r for r in rs if dt.datetime.strptime(r["started"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.UTC)
            >= end - dt.timedelta(days=7)]
    before = [r for r in rs if r not in week]
    L = [f"# Weekly training analysis: week ending {end.astimezone(TZ):%Y-%m-%d}\n",
         f"{len(week)} tests this week ({len(week)} of 21 scheduled; missed and skipped tests are in "
         "registry/evals/schedule.jsonl).\n", "## Each member: first test of the week against the last\n",
         "| Member | Tests | Overall first | Overall last | Verdict | Trend |\n|---|---|---|---|---|---|"]
    names = sorted({n for r in week for n in r["models"]})
    stagnant, better, worse = [], [], []
    for n in names:
        seq = [r["models"][n]["scores"] for r in week if n in r["models"]]
        if len(seq) < 2:
            L.append(f"| {n} | {len(seq)} | {_f(seq[0]['overall']['score']) if seq else '–'} | – | too few tests | – |")
            continue
        pooled_a = hive_scores({"x": {"scores": seq[0]}})
        pooled_b = hive_scores({"x": {"scores": seq[-1]}})
        verdict = change(_pool(seq[: len(seq) // 2]), _pool(seq[len(seq) // 2:]))[0]
        (better if verdict == "improved" else worse if verdict == "declined" else stagnant).append(n)
        L.append(f"| {n} | {len(seq)} | {_f(pooled_a['overall']['score'])} | {_f(pooled_b['overall']['score'])} | "
                 f"{verdict} (first half vs second half of the week) | {_spark([x['overall']['score'] for x in seq])} |")
    L.append("\n## Findings\n")
    L.append(f"- Improving: {', '.join(better) or 'none'}\n- Declining: {', '.join(worse) or 'none'}\n"
             f"- Stagnating (no measurable change): {', '.join(stagnant) or 'none'}")
    exps = _read(store / "experiments.json", []) or []
    L.append("\n## Training methods\n")
    if not exps:
        L.append("No training experiment has test results yet, so no training method can be judged.")
    for e in exps:
        L.append(f"- Apprentice v{e['version']} ({e['method']}): {len(e['tests'])} test(s); "
                 + (f"verdict {e['verdict']}" if e.get("verdict") else "verdict due 7 days after it was first tested"))
    cols = [r["collective"] for r in week if r["collective"].get("questions")]
    if cols:
        m = sum(c["majority_pct"] for c in cols) / len(cols)
        a = sum(c["average_member_pct"] for c in cols) / len(cols)
        b = sum(c["best_member_pct"] or 0 for c in cols) / len(cols)
        L.append(f"\n## Collective\n\nAverage this week: majority vote {m:.1f}%, average member {a:.1f}%, best member "
                 f"{b:.1f}%. " + ("The hive together beats its average member." if m > a else
                                  "Working together did not beat the average member this week."))
    if before and week:
        common = [n for n in week[-1]["models"] if n in before[-1]["models"]]
        verdicts = {c: change(hive_scores(before[-1]["models"], common)[c], hive_scores(week[-1]["models"], common)[c])[0]
                    for c in CATS + ["overall"]}
        L.append("\n## The hive against the week before\n\n" + "\n".join(f"- {LABELS[c]}: {v}" for c, v in verdicts.items()))
    L.append("\n## Recommendations (from the evidence above)\n")
    recs = []
    if worse:
        recs.append(f"Look at the declining members first ({', '.join(worse)}): compare their replies in the evidence files.")
    if stagnant and not better:
        recs.append("Nothing improved measurably: the current training and prompt changes are not moving the scores.")
    if not exps:
        recs.append("Train and test the apprentice so training itself can be measured (the evening run tests it against "
                    "its untrained foundation).")
    L.extend(f"- {x}" for x in recs or ["Keep the current plan; no evidence calls for a change."])
    p = store / "weekly" / f"{end.astimezone(TZ):%Y-%m-%d}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_text("\n".join(L) + "\n")
    return p


def _pool(seq: list[dict]) -> dict:
    return hive_scores({str(i): {"scores": s} for i, s in enumerate(seq)})["overall"]


def _spark(v: list) -> str:
    v = [x for x in v if x is not None]
    if not v:
        return ""
    lo, hi = min(v), max(v)
    return "".join("▁▂▃▄▅▆▇█"[int(7 * (x - lo) / (hi - lo)) if hi > lo else 3] for x in v)


# ---- scoreboard ---------------------------------------------------------------------------------------------------
def _svg(series: dict[str, list], title: str, w: int = 640, h: int = 220) -> str:
    """A small line chart (0-100) as SVG, readable in GitHub and on the phone."""
    colors = ["#ffb300", "#4fc3f7", "#81c784", "#e57373", "#ba68c8", "#ffd54f", "#4db6ac", "#f06292", "#a1887f", "#90a4ae"]
    pad, n = 34, max((len(v) for v in series.values()), default=0)
    x = lambda i: pad + (w - 2 * pad) * (i / max(n - 1, 1))
    y = lambda v: h - pad - (h - 2 * pad) * v / 100
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h + 18 * ((len(series) + 2) // 3)}" '
           f'font-family="sans-serif" font-size="11"><rect width="100%" height="100%" fill="#0b0b0c"/>'
           f'<text x="{pad}" y="18" fill="#eee" font-size="13">{title}</text>']
    for g in (0, 25, 50, 75, 100):
        out.append(f'<line x1="{pad}" x2="{w - pad}" y1="{y(g)}" y2="{y(g)}" stroke="#333"/>'
                   f'<text x="4" y="{y(g) + 4}" fill="#888">{g}</text>')
    for i, (name, vals) in enumerate(series.items()):
        c = colors[i % len(colors)]
        pts = [(x(j), y(v)) for j, v in enumerate(vals) if v is not None]
        if len(pts) > 1:
            out.append(f'<polyline fill="none" stroke="{c}" stroke-width="2" points="'
                       + " ".join(f"{a:.1f},{b:.1f}" for a, b in pts) + '"/>')
        for a, b in pts:
            out.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="2.5" fill="{c}"/>')
        lx, ly = pad + (i % 3) * ((w - 2 * pad) / 3), h + 4 + 18 * (i // 3)
        out.append(f'<rect x="{lx}" y="{ly}" width="10" height="10" fill="{c}"/>'
                   f'<text x="{lx + 14}" y="{ly + 9}" fill="#ddd">{name[:34]}</text>')
    return "".join(out) + "</svg>"


def scoreboard(store: Path = STORE, docs: Path | None = None) -> dict:
    """The permanent dashboard: docs/evals/SCOREBOARD.md with charts, and a compact copy for the phone app."""
    rs = runs(store)
    docs = docs or (DOCS if store == STORE else store / "dashboard")
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "charts").mkdir(exist_ok=True)
    hive = {c: [r["hive"][c]["score"] for r in rs] for c in ["overall"] + CATS}
    (docs / "charts" / "hive.svg").write_text(_svg({LABELS[c]: v for c, v in hive.items() if c != "overall"},
                                                   "The hive: each score over time"))
    (docs / "charts" / "overall.svg").write_text(_svg({"Overall capability": hive["overall"]}, "The hive: overall"))
    names = sorted({n for r in rs for n in r["models"]})
    per = {n: [r["models"][n]["scores"]["overall"]["score"] if n in r["models"] else None for r in rs] for n in names}
    (docs / "charts" / "members.svg").write_text(_svg(per, "Each member: overall score over time"))
    last = rs[-1] if rs else None
    L = ["# Hive scoreboard\n", "Updated after every test (6:00, 14:00 and 22:00 Central). Scores are 0-100. "
         "Every number links back to a report with the evidence.\n",
         "![overall](charts/overall.svg)\n", "![scores](charts/hive.svg)\n", "![members](charts/members.svg)\n"]
    if last:
        L.append(f"## Latest test: [{last['id']}](../../registry/evals/reports/{last['id']}.md)\n")
        L.append("| Score | Latest | Baseline | Trend |\n|---|---|---|---|")
        b = baseline(None, store) or {}
        for c in ["overall"] + CATS:
            L.append(f"| {LABELS[c]} | {_f(last['hive'][c]['score'])} | {_f((b.get('hive') or {}).get(c, {}).get('score'))} "
                     f"| {_spark(hive[c][-30:])} |")
        L.append("\n## Every member (none hidden behind the average)\n\n| Member | Latest overall | Baseline | Tests | "
                 "Trend |\n|---|---|---|---|---|")
        for n in sorted(names, key=lambda n: -([v for v in per[n] if v is not None] or [-1])[-1]):
            vals = [v for v in per[n] if v is not None]
            bm = baseline(n, store) or {}
            L.append(f"| {n} | {_f(vals[-1] if vals else None)} | {_f((bm.get('scores') or {}).get('overall', {}).get('score'))} "
                     f"| {len(vals)} | {_spark(vals[-30:])} |")
        L.append("\n## Reports\n")
        L.extend(f"- [{r['id']}](../../registry/evals/reports/{r['id']}.md): overall {_f(r['hive']['overall']['score'])}"
                 for r in reversed(rs[-60:]))
        wk = sorted((store / "weekly").glob("*.md"), reverse=True)
        if wk:
            L.append("\n## Weekly analyses\n")
            L.extend(f"- [{p.stem}](../../registry/evals/weekly/{p.name})" for p in wk)
    else:
        L.append("No test has run yet.")
    (docs / "SCOREBOARD.md").write_text("\n".join(L) + "\n")
    board = {"updated": rs[-1]["started"] if rs else None,
             "hive": {c: hive[c][-60:] for c in hive}, "runs": [r["id"] for r in rs[-60:]],
             "latest": {n: {c: v["score"] for c, v in rs[-1]["models"][n]["scores"].items()} for n in rs[-1]["models"]}
             if rs else {}, "labels": LABELS,
             "problems": rs[-1]["problems"] if rs else [], "report": rs[-1]["id"] if rs else None}
    (store / "scoreboard.json").write_text(json.dumps(board, ensure_ascii=False) + "\n")
    return board


# ---- the apprentice and its untrained control (local, on the evening run) ------------------------------------------
LOCAL_ITEMS = ["fresh-multistep", "fresh-pattern", "fresh-premise", "fresh-read", "fresh-unknown", "fresh-stated",
               "fresh-transfer", "fresh-write", "fixed-1", "fixed-4", "fixed-6"]


def local_models(models_dir: Path | None = None) -> dict:
    """The apprentice (foundation + newest trained adapter) and the same foundation untrained, as a control, on a
    shortened question set (CPU only). Returns {name: fn(items) -> records}."""
    from . import apprentice, seats
    base = seats.model_path(apprentice.FOUNDATION) or (models_dir and next(Path(models_dir).glob("**/*SmolLM3*.gguf"), None))
    lora = apprentice.current_adapter() or (models_dir and next(Path(models_dir).glob("**/apprentice-v*-lora.gguf"), None))
    if not base:
        return {}

    def runner(lora_path):
        def fn(items):
            m = seats.LocalModel(apprentice.FOUNDATION, base, n_ctx=4096, lora=lora_path)
            variants = [it for it in items if it["kind"] == "variant"][:1]
            pick = [it for it in items if it["id"] in LOCAL_ITEMS] + variants
            asker = lambda n, p: ask(n, p, prov=m, max_tokens=700)
            return test_model("local", pick, deadline=time.time() + 20 * 60, asker=asker)
        return fn
    out = {"foundation (untrained)": runner(None)}
    if lora:
        out["youeye-apprentice"] = runner(lora)
    return out


# ---- CLI ----------------------------------------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="hive.evals")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--slot", default="auto", choices=["auto", "manual", *SLOTS.values()])
    r.add_argument("--local", action="store_true", help="also test the apprentice and its untrained foundation (CPU)")
    r.add_argument("--models-dir", default=None)
    r.add_argument("--only", default=None, help="comma-separated members (manual checks)")
    sub.add_parser("weekly")
    sub.add_parser("scoreboard")
    rp = sub.add_parser("report")
    rp.add_argument("run_id")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        t0 = time.time()
        led = None
        try:
            from memory.ledger import default_ledger
            led = default_ledger(ROOT / ".memory")
        except Exception:  # noqa: BLE001, S110
            pass
        name, _ = slot_for(_now())
        local = a.local or (a.slot == "evening") or (a.slot == "auto" and name == "evening")
        extra = local_models(Path(a.models_dir) if a.models_dir else None) if local else {}
        try:
            rec = run(slot=a.slot, ledger=led, extra_models=extra,
                      names=a.only.split(",") if a.only else None)
        finally:
            record_minutes((time.time() - t0) / 60)
        print(json.dumps({k: rec.get(k) for k in ("id", "skipped", "tested", "seconds")}
                         | {"overall": (rec.get("hive") or {}).get("overall")}, indent=1))
    elif a.cmd == "weekly":
        print(weekly())
    elif a.cmd == "scoreboard":
        print(json.dumps(scoreboard(), indent=1)[:2000])
    elif a.cmd == "report":
        print(write_report(_read(STORE / "runs" / f"{a.run_id}.json")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
