"""BADE: bidirectional development. Two teams build the same task from opposite ends and meet at a contract.

Creator directive 2026-12-11 (Bidirectional Autonomous Development Engine). Built on what the hive already has:
the ledger (shared record, team notes), hive minds (council.default_minds), the upgrade pipeline's edit format,
checks and throwaway git worktrees (upgrades.py), and the normal approval path (upgrades.stage / approve /
rollback) for anything that reaches the live code.

  create    the shared spec: goal, requirements, the integration boundary (interface + which files form the
            FOUNDATION layer and which the TOP layer) and the shared contract tests. Teams cannot change these.
  assign    hive minds are split at random (seed recorded) into team A (forward), team B (backward) and an
            independent council that belongs to neither. More pairs = more teams (A1, B1, A2, B2 ...).
  build     each team works in its own git worktree on its own branch, writing only the task's files and its
            own test file. Forward: foundation first, thoroughly unit-tested, then the top on top of it.
            Backward: end-to-end tests of the finished requirements first, then the top layer, then the
            foundation it needs. A team's members take turns: one writes, the next repairs on test failure.
  review    each team reviews the other team's work (what is better, overlooked, wasteful, insecure, what
            depends on what, which requirement is missed, what fails) and the reviewed team may revise. A
            revision is kept only if it still passes; otherwise the team's earlier passing version stands.
  converge  every foundation x every top is put together at the boundary and tested: the shared contract
            tests, every team's own tests (each team's tests check the other's code), ruff security rules, and
            for candidates that pass, the full existing test suite (regression). Failures are traced to the
            layer and test file, both teams are told (ledger notes), each may send one repair, then retest.
  select    the council (no member of either team) sees only the evidence and votes. Votes count only among
            candidates that passed every gate: agreement never outranks a failing test. Ties and missing
            votes fall to the evidence order. The selection and reasons are recorded.
  integrate the selected files become an ordinary upgrade proposal and are staged against the full suite in a
            fresh worktree. Applying it to the live code still needs Claude or the creator (upgrades approve),
            and rollback stays available. Nothing here writes to the live code.

Every step adds timings, model calls, defects (test failures), integration failures and rework to the task's
metrics; the single-team candidates (A's own foundation+top, B's own) are reported next to any mixed one, so
whether two teams beat one is measured per task rather than assumed. Tasks live in registry/bade/<id>.json.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from itertools import product
from pathlib import Path

from . import upgrades as up

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "registry" / "bade"
TEST_TIMEOUT_S = 600
REVIEW_POINTS = ("better", "overlooked", "efficiency", "security", "dependencies", "requirements", "failure")

BUILD_SYSTEM = """You are {team}, one of two development teams in an AI hive building the SAME task from opposite
ends. The other team does not see your work until the teams meet at the integration boundary below.
{direction}
Rules: write ONLY these files: {files}. Write your own tests in {test_file} (pytest; plain asserts; build any
test data inside the test, e.g. with PIL or tmp_path). The interface in the spec is fixed: the other team's
code must be able to replace either of your layers, so keep every name and return shape exactly as specified
and do not import anything outside the standard library, PIL and numpy unless the spec says so.
Reply in plain text, no markdown fences:
TITLE: <short title>
WHY: <how your version meets the requirements>
LEARNED: <one or two lines: what you found out while building this that the other team should know>
@@@ CREATE <path>
<full file content>
@@@ END
(one CREATE block per file, every file listed above, plus your test file)"""

FORWARD = ("Your direction is FORWARD: start from the foundation. Build the FOUNDATION layer first, carefully,"
           " with unit tests for each foundation function; then build the TOP layer on your foundation.")
BACKWARD = ("Your direction is BACKWARD: start from the finished requirements. First write end-to-end tests that"
            " check the TOP layer against every requirement; then build the TOP layer; then work down and build"
            " the FOUNDATION it needs, keeping to the interface.")

REPAIR_NOTE = """Your team's previous version failed its tests. Fix it. Previous version and test output follow;
reply with the full corrected files in the same format."""

REVIEW_SYSTEM = """You are {team}. The other team built the same task from the opposite direction. Review their
work against the spec. Be specific and short. Reply in plain text with exactly these lines:
BETTER: <what they did better than a typical solution, or none>
OVERLOOKED: <cases or requirements they missed, or none>
EFFICIENCY: <waste or slow parts, or none>
SECURITY: <risks, or none>
DEPENDENCIES: <what their code depends on that could break, or none>
REQUIREMENTS: <which numbered requirements are not met, or all met>
FAILURE: <how it would fail in real use, or none>
ADOPT: <one idea from their work your own team should take, or none>"""

REVISE_NOTE = """The other team reviewed your work (below). Revise only if a point is right; a wrong point can be
ignored. Reply with the full files in the same format, or reply exactly NO CHANGE."""

COUNCIL_SYSTEM = """You are on the independent integration council of an AI hive. Two teams built the same task
from opposite ends; their layers were combined in every way and tested. You belong to neither team. Choose the
candidate to integrate using the evidence only: tests, security findings, regressions, size, speed and the
reviews. Only candidates marked ELIGIBLE (passed every gate) can be chosen. Do not prefer a team, a direction,
a model or whichever was built first. If every eligible candidate falls clearly short of what a capable team should
produce (sloppy, fragile, slow, or only barely meeting the requirements), you may reject them all: the council
then writes its own version as a worked example, and the teams must build the final version themselves from it.
Reply:
CHOICE: <candidate name, or REJECT ALL>
REASON: <the evidence that decides it, in two or three lines>"""

REDO_NOTE = """The independent council REJECTED every candidate. Its reasons, and a version the council wrote as a
worked example, follow. Learn from it: understand why your version fell short, then write YOUR OWN final version
that meets every requirement and is at least as good as the example. Reuse its ideas where they are right; fix
anything in it that is wrong. Reply with the full files in the same format, and a LEARNED line."""


class BadeError(Exception):
    pass


# ---- storage ----------------------------------------------------------------------------------------
def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def load(tid: int, store: Path = STORE) -> dict:
    p = store / f"{tid:04d}.json"
    if not p.exists():
        raise BadeError(f"no BADE task #{tid}")
    return json.loads(p.read_text())


def save(task: dict, store: Path = STORE):
    store.mkdir(parents=True, exist_ok=True)
    (store / f"{task['id']:04d}.json").write_text(json.dumps(task, indent=1, ensure_ascii=False) + "\n")
    if store == STORE:   # the creator's team memory is refreshed after every saved step (hive/team_memory.py)
        from .team_memory import safe_update
        safe_update()


def all_tasks(store: Path = STORE) -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(store.glob("*.json"))] if store.exists() else []


def _metric(task: dict, step: str, seconds: float, **more):
    m = task.setdefault("metrics", {"steps": [], "model_calls": 0, "chars_in": 0, "chars_out": 0, "defects": 0,
                                    "integration_failures": 0, "rework_rounds": 0})
    m["steps"].append({"step": step, "seconds": round(seconds, 1), **more})


def _note(ledger, task: dict, title: str, body: str = "", *, actor: str = "system", kind: str = "note", **data):
    if ledger is None:
        return
    e = ledger.add(kind, f"BADE #{task['id']}: {title}"[:200], body=body[:6000], division="development",
                   actor=actor, actor_type="system" if actor == "system" else "ai",
                   refs=[task["ledger_id"]] if task.get("ledger_id") else None, data={"bade": task["id"], **data})
    return e


def _call(task: dict, provider, system: str, user: str, role: str) -> str:
    text = provider.complete(system, user, max_tokens=12000, role=role).text
    m = task["metrics"]
    m["model_calls"] += 1
    m["chars_in"] += len(system) + len(user)
    m["chars_out"] += len(text)
    return text


# ---- create / assign --------------------------------------------------------------------------------
def create(title: str, goal: str, requirements: list[str], interface: str, foundation: list[str], top: list[str],
           contract_tests: str, *, author: str = "claude", ledger=None, store: Path = STORE, root: Path = ROOT) -> dict:
    """The shared spec. Contract tests are stored here and copied into every workspace; teams cannot edit them."""
    files = foundation + top
    for f in files:
        if (root / f).exists():
            raise BadeError(f"{f} already exists; BADE tasks build new files (edit existing code with upgrades)")
    probs = up.check_edits([{"path": f, "create": ""} for f in files], root)
    if probs:
        raise BadeError("; ".join(probs))
    tid = max([t["id"] for t in all_tasks(store)] or [0]) + 1
    task = {"id": tid, "title": title, "goal": goal, "requirements": requirements, "interface": interface,
            "layers": {"foundation": foundation, "top": top}, "contract_tests": contract_tests,
            "contract_path": f"tests/test_bade_{tid:04d}_contract.py", "author": author, "state": "created",
            "created": _now(), "teams": {}, "council": [], "history": []}
    _metric(task, "create", 0)
    if ledger is not None:
        e = ledger.add("decision", f"BADE #{tid}: {title}", body=goal + "\n\nRequirements:\n" +
                       "\n".join(f"{i + 1}. {r}" for i, r in enumerate(requirements)) + "\n\nInterface:\n" + interface,
                       division="development", actor=author, actor_type="ai", status="proposed",
                       data={"bade": tid, "foundation": foundation, "top": top})
        task["ledger_id"] = e.id
    save(task, store)
    return task


def assign(task: dict, minds: list[tuple[str, object]], *, pairs: int = 1, team_size: int = 2, council: int = 2,
           seed: int | None = None, ledger=None, store: Path = STORE) -> dict:
    """Random, recorded split: no team, direction or model gets the first pick by design."""
    need = pairs * 2 * team_size + 1
    if len(minds) < need:
        team_size = max(1, (len(minds) - 1) // (pairs * 2))
    if len(minds) < pairs * 2 + 1:
        raise BadeError(f"need at least {pairs * 2 + 1} minds (two teams per pair and a council); have {len(minds)}")
    seed = seed if seed is not None else random.SystemRandom().randrange(1 << 30)
    names = [n for n, _ in minds]
    random.Random(seed).shuffle(names)
    teams = {}
    for p in range(pairs):
        for side, direction in (("A", "forward"), ("B", "backward")):
            key = side if pairs == 1 else f"{side}{p + 1}"
            teams[key] = {"direction": direction, "members": [names.pop(0) for _ in range(team_size)],
                          "branch": f"bade/{task['id']}/{key}", "versions": [], "learned": [], "reviews_given": {}}
    task.update(teams=teams, council=names[:council], seed=seed, state="assigned")
    task["history"].append({"step": "assign", "ts": _now(), "seed": seed})
    _note(ledger, task, "teams assigned", json.dumps({k: v["members"] for k, v in teams.items()} |
                                                     {"council": task["council"]}), seed=seed)
    save(task, store)
    return task


# ---- workspaces -------------------------------------------------------------------------------------
def _git(root: Path, *a, check=True) -> str:
    return subprocess.run(["git", *a], cwd=root, check=check, capture_output=True, text=True).stdout


class Workspace:
    """A throwaway git worktree of HEAD with its own branch name; removed afterwards (the branch's commits are
    recorded in the task as file snapshots, so nothing depends on the worktree surviving)."""

    def __init__(self, root: Path, label: str):
        self.root, self.label = root, label
        self.tmp = Path(tempfile.mkdtemp(prefix=f"bade-{label.replace('/', '-')}-"))
        self.path = self.tmp / "wt"

    def __enter__(self):
        head = _git(self.root, "rev-parse", "HEAD").strip()
        _git(self.root, "worktree", "add", "-q", "--detach", str(self.path), head)
        (self.path / ".memory").mkdir(exist_ok=True)
        self.head = head
        return self

    def write(self, files: dict[str, str]):
        for path, text in files.items():
            p = self.path / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)

    def commit(self, message: str) -> str:
        _git(self.path, "add", "-A")
        _git(self.path, "-c", "user.name=hive-bade", "-c", "user.email=bade@hive.local", "commit", "-q",
             "--allow-empty", "-m", message)
        return _git(self.path, "rev-parse", "HEAD").strip()

    def pytest(self, paths: list[str], deselect: list[str] = ()) -> dict:
        t0 = time.time()
        cmd = [sys.executable, "-m", "pytest", "-q", "-rfE", "-p", "no:cacheprovider", *paths,
               *[x for d in deselect for x in ("--deselect", d)]]
        try:
            r = subprocess.run(cmd, cwd=self.path, capture_output=True, text=True, timeout=TEST_TIMEOUT_S, check=False)
            out, rc = r.stdout + r.stderr, r.returncode
        except subprocess.TimeoutExpired:
            out, rc = f"timed out after {TEST_TIMEOUT_S} s", -1
        return {"ok": rc == 0, "rc": rc, "seconds": round(time.time() - t0, 2), "summary": _summary(out),
                "failed": sorted(set(re.findall(r"^FAILED (\S+?)::", out, re.MULTILINE)) |
                                 set(re.findall(r"^ERROR (\S+)", out, re.MULTILINE))),
                "failed_ids": sorted(set(re.findall(r"^(?:FAILED|ERROR) (\S+::\S+)", out, re.MULTILINE))),
                "tail": out[-2500:]}

    def security(self, files: list[str]) -> dict:
        exe = shutil.which("ruff")
        if exe is None:   # fail closed: no security check, no eligibility
            return {"ok": False, "findings": [], "error": "ruff is not installed; the security gate could not run"}
        r = subprocess.run([exe, "check", "--no-cache", "--isolated", "--select", "S", "--ignore", "S101",
                            "--output-format", "concise", *files], cwd=self.path, capture_output=True, text=True,
                           check=False)
        found = [ln for ln in r.stdout.splitlines() if re.match(r"^\S+:\d+:\d+: S\d+", ln)]
        return {"ok": r.returncode in (0, 1) and not found, "findings": found[:20],
                "error": r.stderr[-300:] if r.returncode not in (0, 1) else ""}

    def __exit__(self, *exc):
        _git(self.root, "worktree", "remove", "--force", str(self.path), check=False)
        shutil.rmtree(self.tmp, ignore_errors=True)


def _summary(out: str) -> str:
    lines = [ln for ln in out.strip().splitlines() if re.search(r"\d+ (passed|failed|error)", ln)]
    return lines[-1].strip("= ") if lines else out.strip().splitlines()[-1][:200] if out.strip() else "no output"


def _counts(summary: str) -> tuple[int, int]:
    p = re.search(r"(\d+) passed", summary)
    f = sum(int(x) for x in re.findall(r"(\d+) (?:failed|errors?)\b", summary))
    return (int(p.group(1)) if p else 0), f


# ---- build ------------------------------------------------------------------------------------------
def _spec(task: dict) -> str:
    reqs = "\n".join(f"{i + 1}. {r}" for i, r in enumerate(task["requirements"]))
    return (f"TASK: {task['title']}\nGOAL: {task['goal']}\n\nREQUIREMENTS:\n{reqs}\n\nINTEGRATION BOUNDARY / "
            f"INTERFACE (fixed):\n{task['interface']}\n\nFOUNDATION layer files: {', '.join(task['layers']['foundation'])}"
            f"\nTOP layer files: {', '.join(task['layers']['top'])}\n\nSHARED CONTRACT TESTS (fixed; your code must "
            f"pass them):\n{task['contract_tests']}")


def _test_file(task: dict, team: str) -> str:
    return f"tests/test_bade_{task['id']:04d}_team_{team.lower()}.py"


def _parse(task: dict, team: str, text: str) -> tuple[dict | None, str, str]:
    """Reply -> ({path: text}, title/why, learned) limited to the team's allowed files; None if unusable."""
    obj = up.parse_draft(text)
    learned = re.search(r"^LEARNED:\s*(.+)$", text, re.MULTILINE)
    if obj is None:
        return None, "no usable files in the reply", ""
    allowed = set(task["layers"]["foundation"] + task["layers"]["top"] + [_test_file(task, team)])
    files, problems = {}, []
    for e in obj["edits"]:
        if "create" not in e or e["path"] not in allowed:
            problems.append(f"{e['path']}: not one of this team's files")
            continue
        files[e["path"]] = e["create"]
    missing = [f for f in task["layers"]["foundation"] + task["layers"]["top"] if f not in files]
    if missing:
        problems.append("missing " + ", ".join(missing))
    secretish = [p for p, t in files.items() if up.SECRETISH.search(t)]
    if secretish:
        problems.append("looks like a key in " + ", ".join(secretish))
    if missing or secretish:
        return None, "; ".join(problems), ""
    return files, f"{obj['title']}: {obj['why']}"[:600] + (f" (ignored: {'; '.join(problems)})" if problems else ""), \
        (learned.group(1).strip() if learned else "")


def _team_tests(task: dict, ws: Workspace, team: str, files: dict) -> dict:
    ws.write({task["contract_path"]: task["contract_tests"], **files})
    paths = [task["contract_path"]] + ([_test_file(task, team)] if _test_file(task, team) in files else [])
    return ws.pytest(paths)


def build(task: dict, team: str, minds: dict, *, rounds: int = 3, ledger=None, store: Path = STORE,
          root: Path = ROOT) -> dict:
    """One team writes its version in its own workspace; members take turns repairing until the team's tests and
    the contract tests pass, or the rounds run out. Every version is kept in the task (newest last)."""
    t = task["teams"][team]
    t0 = time.time()
    system = BUILD_SYSTEM.format(team=f"team {team}", direction=FORWARD if t["direction"] == "forward" else BACKWARD,
                                 files=", ".join(task["layers"]["foundation"] + task["layers"]["top"]),
                                 test_file=_test_file(task, team))
    user, last = _spec(task), None
    with Workspace(root, t["branch"]) as ws:
        for r in range(rounds):
            name = t["members"][r % len(t["members"])]
            try:
                text = _call(task, minds[name], system, user, f"bade-build-{team}")
            except Exception as e:  # noqa: BLE001 - a member failing passes the turn to the next
                t["versions"].append({"round": r, "by": name, "error": f"{type(e).__name__}: {str(e)[:200]}"})
                continue
            files, why, learned = _parse(task, team, text)
            if files is None:
                t["versions"].append({"round": r, "by": name, "error": why, "reply_head": text[:400],
                                      "reply_chars": len(text)})
                task["metrics"]["defects"] += 1
                continue
            res = _team_tests(task, ws, team, files)
            commit = ws.commit(f"BADE #{task['id']} team {team} round {r} by {name}: {res['summary']}")
            v = {"round": r, "by": name, "why": why, "files": files, "tests": res, "commit": commit, "kind": "build"}
            t["versions"].append(v)
            if learned:
                t["learned"].append(f"{name}: {learned}")
            last = v
            if res["ok"]:
                break
            task["metrics"]["defects"] += _counts(res["summary"])[1] or 1
            task["metrics"]["rework_rounds"] += 1
            user = (_spec(task) + "\n\n" + REPAIR_NOTE + "\n\n" +
                    "\n\n".join(f"=== {p} ===\n{s}" for p, s in files.items()) + f"\n\nTEST OUTPUT:\n{res['tail']}")
    ok = bool(last and last["tests"]["ok"])
    _metric(task, f"build-{team}", time.time() - t0, ok=ok)
    task["history"].append({"step": "build", "team": team, "ts": _now(), "ok": ok})
    _note(ledger, task, f"team {team} ({t['direction']}) built: {last['tests']['summary'] if last else 'nothing usable'}",
          "\n".join(t["learned"]), actor="hive:" + "+".join(t["members"]), kind="evidence" if ok else "failure",
          team=team, ok=ok)
    save(task, store)
    return task


def best_version(t: dict) -> dict | None:
    """The team's newest passing version, else its newest version with files. Never an unverified revision over a
    passing build: a revision only replaces the team's candidate if it passes too."""
    with_files = [v for v in t["versions"] if v.get("files")]
    passing = [v for v in with_files if v["tests"]["ok"]]
    return (passing or with_files or [None])[-1]


# ---- mutual review ----------------------------------------------------------------------------------
def review(task: dict, minds: dict, *, ledger=None, store: Path = STORE, root: Path = ROOT, revise: bool = True) -> dict:
    """Each team reviews the other's work; each reviewed team may revise. Pairs review each other only."""
    t0 = time.time()
    keys = list(task["teams"])
    pairs = [(keys[i], keys[i + 1]) for i in range(0, len(keys), 2)]
    for a, b in pairs:
        for me, other in ((a, b), (b, a)):
            ov = best_version(task["teams"][other])
            if ov is None:
                continue
            name = task["teams"][me]["members"][0]
            user = (_spec(task) + f"\n\nTHEIR WORK (team {other}, {task['teams'][other]['direction']}; tests: "
                    f"{ov['tests']['summary']}):\n" + "\n\n".join(f"=== {p} ===\n{s}" for p, s in ov["files"].items()))
            try:
                text = _call(task, minds[name], REVIEW_SYSTEM.format(team=f"team {me}"), user, f"bade-review-{me}")
            except Exception as e:  # noqa: BLE001
                text = f"ERROR: {type(e).__name__}: {str(e)[:200]}"
            points = {k: (re.search(rf"^{k.upper()}:\s*(.+)$", text, re.MULTILINE) or [None, ""])[1].strip()
                      for k in REVIEW_POINTS + ("adopt",)}
            task["teams"][me]["reviews_given"][other] = {"by": name, "points": points, "raw": text[:4000]}
            _note(ledger, task, f"team {me} reviewed team {other}", text[:3000], actor=f"hive:{name}", kind="evidence",
                  team=me, reviewed=other)
    if revise:
        for a, b in pairs:
            for me, other in ((a, b), (b, a)):
                _revise(task, me, task["teams"][other]["reviews_given"].get(me), minds, root)
    _metric(task, "review", time.time() - t0)
    task["history"].append({"step": "review", "ts": _now()})
    save(task, store)
    return task


def _revise(task: dict, team: str, rev: dict | None, minds: dict, root: Path):
    t = task["teams"][team]
    cur = best_version(t)
    if not rev or cur is None:
        return
    name = t["members"][-1]
    system = BUILD_SYSTEM.format(team=f"team {team}", direction=FORWARD if t["direction"] == "forward" else BACKWARD,
                                 files=", ".join(task["layers"]["foundation"] + task["layers"]["top"]),
                                 test_file=_test_file(task, team))
    user = (_spec(task) + "\n\n" + REVISE_NOTE + "\n\nREVIEW:\n" + rev["raw"] + "\n\nYOUR CURRENT VERSION:\n" +
            "\n\n".join(f"=== {p} ===\n{s}" for p, s in cur["files"].items()))
    try:
        text = _call(task, minds[name], system, user, f"bade-revise-{team}")
    except Exception as e:  # noqa: BLE001
        t["versions"].append({"by": name, "kind": "revision", "error": f"{type(e).__name__}: {str(e)[:200]}"})
        return
    if text.strip().upper().startswith("NO CHANGE"):
        t["versions"].append({"by": name, "kind": "revision", "error": "no change (review not accepted)"})
        return
    files, why, learned = _parse(task, team, text)
    if files is None:
        t["versions"].append({"by": name, "kind": "revision", "error": why})
        return
    with Workspace(root, t["branch"] + "-rev") as ws:
        res = _team_tests(task, ws, team, files)
        commit = ws.commit(f"BADE #{task['id']} team {team} revision after review: {res['summary']}")
    t["versions"].append({"by": name, "kind": "revision", "why": why, "files": files, "tests": res, "commit": commit,
                          "replaced": res["ok"] or not cur["tests"]["ok"]})
    if learned:
        t["learned"].append(f"{name} (after review): {learned}")
    task["metrics"]["rework_rounds"] += 1
    if not res["ok"]:
        task["metrics"]["defects"] += _counts(res["summary"])[1] or 1


# ---- convergence ------------------------------------------------------------------------------------
def _layer(files: dict, paths: list[str]) -> dict:
    return {p: files[p] for p in paths if p in files}


def candidates(task: dict) -> list[dict]:
    lay = task["layers"]
    have = {k: best_version(t) for k, t in task["teams"].items()}
    have = {k: v for k, v in have.items() if v}
    out = []
    for fk, tk in product(sorted(have), sorted(have)):
        files = {**_layer(have[fk]["files"], lay["foundation"]), **_layer(have[tk]["files"], lay["top"])}
        out.append({"name": f"foundation:{fk}+top:{tk}", "foundation": fk, "top": tk, "files": files,
                    "single_team": fk == tk})
    return out


def _cause(task: dict, res: dict) -> str:
    lay = task["layers"]
    tail = res["tail"]
    hit = [layer for layer, files in lay.items() if any(Path(f).name in tail for f in files)]
    tests = ", ".join(res["failed"]) or "tests"
    return f"failed {tests}; traceback points at {' and '.join(hit) or 'no task file (check the test itself)'}"


def evaluate(task: dict, cand: dict, root: Path, *, regression: bool = True) -> dict:
    """Every gate for one combination, in its own workspace."""
    tests = {task["contract_path"]: task["contract_tests"]}
    for k, t in task["teams"].items():
        v = best_version(t)
        if v and _test_file(task, k) in v["files"]:
            tests[_test_file(task, k)] = v["files"][_test_file(task, k)]
    ev = {"name": cand["name"], "excluded_tests": invalid_tests(task)}
    with Workspace(root, "converge-" + cand["name"].replace(":", "-").replace("+", "_")) as ws:
        ws.write({**tests, **cand["files"]})
        ev["contract"] = ws.pytest([task["contract_path"]])
        ev["cross"] = {p: ws.pytest([p], ev["excluded_tests"]) for p in tests if p != task["contract_path"]}
        ev["security"] = ws.security(task["layers"]["foundation"] + task["layers"]["top"])
        passed_tests = ev["contract"]["ok"] and all(r["ok"] for r in ev["cross"].values())
        ev["regression"] = ws.pytest(["tests"], ev["excluded_tests"]) if regression and passed_tests else None
    ev["eligible"] = bool(passed_tests and ev["security"]["ok"] and (ev["regression"] or {"ok": not regression})["ok"])
    ev["tests_passed"] = sum(_counts(r["summary"])[0] for r in [ev["contract"], *ev["cross"].values()])
    ev["tests_failed"] = sum(_counts(r["summary"])[1] for r in [ev["contract"], *ev["cross"].values()])
    ev["lines"] = sum(t.count("\n") + 1 for t in cand["files"].values())
    ev["contract_seconds"] = ev["contract"]["seconds"]
    ev["causes"] = [f"{p}: {_cause(task, r)}" for p, r in [(task["contract_path"], ev["contract"]), *ev["cross"].items()]
                    if not r["ok"]]
    if not ev["security"]["ok"]:
        ev["causes"].append("security: " + "; ".join(ev["security"]["findings"][:5]) + ev["security"]["error"])
    if ev["regression"] is not None and not ev["regression"]["ok"]:
        ev["causes"].append("regression: existing tests failed: " + ", ".join(ev["regression"]["failed"][:5]))
    return ev


def attribute(evs: list[dict], cands: list[dict]) -> list[dict]:
    """Which team's layer caused a failed combination, by comparison: if the same foundation passes with another
    top, the top is at fault; if the same top passes on another foundation, the foundation is. Otherwise both
    teams own the failure. Adds a cause line and `blame` (teams to notify for repair)."""
    ok = {(c["foundation"], c["top"]) for e, c in zip(evs, cands) if e["eligible"]}
    for e, c in zip(evs, cands):
        if e["eligible"]:
            e["blame"] = []
            continue
        f, t = c["foundation"], c["top"]
        top_bad = any(ff == f and tt != t for ff, tt in ok)
        found_bad = any(tt == t and ff != f for ff, tt in ok)
        if top_bad and not found_bad:
            e["blame"], why = [t], f"the top layer of team {t} (foundation {f} passes with another top)"
        elif found_bad and not top_bad:
            e["blame"], why = [f], f"the foundation of team {f} (top {t} passes on another foundation)"
        else:
            e["blame"], why = sorted({f, t}), "not separable by comparison; both owning teams are told"
        e["causes"].append("integration cause: " + why)
    return evs


def invalid_tests(task: dict) -> list[str]:
    """A team test that fails on its own team's code is a defect of that team (wrong test or wrong code), not
    evidence against the other team. It is left out of cross-testing (and recorded) so it cannot veto a
    combination; the contract tests are never left out."""
    out = []
    for k, t in task["teams"].items():
        v = best_version(t)
        if v and v.get("tests"):
            out += [i for i in v["tests"].get("failed_ids", []) if i.startswith(_test_file(task, k) + "::")]
    return sorted(out)


def _slim(ev: dict) -> dict:
    """What is kept in the task file (test tails trimmed)."""
    def s(r):
        return None if r is None else {k: (v[-800:] if k == "tail" else v) for k, v in r.items()}
    return {**ev, "contract": s(ev["contract"]), "cross": {p: s(r) for p, r in ev["cross"].items()},
            "regression": s(ev["regression"])}


def converge(task: dict, minds: dict, *, repair: bool = True, ledger=None, store: Path = STORE, root: Path = ROOT,
             regression: bool = True) -> dict:
    """Meet at the boundary: test every combination; on integration failure tell both teams, take one repair
    from each team that owns a failing layer, and test again."""
    t0 = time.time()
    cands = candidates(task)
    if not cands:
        raise BadeError("no team produced a usable version; nothing to converge")
    evs = attribute([evaluate(task, c, root, regression=regression) for c in cands], cands)
    fails = [e for e in evs if not e["eligible"]]
    task["metrics"]["integration_failures"] += len(fails)
    for e in fails:
        _note(ledger, task, f"integration failure {e['name']}", "\n".join(e["causes"]), kind="failure",
              candidate=e["name"], notify=list(task["teams"]))
    if repair and not any(e["eligible"] for e in evs):
        owners = {o for e in evs for o in e.get("blame", [])}
        for team in sorted(owners):
            rel = [e for e, c in zip(evs, cands) if team in (c["foundation"], c["top"]) and not e["eligible"]]
            _repair(task, team, rel, minds, root)
        task["history"].append({"step": "repair", "ts": _now(), "teams": sorted(owners)})
        cands = candidates(task)
        evs = attribute([evaluate(task, c, root, regression=regression) for c in cands], cands)
        task["metrics"]["integration_failures"] += sum(not e["eligible"] for e in evs)
    task["convergence"] = {"candidates": [_slim(e) for e in evs], "ts": _now()}
    ok = any(e["eligible"] for e in evs)
    task["state"] = "converged" if ok else "failed"
    _metric(task, "converge", time.time() - t0, eligible=[e["name"] for e in evs if e["eligible"]])
    _note(ledger, task, f"convergence: {sum(e['eligible'] for e in evs)}/{len(evs)} combinations pass every gate",
          "\n".join(f"{e['name']}: {'ELIGIBLE' if e['eligible'] else '; '.join(e['causes'])[:400]}" for e in evs),
          kind="evidence" if ok else "failure")
    save(task, store)
    return task


def _repair(task: dict, team: str, evs: list[dict], minds: dict, root: Path):
    t = task["teams"][team]
    cur = best_version(t)
    name = t["members"][0]
    system = BUILD_SYSTEM.format(team=f"team {team}", direction=FORWARD if t["direction"] == "forward" else BACKWARD,
                                 files=", ".join(task["layers"]["foundation"] + task["layers"]["top"]),
                                 test_file=_test_file(task, team))
    report = "\n".join(f"{e['name']}: " + "; ".join(e["causes"]) + "\n" +
                       "\n".join(r["tail"][-1200:] for r in [e["contract"], *e["cross"].values()] if not r["ok"])
                       for e in evs)
    user = (_spec(task) + "\n\nINTEGRATION FAILED when your layers were combined with the other team's. Find the "
            "cause and send corrected files (keep to the interface; do not weaken your tests to pass).\n\n" + report +
            "\n\nYOUR CURRENT VERSION:\n" + "\n\n".join(f"=== {p} ===\n{s}" for p, s in cur["files"].items()))
    try:
        files, why, learned = _parse(task, team, _call(task, minds[name], system, user, f"bade-repair-{team}"))
    except Exception as e:  # noqa: BLE001
        files, why, learned = None, f"{type(e).__name__}: {str(e)[:200]}", ""
    if files is None:
        t["versions"].append({"by": name, "kind": "repair", "error": why})
        return
    with Workspace(root, t["branch"] + "-repair") as ws:
        res = _team_tests(task, ws, team, files)
        commit = ws.commit(f"BADE #{task['id']} team {team} integration repair: {res['summary']}")
    t["versions"].append({"by": name, "kind": "repair", "why": why, "files": files, "tests": res, "commit": commit})
    if learned:
        t["learned"].append(f"{name} (integration): {learned}")
    task["metrics"]["rework_rounds"] += 1


# ---- selection --------------------------------------------------------------------------------------
def evidence_order(evs: list[dict]) -> list[dict]:
    """Eligible first, then more tests passed, fewer failures, smaller, faster. No team or direction term."""
    return sorted(evs, key=lambda e: (not e["eligible"], -e["tests_passed"], e["tests_failed"], e["lines"],
                                      e["contract_seconds"]))


def select(task: dict, minds: dict, *, ledger=None, store: Path = STORE, allow_reject: bool = False) -> dict:
    t0 = time.time()
    evs = task["convergence"]["candidates"]
    eligible = [e["name"] for e in evs if e["eligible"]]
    if not eligible:
        raise BadeError("no candidate passed every gate; nothing can be selected (known-good code is unchanged)")
    table = "\n".join(
        f"{e['name']} [{'ELIGIBLE' if e['eligible'] else 'NOT ELIGIBLE'}]: tests passed {e['tests_passed']}, failed "
        f"{e['tests_failed']}; security findings {len(e['security']['findings'])}; regression "
        f"{(e['regression'] or {}).get('summary', 'not run')}; {e['lines']} lines; contract tests {e['contract_seconds']} s"
        + (f"; problems: {'; '.join(e['causes'])[:300]}" if e["causes"] else "") for e in evs)
    reviews = "\n".join(f"team {k} on team {o}: " + "; ".join(f"{p}={v[:160]}" for p, v in r["points"].items())
                        for k, t in task["teams"].items() for o, r in t["reviews_given"].items())
    files = {e["name"]: next(c for c in candidates(task) if c["name"] == e["name"])["files"] for e in evs if e["eligible"]}
    code = "\n\n".join(f"##### {n}\n" + "\n".join(f"=== {p} ===\n{s}" for p, s in fs.items()) for n, fs in files.items())
    user = (_spec(task) + f"\n\nEVIDENCE:\n{table}\n\nMUTUAL REVIEWS:\n{reviews}\n\nELIGIBLE CODE:\n{code}")[:90000]
    votes = []
    for name in task["council"]:
        try:
            text = _call(task, minds[name], COUNCIL_SYSTEM, user, "bade-council")
        except Exception as e:  # noqa: BLE001
            votes.append({"by": name, "choice": None, "reason": f"{type(e).__name__}: {str(e)[:150]}"})
            continue
        ch = re.search(r"^CHOICE:\s*(.+)$", text, re.MULTILINE)
        rs = re.search(r"^REASON:\s*(.+)", text, re.MULTILINE | re.DOTALL)
        choice = ch.group(1).strip().strip("`*") if ch else None
        if choice and choice.upper().startswith("REJECT") and allow_reject:
            choice = "REJECT ALL"
        votes.append({"by": name, "choice": choice if choice in eligible or choice == "REJECT ALL" else None,
                      "said": choice,
                      "reason": (rs.group(1).strip() if rs else text.strip())[:1200]})
    rejects = sum(v["choice"] == "REJECT ALL" for v in votes)
    valid = sum(v["choice"] is not None for v in votes)
    if allow_reject and rejects and rejects * 2 > valid:
        task["council_rejection"] = {"votes": votes, "ts": _now(),
                                     "reasons": [v["reason"] for v in votes if v["choice"] == "REJECT ALL"]}
        task["state"] = "council_rejected"
        _metric(task, "select", time.time() - t0, rejected=True)
        _note(ledger, task, "council rejected every candidate", "\n".join(task["council_rejection"]["reasons"]),
              kind="rejection")
        save(task, store)
        return task
    tally = {n: sum(v["choice"] == n for v in votes) for n in eligible}
    order = [e["name"] for e in evidence_order(evs) if e["eligible"]]
    top = max(tally.values()) if tally else 0
    if top:
        tied = [n for n in order if tally[n] == top]
        chosen, how = tied[0], "council vote" + (" (tie broken by evidence order)" if len(tied) > 1 else "")
    else:
        chosen, how = order[0], "evidence order (no valid council vote)"
    task["selection"] = {"chosen": chosen, "decided_by": how, "votes": votes, "tally": tally, "evidence_order": order,
                         "ts": _now()}
    task["state"] = "selected"
    _metric(task, "select", time.time() - t0)
    _note(ledger, task, f"council selected {chosen} ({how})",
          "\n".join(f"{v['by']}: {v.get('said')} - {v['reason'][:300]}" for v in votes), kind="decision",
          chosen=chosen, tally=tally)
    save(task, store)
    return task


# ---- council redo (creator's idea, 2026-12-11: an experiment, measured) -----------------------------
def council_redo(task: dict, minds: dict, *, ledger=None, store: Path = STORE, root: Path = ROOT,
                 regression: bool = True) -> dict:
    """The council writes its own version as a worked example; each team then writes its own final version
    from it. Only team versions are candidates: the hive produces the result, the council teaches."""
    t0 = time.time()
    reasons = (task.get("council_rejection") or {}).get("reasons") or [
        "No candidate passed every gate:\n" + "\n".join(f"{e['name']}: {'; '.join(e['causes'])[:500]}"
                                                       for e in task.get("convergence", {}).get("candidates", []))]
    system = BUILD_SYSTEM.format(team="the integration council", direction="Write the best version you can.",
                                 files=", ".join(task["layers"]["foundation"] + task["layers"]["top"]),
                                 test_file=f"tests/test_bade_{task['id']:04d}_council.py")
    design, by = None, None
    for name in task["council"]:
        try:
            text = _call(task, minds[name], system, _spec(task) + "\n\nWHY THE TEAMS' WORK FELL SHORT:\n" +
                         "\n".join(reasons), "bade-council-design")
        except Exception as e:  # noqa: BLE001 - the next council member tries
            task.setdefault("redo_misses", []).append(f"{name}: {type(e).__name__}: {str(e)[:150]}")
            continue
        obj = up.parse_draft(text)
        files = {e["path"]: e["create"] for e in (obj or {}).get("edits", []) if "create" in e and e["path"] in
                 task["layers"]["foundation"] + task["layers"]["top"]}
        if len(files) == len(task["layers"]["foundation"] + task["layers"]["top"]):
            design, by = files, name
            break
    if design is None:
        task["state"] = "failed"
        task["redo"] = {"error": "no council member wrote a usable example", "reasons": reasons}
        save(task, store)
        return task
    with Workspace(root, f"bade/{task['id']}/council") as ws:
        ws.write({task["contract_path"]: task["contract_tests"], **design})
        dres = ws.pytest([task["contract_path"]])
    example = "\n\n".join(f"=== {p} ===\n{s}" for p, s in design.items())
    before = {k: (best_version(t) or {}).get("tests", {}).get("summary") for k, t in task["teams"].items()}
    for k, t in task["teams"].items():
        name = t["members"][0]
        sysk = BUILD_SYSTEM.format(team=f"team {k}", direction=FORWARD if t["direction"] == "forward" else BACKWARD,
                                   files=", ".join(task["layers"]["foundation"] + task["layers"]["top"]),
                                   test_file=_test_file(task, k))
        cur = best_version(t)
        user = (_spec(task) + "\n\n" + REDO_NOTE + "\n\nCOUNCIL'S REASONS:\n" + "\n".join(reasons) +
                f"\n\nCOUNCIL'S EXAMPLE (contract tests: {dres['summary']}):\n{example}\n\nYOUR PREVIOUS VERSION:\n" +
                ("\n\n".join(f"=== {p} ===\n{s}" for p, s in cur["files"].items()) if cur else "(none)"))
        try:
            files, why, learned = _parse(task, k, _call(task, minds[name], sysk, user, f"bade-relearn-{k}"))
        except Exception as e:  # noqa: BLE001
            files, why, learned = None, f"{type(e).__name__}: {str(e)[:200]}", ""
        if files is None:
            t["versions"].append({"by": name, "kind": "relearn", "error": why})
            continue
        with Workspace(root, t["branch"] + "-relearn") as ws:
            res = _team_tests(task, ws, k, files)
            commit = ws.commit(f"BADE #{task['id']} team {k} rebuilt from the council's example: {res['summary']}")
        t["versions"].append({"by": name, "kind": "relearn", "why": why, "files": files, "tests": res, "commit": commit})
        if learned:
            t["learned"].append(f"{name} (from the council's example): {learned}")
        task["metrics"]["rework_rounds"] += 1
    task["redo"] = {"by": by, "reasons": reasons, "example_contract": dres["summary"], "teams_before": before,
                    "teams_after": {k: (best_version(t) or {}).get("tests", {}).get("summary")
                                    for k, t in task["teams"].items()},
                    "example_lines": sum(s.count("\n") + 1 for s in design.values()), "ts": _now()}
    _metric(task, "council-redo", time.time() - t0)
    _note(ledger, task, f"council example by {by} ({dres['summary']}); teams rebuilt",
          json.dumps(task["redo"]["teams_after"]), kind="evidence")
    save(task, store)
    return converge(task, minds, repair=False, ledger=ledger, store=store, root=root, regression=regression)


# ---- integrate --------------------------------------------------------------------------------------
def integrate(task: dict, *, ledger=None, store: Path = STORE, root: Path = ROOT, upgrades_store: Path = up.STORE,
              test_cmd: list[str] | None = None) -> dict:
    """The selected files (plus the contract tests and every team test that passed with them) become an ordinary
    upgrade proposal, staged against the full suite. Applying it is Claude's or the creator's call."""
    chosen = task["selection"]["chosen"]
    cand = next(c for c in candidates(task) if c["name"] == chosen)
    ev = next(e for e in task["convergence"]["candidates"] if e["name"] == chosen)
    # a team test file that holds a test which failed on its own team's code is not shipped
    bad_files = {i.split("::")[0] for i in ev.get("excluded_tests", [])}
    keep = [p for p, r in ev["cross"].items() if r["ok"] and p not in bad_files]
    tests = {task["contract_path"]: task["contract_tests"]}
    for k, t in task["teams"].items():
        v = best_version(t)
        if v and _test_file(task, k) in keep:
            tests[_test_file(task, k)] = v["files"][_test_file(task, k)]
    edits = [{"path": p, "create": s} for p, s in {**cand["files"], **tests}.items()]
    why = (f"BADE #{task['id']}: {task['goal']}\nSelected {chosen} by {task['selection']['decided_by']}. "
           f"Teams: " + "; ".join(f"{k} ({t['direction']}): {', '.join(t['members'])}" for k, t in task["teams"].items()))
    prop = up.propose(f"BADE #{task['id']}: {task['title']}"[:120], why, edits, "hive:bade", ledger=ledger,
                      store=upgrades_store, root=root, goal=task["goal"])
    if prop["state"] == "proposed":
        prop = up.stage(prop["id"], ledger=ledger, store=upgrades_store, root=root, test_cmd=test_cmd)
    task["integration"] = {"upgrade": prop["id"], "state": prop["state"], "tests_passed": prop.get("tests_passed"),
                           "files": [e["path"] for e in edits], "ts": _now()}
    task["state"] = "staged" if prop.get("tests_passed") else "integration_failed"
    _note(ledger, task, f"staged as upgrade #{prop['id']}: {prop['state']}",
          "Apply with: python -m hive.upgrades approve " + str(prop["id"]), kind="evidence" if prop.get("tests_passed")
          else "failure", upgrade=prop["id"])
    save(task, store)
    return task


# ---- the whole run and the acceptance record --------------------------------------------------------
def run(task: dict, minds: dict, *, ledger=None, store: Path = STORE, root: Path = ROOT, rounds: int = 3,
        regression: bool = True, integrate_after: bool = True, test_cmd: list[str] | None = None,
        council_redo_on_shortfall: bool = False) -> dict:
    """`council_redo_on_shortfall`: the creator's experiment. The council may reject everything (or nothing passed);
    it then writes a worked example and the teams rebuild from it. Once per task."""
    task["council_redo_enabled"] = council_redo_on_shortfall
    for team in task["teams"]:
        task = build(task, team, minds, rounds=rounds, ledger=ledger, store=store, root=root)
    task = review(task, minds, ledger=ledger, store=store, root=root)
    task = converge(task, minds, ledger=ledger, store=store, root=root, regression=regression)
    if task["state"] == "failed" and council_redo_on_shortfall:
        task = council_redo(task, minds, ledger=ledger, store=store, root=root, regression=regression)
    if task["state"] != "converged":
        return task
    task = select(task, minds, ledger=ledger, store=store, allow_reject=council_redo_on_shortfall and "redo" not in task)
    if task["state"] == "council_rejected":
        task = council_redo(task, minds, ledger=ledger, store=store, root=root, regression=regression)
        if task["state"] != "converged":
            return task
        task = select(task, minds, ledger=ledger, store=store)
    if integrate_after:
        task = integrate(task, ledger=ledger, store=store, root=root, test_cmd=test_cmd)
    return task


def report(task: dict) -> str:
    """Section 11 record: what each team produced and learned, convergence changes, defects, improvements kept,
    measurements, pass/fail."""
    L = [f"BADE #{task['id']}: {task['title']}  [{task['state']}]", f"goal: {task['goal']}", ""]
    sel = task.get("selection", {})
    for k, t in task["teams"].items():
        v = best_version(t)
        L.append(f"team {k} ({t['direction']}; {', '.join(t['members'])}):")
        for x in t["versions"]:
            L.append(f"  - {x.get('kind', 'build')} by {x['by']}: "
                     + (x["tests"]["summary"] if x.get("tests") else "unusable: " + x.get("error", "")[:160]))
        if v:
            L.append(f"  produced: {', '.join(f'{p} ({s.count(chr(10)) + 1} lines)' for p, s in v['files'].items())}")
        for ln in t["learned"]:
            L.append(f"  learned: {ln[:300]}")
        for o, r in t["reviews_given"].items():
            L.append(f"  review of {o}: " + "; ".join(f"{p}: {q[:140]}" for p, q in r["points"].items() if q))
    conv = task.get("convergence", {}).get("candidates", [])
    if conv:
        L.append("\nconvergence:")
        for e in conv:
            L.append(f"  {e['name']}: {'ELIGIBLE' if e['eligible'] else 'not eligible'}; tests {e['tests_passed']} passed "
                     f"{e['tests_failed']} failed; security {len(e['security']['findings'])}; regression "
                     f"{(e['regression'] or {}).get('summary', 'not run')}; {e['lines']} lines"
                     + (f"\n      causes: {'; '.join(e['causes'])[:300]}" if e["causes"] else ""))
        singles = [e for e in conv if e["name"].split("+")[0].split(":")[1] == e["name"].split(":")[-1]]
        mixed = [e for e in conv if e not in singles]
        best_single = evidence_order(singles)[0]["name"] if singles else None
        if conv[0].get("excluded_tests"):
            L.append("  team tests left out (they failed on their own team's code): " + ", ".join(conv[0]["excluded_tests"]))
        L.append(f"  best single-team candidate by evidence: {best_single}; "
                 f"mixed candidates eligible: {sum(e['eligible'] for e in mixed)}/{len(mixed)}")
    if sel:
        L.append(f"\nselected: {sel['chosen']} by {sel['decided_by']}; tally {sel['tally']}")
        for v in sel["votes"]:
            L.append(f"  {v['by']}: {v.get('said')} - {v['reason'][:200]}")
    if task.get("redo"):
        r = task["redo"]
        L.append(f"council redo: example by {r.get('by')} ({r.get('example_contract', r.get('error'))}); teams before "
                 f"{r.get('teams_before')} -> after {r.get('teams_after')}")
    kept = [f"team {k} {(best_version(t) or {}).get('kind')}" for k, t in task["teams"].items()
            if (best_version(t) or {}).get("kind") in ("revision", "repair", "relearn")]
    L.append(f"improvements retained from review/repair: {', '.join(kept) or 'none'}")
    if task.get("integration"):
        i = task["integration"]
        L.append(f"integration: upgrade #{i['upgrade']} {i['state']} (full suite {'passed' if i['tests_passed'] else 'FAILED'})")
    m = task.get("metrics", {})
    L.append(f"\nmetrics: {sum(s['seconds'] for s in m.get('steps', []))} s total; model calls {m.get('model_calls')}; "
             f"chars in/out {m.get('chars_in')}/{m.get('chars_out')}; defects {m.get('defects')}; integration failures "
             f"{m.get('integration_failures')}; rework rounds {m.get('rework_rounds')}")
    L.append("  steps: " + ", ".join(f"{s['step']} {s['seconds']}s" for s in m.get("steps", [])))
    verdict = "PASS" if task["state"] == "staged" else "FAIL"
    L.append(f"\nacceptance: {verdict} ({task['state']})")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hive.bade")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("run", help="run a task spec (JSON file) end to end with the free hive minds")
    s.add_argument("spec")
    s.add_argument("--pairs", type=int, default=1)
    s.add_argument("--team-size", type=int, default=2)
    s.add_argument("--council", type=int, default=2)
    s.add_argument("--seed", type=int)
    s.add_argument("--no-regression", action="store_true")
    s.add_argument("--council-redo", action="store_true", help="experiment: council may reject all and teach")
    for name in ("report", "show"):
        x = sub.add_parser(name)
        x.add_argument("id", type=int)
    sub.add_parser("list")
    a = ap.parse_args(argv)
    if a.cmd == "list":
        for t in all_tasks():
            print(f"#{t['id']} [{t['state']}] {t['title']}")
        return
    if a.cmd in ("report", "show"):
        t = load(a.id)
        print(report(t) if a.cmd == "report" else json.dumps(t, indent=1)[:20000])
        return
    from memory.ledger import default_ledger

    from .council import default_minds
    ledger = default_ledger(ROOT / ".memory")
    spec = json.loads(Path(a.spec).read_text())
    # Plan first (creator's standing rule): every member's live status, limits and record are checked and the
    # job only starts if it can be staffed safely. Roles are then split at random among the planned members.
    from . import planner
    pool = default_minds(max(12, a.pairs * 2 * a.team_size + a.council))
    material = json.dumps(spec) + Path(spec["contract_tests_file"]).read_text()
    pl = planner.require(planner.plan(f"BADE: {spec['title']}", [n for n, _ in pool],
                                      {"builder": a.pairs * 2 * a.team_size, "council": a.council}, category="code",
                                      input_tokens=planner.est_tokens(material) * 3, output_tokens=8000, calls=4,
                                      distinct_providers=False, ledger=ledger))
    print(planner.summary(pl))
    chosen = {m for ms in pl["assignments"].values() for m in ms}
    pool = [(n, p) for n, p in pool if n in chosen]
    task = create(spec["title"], spec["goal"], spec["requirements"], spec["interface"], spec["foundation"],
                  spec["top"], Path(spec["contract_tests_file"]).read_text(), ledger=ledger)
    task = assign(task, pool, pairs=a.pairs, team_size=a.team_size, council=a.council, seed=a.seed, ledger=ledger)
    task = run(task, dict(pool), ledger=ledger, regression=not a.no_regression, council_redo_on_shortfall=a.council_redo)
    print(report(task))


if __name__ == "__main__":
    try:
        main()
    finally:   # whatever changed, the phone's counts are updated now, not at the next scheduled run
        from .inbox import refresh
        refresh()
