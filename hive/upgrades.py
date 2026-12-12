"""Hive self-upgrades: the hive proposes changes to its own code; Claude reviews and approves or denies them.

Flow (requirement 4: staging, testing, approval, promotion, rollback; requirement 11: full audit trail):

  draft    a hive mind reads the files it wants to change and writes a proposal: title, why, and exact edits
           (find-and-replace blocks or new files). Proposals can also be written by hand with `propose`.
  stage    the edits are applied in a throwaway git worktree of the current code and the FULL test suite runs
           there. The live code is never touched. Result: tested (all tests pass) or failed.
  peer     other hive minds (never the author) review the staged change; one that can do better submits an
           improved version, which is staged as its own proposal. `cycle` runs draft, stage and peer review.
  review   Claude reads the diff, the reason, the test result and the peer reviews, and may improve the work.
           Only Claude (or the creator) can approve.
  approve  the exact staged diff is applied to the live code and committed, naming the author and approver.
           Refused if the tests did not pass, or if the code moved since staging (re-stage first).
  deny     recorded with the reason; nothing changes.
  rollback reverts an approved upgrade's commit; recorded.

Guard rails the hive cannot change by proposal: this file, the content policy, the ledger, backups, secrets,
CI/settings, and existing tests (new test files may be added; old ones may not be edited or deleted, so a
proposal cannot make itself pass by weakening a test). Edits must not contain anything that looks like a key.
Every step is a ledger entry; proposals live in registry/upgrades/<id>.json so they survive between sessions.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "registry" / "upgrades"
PROTECTED = ("hive/upgrades.py", "hive/policy.py", "memory/ledger.py", "memory/backup.py", "tests/test_upgrades.py",
             "apps/hive-chat/config.js", "apps/hive-chat/deploy.py", ".github/", ".claude/", ".gitignore",
             # the owner-only identity registry: the hive may never change its code (it could grant itself access)
             "apps/identity-vault/", "tests/identity_vault.test.mjs", "tests/identity_vault_browser.test.cjs",
             "tests/test_identity_vault.py",
             # who teaches is decided by the tryout, never by the hive changing the rules or the record
             "hive/teachers.py", "registry/teachers/teachers.json", "registry/teachers/tryouts/", "tests/test_teachers.py",
             # the lab's trials and verdicts: a model must not be able to change how it is judged
             "hive/lab.py", "registry/lab/", "tests/test_lab.py",
             # the compute coordinators' code limits (no paid use, no infeasible members) stay as the creator set them
             "hive/dispatch.py", "tests/test_dispatch.py", "hive/reliability.py", "tests/test_reliability.py", "registry/reliability/",
             "hive/manus_duty.py", "registry/manus_duty/", "docs/audit/",
             # the hive's own tests: a member must not be able to change how it is graded
             "hive/evals.py", "hive/evalbank.py", "registry/evals/", "tests/test_evals.py")
SECRETISH = re.compile(r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*['\"][^'\"]{12,}|"
                       r"\b(sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|hf_[A-Za-z0-9]{30,}|gsk_[A-Za-z0-9]{30,})")
APPROVERS = ("claude", "creator")
TEST_TIMEOUT_S = 1800


class UpgradeError(Exception):
    pass


# ---- storage -------------------------------------------------------------------------------------
def _path(pid: int, store: Path = STORE) -> Path:
    return store / f"{pid:04d}.json"


def load(pid: int, store: Path = STORE) -> dict:
    p = _path(pid, store)
    if not p.exists():
        raise UpgradeError(f"no upgrade proposal #{pid}")
    return json.loads(p.read_text())


def _save(prop: dict, store: Path = STORE):
    store.mkdir(parents=True, exist_ok=True)
    _path(prop["id"], store).write_text(json.dumps(prop, indent=1, ensure_ascii=False) + "\n")
    if store == STORE:   # the creator's team memory is refreshed after every saved step (hive/team_memory.py)
        from .team_memory import safe_update
        safe_update()


def _learn(pid: int, approved: bool, by: str, ledger) -> None:
    """Score the council's votes on this upgrade against the outcome (hive/dissent.py). Never blocks a decision."""
    try:
        from . import dissent
        dissent.from_upgrade_decision(pid, approved, by, ledger=ledger)
    except Exception:   # noqa: BLE001, S110 - learning must never stop an approval or denial
        pass


def all_proposals(store: Path = STORE) -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(store.glob("*.json"))] if store.exists() else []


def _git(root: Path, *args, check=True) -> str:
    return subprocess.run(["git", *args], cwd=root, check=check, capture_output=True, text=True).stdout


# ---- checks --------------------------------------------------------------------------------------
def check_edits(edits: list[dict], root: Path = ROOT) -> list[str]:
    """Problems that stop a proposal before it is staged (empty list = acceptable)."""
    problems = []
    if not edits:
        problems.append("no edits")
    for i, e in enumerate(edits):
        path = str(e.get("path", "")).strip()
        if not path or path.startswith("/") or ".." in Path(path).parts:
            problems.append(f"edit {i}: bad path {path!r}")
            continue
        if any(path == p or (p.endswith("/") and path.startswith(p)) for p in PROTECTED) or "secret" in path.lower():
            problems.append(f"edit {i}: {path} is protected; the hive cannot change it by proposal")
        exists = (root / path).exists()
        if path.startswith("tests/") and exists:
            problems.append(f"edit {i}: existing tests cannot be edited by proposal ({path}); add a new test file")
        if "create" in e:
            if exists:
                problems.append(f"edit {i}: {path} already exists; use find/replace")
            text = e["create"]
        elif "find" in e and "replace" in e:
            if not exists:
                problems.append(f"edit {i}: {path} does not exist")
            elif (root / path).read_text(errors="replace").count(e["find"]) != 1:
                problems.append(f"edit {i}: the text to find must occur exactly once in {path}")
            text = e["replace"]
        else:
            problems.append(f"edit {i}: needs either 'create' or 'find' and 'replace'")
            continue
        if SECRETISH.search(str(text)):
            problems.append(f"edit {i}: contains something that looks like a key or password")
    return problems


def apply_edits(root: Path, edits: list[dict]):
    for e in edits:
        p = root / e["path"]
        if "create" in e:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(e["create"])
        else:
            text = p.read_text()
            if text.count(e["find"]) != 1:
                raise UpgradeError(f"{e['path']}: the text to find no longer occurs exactly once")
            p.write_text(text.replace(e["find"], e["replace"], 1))


# ---- steps ---------------------------------------------------------------------------------------
def propose(title: str, why: str, edits: list[dict], author: str, *, ledger=None, store: Path = STORE,
            root: Path = ROOT, goal: str = "") -> dict:
    problems = check_edits(edits, root)
    pid = max([p["id"] for p in all_proposals(store)] or [0]) + 1
    prop = {"id": pid, "title": title, "why": why, "goal": goal, "author": author, "edits": edits,
            "state": "rejected_by_checks" if problems else "proposed", "problems": problems,
            "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "history": []}
    if ledger is not None:
        e = ledger.add("code_change", f"Upgrade proposal #{pid}: {title}", body=why, division="development",
                       actor=author, actor_type="ai", status="proposed",
                       data={"upgrade": pid, "files": sorted({x["path"] for x in edits}), "problems": problems})
        prop["ledger_id"] = e.id
    _save(prop, store)
    return prop


def stage(pid: int, *, ledger=None, store: Path = STORE, root: Path = ROOT, test_cmd: list[str] | None = None) -> dict:
    """Apply the edits in a throwaway worktree of HEAD and run the full test suite there."""
    prop = load(pid, store)
    if prop["state"] not in ("proposed", "tested", "failed", "stale"):
        raise UpgradeError(f"#{pid} is {prop['state']}; only open proposals can be staged")
    problems = check_edits(prop["edits"], root)
    head = _git(root, "rev-parse", "HEAD").strip()
    tmp = Path(tempfile.mkdtemp(prefix=f"upgrade-{pid}-"))
    wt = tmp / "wt"
    try:
        _git(root, "worktree", "add", "-q", "--detach", str(wt), head)
        (wt / ".memory").mkdir(exist_ok=True)   # git-ignored working folder some code expects to exist
        if problems:
            raise UpgradeError("; ".join(problems))
        apply_edits(wt, prop["edits"])
        _git(wt, "add", "-A")
        diff = _git(wt, "diff", "--cached")
        cmd = test_cmd or [sys.executable, "-m", "pytest", "-q", "-x", "tests"]
        t0 = time.time()
        try:
            r = subprocess.run(cmd, cwd=wt, capture_output=True, text=True, timeout=TEST_TIMEOUT_S, check=False)
            ok, tail = r.returncode == 0, (r.stdout + r.stderr)[-3000:]
        except subprocess.TimeoutExpired:
            ok, tail = False, f"tests timed out after {TEST_TIMEOUT_S} s"
        prop.update(state="tested" if ok else "failed", head=head, diff=diff, tests_passed=ok, test_tail=tail,
                    test_seconds=round(time.time() - t0, 1), problems=[])
    except (UpgradeError, subprocess.CalledProcessError) as e:
        msg = str(e) if isinstance(e, UpgradeError) else (e.stderr or str(e))[-1500:]
        prop.update(state="failed", head=head, tests_passed=False, test_tail=msg, problems=problems)
    finally:
        _git(root, "worktree", "remove", "--force", str(wt), check=False)
        shutil.rmtree(tmp, ignore_errors=True)
    prop["history"].append({"step": "stage", "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                            "result": prop["state"], "head": head})
    if ledger is not None and prop.get("ledger_id"):
        if prop["tests_passed"]:
            ledger.set_status(prop["ledger_id"], "tested", f"Full test suite passed in staging at {head[:12]}:\n"
                              + prop["test_tail"][-600:], actor="system", actor_type="system")
        else:
            ledger.add("failure", f"Upgrade #{pid} failed staging", body=prop["test_tail"][-1500:],
                       division="development", actor="system", actor_type="system", refs=[prop["ledger_id"]])
    _save(prop, store)
    return prop


def pending(store: Path = STORE) -> list[dict]:
    """Proposals waiting for review (tested) or for re-staging."""
    return [p for p in all_proposals(store) if p["state"] in ("proposed", "tested", "stale")]


def approve(pid: int, approver: str, note: str, *, ledger=None, store: Path = STORE, root: Path = ROOT,
            trailer: str = "", without_manus: str = "", reviews_store: Path | None = None) -> dict:
    """Needs a settled final review with Manus (hive/final_review.py), subject 'upgrade:<id>', unless Manus was
    unavailable and `without_manus` states why Claude decides alone."""
    from . import final_review
    if approver not in APPROVERS:
        raise UpgradeError(f"only {' or '.join(APPROVERS)} can approve an upgrade; the hive cannot approve its own")
    prop = load(pid, store)
    if prop["state"] != "tested" or not prop.get("tests_passed"):
        raise UpgradeError(f"#{pid} is {prop['state']}: only a proposal whose full test suite passed can be approved")
    try:
        cleared = final_review.clearance(f"upgrade:{pid}", without_manus=without_manus,
                                         store=reviews_store or final_review.STORE)
    except PermissionError as e:
        raise UpgradeError(str(e)) from e
    head = _git(root, "rev-parse", "HEAD").strip()
    if head != prop.get("head"):
        prop["state"] = "stale"
        _save(prop, store)
        raise UpgradeError(f"#{pid} was staged on {prop.get('head', '?')[:12]} but the code is now at {head[:12]}; re-stage it")
    files = sorted({e["path"] for e in prop["edits"]})
    dirty = _git(root, "status", "--porcelain", "--", *files).strip()
    if dirty:
        raise UpgradeError(f"uncommitted changes in {files}; commit or stash them first")
    apply_edits(root, prop["edits"])
    _git(root, "add", "--", *files)
    msg = (f"Hive upgrade #{pid}: {prop['title']}\n\n{prop['why']}\n\nProposed by: {prop['author']}\n"
           f"Approved by: {approver}: {note}\n" + (f"\n{trailer}\n" if trailer else ""))
    _git(root, "commit", "-q", "-m", msg, "--", *files)
    commit = _git(root, "rev-parse", "HEAD").strip()
    prop.update(state="approved", commit=commit, approver=approver, approval_note=note, final_review=cleared)
    prop["history"].append({"step": "approve", "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                            "by": approver, "commit": commit})
    if ledger is not None and prop.get("ledger_id"):
        a = ledger.add("approval", f"Upgrade #{pid} approved: {prop['title']}", body=note, division="development",
                       actor=approver, actor_type="human" if approver == "creator" else "ai",
                       refs=[prop["ledger_id"]], data={"commit": commit})
        ledger.set_status(prop["ledger_id"], "implemented", f"Applied as commit {commit[:12]} (approval #{a.id})",
                          actor=approver, actor_type="human" if approver == "creator" else "ai")
    _learn(pid, True, approver, ledger)
    _save(prop, store)
    return prop


def deny(pid: int, reviewer: str, reason: str, *, ledger=None, store: Path = STORE) -> dict:
    if reviewer not in APPROVERS:
        raise UpgradeError(f"only {' or '.join(APPROVERS)} can review upgrades")
    if not reason.strip():
        raise UpgradeError("a denial needs a reason, so the hive can learn from it")
    prop = load(pid, store)
    if prop["state"] in ("approved", "rolled_back"):
        raise UpgradeError(f"#{pid} is {prop['state']}; use rollback")
    prop.update(state="denied", reviewer=reviewer, denial_reason=reason)
    prop["history"].append({"step": "deny", "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "by": reviewer})
    if ledger is not None and prop.get("ledger_id"):
        ledger.add("rejection", f"Upgrade #{pid} denied: {prop['title']}", body=reason, division="development",
                   actor=reviewer, actor_type="human" if reviewer == "creator" else "ai", refs=[prop["ledger_id"]])
    _learn(pid, False, reviewer, ledger)
    _save(prop, store)
    return prop


def rollback(pid: int, by: str, reason: str, *, ledger=None, store: Path = STORE, root: Path = ROOT,
             trailer: str = "") -> dict:
    if by not in APPROVERS:
        raise UpgradeError(f"only {' or '.join(APPROVERS)} can roll back an upgrade")
    prop = load(pid, store)
    if prop["state"] != "approved":
        raise UpgradeError(f"#{pid} is {prop['state']}; only an approved upgrade can be rolled back")
    _git(root, "revert", "--no-edit", prop["commit"])
    if trailer:
        _git(root, "commit", "--amend", "-q", "-m", f"Roll back hive upgrade #{pid}: {prop['title']}\n\n{reason}\n\n{trailer}")
    revert = _git(root, "rev-parse", "HEAD").strip()
    prop.update(state="rolled_back", rollback_commit=revert, rollback_reason=reason)
    prop["history"].append({"step": "rollback", "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "by": by})
    if ledger is not None and prop.get("ledger_id"):
        ledger.add("correction", f"Upgrade #{pid} rolled back", body=reason, division="development", actor=by,
                   actor_type="human" if by == "creator" else "ai", refs=[prop["ledger_id"]], data={"commit": revert})
    _save(prop, store)
    return prop


# ---- the hive writes its own proposals ------------------------------------------------------------
DRAFT_SYSTEM = """You are a developer in an AI hive improving the hive's own Python code.
You get a goal and the current text of the files involved. Propose the smallest correct change.
Reply in plain text in exactly this format (no tools, no JSON, no markdown fences):

TITLE: <short title>
WHY: <what it fixes or adds and why it is safe>
@@@ EDIT <repo path>
@@@ FIND
<exact existing lines, copied from the file, occurring once>
@@@ REPLACE
<new lines>
@@@ END
@@@ CREATE <new file path>
<full content of the new file>
@@@ END

Use as many EDIT and CREATE blocks as needed. Copy FIND text exactly (whitespace included) with enough lines
to be unique. Keep existing behaviour unless the goal says otherwise. Add a NEW test file under tests/ for new
behaviour; never edit existing tests. Never touch: """ + ", ".join(PROTECTED) + """. No keys, passwords or
tokens. Your change will be run against the full test suite and reviewed before it is applied."""

BLOCK = re.compile(r"^@@@ (EDIT|CREATE) (\S+)\n(.*?)^@@@ END\s*$", re.DOTALL | re.MULTILINE)


def parse_draft(text: str) -> dict | None:
    """The marked-text draft format above -> {title, why, edits}; None if no usable edits."""
    text = re.sub(r"^```\w*\n|^```\s*$", "", text.replace("\r\n", "\n"), flags=re.MULTILINE)
    title = re.search(r"^TITLE:\s*(.+)$", text, re.MULTILINE)
    why = re.search(r"^WHY:\s*(.+?)(?=^@@@|\Z)", text, re.MULTILINE | re.DOTALL)
    edits = []
    for kind, path, body in BLOCK.findall(text):
        if kind == "CREATE":
            edits.append({"path": path, "create": body})
            continue
        m = re.match(r"^@@@ FIND\n(.*?)^@@@ REPLACE\n(.*)\Z", body, re.DOTALL | re.MULTILINE)
        if not m:
            return None
        edits.append({"path": path, "find": m.group(1), "replace": m.group(2)})
    if not edits:
        return None
    return {"title": title.group(1).strip() if title else "", "why": why.group(1).strip() if why else "", "edits": edits}


def draft(goal: str, files: list[str], *, mind=None, minds=None, ledger=None, store: Path = STORE, root: Path = ROOT,
          max_chars: int = 60000) -> dict:
    """Ask hive minds, in turn, to write a proposal for `goal`; the first usable one is recorded.
    `mind` / `minds`: (name, Provider) pairs; default: the verified free minds. Failed attempts are recorded too."""
    if mind is not None:
        minds = [mind]
    if minds is None:
        from .council import default_minds
        minds = default_minds(4)
    if not minds:
        raise UpgradeError("no verified hive mind is available to draft an upgrade")
    parts, used = [], 0
    for f in files:
        text = (root / f).read_text(errors="replace")
        if used + len(text) > max_chars:
            raise UpgradeError(f"files too large to send whole ({used + len(text)} chars); name fewer files")
        used += len(text)
        parts.append(f"=== {f} ===\n{text}")
    user = f"GOAL: {goal}\n\n" + "\n\n".join(parts)
    misses = []
    for name, provider in minds:
        try:
            reply = provider.complete(DRAFT_SYSTEM, user, max_tokens=8000, role="upgrade")
            obj = parse_draft(reply.text)
        except Exception as e:  # noqa: BLE001 - one mind failing must not stop the others
            misses.append(f"{name}: {type(e).__name__}: {str(e)[:150]}")
            continue
        if obj is None:
            misses.append(f"{name}: no usable proposal ({len(reply.text)} chars: {reply.text[:120]!r})")
            continue
        prop = propose(obj["title"][:120] or goal[:120], obj["why"], obj["edits"], f"hive:{name}", ledger=ledger,
                       store=store, root=root, goal=goal)
        prop["draft_misses"] = misses
        _save(prop, store)
        return prop
    if ledger is not None:
        ledger.add("failure", f"No hive mind could draft an upgrade: {goal[:80]}", body="\n".join(misses),
                   division="development", actor="system", actor_type="system")
    raise UpgradeError("no hive mind returned a usable proposal:\n" + "\n".join(misses))


REVIEW_SYSTEM = """You are a reviewer in an AI hive. Another hive member proposed a change to the hive's own code.
Check it like a careful senior engineer: is it correct, does it do what the goal asks, could it break anything,
is it the smallest sensible change, are its tests meaningful? The test result is from the full suite.
Reply in plain text:
VERDICT: approve | changes | reject
NOTES: <specific findings; say what is wrong and where>
If you can make it better, also give a complete improved proposal in the same format the author used
(TITLE/WHY lines and @@@ EDIT/CREATE blocks, against the ORIGINAL files, not on top of this diff)."""


def peer_review(pid: int, *, minds=None, n: int = 2, ledger=None, store: Path = STORE, root: Path = ROOT) -> dict:
    """Other hive minds (never the author) review a staged proposal; an improved version becomes its own proposal.
    Claude then reviews with their findings in hand."""
    prop = load(pid, store)
    if prop["state"] not in ("tested", "failed"):
        raise UpgradeError(f"#{pid} is {prop['state']}; stage it before peer review")
    if minds is None:
        from .council import default_minds
        minds = default_minds(n + 1)
    reviewers = [m for m in minds if f"hive:{m[0]}" != prop["author"]][:n]
    files = sorted({e["path"] for e in prop["edits"] if "find" in e})
    originals = "\n\n".join(f"=== {f} (original) ===\n{(root / f).read_text(errors='replace')}" for f in files)
    user = (f"GOAL: {prop.get('goal') or prop['title']}\nTITLE: {prop['title']}\nWHY: {prop['why']}\n\n"
            f"TESTS: {'all passed' if prop.get('tests_passed') else 'FAILED'}\n{prop.get('test_tail', '')[-1200:]}\n\n"
            f"DIFF:\n{prop.get('diff') or json.dumps(prop['edits'], indent=1)}\n\n{originals}")
    reviews = prop.setdefault("peer_reviews", [])
    for name, provider in reviewers:
        try:
            from .work import reviewer_system
            guide = reviewer_system().split("THE HIVE'S REVIEWER GUIDE:", 1)
            text = provider.complete(REVIEW_SYSTEM + (f"\n\nTHE HIVE'S REVIEWER GUIDE:{guide[1]}" if len(guide) > 1 else ""),
                                     user, max_tokens=8000, role="upgrade-review").text
        except Exception as e:  # noqa: BLE001 - a reviewer failing must not stop the others
            reviews.append({"reviewer": f"hive:{name}", "verdict": "error", "notes": f"{type(e).__name__}: {str(e)[:150]}"})
            continue
        v = re.search(r"VERDICT:\s*(approve|changes|reject)", text, re.IGNORECASE)
        notes = re.search(r"NOTES:\s*(.+?)(?=^TITLE:|^@@@|\Z)", text, re.DOTALL | re.MULTILINE)
        review = {"reviewer": f"hive:{name}", "verdict": v.group(1).lower() if v else "unclear",
                  "notes": (notes.group(1).strip() if notes else text.strip())[:3000]}
        better = parse_draft(text)
        if better:
            rev = propose(better["title"][:120] or f"Revision of #{pid}", better["why"] or f"Improves #{pid}",
                          better["edits"], f"hive:{name}", ledger=ledger, store=store, root=root,
                          goal=prop.get("goal", ""))
            rev["revises"] = pid
            _save(rev, store)
            review["revision"] = rev["id"]
        reviews.append(review)
        if ledger is not None and prop.get("ledger_id"):
            ledger.add("evidence", f"Peer review of upgrade #{pid} by {name}: {review['verdict']}", body=review["notes"],
                       division="qa", actor=f"hive:{name}", actor_type="ai", refs=[prop["ledger_id"]],
                       data={"upgrade": pid, "verdict": review["verdict"], "revision": review.get("revision")})
    prop["history"].append({"step": "peer_review", "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                            "reviewers": [r["reviewer"] for r in reviews]})
    _save(prop, store)
    return prop


def cycle(goal: str, files: list[str], *, minds=None, ledger=None, store: Path = STORE, root: Path = ROOT,
          test_cmd: list[str] | None = None) -> list[dict]:
    """The hive's whole part: draft, stage, peer review, and stage any improved revisions. Claude reviews after."""
    prop = draft(goal, files, minds=minds, ledger=ledger, store=store, root=root)
    if prop["state"] != "proposed":
        return [prop]
    prop = stage(prop["id"], ledger=ledger, store=store, root=root, test_cmd=test_cmd)
    prop = peer_review(prop["id"], minds=minds, ledger=ledger, store=store, root=root)
    out = [prop]
    for r in prop.get("peer_reviews", []):
        if r.get("revision"):
            rev = load(r["revision"], store)
            out.append(stage(rev["id"], ledger=ledger, store=store, root=root, test_cmd=test_cmd)
                       if rev["state"] == "proposed" else rev)
    return out


def summary(prop: dict) -> str:
    lines = [f"#{prop['id']} [{prop['state']}] {prop['title']}  (by {prop['author']})", f"  why: {prop['why'][:300]}"]
    if prop.get("problems"):
        lines.append("  problems: " + "; ".join(prop["problems"]))
    for r in prop.get("peer_reviews", []):
        lines.append(f"  peer {r['reviewer']}: {r['verdict']}" + (f" (improved version #{r['revision']})" if r.get("revision") else "")
                     + f" - {r['notes'][:160]}")
    if prop.get("revises"):
        lines.append(f"  revises #{prop['revises']}")
    if "tests_passed" in prop:
        lines.append(f"  tests: {'passed' if prop['tests_passed'] else 'FAILED'}"
                     + (f" in {prop.get('test_seconds')} s" if prop.get("test_seconds") else ""))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hive.upgrades", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("draft", help="a hive mind writes a proposal"); d.add_argument("goal")
    d.add_argument("--files", nargs="+", required=True); d.add_argument("--no-stage", action="store_true")
    p = sub.add_parser("propose", help="record a proposal from a JSON file {title, why, edits}")
    p.add_argument("json_file"); p.add_argument("--author", required=True)
    s = sub.add_parser("stage"); s.add_argument("id", type=int)
    pr = sub.add_parser("review", help="other hive minds review a staged proposal"); pr.add_argument("id", type=int)
    cy = sub.add_parser("cycle", help="draft, stage, peer-review and stage revisions"); cy.add_argument("goal")
    cy.add_argument("--files", nargs="+", required=True)
    sub.add_parser("list"); sub.add_parser("pending")
    sh = sub.add_parser("show"); sh.add_argument("id", type=int)
    for name in ("approve", "deny", "rollback"):
        x = sub.add_parser(name); x.add_argument("id", type=int); x.add_argument("--by", default="claude")
        x.add_argument("--note", required=True)
        if name != "deny":
            x.add_argument("--trailer", default="")
        if name == "approve":
            x.add_argument("--without-manus", default="", help="only when Manus was unavailable: why Claude decides alone")
    a = ap.parse_args(argv)
    from memory.ledger import default_ledger
    led = default_ledger()
    if a.cmd == "draft":
        prop = draft(a.goal, a.files, ledger=led)
        if prop["state"] == "proposed" and not a.no_stage:
            prop = stage(prop["id"], ledger=led)
        print(summary(prop))
    elif a.cmd == "propose":
        obj = json.loads(Path(a.json_file).read_text())
        print(summary(propose(obj["title"], obj.get("why", ""), obj["edits"], a.author, ledger=led)))
    elif a.cmd == "review":
        print(summary(peer_review(a.id, ledger=led)))
    elif a.cmd == "cycle":
        for prop in cycle(a.goal, a.files, ledger=led):
            print(summary(prop))
    elif a.cmd == "stage":
        print(summary(stage(a.id, ledger=led)))
    elif a.cmd in ("list", "pending"):
        for prop in (all_proposals() if a.cmd == "list" else pending()):
            print(summary(prop))
    elif a.cmd == "show":
        prop = load(a.id)
        print(summary(prop))
        print("\n".join(f"  goal: {prop['goal']}" for _ in [0] if prop.get("goal")))
        print(prop.get("diff") or json.dumps(prop["edits"], indent=1))
        if prop.get("test_tail"):
            print("---- tests ----\n" + prop["test_tail"][-1500:])
    elif a.cmd == "approve":
        print(summary(approve(a.id, a.by, a.note, ledger=led, trailer=a.trailer, without_manus=a.without_manus)))
    elif a.cmd == "deny":
        print(summary(deny(a.id, a.by, a.note, ledger=led)))
    elif a.cmd == "rollback":
        print(summary(rollback(a.id, a.by, a.note, ledger=led, trailer=a.trailer)))


if __name__ == "__main__":
    try:
        main()
    finally:   # whatever changed, the phone's counts are updated now, not at the next scheduled run
        from .inbox import refresh
        refresh()
