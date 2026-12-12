from hive import inbox, notices
from memory.ledger import Ledger

NOW = 1797100000.0   # 2026-12-12


def test_action_stays_yellow_until_its_check_passes_and_everything_is_recorded(tmp_path):
    led = Ledger(tmp_path / "l.sqlite")
    a = notices.add("action", "Kaggle key not reaching the runner", "Check the Secrets tab.", probe="kaggle-gpu", now=NOW)
    u = notices.add("update", "Scout reads physics journals", "APS, MNRAS, ApJ, A&A.", now=NOW)
    again = notices.add("action", "Kaggle key not reaching the runner", "Still empty in run 2.", now=NOW + 60)
    assert again["id"] == a["id"] and len(notices.load()) == 2          # same title: updated, not duplicated
    app = notices.for_app(now=NOW + 3 * 86400)                            # three days later
    assert [r["title"] for r in app["yellow"]] == ["Your action: Kaggle key not reaching the runner"]
    assert app["yellow"][0]["summary"] == "Still empty in run 2." and app["blue"] == []   # updates last 48 h
    assert notices.for_app(now=NOW + 3600)["blue"][0]["title"] == u["title"]
    r1 = notices.sync(led, {"kaggle-gpu": "error"}, now=NOW)
    assert r1 == {"resolved": [], "recorded": 2}
    r2 = notices.sync(led, {"kaggle-gpu": "ok"}, now=NOW + 7200)
    assert r2 == {"resolved": [a["id"]], "recorded": 0}
    assert notices.for_app(now=NOW + 7200)["yellow"] == []
    kinds = [e.kind for e in led.entries()]
    assert kinds.count("audit_finding") == 2 and kinds.count("solution") == 1
    assert notices.sync(led, {"kaggle-gpu": "ok"}) == {"resolved": [], "recorded": 0}   # idempotent
    led.close()


def test_snapshot_shows_notices_in_the_apps_colours(tmp_path):
    led = Ledger(tmp_path / "l.sqlite")
    notices.add("action", "Add the Kaggle key", "Settings > Secrets and variables > Actions.")
    notices.add("update", "Audit ready", "docs/audit/2026-12-12-systems-audit.md")
    snap = inbox.snapshot(tmp_path / "w", led, reviews=tmp_path / "r")
    a = snap["alerts"]
    assert a["yellow"][0]["title"] == "Your action: Add the Kaggle key" and a["blue"][0]["title"] == "Audit ready"
    assert a["counts"]["yellow"] == 1 and a["counts"]["blue"] == 1
    assert "1 problem" in inbox.notice_text(snap) and "1 update" in inbox.notice_text(snap)
    led.close()


def test_bad_kind_and_empty_text_are_refused():
    import pytest
    with pytest.raises(ValueError):
        notices.add("gossip", "t", "s")
    with pytest.raises(ValueError):
        notices.add("update", "t", " ")


def test_a_lost_file_update_never_records_a_notice_twice(tmp_path):
    led = Ledger(tmp_path / "l.sqlite")
    notices.add("update", "Once only", "recorded once")
    before = notices.FILE.read_text()
    notices.sync(led)
    notices.FILE.write_text(before)          # the runner's commit of the file was lost
    assert notices.sync(led)["recorded"] == 0 and len(led.entries("audit_finding")) == 1
    assert notices.all_notices()[0]["ledger_id"]
    assert "ledger_id" not in notices.load()[0]          # the runner never writes Claude's file
    led.close()
