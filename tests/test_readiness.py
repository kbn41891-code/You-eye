import pytest

from hive import readiness as rd
from memory.ledger import Ledger

S = {"hive_share": 9, "quality": 9, "teamwork": 8, "ready": 8}


def test_not_ready_until_five_strong_ratings(tmp_path):
    led = Ledger(tmp_path / "l.sqlite")
    assert rd.report(led, [])["overall"] == "no ratings yet"
    for i in range(4):
        rd.rate(led, f"task {i}", S, "good", kind_of_work="code")
    assert rd.report(led, [])["by_kind_of_work"]["code"]["verdict"] == "not yet"
    rd.rate(led, "task 5", S, "good", kind_of_work="code")
    rep = rd.report(led, [])
    assert rep["by_kind_of_work"]["code"]["verdict"] == "READY" and rep["overall"] == "READY"
    rd.rate(led, "task 6", {**S, "ready": 3, "quality": 2}, "Claude rewrote it", kind_of_work="code")
    rep = rd.report(led, [])
    assert rep["overall"] == "not yet" and "quality" in rep["by_kind_of_work"]["code"]["holding_back"]


def test_measured_approval_rate_overrides(tmp_path):
    led = Ledger(tmp_path / "l.sqlite")
    for i in range(5):
        rd.rate(led, f"t{i}", S, "ok", kind_of_work="code")
    props = [{"author": "hive:a", "state": "denied"}, {"author": "hive:b", "state": "approved", "tests_passed": True}]
    rep = rd.report(led, props)
    assert rep["upgrade_pipeline"]["approval_rate"] == 0.5 and rep["by_kind_of_work"]["code"]["verdict"].startswith("not yet")


def test_rating_validation(tmp_path):
    led = Ledger(tmp_path / "l.sqlite")
    with pytest.raises(ValueError):
        rd.rate(led, "x", {**S, "ready": 11}, "n")
    with pytest.raises(ValueError):
        rd.rate(led, "x", {"ready": 5}, "n")
    with pytest.raises(ValueError):
        rd.rate(led, "x", S, " ")
