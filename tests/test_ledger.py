import json
import sqlite3

import pytest

from memory.ledger import Ledger, LedgerError, seed_decisions


@pytest.fixture
def led(tmp_path):
    lg = Ledger(tmp_path / "ledger.sqlite")
    yield lg
    lg.close()


def test_append_only_enforced_by_database(led):
    e = led.add("decision", "Use 2D first", body="cheaper to test", division="think_tank")
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        led.db.execute("UPDATE entries SET title='changed' WHERE id=?", (e.id,))
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        led.db.execute("DELETE FROM entries WHERE id=?", (e.id,))
    assert led.get(e.id).title == "Use 2D first"


def test_hash_chain_detects_tampering(led, tmp_path):
    for i in range(5):
        led.add("note", f"note {i}")
    assert led.verify()["ok"] and led.verify()["entries"] == 5
    led.close()
    # Someone bypasses the triggers (drops them) and edits a row directly: the chain must catch it.
    raw = sqlite3.connect(tmp_path / "ledger.sqlite")
    raw.execute("DROP TRIGGER entries_no_update")
    raw.execute("UPDATE entries SET body='forged' WHERE id=3")
    raw.commit(); raw.close()
    lg = Ledger(tmp_path / "ledger.sqlite")  # reopening re-creates the triggers
    v = lg.verify()
    assert not v["ok"] and v["first_bad_id"] == 3
    lg.close()


def test_missing_row_detected(led, tmp_path):
    for i in range(4):
        led.add("note", f"n{i}")
    led.close()
    raw = sqlite3.connect(tmp_path / "ledger.sqlite")
    raw.execute("DROP TRIGGER entries_no_delete"); raw.execute("DELETE FROM entries WHERE id=2"); raw.commit(); raw.close()
    lg = Ledger(tmp_path / "ledger.sqlite")
    assert lg.verify()["first_bad_id"] == 3
    lg.close()


def test_status_levels_are_new_entries_and_verification_is_independent(led):
    e = led.add("solution", "Retry with backoff", status="implemented", actor="claude")
    led.set_status(e.id, "tested", "pytest: 3 passed")
    with pytest.raises(LedgerError, match="someone other than the author"):
        led.set_status(e.id, "verified", "I checked my own work")
    led.set_status(e.id, "verified", "reviewed live run", actor="gemini-3.8-flash")
    assert led.status_of(e.id) == "verified"
    assert [h.status for h in led.history(e.id)] == ["implemented", "tested", "verified"]
    assert led.get(e.id).status == "implemented"  # the original is untouched
    with pytest.raises(LedgerError, match="evidence"):
        led.set_status(e.id, "tested", "  ")


def test_summary_needs_sources_and_keeps_them(led):
    a = led.add("experiment", "A"); b = led.add("failure", "B")
    with pytest.raises(LedgerError, match="refs"):
        led.add("summary", "lonely summary")
    with pytest.raises(LedgerError, match="does not exist"):
        led.summarize([999], "bad", "x")
    s = led.summarize([a.id, b.id], "A and B", "short")
    assert s.refs == [a.id, b.id] and led.count() == 3


def test_validation(led):
    with pytest.raises(LedgerError):
        led.add("gossip", "x")
    with pytest.raises(LedgerError):
        led.add("note", "x", division="marketing")
    with pytest.raises(LedgerError):
        led.add("note", "x", status="done-ish")


def test_leaderboard_and_observer_seat(led):
    q = led.add("evidence", "Question: 2D or 3D?", division="think_tank")
    led.contribution("groq/gpt-oss-120b", q.id, used=True, endorsed_by=["gemini-3.8-flash", "qwen"])
    led.contribution("gemini-3.8-flash", q.id, used=True)
    led.contribution("qwen", q.id, used=False)
    # The apprentice observer: ignored unless used or backed by another model.
    led.contribution("youeye-apprentice", q.id, used=False, seat="observer")
    led.contribution("youeye-apprentice", q.id, used=False, endorsed_by=["youeye-apprentice"], seat="observer")
    board = {b["model"]: b for b in led.leaderboard()}
    assert board["groq/gpt-oss-120b"]["rank"] == 1 and board["groq/gpt-oss-120b"]["score"] == 2.0
    assert board["gemini-3.8-flash"]["rank"] == 2
    assert board["youeye-apprentice"]["score"] == 0.0  # self-endorsement does not count
    led.contribution("youeye-apprentice", q.id, used=False, endorsed_by=["qwen"], seat="observer")
    assert {b["model"]: b for b in led.leaderboard()}["youeye-apprentice"]["score"] == 0.5
    led.grant_seat("youeye-apprentice", "observer", "new module starts observation-only")
    led.grant_seat("youeye-apprentice", "seat", "input endorsed by qwen (entry chain)")
    assert led.seats() == {"youeye-apprentice": "seat"}


def test_seed_decisions_once(led, tmp_path):
    md = tmp_path / "d.md"
    md.write_text("| # | Date | Decision | Reason | Status |\n|---|---|---|---|---|\n"
                  "| 1 | 2026-12-09 | Use SQLite | dependable | Confirmed |\n| 2 | 2026-12-09 | Free only | rule | Confirmed |\n")
    assert seed_decisions(led, md) == 2
    assert seed_decisions(led, md) == 0
    assert led.entries("decision")[-1].ts == "2026-12-09T00:00:00Z"


def test_graft_joins_a_fork_without_losing_entries(tmp_path):
    from memory.ledger import Ledger, fork_point, graft
    a, b = Ledger(tmp_path / "a.sqlite"), Ledger(tmp_path / "b.sqlite")
    for led in (a, b):
        led.add("note", "shared 1", ts="2026-01-01T00:00:00Z")
        led.add("note", "shared 2", ts="2026-01-01T00:00:01Z")
    a.add("note", "runner did this")
    x = b.add("note", "session did this")
    b.add("summary", "about the session entry", refs=[x.id])
    assert fork_point(a, b) == 2
    new = graft(a, b, note="test")
    assert len(new) == 2 and a.verify()["ok"]
    titles = [r[0] for r in a.db.execute("SELECT title FROM entries ORDER BY id")]
    assert titles == ["shared 1", "shared 2", "runner did this", "session did this", "about the session entry"]
    assert json.loads(a.get(new[1]).refs if isinstance(a.get(new[1]).refs, str) else json.dumps(a.get(new[1]).refs)) == [new[0]]
    assert graft(a, b) == []   # already joined: nothing twice
