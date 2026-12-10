import pytest

from hive import divisions as dv
from hive import work
from memory.ledger import Ledger


class P:
    def __init__(self, fn):
        self.fn = fn

    def complete(self, system, user, **kw):
        from hive.providers import Reply
        return Reply(self.fn(system, user), 1, 1, "x")


def members():
    return [dv.Member("a", "cloud:x:a", ["writing", "reasoning"], True, 1.0, proven_in=["writing"]),
            dv.Member("b", "cloud:x:b", ["writing", "reasoning"], True, 0.9, proven_in=["writing"]),
            dv.Member("c", "cloud:x:c", ["reasoning"], True, 0.8, proven_in=["reasoning"]),
            dv.Member("d", "cloud:x:d", ["code"], True, 0.5, proven_in=["code"])]


@pytest.fixture
def env(tmp_path, monkeypatch):
    replies = {
        "a": lambda s, u: "first draft",
        "b": lambda s, u: "VERDICT: changes\nNOTES: missing the ending\nIMPROVED:\nfirst draft, with an ending",
        "c": lambda s, u: "VERDICT: approve\nNOTES: good now" if "with an ending" in u else "VERDICT: reject\nNOTES: no",
        "d": lambda s, u: "VERDICT: approve\nNOTES: fine",
    }
    monkeypatch.setattr(work, "provider_for", lambda m, ledger=None: P(replies[m.name]))
    monkeypatch.setattr(work, "runnable", lambda m: True)
    return {"store": tmp_path / "work", "cd": tmp_path / "cd.json", "led": Ledger(tmp_path / "l.sqlite")}


def test_task_done_reviewed_improved_and_approved(env):
    t = work.add("Write intro", "write the game intro", "writing", ledger=env["led"], store=env["store"])
    [t] = work.run(ledger=env["led"], store=env["store"], cooldown=env["cd"], ms=members())
    assert t["state"] == "awaiting_approval" and t["author"] == "a"
    stages = [(r["stage"], r["reviewer"], r["verdict"]) for r in t["reviews"]]
    assert stages[0] == ("peers", "b", "changes") and ("checkers", "c", "approve") in stages
    assert t["final"] == "first draft, with an ending" and t["final_by"] == "b"     # peer improvement was kept
    assert any(r["stage"] == "open_floor" for r in t["reviews"])
    with pytest.raises(ValueError):
        work.decide(t["id"], True, "a", "self", store=env["store"])
    with pytest.raises(PermissionError):
        work.decide(t["id"], True, "claude", "good", store=env["store"], reviews_store=env["store"] / "rv")
    t = work.decide(t["id"], True, "claude", "good", ledger=env["led"], store=env["store"], without_manus="test",
                    reviews_store=env["store"] / "rv")
    assert t["state"] == "approved"
    rec = dv.track_records(env["led"], [])
    assert rec["a"]["answers"] == 1 and rec["b"]["used"] == 1     # the improver gets credit too


def test_limits_rest_members_and_stop(env, monkeypatch):
    def limited(m, ledger=None):
        def fn(s, u):
            raise RuntimeError("HTTP 429: Rate limit exceeded: free-models-per-day")
        return P(fn)
    monkeypatch.setattr(work, "provider_for", limited)
    work.add("Write intro", "x", "writing", store=env["store"])
    [t] = work.run(store=env["store"], cooldown=env["cd"], ms=members())
    assert t["state"] == "waiting_for_quota" and {a["member"] for a in t["attempts"]} == {"a", "b"}
    assert work.available(members(), env["cd"]) == [m for m in members() if m.name in ("c", "d")]


def test_image_tasks_wait_for_kaggle_and_code_needs_files(env):
    work.add("Draw chest", "a chest", "image", store=env["store"])
    [t] = work.run(store=env["store"], cooldown=env["cd"], ms=members())
    assert t["state"] == "waiting_for_kaggle"
    with pytest.raises(ValueError):
        work.add("fix", "x", "code", store=env["store"])


def test_send_back_author_revises_with_feedback(env, monkeypatch):
    seen = []

    def prov(m, ledger=None):
        def fn(s, u):
            seen.append((m.name, u))
            if m.name in ("a", "b") and "REQUIRED CHANGES" in u:
                return "revised draft without markdown"
            return {"a": "first draft", "b": "VERDICT: approve\nNOTES: ok", "c": "VERDICT: approve\nNOTES: ok",
                    "d": "VERDICT: approve\nNOTES: ok"}[m.name]
        return P(fn)
    monkeypatch.setattr(work, "provider_for", prov)
    t = work.add("Guide", "write it", "writing", store=env["store"])
    work.run(store=env["store"], cooldown=env["cd"], ms=members())
    t = work.send_back(t["id"], "remove markdown", store=env["store"])
    assert t["state"] == "open" and t["round"] == 2
    [t] = work.run(store=env["store"], cooldown=env["cd"], ms=members())
    assert t["author"] == "a" and t["final"] == "revised draft without markdown"
    author_prompt = next(u for n, u in seen if n == "a" and "REQUIRED CHANGES" in u)
    assert "remove markdown" in author_prompt and "first draft" in author_prompt


def test_runnable_excludes_kaggle_only():
    assert not work.runnable(dv.Member("x", "kaggle:x", ["image"], True))
    assert work.runnable(dv.Member("y", "cloud:groq:y", ["writing"], True))
