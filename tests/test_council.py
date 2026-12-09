"""Hive council with scripted minds (no AI calls): independent answers, one merged voice, continuity."""
import time

import pytest

from hive.council import Council
from hive.providers import Provider, ProviderError, Reply, ScriptedProvider
from memory import Memory


class Broken(Provider):
    name = model = "broken"

    def complete(self, system, user, **kw):
        raise ProviderError("down")


class Slow(Provider):
    name = model = "slow"

    def complete(self, system, user, **kw):
        time.sleep(0.5)
        return Reply("slow answer", 1, 1, "slow")


def mind(text):
    return ScriptedProvider(text, lambda role, system, user: text)


def test_minds_answer_independently_and_merge_into_one(tmp_path):
    seen = {}

    def synth(role, system, user):
        seen["user"] = user
        return "We think: lanterns."
    mem = Memory(tmp_path / "m")
    mem.remember("design.md", "The hero carries a lantern.")
    c = Council([("a", mind("lantern")), ("b", mind("torch")), ("c", Broken())], ScriptedProvider("s", synth),
                mem, session=None)
    t = c.ask("What does the hero carry?")
    assert t.answer == "We think: lanterns." and set(t.minds) == {"a", "b"} and "c" in t.failed
    assert "Mind 1" in seen["user"] and "Mind 2" in seen["user"] and "The hero carries a lantern" in seen["user"]
    assert mem.search("hero carry", 5, kinds=["conversation"])  # the exchange is remembered


def test_waits_for_every_mind_by_default(tmp_path):
    c = Council([("fast", mind("fast answer")), ("slow", Slow())], mind("merged"), None)
    t = c.ask("q")
    assert set(t.minds) == {"fast", "slow"}


def test_follow_ups_see_the_conversation(tmp_path, monkeypatch):
    import hive.council as hc
    monkeypatch.setattr(hc, "SESSIONS", tmp_path)
    seen = []
    c = Council([("a", ScriptedProvider("a", lambda r, s, u: seen.append(u) or "ok"))], mind("x"), None, session="s1")
    c.ask("first question")
    again = Council([("a", ScriptedProvider("a", lambda r, s, u: seen.append(u) or "ok"))], mind("x"), None, session="s1")
    again.ask("second")
    assert "first question" in seen[-1]


def test_all_minds_down_is_reported_not_faked():
    with pytest.raises(ProviderError, match="no mind could answer"):
        Council([("c", Broken())], mind("x"), None).ask("q")
