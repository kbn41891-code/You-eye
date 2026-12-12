"""Independent evaluation council: Claude never sits, criteria are frozen and cannot drift, majority grading."""
import json

import pytest

from hive import trials
from hive.providers import ScriptedProvider
from memory.ledger import Ledger


def draft(strict=""):
    out = "## ARCHITECTURE FINDINGS\nClaude is a single point of failure.\n## CONFLICTS OF INTEREST\nClaude must not grade.\n"
    for n in range(1, 9):
        out += (f"### TRIAL {n}\nPREREQUISITES: copies\nISOLATION: isolated\nPROCEDURE: do it\nPASS IF:\n"
                f"1. condition A{n}{strict}\n2. condition B{n}\nFAIL IF: otherwise\nEVIDENCE: raw logs\nRECOVERY: restore\n")
    return out


def script_for(name, grade_verdict="PASS", object_trial=None):
    def s(role, system, user):
        if role == "trials-design":
            return draft()
        if role == "trials-merge":
            return draft(" (merged)") + "## MERGE NOTES\nkept the stricter version"
        if role == "trials-signoff":
            return "\n".join(f"TRIAL {n}: " + ("OBJECT - missing a time limit" if n == object_trial else "ACCEPT")
                             for n in range(1, 9))
        if role == "trials-grade":
            return f"1: {grade_verdict}\n2: PASS\nVERDICT: {grade_verdict}\nNOTES: n"
        raise AssertionError(role)
    return ScriptedProvider(name, s)


@pytest.fixture
def ledger(tmp_path):
    return Ledger(tmp_path / "ledger.sqlite")


def test_council_never_seats_claude_and_mixes_providers():
    minds = [(n, object()) for n in ("claude-x", "anthropic:y", "gemini/a", "gemini/b", "groq:c", "openrouter:d")]
    c = trials.council(minds, manus=object(), size=3, seed=5)
    names = [n for n, _ in c["members"]]
    assert not any(trials.is_claude(n) for n in names)
    assert names[-1] == "manus" and len(names) == 4
    assert len({n.split(":")[0].split("/")[0] for n in names[:-1]}) == 3   # one per provider
    with pytest.raises(trials.TrialError):
        trials.council([("claude", object()), ("gemini/a", object())], manus=object())   # Manus would be alone


def test_design_freezes_with_objections_and_hash(tmp_path, ledger):
    members = [("gemini/a", script_for("a", object_trial=3)), ("groq:b", script_for("b")), ("manus", script_for("m"))]
    f = trials.design("baseline", members, seed=1, ledger=ledger, store=tmp_path / "t")
    assert f["chair"] in {"gemini/a", "groq:b", "manus"}
    assert f["criteria"]["1"]["pass_if"] == ["condition A1 (merged)", "condition B1"]
    assert f["criteria"]["3"]["objections"] == {"gemini/a": "missing a time limit"}
    assert trials.load_frozen(1, tmp_path / "t", ledger)["criteria_sha256"] == f["criteria_sha256"]
    with pytest.raises(trials.TrialError):
        trials.design("b", [("claude", script_for("c")), ("groq:b", script_for("b"))], seed=1, store=tmp_path / "t")


def test_changed_criteria_are_refused(tmp_path, ledger):
    members = [("gemini/a", script_for("a")), ("groq:b", script_for("b"))]
    trials.design("baseline", members, seed=2, ledger=ledger, store=tmp_path / "t")
    p = tmp_path / "t" / "criteria-v1.json"
    f = json.loads(p.read_text())
    f["criteria"]["2"]["pass_if"][0] = "something easier"
    p.write_text(json.dumps(f))
    with pytest.raises(trials.TrialError):
        trials.load_frozen(1, tmp_path / "t")
    f["criteria_sha256"] = trials._sha(json.dumps(f["criteria"], sort_keys=True))   # forging the file's own hash...
    p.write_text(json.dumps(f))
    with pytest.raises(trials.TrialError):
        trials.load_frozen(1, tmp_path / "t", ledger)   # ...is caught by the ledger's record


def test_grading_needs_a_majority_and_no_majority_failed_condition(tmp_path, ledger):
    members = [("gemini/a", script_for("a")), ("groq:b", script_for("b")), ("openrouter:c", script_for("c", "FAIL"))]
    trials.design("baseline", members, seed=3, ledger=ledger, store=tmp_path / "t")
    r = trials.grade(2, "raw evidence", members, version=1, ledger=ledger, store=tmp_path / "t")
    assert r["verdict"] == "PASS" and r["votes"]["openrouter:c"] == "FAIL"   # the dissent is kept
    two_fail = [("gemini/a", script_for("a", "FAIL")), ("groq:b", script_for("b", "FAIL")), ("openrouter:c", script_for("c"))]
    r = trials.grade(2, "raw evidence", two_fail, version=1, ledger=ledger, store=tmp_path / "t")
    assert r["verdict"] == "FAIL" and r["conditions_failed_by_majority"] == [1]
    with pytest.raises(trials.TrialError):
        trials.grade(2, "e", [("claude", script_for("c"))] + members, version=1, store=tmp_path / "t")
