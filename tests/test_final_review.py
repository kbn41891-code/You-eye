import pytest

from hive import final_review as fr
from hive.providers import Reply
from memory.ledger import Ledger


class M:
    def __init__(self, *texts):
        self.texts, self.seen = list(texts), []

    def complete(self, system, user, **kw):
        self.seen.append(user)
        t = self.texts.pop(0)
        if isinstance(t, Exception):
            raise t
        return Reply(t, 0, 9, "manus/max")


def test_agree_settles_and_clears(tmp_path):
    led = Ledger(tmp_path / "l.sqlite")
    m = M("VERDICT: approve\nNOTES: checked the diff; agree.")
    r = fr.open_review("upgrade:3", "diff...", "approve", "tests pass", provider=m, seniors=[], ledger=led, store=tmp_path)
    assert r["state"] == "settled" and r["outcome"] == "approve"
    assert "CLAUDE (approve): tests pass" in m.seen[0]                       # Manus sees Claude's view
    assert fr.clearance("upgrade:3", store=tmp_path)["with"] == "manus"
    assert any(e.kind == "decision" for e in led.entries())


def test_disagreement_debates_then_escalates(tmp_path):
    m = M("VERDICT: deny\nNOTES: misses a case", "VERDICT: deny\nNOTES: still misses it")
    r = fr.open_review("work:1", "text", "approve", "fine", provider=m, seniors=[], store=tmp_path)
    assert r["state"] == "debating"
    with pytest.raises(PermissionError, match="debated"):
        fr.clearance("work:1", store=tmp_path)
    r = fr.reply(r["id"], "approve", "the case is handled on line 4", provider=m, seniors=[], store=tmp_path)
    assert r["state"] == "escalated" and "FINAL round" in m.seen[1]
    with pytest.raises(PermissionError, match="creator"):
        fr.clearance("work:1", store=tmp_path)


def test_debate_can_converge(tmp_path):
    m = M("VERDICT: changes\nNOTES: add a test", "VERDICT: approve\nNOTES: convinced")
    r = fr.open_review("work:2", "t", "approve", "ok", provider=m, seniors=[], store=tmp_path)
    r = fr.reply(r["id"], "approve", "a test exists: tests/x.py", provider=m, seniors=[], store=tmp_path)
    assert r["state"] == "settled" and r["outcome"] == "approve"


def test_manus_unavailable_needs_stated_reason(tmp_path):
    m = M(RuntimeError("today's share is used"))
    r = fr.open_review("work:3", "t", "approve", "ok", provider=m, seniors=[], store=tmp_path)
    assert r["state"] == "manus_unavailable"
    with pytest.raises(PermissionError):
        fr.clearance("work:3", store=tmp_path)
    assert fr.clearance("work:3", without_manus="urgent fix; Manus share spent", store=tmp_path)["with"] == "claude alone"


def test_never_reviewed_or_denied_blocks(tmp_path):
    with pytest.raises(PermissionError, match="needs a final review"):
        fr.clearance("upgrade:9", store=tmp_path)
    fr.open_review("upgrade:9", "t", "deny", "bad", provider=M("VERDICT: deny\nNOTES: agree"), seniors=[], store=tmp_path)
    with pytest.raises(PermissionError, match="deny"):
        fr.clearance("upgrade:9", store=tmp_path)


def test_senior_member_must_agree_too(tmp_path):
    senior = M("VERDICT: deny\nNOTES: misses a case")
    r = fr.open_review("work:7", "t", "approve", "ok", provider=M("VERDICT: approve\nNOTES: fine"),
                       seniors=[("gpt-oss", senior)], store=tmp_path)
    assert r["state"] == "debating" and [t["who"] for t in r["turns"]] == ["claude", "manus", "gpt-oss"]
    r = fr.open_review("work:8", "t", "approve", "ok", provider=M("VERDICT: approve\nNOTES: fine"),
                       seniors=[("gpt-oss", M(RuntimeError("429")))], store=tmp_path)
    assert r["state"] == "settled"            # an unavailable senior is noted, not blocking


def test_senior_test_and_promotion(tmp_path):
    for i, v in enumerate(["approve", "deny"] * 3):
        fr.open_review(f"work:{i}", f"material {i}", v, "x", provider=M(f"VERDICT: {v}\nNOTES: agree"), seniors=[],
                       store=tmp_path)
    good = M(*[f"VERDICT: {v}\nNOTES: found it" for v in ["approve", "deny"] * 3])
    res = fr.senior_test("cand", good, store=tmp_path)
    assert res["cases"] == 6 and res["agreement"] == 1.0
    assert "CLAUDE" not in good.seen[0]                               # blind: no Claude/Manus notes
    with pytest.raises(PermissionError, match="grade"):
        fr.promote("cand", "groq:cand", res, 6, "shallow", path=tmp_path / "council" / "c.json")
    fr.promote("cand", "groq:cand", res, 9, "specific, caught the key flaws", path=tmp_path / "council" / "c.json")
    assert fr.council(tmp_path / "council" / "c.json")[0]["name"] == "cand"
    bad = fr.senior_test("weak", M(*["VERDICT: approve\nNOTES: fine"] * 6), store=tmp_path)
    with pytest.raises(PermissionError, match="agreement"):
        fr.promote("weak", "x", bad, 9, "n", path=tmp_path / "council" / "c.json")
    few = {"candidate": "x", "cases": 2, "agreement": 1.0, "enough_cases": False}
    with pytest.raises(PermissionError, match="at least"):
        fr.promote("x", "x", few, 9, "n", path=tmp_path / "council" / "c.json")
