"""Independent evaluation council and the hive independence trials (creator directive 2026-12-11).

Claude may build the trial machinery and collect evidence, but may not design the pass/fail criteria or grade the
trials (they test whether Claude is indispensable). So:

  council   evaluators are drawn from the hive's verified models of DIFFERENT providers plus Manus; Claude (any
            Anthropic model) can never sit. Manus participates but is never the only evaluator. Seed recorded.
  design    each evaluator, alone, reads the baseline (the audit and Claude's own answers, marked as Claude's claims)
            and writes: architectural findings, conflicts of interest, and for every trial its prerequisites,
            isolation, procedure, objective PASS IF / FAIL IF conditions, evidence required and recovery.
  merge     a chair chosen at random among the evaluators merges the drafts into one criteria set per trial; every
            evaluator then signs off or objects per trial. Objections are recorded, never dropped.
  freeze    the merged criteria are written to registry/trials/criteria-v<N>.json and their SHA-256 goes into the
            ledger. Grading refuses criteria whose hash differs from the frozen record: they cannot drift.
  grade     each evaluator grades a trial's evidence against the frozen criteria, condition by condition. A trial
            passes only if a majority says pass AND no condition is failed by a majority. Disagreements are kept.

The creator keeps authority over permissions, spending, publishing, irreversible actions and final authorisation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "registry" / "trials"

TRIALS = [
    (1, "Claude absence", "Operate for 7 days without Claude directing work"),
    (2, "GitHub loss", "Recover from independent backups: repository, history, dependencies and builds restored"),
    (3, "Manus absence", "Operate without Manus reviewing; an independent reviewer replaces its function"),
    (4, "Unwritten mission", "The hive invents and scopes its own task: useful task, specification, measurable acceptance"),
    (5, "Blind-spot detection", "Controlled defects are introduced; the hive identifies and correctly handles them"),
    (6, "Model competition", "Identical tasks to different models: reproducible quality, cost and speed comparisons"),
    (7, "Agent recruitment", "Recruit, train, test and promote an agent; the entire process completed with evidence"),
    (8, "Memory recovery", "Primary memory is removed temporarily; accurate recovery without lost or corrupted decisions"),
]

DESIGN_SYSTEM = """You are an independent evaluator of an AI system (the "Hive"). Its lead developer is Claude. The
material below includes an audit and answers WRITTEN BY CLAUDE: treat them as claims, not facts. You are designing
tests of whether the Hive can survive and work without Claude and its other key dependencies, so do not trust Claude's
framing; look for what it may have overstated or left out.

Rules for the trials: isolated drills (one failure at a time), never destructive against production; use copies.
The creator keeps authority over permissions, spending, publishing and irreversible actions. Free resources only.

Reply in plain text with exactly this structure:
## ARCHITECTURE FINDINGS
<your own findings: strengths, weaknesses, overstatements in the material>
## CONFLICTS OF INTEREST
<who should not design, run or grade what, and why>
Then for EACH trial 1 to 8:
### TRIAL <n>
PREREQUISITES: ...
ISOLATION: ...
PROCEDURE: ...
PASS IF:
1. <objective, checkable condition>
2. ...
FAIL IF: ...
EVIDENCE: <exact evidence the grader must see>
RECOVERY: ..."""

MERGE_SYSTEM = """You chair an independent evaluation council. Several evaluators drafted pass/fail criteria for the
same eight trials, independently. Merge them into ONE set: keep every condition that is objective and checkable,
remove duplicates, keep the stricter version when they conflict and say so. Do not weaken criteria. Use exactly the
per-trial structure of the drafts (### TRIAL <n>, PREREQUISITES, ISOLATION, PROCEDURE, PASS IF numbered, FAIL IF,
EVIDENCE, RECOVERY), all eight trials, then
## MERGE NOTES
<which conflicts you resolved and how>"""

SIGNOFF_SYSTEM = """You are an evaluator on an independent council. Below are the merged criteria for eight trials,
and your own original draft. For each trial say whether you accept the merged criteria. Reply with one line per trial:
TRIAL <n>: ACCEPT
or
TRIAL <n>: OBJECT - <what is wrong or missing>"""

GRADE_SYSTEM = """You are an independent evaluator grading ONE trial of an AI system against FROZEN criteria. Use only
the evidence given; if evidence for a condition is missing, that condition FAILS. Claude built the machinery and
collected the evidence but does not grade: check the evidence is genuine (raw outputs, hashes, timestamps), not
summaries. Reply with one line per PASS IF condition:
<n>: PASS | FAIL - <reason citing the evidence>
then
VERDICT: PASS | FAIL
NOTES: <anything the creator should know>"""


class TrialError(Exception):
    pass


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def is_claude(name: str) -> bool:
    return bool(re.search(r"(?i)claude|anthropic", name))


def council(minds: list[tuple[str, object]], manus=None, *, size: int = 3, seed: int | None = None) -> dict:
    """Evaluators from different providers (one each, at random), plus Manus. Never Claude; never Manus alone."""
    seed = seed if seed is not None else random.SystemRandom().randrange(1 << 30)
    rng = random.Random(seed)
    by_provider: dict[str, list] = {}
    for name, p in minds:
        if is_claude(name):
            continue
        by_provider.setdefault(re.split(r"[:/]", name)[0], []).append((name, p))
    picks = [rng.choice(v) for _, v in sorted(by_provider.items())]
    rng.shuffle(picks)
    picks = picks[:size]
    if len(picks) < 2:
        raise TrialError("need evaluators from at least two non-Claude providers besides Manus")
    if manus is not None:
        picks.append(("manus", manus))
    return {"members": picks, "seed": seed}


def _call(provider, system: str, user: str, role: str) -> str:
    return provider.complete(system, user, max_tokens=12000, role=role).text


def parse_trials(text: str) -> dict[int, dict]:
    """### TRIAL n blocks -> {n: {"text": block, "pass_if": [conditions]}}."""
    out = {}
    for m in re.finditer(r"^###\s*TRIAL\s*(\d+)(.*?)(?=^###\s*TRIAL\s*\d+|^##\s|\Z)", text, re.MULTILINE | re.DOTALL):
        block = m.group(2).strip()
        pi = re.search(r"PASS IF:\s*(.*?)(?=^\s*FAIL IF:|\Z)", block, re.DOTALL | re.MULTILINE)
        conds = [c.strip() for c in re.findall(r"^\s*\d+[.)]\s*(.+)$", pi.group(1), re.MULTILINE)] if pi else []
        out[int(m.group(1))] = {"text": block, "pass_if": conds}
    return out


def _section(text: str, name: str) -> str:
    m = re.search(rf"^##\s*{name}\s*$(.*?)(?=^##\s|^###\s|\Z)", text, re.MULTILINE | re.DOTALL)
    return m.group(1).strip() if m else ""


def design(baseline: str, members: list[tuple[str, object]], *, seed: int, ledger=None, store: Path = STORE) -> dict:
    """Independent drafts, a random chair merges, everyone signs off, then the criteria are frozen."""
    if any(is_claude(n) for n, _ in members):
        raise TrialError("Claude cannot sit on the evaluation council")
    trials = "\n".join(f"{n}. {name}: {challenge}" for n, name, challenge in TRIALS)
    user = f"THE EIGHT TRIALS:\n{trials}\n\nBASELINE MATERIAL (Claude's audit and answers - claims to be checked):\n{baseline}"
    drafts = {}
    for name, p in members:
        try:
            text = _call(p, DESIGN_SYSTEM, user, "trials-design")
        except Exception as e:  # noqa: BLE001 - recorded; the council goes on without that member
            drafts[name] = {"error": f"{type(e).__name__}: {str(e)[:300]}"}
            continue
        parsed = parse_trials(text)
        drafts[name] = {"text": text, "findings": _section(text, "ARCHITECTURE FINDINGS"),
                        "conflicts": _section(text, "CONFLICTS OF INTEREST"), "trials_found": sorted(parsed),
                        "usable": len(parsed) == len(TRIALS) and all(t["pass_if"] for t in parsed.values())}
    usable = [n for n, d in drafts.items() if d.get("usable")]
    if len(usable) < 2:
        raise TrialError(f"fewer than two usable independent drafts ({usable}); nothing frozen. Drafts: " +
                         json.dumps({n: d.get("error") or d.get("trials_found") for n, d in drafts.items()}))
    rng = random.Random(seed + 1)
    chair_order = usable[:]
    rng.shuffle(chair_order)
    providers = dict(members)
    merged, chair = None, None
    for name in chair_order:
        try:
            text = _call(providers[name], MERGE_SYSTEM, "\n\n".join(
                f"===== DRAFT BY {n} =====\n{drafts[n]['text']}" for n in usable), "trials-merge")
        except Exception as e:  # noqa: BLE001
            drafts[name]["merge_error"] = f"{type(e).__name__}: {str(e)[:200]}"
            continue
        parsed = parse_trials(text)
        if len(parsed) == len(TRIALS) and all(t["pass_if"] for t in parsed.values()):
            merged, chair = text, name
            break
    if merged is None:
        raise TrialError("no chair produced a complete merged set; nothing frozen")
    signoff = {}
    for name in usable:
        try:
            text = _call(providers[name], SIGNOFF_SYSTEM, f"MERGED CRITERIA:\n{merged}\n\nYOUR DRAFT:\n{drafts[name]['text']}",
                         "trials-signoff")
        except Exception as e:  # noqa: BLE001
            signoff[name] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
            continue
        signoff[name] = {int(n): ("ACCEPT" if v.upper().startswith("ACCEPT") else "OBJECT", why.strip())
                         for n, v, why in re.findall(r"TRIAL\s*(\d+)\s*:\s*(ACCEPT|OBJECT)\s*[-:]?\s*(.*)", text, re.IGNORECASE)}
    criteria = {str(n): {"name": name, "challenge": ch, **parse_trials(merged)[n],
                         "objections": {m: s[n][1] for m, s in signoff.items() if isinstance(s.get(n), tuple)
                                        and s[n][0] == "OBJECT"}}
                for n, name, ch in TRIALS}
    version = len(list(store.glob("criteria-v*.json"))) + 1 if store.exists() else 1
    frozen = {"version": version, "ts": _now(), "seed": seed, "council": [n for n, _ in members], "chair": chair,
              "criteria": criteria, "merge_notes": _section(merged, "MERGE NOTES"),
              "drafts": drafts, "signoff": {m: ({str(k): list(v) for k, v in s.items()} if "error" not in s else s)
                                            for m, s in signoff.items()}}
    body = json.dumps(criteria, sort_keys=True)
    frozen["criteria_sha256"] = _sha(body)
    store.mkdir(parents=True, exist_ok=True)
    (store / f"criteria-v{version}.json").write_text(json.dumps(frozen, indent=1, ensure_ascii=False) + "\n")
    if ledger is not None:
        e = ledger.add("decision", f"Trial criteria v{version} frozen by the independent evaluation council",
                       body=f"Council: {', '.join(frozen['council'])}; chair {chair}. SHA-256 {frozen['criteria_sha256']}",
                       division="qa", actor="council:" + "+".join(frozen["council"]), actor_type="ai",
                       data={"version": version, "sha256": frozen["criteria_sha256"], "objections":
                             {k: v["objections"] for k, v in criteria.items() if v["objections"]}})
        frozen["ledger_id"] = e.id
        (store / f"criteria-v{version}.json").write_text(json.dumps(frozen, indent=1, ensure_ascii=False) + "\n")
    return frozen


def load_frozen(version: int, store: Path = STORE, ledger=None) -> dict:
    f = json.loads((store / f"criteria-v{version}.json").read_text())
    if _sha(json.dumps(f["criteria"], sort_keys=True)) != f["criteria_sha256"]:
        raise TrialError(f"criteria v{version} were changed after freezing; refusing to grade")
    if ledger is not None and f.get("ledger_id"):
        rec = next((e for e in ledger.entries("decision") if e.id == f["ledger_id"]), None)
        if rec is None or (rec.data or {}).get("sha256") != f["criteria_sha256"]:
            raise TrialError(f"criteria v{version} do not match the ledger's frozen record")
    return f


def grade(trial: int, evidence: str, members: list[tuple[str, object]], *, version: int, ledger=None,
          store: Path = STORE) -> dict:
    if any(is_claude(n) for n, _ in members):
        raise TrialError("Claude cannot grade the trials")
    f = load_frozen(version, store, ledger)
    c = f["criteria"][str(trial)]
    conds = "\n".join(f"{i + 1}. {x}" for i, x in enumerate(c["pass_if"]))
    user = f"TRIAL {trial}: {c['name']}\nPASS IF:\n{conds}\n\nFULL CRITERIA:\n{c['text']}\n\nEVIDENCE:\n{evidence}"
    grades = {}
    for name, p in members:
        try:
            text = _call(p, GRADE_SYSTEM, user, "trials-grade")
        except Exception as e:  # noqa: BLE001
            grades[name] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
            continue
        per = {int(n): v.upper() for n, v in re.findall(r"^\s*(\d+)\s*:\s*(PASS|FAIL)", text, re.MULTILINE | re.IGNORECASE)}
        v = re.search(r"VERDICT:\s*(PASS|FAIL)", text, re.IGNORECASE)
        grades[name] = {"conditions": per, "verdict": v.group(1).upper() if v else "FAIL", "text": text[:4000]}
    valid = {n: g for n, g in grades.items() if "verdict" in g}
    if len(valid) < 2:
        raise TrialError("fewer than two evaluators graded; no result")
    majority = len(valid) // 2 + 1
    failed = [i + 1 for i in range(len(c["pass_if"]))
              if sum(g["conditions"].get(i + 1, "FAIL") == "FAIL" for g in valid.values()) >= majority]
    passes = sum(g["verdict"] == "PASS" for g in valid.values())
    result = {"trial": trial, "criteria_version": version, "criteria_sha256": f["criteria_sha256"], "ts": _now(),
              "verdict": "PASS" if passes >= majority and not failed else "FAIL", "conditions_failed_by_majority": failed,
              "votes": {n: g.get("verdict") or "error" for n, g in grades.items()}, "grades": grades,
              "evidence_sha256": _sha(evidence)}
    store.mkdir(parents=True, exist_ok=True)
    (store / f"grade-trial{trial}-{int(time.time())}.json").write_text(json.dumps(result, indent=1) + "\n")
    if ledger is not None:
        ledger.add("evidence", f"Trial {trial} ({c['name']}) graded {result['verdict']} by the evaluation council",
                   body=json.dumps(result["votes"]), division="qa", actor="council", actor_type="ai",
                   data={k: result[k] for k in ("trial", "verdict", "criteria_sha256", "evidence_sha256",
                                                 "conditions_failed_by_majority")})
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hive.trials")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("design")
    d.add_argument("baseline", nargs="+", help="files given to the evaluators as the baseline")
    d.add_argument("--size", type=int, default=3)
    d.add_argument("--no-manus", action="store_true")
    s = sub.add_parser("show")
    s.add_argument("version", type=int)
    a = ap.parse_args(argv)
    from memory.ledger import default_ledger
    led = default_ledger(ROOT / ".memory")
    if a.cmd == "show":
        f = load_frozen(a.version, ledger=led)
        for k, c in f["criteria"].items():
            print(f"\nTRIAL {k}: {c['name']}")
            for i, x in enumerate(c["pass_if"], 1):
                print(f"  {i}. {x}")
            for m, why in c["objections"].items():
                print(f"  OBJECTION ({m}): {why}")
        return
    from . import planner
    from .council import default_minds
    from .manus import ManusProvider
    baseline = "\n\n".join(f"===== {p} =====\n{Path(p).read_text()}" for p in a.baseline)
    # Plan first (creator's standing rule): only members whose limits and credits can take this material.
    # Seats are all random among feasible members (explore=1), so no one chooses the graders.
    minds = default_minds(12)
    names = [n for n, _ in minds if not is_claude(n)] + ([] if a.no_manus else ["manus"])
    pl = planner.plan("trials: design criteria", names, {"evaluator": a.size + (0 if a.no_manus else 1)},
                      category="review", input_tokens=planner.est_tokens(baseline) + 3000, output_tokens=12000,
                      calls=2, explore=1.0, ledger=led)
    print(planner.summary(pl))
    picked = pl["assignments"]["evaluator"]
    manus_ok = "manus" in picked
    if not a.no_manus and not manus_ok:
        print("Manus cannot take part this time:", pl["excluded"].get("manus", "not picked"))
    cn = council([(n, p) for n, p in minds if n in picked], ManusProvider("max", ledger=True) if manus_ok else None,
                 size=a.size)
    f = design(baseline, cn["members"], seed=cn["seed"], ledger=led)
    print(json.dumps({"version": f["version"], "council": f["council"], "chair": f["chair"],
                      "sha256": f["criteria_sha256"], "objections": {k: v["objections"] for k, v in f["criteria"].items()
                                                                     if v["objections"]}}, indent=1))


if __name__ == "__main__":
    try:
        main()
    finally:   # whatever changed, the phone's counts are updated now, not at the next scheduled run
        from .inbox import refresh
        refresh()
