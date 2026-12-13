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
        assert a["participating"] in (True, False, "observer", "council")
        assert isinstance(a.get("proven"), list) and isinstance(a.get("probation"), list)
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


def test_combined_measures_only_participants():
    """The headline % is over the agents that actually answer, not a roster average (Manus audit, E).
    A benched or specialist member must not change it."""
    rep = liveness.report()
    parts = [a for a in rep["agents"] if a["participating"] is True]
    expected = round(100 * sum(a["avail"] for a in parts) / len(parts)) if parts else 0
    assert rep["percent"] == expected
    assert rep["summary"]["counted"] == len(parts)
    # non-participants are excluded from the denominator
    assert rep["summary"]["debating"] == len(parts)


def test_zero_participants_reads_zero():
    """If nothing would answer, the number is 0 (the hive would be silent) — never a misleading high."""
    ags = [{"name": "x/y", "role": "seat", "provider": "local", "state": "offline", "pct": None,
            "participating": False, "why": "offline", "avail": 0.0}]
    assert liveness.combined(ags)["percent"] == 0


def test_the_council_is_claude_and_manus_and_cloud_minds_are_seats():
    """The creator's design (docs/hive/HIVE-DESIGN.md): the council is Claude + Manus; every other member is a seat
    or an observer. The council reviews after the debate, so it never changes the debate's readiness number."""
    rep = liveness.report()
    council = {a["name"] for a in rep["agents"] if a["role"] == "council"}
    assert council == {"claude", "manus/max"}
    assert all(a["participating"] == "council" for a in rep["agents"] if a["role"] == "council")
    claude = next(a for a in rep["agents"] if a["name"] == "claude")
    assert claude["pct"] is None                       # its usage is not visible to the hive: no invented number
    assert not any(a["role"] == "council" and a["proven"] for a in rep["agents"])   # nothing claimed as proven
