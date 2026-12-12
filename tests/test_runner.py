import json

import pytest

from hive import runner
from storage.backends import LocalBackend


def test_budget_counts_whole_minutes_per_month_and_stops_early(tmp_path):
    u = tmp_path / "usage.json"
    now = 1796900000.0
    assert runner.budget_left(u, now) == runner.BUDGET_MINUTES
    runner.record_minutes(3.2, "ok", u, now)
    runner.record_minutes(0.1, "skipped", u, now)
    assert runner.budget_left(u, now) == runner.BUDGET_MINUTES - 5   # 4 + 1, rounded up like Actions billing
    m = json.loads(u.read_text())[runner._month(now)]
    assert m["runs"] == 2 and m["last"]["outcome"] == "skipped"


def test_writer_lock_is_exclusive_until_it_expires_or_is_released(tmp_path):
    b = LocalBackend("lock", tmp_path / "b")
    runner.acquire("claude-session", 60, b, now=1000)
    with pytest.raises(runner.Busy):
        runner.acquire("github-actions", 15, b, now=1000 + 30 * 60)
    runner.acquire("github-actions", 15, b, now=1000 + 61 * 60)       # expired: taken over
    assert not runner.release("claude-session", b)                     # not the holder
    assert runner.release("github-actions", b)
    runner.acquire("claude-session", 60, b, now=1000 + 62 * 60)


def test_run_skips_while_a_session_holds_the_lock(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "USAGE", tmp_path / "usage.json")
    b = LocalBackend("lock", tmp_path / "b")
    runner.acquire("claude-session", 60, b)
    rep = runner.once(5, backend=b, root=tmp_path)
    assert rep["outcome"].startswith("skipped: claude-session holds")
    assert runner.read_lock(b)["holder"] == "claude-session"           # untouched


def test_run_skips_when_month_budget_is_used(tmp_path, monkeypatch):
    u = tmp_path / "usage.json"
    monkeypatch.setattr(runner, "USAGE", u)
    runner.record_minutes(runner.BUDGET_MINUTES - 5, "ok", u)
    rep = runner.once(5, backend=LocalBackend("lock", tmp_path / "b"), root=tmp_path)
    assert rep["outcome"].startswith("skipped: monthly budget used")


def test_restore_never_goes_backwards_but_catches_up(tmp_path):
    from memory import backup
    from memory.ledger import Ledger
    root = tmp_path
    (root / ".memory").mkdir()
    led = Ledger(root / ".memory" / "ledger.sqlite")
    for i in range(3):
        led.add("note", f"n{i}")
    backup.run(root, local_only=True, ledger=led)          # the backup now holds the ledger
    led.add("note", "written after the backup")
    n_local = len(led.entries())
    led.close()
    store = backup.backup_store(root, local_only=True)
    rep = runner.restore_all(root, store=store)
    assert not rep["replaced"] and rep["restored"] == []   # local is newer: nothing replaced
    # Simulate a stale container: an older, shorter ledger locally while the backup is ahead.
    (root / ".memory" / "ledger.sqlite").rename(root / "keep.sqlite")
    old = Ledger(root / ".memory" / "ledger.sqlite"); old.add("note", "only one"); old.close()
    rep = runner.restore_all(root, store=store)
    store.close()
    assert rep["replaced"] and ".memory/ledger.sqlite" in rep["restored"]
    got = Ledger(root / ".memory" / "ledger.sqlite")
    assert len(got.entries()) >= n_local - 1 and got.verify()["ok"]
    got.close()
    assert list((root / ".memory").glob("ledger.sqlite.before-restore-*"))   # moved aside, not deleted
