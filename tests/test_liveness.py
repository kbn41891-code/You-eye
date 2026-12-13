"""hive.liveness: the home-screen readiness report (combined % + who is in the next debate).

These are deterministic and need no network: liveness reads the last pool verification and the
seat roster, and only touches a provider live when live=True (never in these tests).
"""
from hive import liveness


def test_report_shape():
    rep = liveness.report(live=False)
    assert set(rep) >= {"as_of", "live", "percent", "summary", "agents"}
    assert 0 <= rep["percent"] <= 100
    assert rep["live"] is False
    s = rep["summary"]
    assert set(s) >= {"total_members", "debating", "observing", "participation", "percent"}
    assert s["debating"] <= s["total_members"]


def test_every_agent_is_honest():
    """No invented numbers: pct is either a real int 0..100 or None (shown as a state chip)."""
    for a in liveness.report()["agents"]:
        assert set(a) >= {"name", "role", "provider", "state", "pct", "participating", "why", "avail"}
        assert a["pct"] is None or (isinstance(a["pct"], int) and 0 <= a["pct"] <= 100)
        assert a["participating"] in (True, False, "observer")
        assert a["state"] in ("ready", "cooling", "offline", "unknown")
        assert 0.0 <= a["avail"] <= 1.0


def test_participation_counts_match_agent_flags():
    rep = liveness.report()
    debating = sum(1 for a in rep["agents"] if a["participating"] is True)
    observing = sum(1 for a in rep["agents"] if a["participating"] == "observer")
    assert rep["summary"]["debating"] == debating
    assert rep["summary"]["observing"] == observing
    assert rep["summary"]["total_members"] == len(rep["agents"])


def test_specialists_sit_out_text_debates():
    """An image/sound/vision specialist must never be marked as debating a text question."""
    for a in liveness.report()["agents"]:
        if any(s in a["name"].lower() for s in liveness._SPECIALIST):
            assert a["participating"] is not True


def test_combined_is_average_availability():
    rep = liveness.report()
    picked = [a for a in rep["agents"] if a["role"] in ("council", "seat")] or rep["agents"]
    expected = round(100 * sum(a["avail"] for a in picked) / len(picked))
    assert rep["percent"] == expected
