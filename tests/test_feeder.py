"""The creator's rule: the hive never runs out of work, and the most important work goes first."""
import json

from hive import feeder, work


def test_top_up_fills_from_failures_then_backlog_by_priority(tmp_path):
    from memory.ledger import Ledger
    led = Ledger(tmp_path / "l.db")
    led.add("failure", "relay timed out", body="details", division="qa")
    bl = tmp_path / "backlog.json"
    bl.write_text(json.dumps([{"key": "a", "priority": 3, "division": "writing", "title": "low", "brief": "b"},
                              {"key": "b", "priority": 9, "division": "reasoning", "title": "high", "brief": "b"}]))
    store = tmp_path / "work"
    r = feeder.top_up(ledger=led, store=store, path=bl, target=2, allow_proposals=False)
    assert [a["title"] for a in r["added"]] == ["high", "Find the cause and a fix: relay timed out"]
    r = feeder.top_up(ledger=led, store=store, path=bl, target=3, allow_proposals=False)
    assert [a["title"] for a in r["added"]] == ["low"]                  # nothing is added twice
    assert feeder.top_up(ledger=led, store=store, path=bl, target=3, allow_proposals=False)["added"] == []


def test_queue_runs_highest_priority_first(tmp_path, monkeypatch):
    store = tmp_path / "work"
    for title, p in (("a", 2), ("b", 9), ("c", 5)):
        t = work.add(title, "x", "writing", store=store)
        t["priority"] = p
        work.save(t, store)
    seen = []
    monkeypatch.setattr(work, "do_text_task", lambda t, ms, **kw: seen.append(t["title"]) or {**t, "state": "done"})
    monkeypatch.setattr(work, "available", lambda ms, cd: ms)
    work.run(store=store, ms=["m"], cooldown=tmp_path / "cd.json")
    assert seen == ["b", "c", "a"]
