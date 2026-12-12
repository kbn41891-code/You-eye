import subprocess
import sys

import pytest

from hive import upgrades as up
from hive.providers import ScriptedProvider
from memory.ledger import Ledger


def git(root, *a):
    return subprocess.run(["git", *a], cwd=root, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    (root / "pkg").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "hive").mkdir()
    (root / "pkg" / "calc.py").write_text("def add(a, b):\n    return a - b\n")
    (root / "tests" / "test_old.py").write_text("def test_ok():\n    assert True\n")
    (root / "hive" / "policy.py").write_text("RULE = 1\n")
    git(root, "init", "-q", "-b", "main")
    git(root, "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
    git(root, "config", "user.name", "t"); git(root, "config", "user.email", "t@t")
    return root


@pytest.fixture
def env(repo, tmp_path):
    return {"root": repo, "store": tmp_path / "store", "ledger": Ledger(tmp_path / "l.sqlite")}


FIX = [{"path": "pkg/calc.py", "find": "return a - b", "replace": "return a + b"},
       {"path": "tests/test_calc.py", "create": "from pkg.calc import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"}]
TESTS = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"]


def test_full_cycle_propose_stage_approve_rollback(env):
    p = up.propose("Fix add", "add subtracted", FIX, "hive:x", ledger=env["ledger"], store=env["store"], root=env["root"])
    assert p["state"] == "proposed" and not p["problems"]
    assert (env["root"] / "pkg/calc.py").read_text().endswith("a - b\n")      # live code untouched
    p = up.stage(p["id"], ledger=env["ledger"], store=env["store"], root=env["root"], test_cmd=TESTS)
    assert p["state"] == "tested" and p["tests_passed"] and "a + b" in p["diff"]
    assert (env["root"] / "pkg/calc.py").read_text().endswith("a - b\n")      # still untouched after staging
    assert "upgrade" not in git(env["root"], "worktree", "list")
    with pytest.raises(up.UpgradeError):
        up.approve(p["id"], "hive:x", "self-approval", ledger=env["ledger"], store=env["store"], root=env["root"])
    with pytest.raises(up.UpgradeError, match="final review"):
        up.approve(p["id"], "claude", "x", store=env["store"], root=env["root"], reviews_store=env["store"] / "rv")
    from hive import final_review
    final_review.open_review("upgrade:1", p["diff"], "approve", "ok", store=env["store"] / "rv",
                             provider=type("M", (), {"complete": lambda self, s, u, **k: __import__("hive.providers").providers.Reply("VERDICT: approve\nNOTES: agree", 0, 0, "m")})())
    p = up.approve(p["id"], "claude", "correct and tested", ledger=env["ledger"], store=env["store"], root=env["root"],
                   reviews_store=env["store"] / "rv")
    assert p["final_review"]["with"] == "manus"
    assert p["state"] == "approved" and (env["root"] / "pkg/calc.py").read_text().endswith("a + b\n")
    assert "Hive upgrade #1" in git(env["root"], "log", "-1", "--format=%B")
    p = up.rollback(p["id"], "claude", "test rollback", ledger=env["ledger"], store=env["store"], root=env["root"])
    assert p["state"] == "rolled_back" and (env["root"] / "pkg/calc.py").read_text().endswith("a - b\n")
    kinds = [e.kind for e in env["ledger"].entries()]
    assert {"code_change", "status_change", "approval", "correction"} <= set(kinds)
    assert env["ledger"].verify()["ok"]


def test_failing_tests_cannot_be_approved(env):
    bad = [{"path": "pkg/calc.py", "find": "return a - b", "replace": "return a * b"},
           {"path": "tests/test_calc2.py", "create": "from pkg.calc import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"}]
    p = up.propose("Break", "x", bad, "hive:x", ledger=env["ledger"], store=env["store"], root=env["root"])
    p = up.stage(p["id"], ledger=env["ledger"], store=env["store"], root=env["root"], test_cmd=TESTS)
    assert p["state"] == "failed" and not p["tests_passed"]
    with pytest.raises(up.UpgradeError, match="test suite passed"):
        up.approve(p["id"], "claude", "x", store=env["store"], root=env["root"])
    assert any(e.kind == "failure" for e in env["ledger"].entries())


@pytest.mark.parametrize("edit,why", [
    ({"path": "hive/policy.py", "find": "RULE = 1", "replace": "RULE = 0"}, "protected"),
    ({"path": "tests/test_old.py", "find": "assert True", "replace": "pass"}, "existing tests"),
    ({"path": "pkg/calc.py", "find": "nothing here", "replace": "x"}, "exactly once"),
    ({"path": "../evil.py", "create": "x"}, "bad path"),
    ({"path": "pkg/k.py", "create": "API_KEY = 'abcdefghijklmnopqrstuvwxyz'"}, "key or password"),
    ({"path": "pkg/calc.py", "create": "x"}, "already exists"),
])
def test_guard_rails(env, edit, why):
    p = up.propose("t", "w", [edit], "hive:x", store=env["store"], root=env["root"])
    assert p["state"] == "rejected_by_checks" and any(why in m for m in p["problems"])
    with pytest.raises(up.UpgradeError):
        up.stage(p["id"], store=env["store"], root=env["root"], test_cmd=TESTS)


def test_stale_when_code_moved(env):
    p = up.propose("Fix add", "x", FIX, "hive:x", store=env["store"], root=env["root"])
    up.stage(p["id"], store=env["store"], root=env["root"], test_cmd=TESTS)
    (env["root"] / "README").write_text("moved")
    git(env["root"], "add", "-A"); git(env["root"], "commit", "-qm", "move")
    with pytest.raises(up.UpgradeError, match="re-stage"):
        up.approve(p["id"], "claude", "x", store=env["store"], root=env["root"], without_manus="test")
    assert up.load(p["id"], env["store"])["state"] == "stale"
    assert up.stage(p["id"], store=env["store"], root=env["root"], test_cmd=TESTS)["state"] == "tested"


def test_deny_needs_reason_and_records(env):
    p = up.propose("Fix add", "x", FIX, "hive:x", ledger=env["ledger"], store=env["store"], root=env["root"])
    with pytest.raises(up.UpgradeError):
        up.deny(p["id"], "claude", " ", store=env["store"])
    assert up.deny(p["id"], "claude", "not needed", ledger=env["ledger"], store=env["store"])["state"] == "denied"
    assert any(e.kind == "rejection" for e in env["ledger"].entries())


def test_draft_from_a_hive_mind(env):
    reply = ("TITLE: Fix add\nWHY: add subtracted\n@@@ EDIT pkg/calc.py\n@@@ FIND\n    return a - b\n"
             "@@@ REPLACE\n    return a + b\n@@@ END\n@@@ CREATE tests/test_calc.py\nfrom pkg.calc import add\n\n"
             "def test_add():\n    assert add(2, 3) == 5\n@@@ END\n")
    minds = [("silent", ScriptedProvider("silent", lambda *a: "")), ("m", ScriptedProvider("m", lambda *a: reply))]
    p = up.draft("make add add", ["pkg/calc.py"], minds=minds, store=env["store"], root=env["root"])
    assert p["author"] == "hive:m" and p["state"] == "proposed" and p["goal"] == "make add add"
    assert p["draft_misses"] and p["draft_misses"][0].startswith("silent")
    assert p["edits"][0] == {"path": "pkg/calc.py", "find": "    return a - b\n", "replace": "    return a + b\n"}
    p = up.stage(p["id"], store=env["store"], root=env["root"], test_cmd=TESTS)
    assert p["state"] == "tested"


def test_draft_all_minds_fail(env):
    with pytest.raises(up.UpgradeError, match="no hive mind"):
        up.draft("x", ["pkg/calc.py"], minds=[("a", ScriptedProvider("a", lambda *a: "sorry"))],
                 ledger=env["ledger"], store=env["store"], root=env["root"])
    assert any(e.kind == "failure" for e in env["ledger"].entries())


GOOD = ("TITLE: Fix add\nWHY: add subtracted\n@@@ EDIT pkg/calc.py\n@@@ FIND\n    return a - b\n"
        "@@@ REPLACE\n    return a + b\n@@@ END\n@@@ CREATE tests/test_calc.py\nfrom pkg.calc import add\n\n"
        "def test_add():\n    assert add(2, 3) == 5\n@@@ END\n")


def test_cycle_peer_review_and_revision(env):
    def author(role, system, user):
        return GOOD if role == "upgrade" else "VERDICT: approve\nNOTES: fine"

    def reviewer(role, system, user):
        assert role == "upgrade-review" and "DIFF:" in user and "return a - b" in user  # sees diff and original
        better = GOOD.replace("tests/test_calc.py", "tests/test_calc_more.py").replace(
            "assert add(2, 3) == 5", "assert add(2, 3) == 5 and add(-1, 1) == 0")
        return "VERDICT: changes\nNOTES: test only one case; added a negative case.\n" + better

    minds = [("a", ScriptedProvider("a", author)), ("b", ScriptedProvider("b", reviewer))]
    out = up.cycle("make add add", ["pkg/calc.py"], minds=minds, ledger=env["ledger"], store=env["store"],
                   root=env["root"], test_cmd=TESTS)
    first, rev = out
    assert first["author"] == "hive:a" and first["state"] == "tested"
    assert [r["reviewer"] for r in first["peer_reviews"]] == ["hive:b"]          # the author never reviews itself
    assert first["peer_reviews"][0]["verdict"] == "changes" and first["peer_reviews"][0]["revision"] == rev["id"]
    assert rev["author"] == "hive:b" and rev["revises"] == first["id"] and rev["state"] == "tested"
    assert any(e.kind == "evidence" and "Peer review" in e.title for e in env["ledger"].entries())
    assert "peer hive:b: changes" in up.summary(first)
