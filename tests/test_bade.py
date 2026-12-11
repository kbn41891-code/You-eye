"""BADE: two teams, shared contract, convergence, council, staging through the upgrade pipeline."""
import shutil
import subprocess

import pytest

from hive import bade
from hive.providers import ScriptedProvider

pytestmark = pytest.mark.skipif(shutil.which("ruff") is None, reason="security gate needs ruff")

CONTRACT = """from mathf import double
from mathtop import quad

def test_double():
    assert double(3) == 6

def test_quad():
    assert quad(2) == 8
"""
GOOD_F = "def double(x):\n    return x * 2\n"
GOOD_T = "from mathf import double\n\n\ndef quad(x):\n    return double(double(x))\n"
BAD_T = "def quad(x):\n    return x * 3\n"
ODD_F = "def double(x):\n    return x + x\n\n\ndef half(x):\n    return x / 2\n"


def git(root, *a):
    subprocess.run(["git", *a], cwd=root, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "test_old.py").write_text("def test_ok():\n    assert True\n")
    git(root, "init", "-q", "-b", "main")
    git(root, "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
    git(root, "config", "user.name", "t")
    git(root, "config", "user.email", "t@t")
    return root


def reply(f, t, test_file, extra_test="", learned="x"):
    tests = f"from mathf import double\n\ndef test_mine():\n    assert double(0) == 0\n{extra_test}"
    return (f"TITLE: v\nWHY: w\nLEARNED: {learned}\n@@@ CREATE mathf.py\n{f}@@@ END\n@@@ CREATE mathtop.py\n{t}"
            f"@@@ END\n@@@ CREATE {test_file}\n{tests}@@@ END\n")


def make_task(repo, tmp_path, script, council_script=None, seed=1):
    task = bade.create("Quad", "quad via double", ["double doubles", "quad quadruples"],
                       "double(x)->number; quad(x)->number", ["mathf.py"], ["mathtop.py"], CONTRACT,
                       store=tmp_path / "bade", root=repo)
    names = ["m1", "m2", "m3", "m4", "m5"]
    minds = [(n, ScriptedProvider(n, script)) for n in names]
    task = bade.assign(task, minds, team_size=2, council=1, seed=seed, store=tmp_path / "bade")
    md = dict(minds)
    if council_script:
        md[task["council"][0]] = ScriptedProvider("c", council_script)
    return task, md


def test_assign_is_disjoint_and_recorded(repo, tmp_path):
    task, _ = make_task(repo, tmp_path, lambda r, s, u: "")
    a, b, c = task["teams"]["A"]["members"], task["teams"]["B"]["members"], task["council"]
    assert not (set(a) & set(b)) and not (set(c) & (set(a) | set(b)))
    assert task["teams"]["A"]["direction"] == "forward" and task["teams"]["B"]["direction"] == "backward"
    again, _ = make_task(repo, tmp_path, lambda r, s, u: "", seed=task["seed"])
    assert again["teams"]["A"]["members"] == a   # same seed, same split: reproducible, not hand-picked


def test_full_run_repairs_converges_selects_and_stages(repo, tmp_path):
    calls = {"B": 0}

    def script(role, system, user):
        if role == "bade-build-A":
            return reply(GOOD_F, GOOD_T, "tests/test_bade_0001_team_a.py")
        if role == "bade-build-B":
            calls["B"] += 1   # backward team's first try fails the contract; its next member repairs it
            return reply(ODD_F, BAD_T if calls["B"] == 1 else GOOD_T, "tests/test_bade_0001_team_b.py")
        if role.startswith("bade-review"):
            return "BETTER: none\nOVERLOOKED: negative numbers\nADOPT: none"
        if role.startswith("bade-revise"):
            return "NO CHANGE"
        return "CHOICE: foundation:B+top:A\nREASON: smallest passing"

    task, minds = make_task(repo, tmp_path, script)
    task = bade.run(task, minds, store=tmp_path / "bade", root=repo, integrate_after=False)
    assert calls["B"] == 2
    assert task["metrics"]["defects"] >= 1 and task["metrics"]["rework_rounds"] >= 1
    assert task["state"] == "selected"
    conv = {e["name"]: e for e in task["convergence"]["candidates"]}
    assert len(conv) == 4 and all(e["eligible"] for e in conv.values())
    assert task["selection"]["chosen"] == "foundation:B+top:A"
    assert task["selection"]["decided_by"] == "council vote"
    assert task["teams"]["A"]["learned"]
    task = bade.integrate(task, store=tmp_path / "bade", root=repo, upgrades_store=tmp_path / "up")
    assert task["state"] == "staged"
    assert "mathf.py" in task["integration"]["files"] and task["contract_path"] in task["integration"]["files"]
    assert not (repo / "mathf.py").exists()   # nothing touches the live code before approval
    assert "acceptance: PASS" in bade.report(task)


def test_council_cannot_pick_a_failing_candidate(repo, tmp_path):
    def script(role, system, user):
        if role == "bade-build-A":
            return reply(GOOD_F, GOOD_T, "tests/test_bade_0001_team_a.py")
        if role == "bade-build-B":   # B's top never passes; B's own test also asserts B's wrong idea
            return reply(GOOD_F, BAD_T, "tests/test_bade_0001_team_b.py")
        if role.startswith("bade-review"):
            return "OVERLOOKED: none"
        if role.startswith(("bade-revise", "bade-repair")):
            return "NO CHANGE"
        return "CHOICE: foundation:B+top:B\nREASON: I like it"

    task, minds = make_task(repo, tmp_path, script)
    task = bade.run(task, minds, store=tmp_path / "bade", root=repo, rounds=1, integrate_after=False)
    conv = {e["name"]: e for e in task["convergence"]["candidates"]}
    assert not conv["foundation:B+top:B"]["eligible"] and conv["foundation:A+top:A"]["eligible"]
    assert conv["foundation:B+top:B"]["blame"] == ["B"] and conv["foundation:A+top:B"]["blame"] == ["B"]
    assert any("top layer of team B" in c for c in conv["foundation:A+top:B"]["causes"])
    assert task["selection"]["chosen"] != "foundation:B+top:B"
    assert task["selection"]["decided_by"].startswith("evidence order")
    assert task["metrics"]["integration_failures"] >= 2


def test_no_eligible_candidate_fails_safely(repo, tmp_path):
    def script(role, system, user):
        if role.startswith("bade-build"):
            team = role[-1].lower()
            return reply(GOOD_F, BAD_T, f"tests/test_bade_0001_team_{team}.py")
        return "NO CHANGE"

    task, minds = make_task(repo, tmp_path, script)
    task = bade.run(task, minds, store=tmp_path / "bade", root=repo, rounds=1)
    assert task["state"] == "failed"
    with pytest.raises(bade.BadeError):
        bade.select(task, minds, store=tmp_path / "bade")
    assert "acceptance: FAIL" in bade.report(task)


def test_failed_revision_never_replaces_a_passing_version():
    ok = {"files": {"a": "1"}, "tests": {"ok": True}, "kind": "build"}
    bad = {"files": {"a": "2"}, "tests": {"ok": False}, "kind": "revision"}
    assert bade.best_version({"versions": [ok, bad]}) is ok
    good_rev = {"files": {"a": "3"}, "tests": {"ok": True}, "kind": "revision"}
    assert bade.best_version({"versions": [ok, bad, good_rev]}) is good_rev


def test_teams_cannot_write_outside_their_files(repo, tmp_path):
    task, _ = make_task(repo, tmp_path, lambda r, s, u: "")
    text = reply(GOOD_F, GOOD_T, "tests/test_bade_0001_team_a.py") + "@@@ CREATE hive/policy.py\nX=1\n@@@ END\n"
    files, why, _ = bade._parse(task, "A", text)
    assert "hive/policy.py" not in files and "ignored" in why
    files, why, _ = bade._parse(task, "A", reply(GOOD_F, GOOD_T, "tests/test_bade_0001_team_b.py"))
    assert "tests/test_bade_0001_team_b.py" not in files   # the other team's test file is not yours
    assert bade._parse(task, "A", "TITLE: x\n@@@ CREATE mathf.py\nx\n@@@ END\n")[0] is None   # top layer missing


def test_a_team_test_that_fails_on_its_own_code_cannot_veto(repo, tmp_path):
    wrong = "\ndef test_wrong_idea():\n    assert double(1) == 3\n"

    def script(role, system, user):
        if role == "bade-build-A":
            return reply(GOOD_F, GOOD_T, "tests/test_bade_0001_team_a.py")
        if role == "bade-build-B":
            return reply(GOOD_F, GOOD_T, "tests/test_bade_0001_team_b.py", extra_test=wrong)
        if role.startswith("bade-review"):
            return "OVERLOOKED: none"
        if role.startswith(("bade-revise", "bade-repair")):
            return "NO CHANGE"
        return "CHOICE: foundation:A+top:B\nREASON: r"

    task, minds = make_task(repo, tmp_path, script)
    task = bade.run(task, minds, store=tmp_path / "bade", root=repo, rounds=1, integrate_after=False)
    conv = {e["name"]: e for e in task["convergence"]["candidates"]}
    assert conv["foundation:A+top:B"]["excluded_tests"] == ["tests/test_bade_0001_team_b.py::test_wrong_idea"]
    assert all(e["eligible"] for e in conv.values())
    assert task["selection"]["chosen"] == "foundation:A+top:B"
    assert "left out" in bade.report(task)
    task = bade.integrate(task, store=tmp_path / "bade", root=repo, upgrades_store=tmp_path / "up")
    assert task["state"] == "staged" and "tests/test_bade_0001_team_b.py" not in task["integration"]["files"]


def test_council_rejects_and_teams_rebuild_from_its_example(repo, tmp_path):
    seen = {}

    def script(role, system, user):
        if role.startswith("bade-build"):
            return reply(GOOD_F, GOOD_T, f"tests/test_bade_0001_team_{role[-1].lower()}.py")
        if role.startswith("bade-review"):
            return "OVERLOOKED: none"
        if role.startswith("bade-revise"):
            return "NO CHANGE"
        if role == "bade-council":
            seen["votes"] = seen.get("votes", 0) + 1
            return ("CHOICE: REJECT ALL\nREASON: barely meets it" if seen["votes"] == 1
                    else "CHOICE: foundation:B+top:B\nREASON: rebuilt well")
        if role == "bade-council-design":
            return reply(GOOD_F, GOOD_T, "tests/x.py")
        if role.startswith("bade-relearn"):
            seen.setdefault("relearn", []).append(role)
            assert "COUNCIL'S EXAMPLE" in user and "barely meets it" in user
            return reply(GOOD_F, GOOD_T, f"tests/test_bade_0001_team_{role[-1].lower()}.py", learned="from example")
        raise AssertionError(role)

    task, minds = make_task(repo, tmp_path, script)
    task = bade.run(task, minds, store=tmp_path / "bade", root=repo, rounds=1, integrate_after=False,
                    council_redo_on_shortfall=True)
    assert sorted(seen["relearn"]) == ["bade-relearn-A", "bade-relearn-B"]
    assert task["council_rejection"]["reasons"] == ["barely meets it"]
    assert task["redo"]["by"] in task["council"] and "passed" in task["redo"]["example_contract"]
    assert task["state"] == "selected" and task["selection"]["chosen"] == "foundation:B+top:B"
    assert all(bade.best_version(t)["kind"] == "relearn" for t in task["teams"].values())   # the hive produced it
    assert "council redo" in bade.report(task)
