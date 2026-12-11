"""Plan before every task or test: check every member's live status, limits and remaining credits, then assign.

The creator's standing rule (2026-12-11): "System always checks all available resources when doing a task and
optimizes for best result feasible with each hive member's exact information taken into account, including
availability of the work it can do with its available credits or limits, and then coordinates them all
accordingly before starting the task or test."

What it does, before anything starts:
1. Profiles each candidate member:
   - its status in the verified pool;
   - whether it is resting after a rate limit;
   - its learned limits (tokens per request or minute, context window);
   - its measured speed;
   - its record on this kind of work.
   Manus is profiled by today's credit share and its prompt-size cut. The Kaggle GPU is profiled by hours left.
2. Works out whether each member can actually do this job (estimated input and output size against its limits,
   and the calls the job needs against its credits). It records the reason for every member left out.
3. Fills the roles with the best feasible members. Distinct providers come first (independence). A share of seats
   is filled at random, so newer or weaker members keep getting chances (no permanent leaders).
4. Saves the plan (registry/planner/plans/) and a ledger entry BEFORE the work starts. If a role cannot be filled
   safely, the plan says so and the caller must not start.

Limits are learned. When a provider refuses a request as too large (e.g. Groq's "Limit 8000, Requested 12664"),
`learn_from_error` stores that ceiling, so the next plan never sends it a job that size again.
"""
from __future__ import annotations

import json
import random
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "registry" / "planner"
LIMITS = DIR / "limits.json"
PLANS = DIR / "plans"

# Known ceilings, each with where it came from. Learned ones are added to limits.json at run time.
SEED_LIMITS = {
    "groq:openai/gpt-oss-120b": {"request_tokens": 8000, "source": "Groq HTTP 413 on 2026-12-11: TPM limit 8000"},
    "manus": {"prompt_chars": 20_000_000, "source": "long material goes whole as an attached file, up to 20 MB "
              "(open.manus.ai/docs/v2/task.create; hive/manus.message_content, 2026-12-11)"},
}
DEFAULT_CONTEXT = {"gemini": 1_000_000, "groq": 128_000, "openrouter": 128_000, "local": 32_000}
# Groq's free tier limits tokens per minute per model (6,000-12,000 on most). Until a model's own ceiling is
# known, assume the low end, so a large job is never sent where it will be refused.
DEFAULT_REQUEST = {"groq": 8000}
MANUS_CREDITS_PER_CALL = 60       # rough planning figure; refined once measured usage is recorded
EXPLORE = 0.2


class PlanError(RuntimeError):
    pass


def est_tokens(text_or_chars) -> int:
    """Rough token count (about 4 characters a token). An estimate, and labelled as one in every plan."""
    n = text_or_chars if isinstance(text_or_chars, int) else len(text_or_chars)
    return max(1, n // 4)


def provider_of(name: str) -> str:
    if name == "manus":
        return "manus"
    if name.startswith("local"):
        return "local"
    return re.split(r"[:/]", name)[0]


# ---- learned limits ---------------------------------------------------------------------------------
def limits(path: Path | None = None) -> dict:
    path = path or LIMITS
    out = {k: dict(v) for k, v in SEED_LIMITS.items()}
    try:
        for k, v in json.loads(path.read_text()).items():
            out.setdefault(k, {}).update(v)
    except (OSError, ValueError):
        pass
    return out


def learn_from_error(member: str, message: str, path: Path | None = None) -> dict | None:
    """Store a ceiling a provider just told us about. Returns what was learned, or None."""
    path = path or LIMITS
    learned = {}
    m = re.search(r"Limit (\d+), Requested (\d+)", message)
    if m:
        learned["request_tokens"] = int(m.group(1))
    m = re.search(r"maximum context length is (\d+)", message)
    if m:
        learned["context"] = int(m.group(1))
    if not learned:
        return None
    try:
        cur = json.loads(path.read_text())
    except (OSError, ValueError):
        cur = {}
    entry = cur.setdefault(member, {})
    entry.update(learned)
    entry["source"] = f"learned from a refusal {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}: {message[:160]}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cur, indent=1, sort_keys=True) + "\n")
    return learned


def learn_from_headers(member: str, headers, path: Path | None = None, now: float | None = None) -> dict | None:
    """Store the per-minute token and daily request ceilings a provider states in its reply headers (Groq does).
    Written only when they change, so normal traffic costs nothing."""
    path = path or LIMITS
    learned = {}
    for key, name in (("x-ratelimit-limit-tokens", "request_tokens"), ("x-ratelimit-limit-requests", "requests_per_day")):
        v = headers.get(key)
        if v and str(v).isdigit():
            learned[name] = int(v)
    if not learned:
        return None
    try:
        cur = json.loads(path.read_text())
    except (OSError, ValueError):
        cur = {}
    entry = cur.setdefault(member, {})
    if all(entry.get(k) == v for k, v in learned.items()):
        return None
    entry.update(learned)
    entry["source"] = (f"measured from the provider's rate-limit headers "
                       f"{time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(now))}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cur, indent=1, sort_keys=True) + "\n")
    return learned


# ---- measured record --------------------------------------------------------------------------------
def record(bade_dir: Path = ROOT / "registry" / "bade") -> dict:
    """Per member, per category: independently measured results. Today: BADE builds graded by contract tests
    the members did not write. Returns {category: {member: {"score": 0..1, "n": runs}}}."""
    out: dict[str, dict[str, dict]] = {}
    for f in sorted(bade_dir.glob("[0-9]*.json")):
        try:
            t = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        for team in (t.get("teams") or {}).values():
            built = [v for v in team.get("versions", []) if v.get("kind") != "council_example"]
            if not built:
                continue
            score = _pass_fraction(str(built[0].get("tests", "")))   # first attempt: the members' own ability
            if score is None:
                continue
            for mbr in team.get("members", []):
                s = out.setdefault("code", {}).setdefault(mbr, {"total": 0.0, "n": 0})
                s["total"] += score
                s["n"] += 1
    for cat in out.values():
        for s in cat.values():
            s["score"] = round(s.pop("total") / s["n"], 3)
    # Judgement: whose calls held up when members disagreed (hive/dissent.py). "review" and "council" roles
    # are planned from these; each kind of review also counts toward the general "review" record.
    try:
        from . import dissent
        tr = dissent.track_record(dissent.STORE)
    except Exception:   # noqa: BLE001 - no record yet
        tr = {}
    agg: dict[str, dict] = {}
    for cat, members in tr.items():
        out[cat] = {m: {"score": s["score"], "n": s["n"]} for m, s in members.items()}
        if cat.startswith("review:"):
            for m, s in members.items():
                a = agg.setdefault(m, {"right": 0, "n": 0})
                a["right"] += s["right"]
                a["n"] += s["n"]
    if agg:
        out["review"] = {m: {"score": round((a["right"] + 1) / (a["n"] + 2), 3), "n": a["n"]} for m, a in agg.items()}
    return out


def _pass_fraction(tests: str) -> float | None:
    p = re.search(r"(\d+) passed", tests)
    f = re.search(r"(\d+) failed", tests)
    e = re.search(r"(\d+) error", tests)
    passed, failed = int(p.group(1)) if p else 0, (int(f.group(1)) if f else 0) + (int(e.group(1)) if e else 0)
    return passed / (passed + failed) if passed + failed else None


# ---- live status ------------------------------------------------------------------------------------
def live_status(*, manus: bool = True, kaggle: bool = False) -> dict:
    """What is true right now. Every probe that fails is reported, never guessed."""
    from . import resources
    st: dict = {"resting": resources.probe_cooldowns(), "checked": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())}
    if manus:
        try:
            cap = resources.probe_manus()["capacity"]
            st["manus"] = {"credits_left_today": max(0, (cap.get("today_allowance") or 0) - (cap.get("spent_today") or 0)),
                           **cap}
        except Exception as e:   # noqa: BLE001 - recorded, and Manus is then treated as unavailable
            st["manus"] = {"error": f"{type(e).__name__}: {str(e)[:160]}", "credits_left_today": 0}
    if kaggle:
        try:
            st["kaggle"] = resources.probe_kaggle()["capacity"]
        except Exception as e:   # noqa: BLE001
            st["kaggle"] = {"error": f"{type(e).__name__}: {str(e)[:160]}", "gpu_hours_left": 0}
    return st


def _pool_index() -> dict:
    try:
        from .pool import load
        return {r["id"]: r for r in load()}
    except Exception:   # noqa: BLE001 - the plan then says "not in the verified pool"
        return {}


# ---- the plan ---------------------------------------------------------------------------------------
def feasibility(name: str, *, input_tokens: int, output_tokens: int, calls: int, status: dict, lim: dict,
                pool: dict) -> tuple[bool, str]:
    prov = provider_of(name)
    if prov == "manus":
        m = status.get("manus") or {}
        if m.get("error"):
            return False, f"Manus status unknown: {m['error']}"
        need = MANUS_CREDITS_PER_CALL * calls
        if m.get("credits_left_today", 0) < need:
            return False, f"Manus has {m.get('credits_left_today', 0)} credits left today; this job needs about {need}"
        cut = lim.get("manus", {}).get("prompt_chars")
        if cut and input_tokens * 4 > cut:
            return False, f"input is about {input_tokens * 4:,} characters; Manus accepts at most {cut:,}"
        return True, "ok"
    model = name.split("/", 1)[1] if prov == "gemini" and "/" in name else name.split(":", 1)[-1]
    for k, until in (status.get("resting") or {}).items():
        if k in (name, model) or k.endswith(model):
            return False, f"resting after a rate limit until {until}"
    if pool and prov != "local":
        key = model if prov == "gemini" else name
        row = pool.get(key)
        if row is not None and row.get("status") != "passed":
            return False, f"not passing in the verified pool ({row.get('status')})"
    L = lim.get(name, {})
    need = input_tokens + output_tokens
    ceiling = L.get("request_tokens") or DEFAULT_REQUEST.get(prov)
    if ceiling and need > ceiling:
        src = L.get("source") if L.get("request_tokens") else "assumed free-tier limit until measured"
        return False, f"needs about {need:,} tokens per request; its limit is {ceiling:,} ({src})"
    ctx = L.get("context") or DEFAULT_CONTEXT.get(prov)
    if ctx and need > ctx:
        return False, f"needs about {need:,} tokens; its context window is about {ctx:,}"
    return True, "ok"


def plan(job: str, members: list[str], roles: dict[str, int], *, category: str = "general", input_tokens: int,
         output_tokens: int = 4000, calls: int = 1, distinct_providers: bool = True, explore: float = EXPLORE,
         seed: int | None = None, status: dict | None = None, perf: dict | None = None, ledger=None,
         save: bool = True, store: Path = PLANS) -> dict:
    """Assign `roles` ({role: count}, filled in order) from `members`. Never starts anything itself."""
    seed = seed if seed is not None else random.SystemRandom().randrange(1 << 30)
    rng = random.Random(seed)
    status = status if status is not None else live_status(manus="manus" in members)
    lim, pool = limits(), _pool_index()
    perf = perf if perf is not None else record()
    cat = perf.get(category, {})
    feasible, excluded = [], {}
    for m in dict.fromkeys(members):
        ok, why = feasibility(m, input_tokens=input_tokens, output_tokens=output_tokens, calls=calls,
                              status=status, lim=lim, pool=pool)
        if ok:
            feasible.append(m)
        else:
            excluded[m] = why

    order = {m: i for i, m in enumerate(dict.fromkeys(members))}

    def rank(m):
        # A measured record counts first. Untested members get a prior from the order they were offered in
        # (callers list the strongest first, e.g. default_minds), so a tiny model never outranks a large one
        # on luck alone.
        r = cat.get(m)
        return (r["score"] if r else 0.55 - 0.01 * order[m], rng.random())
    ranked = sorted(feasible, key=rank, reverse=True)
    assignments, used, used_prov, warnings, why = {}, set(), set(), [], {}
    for role, count in roles.items():
        assignments[role] = []
        for _ in range(count):
            left = [m for m in ranked if m not in used]
            fresh = [m for m in left if provider_of(m) not in used_prov] if distinct_providers else left
            choose_from = fresh or left
            if not choose_from:
                warnings.append(f"role {role!r}: not enough feasible members ({len(assignments[role])} of {count})")
                break
            if fresh != left and not fresh:
                warnings.append(f"role {role!r}: providers repeat (only {len(used_prov)} distinct providers feasible)")
            if rng.random() < explore:
                # Exploration gives untried or weaker members a chance, but only from the better half, so a
                # seat is never handed to a member clearly unfit for the job.
                pool_half = choose_from[:max(1, (len(choose_from) + 1) // 2)] if explore < 1 else choose_from
                pick, how = rng.choice(pool_half), "exploration seat (random)"
            else:
                pick = choose_from[0]
                r = cat.get(pick)
                how = f"best measured record in {category}: {r['score']:.0%} over {r['n']} run(s)" if r else "no record here yet; ranked by listed strength"
            assignments[role].append(pick)
            why[pick] = how
            used.add(pick)
            used_prov.add(provider_of(pick))
    short = [r for r, c in roles.items() if len(assignments[r]) < c]
    p = {"job": job, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seed": seed, "category": category,
         "estimate": {"input_tokens": input_tokens, "output_tokens": output_tokens, "calls_per_member": calls,
                      "note": "token counts are estimates (about 4 characters a token)"},
         "assignments": assignments, "why": why, "excluded": excluded, "warnings": list(dict.fromkeys(warnings)),
         "status": {k: v for k, v in status.items()}, "feasible": not short,
         "verdict": "ready to start" if not short else f"do not start: cannot fill {', '.join(short)}"}
    if save:
        store.mkdir(parents=True, exist_ok=True)
        n = len(list(store.glob("*.json"))) + 1
        p["id"] = n
        (store / f"{n:04d}.json").write_text(json.dumps(p, indent=1) + "\n")
    if ledger is not None:
        e = ledger.add("decision", f"Plan for {job}: {p['verdict']}"[:200], body=summary(p), division="swarm_controller",
                       actor="hive:planner", actor_type="system", data={"plan": p.get("id"), "seed": seed})
        p["ledger_id"] = e.id
        if save:
            (store / f"{p['id']:04d}.json").write_text(json.dumps(p, indent=1) + "\n")
    return p


def require(p: dict) -> dict:
    """Callers start only on a feasible plan."""
    if not p["feasible"]:
        raise PlanError(summary(p))
    return p


def summary(p: dict) -> str:
    lines = [f"PLAN: {p['job']} ({p['verdict']})",
             (f"Estimate: about {p['estimate']['input_tokens']:,} tokens in, {p['estimate']['output_tokens']:,} out, "
              f"{p['estimate']['calls_per_member']} call(s) each")]
    for role, ms in p["assignments"].items():
        lines += [f"  {role}: {m} ({p['why'].get(m, '')})" for m in ms] or [f"  {role}: (none)"]
    if p["excluded"]:
        lines.append("Left out:")
        lines += [f"  {m}: {why}" for m, why in p["excluded"].items()]
    lines += [f"WARNING: {w}" for w in p["warnings"]]
    return "\n".join(lines)


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m hive.planner", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="plan a job against everyone's live status (saves nothing)")
    c.add_argument("--job", default="dry run")
    c.add_argument("--input-file", nargs="*", default=[], help="material the members will receive")
    c.add_argument("--input-tokens", type=int, default=0)
    c.add_argument("--output-tokens", type=int, default=4000)
    c.add_argument("--role", action="append", default=[], help="name=count, e.g. evaluator=3 (repeatable)")
    c.add_argument("--category", default="general")
    c.add_argument("--manus", action="store_true", help="consider Manus too")
    sub.add_parser("record", help="measured results per member and category")
    sub.add_parser("limits", help="known and learned limits")
    a = ap.parse_args(argv)
    if a.cmd == "record":
        print(json.dumps(record(), indent=1))
        return 0
    if a.cmd == "limits":
        print(json.dumps(limits(), indent=1))
        return 0
    from .council import default_minds
    members = [n for n, _ in default_minds(12)] + (["manus"] if a.manus else [])
    tokens = a.input_tokens + sum(est_tokens(Path(f).read_text()) for f in a.input_file)
    roles = dict(r.split("=") for r in a.role) or {"worker": 3}
    p = plan(a.job, members, {k: int(v) for k, v in roles.items()}, category=a.category, input_tokens=tokens,
             output_tokens=a.output_tokens, save=False)
    print(summary(p))
    return 0 if p["feasible"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
