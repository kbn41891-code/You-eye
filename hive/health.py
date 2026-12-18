"""The hive audits itself on every runner pass and tells the creator.

Creator, 2026-12-12: progress of everything that trains, a full audit, and "anything you find out that needs to be
updated to the app needs to be updated to the app every time". On 12 Dec Claude found by hand, in job logs, that two
keys had never reached the runner, that a finished lab job sat uncollected for 18 hours and that the model try-outs
had stopped. These checks find such things on their own:

- `summary()` gathers one picture of the whole hive (training, research, lab, resources, keys, schedules) from the
  registries. The runner saves it to registry/health/latest.json; the app shows it under "Hive health".
- `findings()` turns what is wrong into notices for the phone (hive/notices.py), each owned by its check: an open
  notice is resolved automatically on the first pass where its check passes.

Every number comes from a file the hive wrote; nothing is estimated. A section that cannot be read says so.
"""
from __future__ import annotations

import calendar
import datetime as dt
import json
import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "registry"
OUT = REG / "health" / "latest.json"
# The keys the runner's workflow passes in (.github/workflows/hive-runner.yml). Only their presence is checked.
KEYS = {"HF_TOKEN": "backups and the writer lock", "GEMINI_API_KEY": "Gemini members", "GROQ_API_KEY": "Groq members",
        "OPENROUTER_API_KEY": "OpenRouter members", "KAGGLE_API_TOKEN": "Kaggle GPUs: AI lab, try-outs, training",
        "MANUS_API_KEY": "Manus reviews and weekly audit (paid; optional)"}
OPTIONAL = {"MANUS_API_KEY"}
TRAIN_STALE_DAYS = 7
TESTS_STALE_HOURS = 30   # tests run once a day (10 PM Central) while free minutes are short (18 Dec 2026)
SCOUT_STALE_HOURS = 24


def _read(p: Path, default=None):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return default


def _age_h(iso: str | None, now: float) -> float | None:
    if not iso:
        return None
    try:
        t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return round((now - t.timestamp()) / 3600, 1)


def _safe(fn, *a):
    try:
        return fn(*a)
    except Exception as e:  # noqa: BLE001 - one unreadable section must not hide the others
        return {"error": f"{type(e).__name__}: {str(e)[:160]}"}


# ---- sections ------------------------------------------------------------------------------------------------------
def keys(env=None) -> dict:
    """Which keys the runner received (names only, never values). Only meaningful inside GitHub Actions."""
    env = os.environ if env is None else env
    if env.get("GITHUB_ACTIONS") != "true":
        return {"checked": False, "why": "only checked inside the scheduled runner"}
    return {"checked": True, "missing": [k for k in KEYS if not env.get(k)], "present": [k for k in KEYS if env.get(k)]}


def training(now: float) -> dict:
    out = {}
    vs = _read(REG / "apprentice" / "versions.json", []) or []
    done = [v for v in vs if v.get("status") == "complete"]
    board = _read(REG / "evals" / "scoreboard.json", {}) or {}
    last = {}   # each member's most recent overall score: the apprentice is not tested in every run
    for p in sorted((REG / "evals" / "runs").glob("*.json"), key=lambda p: (_read(p, {}) or {}).get("started") or p.name):
        for name, m in ((_read(p, {}) or {}).get("models") or {}).items():
            o = ((m or {}).get("scores") or {}).get("overall")
            o = o.get("score") if isinstance(o, dict) else o
            if o is not None:
                last[name] = o
    out["apprentice"] = {"versions": len(vs), "trained": len(done),
                         "examples": (done[-1].get("sft") if done else 0), "pairs": (done[-1].get("pairs") if done else 0),
                         "score": last.get("youeye-apprentice"), "foundation_score": last.get("foundation (untrained)")}
    t = _read(REG / "teachers" / "teachers.json", {}) or {}
    out["teachers"] = {"assigned": t.get("teachers") or [], "status": t.get("status", "unknown"),
                       "tryouts": len(list((REG / "teachers" / "tryouts").glob("*.json")))}
    exps = [_read(p, {}) for p in sorted((REG / "lab" / "experiments").glob("*.json"))]
    pend = _read(REG / "lab" / "pending.json")
    out["lab"] = {"experiments": [{"id": e.get("id"), "status": e.get("status"),
                                   "sessions": sum(1 for s in e.get("sessions", []) if not s.get("void")),
                                   "call": (e.get("verdict") or {}).get("call")} for e in exps],
                  "pending_job": pend.get("slug") if pend else None,
                  "pending_hours": _age_h(pend.get("pushed"), now) if pend else None}
    try:
        from .recruit_queue import status
        st = status()
        out["tryouts"] = {"queue": len(st), "tested": sum(1 for x in st if x["tested"]),
                          "untested": sum(1 for x in st if not x["tested"])}
    except Exception as e:  # noqa: BLE001
        out["tryouts"] = {"error": f"{type(e).__name__}: {str(e)[:120]}"}
    hive = board.get("hive") or {}
    out["tests"] = {"runs": len(board.get("runs") or []), "last": board.get("updated"),
                    "hours_since": _age_h(board.get("updated"), now),
                    "overall": (hive.get("overall") or [None])[-3:],
                    "skills": {k: v[-1] for k, v in hive.items() if v and v[-1] is not None and k != "overall"}}
    return out


def research(now: float) -> dict:
    d = REG / "scout"
    log = []
    if (d / "screened.jsonl").exists():
        for line in (d / "screened.jsonl").read_text().splitlines():
            try:
                log.append(json.loads(line))
            except ValueError:
                continue
    day = [e for e in log if (_age_h(e.get("ts"), now) or 1e9) <= 24]
    best = lambda es: max((min(s["score"] for s in e["screens"] if "score" in s) for e in es
                           if any("score" in s for s in e["screens"])), default=None)
    topics = (_read(d / "topics.json", {}) or {}).get("topics", [])
    return {"screened_total": len(log), "screened_24h": len(day), "best_24h": best(day), "best_ever": best(log),
            "last": log[-1]["ts"] if log else None, "topics": len(topics),
            "topics_grown": sum(1 for t in topics if t.get("origin") == "grown"),
            "discoveries": len(list((REG / "discoveries").glob("*.json"))) if (REG / "discoveries").exists() else 0}


def experimental() -> dict:
    from lab import models as m
    led = REG / "lab-ledger" / "ledger.jsonl"
    return {"models": len(m.MODELS), "questions": len({x.question for x in m.MODELS.values()}),
            "measurements": sum(1 for _ in led.open()) if led.exists() else 0}


def resources() -> dict:
    rows = _read(REG / "resources" / "resources.json", []) or []
    rows = rows if isinstance(rows, list) else rows.get("resources", [])
    by = {r["id"]: r for r in rows}
    k = by.get("kaggle-gpu", {})
    hf = by.get("hf-datasets", {})
    use = (_read(REG / "runner" / "usage.json", {}) or {}).get(time.strftime("%Y-%m", time.gmtime()), {})
    return {"gpu_hours_left": (k.get("capacity") or {}).get("gpu_hours_left"), "gpu_refresh": k.get("expires_at"),
            "gpu_checked": k.get("measured_at"), "storage_gb": (hf.get("capacity") or {}).get("used_gb"),
            "storage_safe_gb": (hf.get("capacity") or {}).get("safe_gb"),
            "runner_minutes_month": use.get("minutes"), "runner_runs_month": use.get("runs"),
            "runner_last": (use.get("last") or {}).get("at"), "runner_last_outcome": (use.get("last") or {}).get("outcome")}


def work() -> dict:
    states: dict[str, int] = {}
    for p in (REG / "work").glob("*.json"):
        s = (_read(p, {}) or {}).get("state", "?")
        states[s] = states.get(s, 0) + 1
    return states


def summary(probe: dict | None = None, env=None, now: float | None = None) -> dict:
    now = time.time() if now is None else now
    return {"updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)), "probe": probe or {},
            "keys": _safe(keys, env), "training": _safe(training, now), "research": _safe(research, now),
            "experimental": _safe(experimental), "resources": _safe(resources), "work": _safe(work)}


# ---- what is wrong -------------------------------------------------------------------------------------------------
def findings(s: dict, lab_step: dict | None = None, now: float | None = None) -> list[dict]:
    """Notices for the phone: {key, kind, title, summary[, probe]}. Plain words; the creator reads them."""
    now = time.time() if now is None else now
    out = []
    k = s.get("keys") or {}
    for name in k.get("missing", []) if k.get("checked") else []:
        if name in OPTIONAL:
            out.append({"key": f"health:key:{name}", "kind": "update", "title": f"{name} not set (paid, your choice)",
                        "summary": f"Without it: {KEYS[name]}. Leaving it off keeps the hive free-only."})
        else:
            out.append({"key": f"health:key:{name}", "kind": "action", "title": f"Add {name} to GitHub",
                        "summary": f"The scheduled runner received no {name}, so this does not work: {KEYS[name]}. "
                                   "On GitHub: You-eye > Settings > Secrets and variables > Actions > Secrets tab > "
                                   f"New repository secret, named exactly {name}. This clears itself once it arrives."})
    p = s.get("probe") or {}
    for res, what in (("gemini-free", "Gemini"), ("groq-free", "Groq"), ("openrouter-free", "OpenRouter"),
                      ("hf-datasets", "Hugging Face storage")):
        if p.get(res) == "error":
            out.append({"key": f"health:probe:{res}", "kind": "problem", "title": f"{what} not answering",
                        "summary": f"The runner's check of {what} failed this pass. The hive works around it with the "
                                   "other members; this clears itself when the check passes again."})
    tr = s.get("training") or {}
    lab = tr.get("lab") or {}
    if lab.get("pending_job") and (lab.get("pending_hours") or 0) > 8 and lab_step and "error" in lab_step:
        out.append({"key": "health:lab:stranded", "kind": "problem", "title": "AI lab job finished but not collected",
                    "summary": f"{lab['pending_job']} was sent to Kaggle {lab['pending_hours']} hours ago and the runner "
                               f"cannot collect it ({str(lab_step['error'])[:120]}). Claude's daily Kaggle session collects "
                               "it meanwhile."})
    ap = tr.get("apprentice") or {}
    if (ap.get("trained") and ap.get("score") is not None and ap.get("foundation_score") is not None
            and ap["score"] <= ap["foundation_score"]):
        out.append({"key": "health:train:apprentice-flat", "kind": "problem",
                    "title": "The hive's own model has not improved yet",
                    "summary": f"In its latest test the apprentice scored {ap['score']}, its untrained base "
                               f"{ap['foundation_score']} (few questions: no measurable difference). It learned from only "
                               f"{ap.get('examples')} examples and {ap.get('pairs')} pairs; it needs far more lessons."})
    te = tr.get("teachers") or {}
    if te.get("tryouts") and not te.get("assigned"):
        out.append({"key": "health:train:no-teachers", "kind": "problem", "title": "No teachers: daily lessons are skipped",
                    "summary": f"{te['tryouts']} teacher tryouts so far; none helped weaker members measurably, so no "
                               "lessons are given until a tryout finds a teacher."})
    tests = tr.get("tests") or {}
    if tests.get("hours_since") is not None and tests["hours_since"] > TESTS_STALE_HOURS:
        out.append({"key": "health:tests:stale", "kind": "problem", "title": "Hive tests have not run on time",
                    "summary": f"The last hive test was {tests['hours_since']} hours ago; they should run once a day "
                               "(10 PM Central) when the month's free GitHub minutes allow it."})
    rs = s.get("research") or {}
    if rs.get("screened_total") and rs.get("screened_24h") == 0:
        out.append({"key": "health:scout:idle", "kind": "problem", "title": "The research scout screened nothing today",
                    "summary": f"No paper screened in 24 hours (last: {rs.get('last')}). Usually every free screener "
                               "is out of quota or the runner had no time left."})
    res = s.get("resources") or {}
    left, refresh = res.get("gpu_hours_left"), res.get("gpu_refresh")
    if left is not None and refresh:
        days = (_age_h(refresh, now) or 0) / -24
        if 0 < days <= 3 and left >= 15:
            out.append({"key": "health:gpu:unused", "kind": "update", "title": "Free GPU hours going unused",
                        "summary": f"{left} of 30 free Kaggle GPU hours are left and they reset in {days:.0f} days. The "
                                   "daily Kaggle session spends them on model try-outs and training."})
    return out


def run(ledger=None, probe: dict | None = None, lab_step: dict | None = None, *, env=None, now: float | None = None,
        out: Path | None = None) -> dict:
    """Runner pass: save the summary, post what is wrong, resolve what is fixed. Returns a short report."""
    from . import notices
    s = summary(probe, env, now)
    found = findings(s, lab_step, now)
    s["problems"] = [f["title"] for f in found if f["kind"] != "update"]
    p = out or OUT
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n")
    for f in found:
        notices.add(f["kind"], f["title"], f["summary"], by="hive health check", key=f["key"], probe=f.get("probe"),
                    owner="hive")
    active = {f["key"] for f in found}
    prefixes = ["health:probe:", "health:lab:", "health:train:", "health:tests:", "health:scout:", "health:gpu:"]
    if (s.get("keys") or {}).get("checked"):
        prefixes.append("health:key:")   # key notices can only be cleared by a pass that could see the keys
    resolved = [i for pre in prefixes for i in notices.reconcile(pre, active, "checked by the runner: fixed", now=now)]
    return {"problems": s["problems"], "posted": len(found), "resolved": resolved}


def load() -> dict | None:
    return _read(OUT)


if __name__ == "__main__":
    print(json.dumps(summary(), indent=1))
