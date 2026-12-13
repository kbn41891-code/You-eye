"""End to end: a real council debate (scripted models) records what EVERY observer watched, and an observer's
judged lessons come back to it in its next debate. Proves the wiring, not just the module."""
import pytest

from hive import retention as R
from hive.council import Council
from hive.providers import ProviderError, ScriptedProvider
from memory.ledger import Ledger


def mind(name):
    def script(role, system, user):
        if "debate between independent minds" in system:
            return "I hold my view.\nO1: endorse - checked it\nCHANGED: no\nVERDICT: agree"
        return f"{name} says: ship the 2D version first."
    return (name, ScriptedProvider(name, script))


@pytest.fixture
def led(tmp_path):
    lg = Ledger(tmp_path / "l.sqlite")
    yield lg
    lg.close()


def test_every_observer_keeps_what_it_watched_and_learns_next_time(led):
    seen_by_trainee = []

    def trainee(role, system, user):
        seen_by_trainee.append(user)
        return "Check the frame rate on old phones before choosing the 2D engine."

    def broken(role, system, user):
        raise ProviderError("model crashed")

    observers = [("trainee", ScriptedProvider("trainee", trainee)),
                 ("quiet", ScriptedProvider("quiet", lambda r, s, u: "NOTHING TO ADD")),
                 ("broken", ScriptedProvider("broken", broken))]
    synth = ScriptedProvider("synth", lambda r, s, u:
                             "We recommend 2D, and check the frame rate on old phones before choosing the engine."
                             "\nUSED: Mind 1, O1")
    Council([mind("a"), mind("b")], synth, debate_rounds=1, observers=observers, ledger=led).ask("2D or 3D?")

    t = R.load("trainee")["episodes"]
    assert len(t) == 1
    ep = t[0]
    assert ep["input"].startswith("Check the frame rate")
    assert "QUESTION:\n2D or 3D?" in ep["watched"] and "FINAL ANSWER:" in ep["watched"]
    assert "ship the 2D version first" in ep["watched"]          # the seats' actual positions, not a summary line
    assert ep["used"] is True and ep["used_verified"] is True     # credited AND found in the final draft

    q = R.load("quiet")["episodes"]
    assert len(q) == 1 and q[0]["input"] == "" and "QUESTION:" in q[0]["watched"]   # silent, but it watched

    b = R.load("broken")["episodes"]
    assert len(b) == 1 and "model crashed" in (b[0]["error"] or "")               # errors are visible, not lost

    assert R.memory_block("trainee") == ""                         # nothing judged yet: nothing claimed as learned
    R.settle(ep["id"], 0.9, outcome="the frame-rate check caught a real problem", member="trainee", by="creator",
             ledger=led)
    notes = [e for e in led.entries("note") if (e.data or {}).get("retention")]
    assert any("contributed" in e.title for e in notes)           # the contribution reached the shared ledger
    assert any("scored 0.90" in e.title for e in notes)           # and so did the score

    Council([mind("a"), mind("b")], synth, debate_rounds=1, observers=observers[:1], ledger=led).ask("Which engine?")
    assert "WHAT YOU HAVE LEARNED AS AN OBSERVER" in seen_by_trainee[-1]
    assert "Check the frame rate on old phones" in seen_by_trainee[-1]
    assert R.growth("trainee")["watched"] == 2


def test_no_ledger_means_no_records(tmp_path):
    obs = [("t", ScriptedProvider("t", lambda r, s, u: "a point worth making here"))]
    synth = ScriptedProvider("s", lambda r, s, u: "Merged.\nUSED: Mind 1")
    Council([mind("a"), mind("b")], synth, debate_rounds=1, observers=obs).ask("Q?")
    assert R.load("t")["episodes"] == []
