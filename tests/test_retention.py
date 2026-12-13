"""Observer retention actually keeps what was watched, scores it, and measures growth honestly."""
from __future__ import annotations

import pytest

from hive import retention as R


@pytest.fixture
def store(tmp_path):
    return tmp_path / "retention"


def test_watch_records_and_is_idempotent(store):
    R.watch("obs-a", "q1", division="reasoning", watched="seats missed a unit error", input_text="check the units",
            store=store)
    R.watch("obs-a", "q1", division="reasoning", watched="seats missed a unit error",
            input_text="check the units (clarified)", store=store)  # same episode id -> update, not duplicate
    d = R.load("obs-a", store)
    assert len(d["episodes"]) == 1
    assert d["episodes"][0]["input"] == "check the units (clarified)"


def test_unscored_watching_is_not_counted_as_learning(store):
    R.watch("obs-a", "q1", input_text="a point", store=store)
    g = R.growth("obs-a", store)
    assert g["episodes"] == 1 and g["scored"] == 0
    assert g["value_avg"] is None
    assert "judged" in g["trend"] or "nothing judged" in g["trend"]
    assert R.memory_block("obs-a", store=store) == ""  # nothing to teach from until something is judged


def test_settle_scores_input_and_feeds_memory(store):
    R.watch("obs-a", "q1", division="coding", watched="off-by-one", input_text="loop runs one time too many",
            used=True, store=store)
    R.settle("q1", 0.9, outcome="confirmed by tests", member="obs-a", store=store)
    d = R.load("obs-a", store)
    assert d["episodes"][0]["value"] == 0.9
    block = R.memory_block("obs-a", store=store)
    assert "loop runs one time too many" in block
    assert "useful" in block.lower()


def test_settle_shared_episode_scores_each_member(store):
    R.watch("obs-a", "shared", input_text="a", store=store)
    R.watch("obs-b", "shared", input_text="b", store=store)
    hit = R.settle("shared", 0.7, store=store)  # no member -> every member with the episode
    members = {h["member"] for h in hit}
    assert members == {"obs-a", "obs-b"}


def test_trend_needs_enough_judged_input(store):
    for i in range(3):
        R.watch("obs-a", f"q{i}", input_text="x", store=store)
        R.settle(f"q{i}", 0.8, member="obs-a", store=store)
    g = R.growth("obs-a", store)
    assert g["scored"] == 3
    assert "not enough judged input" in g["trend"]  # below MIN_TREND -> no invented trend


def test_improving_observer_reads_improving(store):
    vals = [0.1, 0.2, 0.2, 0.8, 0.9, 0.9, 1.0, 1.0]
    for i, v in enumerate(vals):
        R.watch("rise", f"q{i}", input_text=f"point {i}", store=store)
        R.settle(f"q{i}", v, member="rise", store=store)
    g = R.growth("rise", store)
    assert g["trend"] == "improving"
    assert g["stale"] is False


def test_static_weak_observer_is_flagged_stale(store):
    # The exact case the creator named: lots of watching, never grows, stays low.
    for i in range(10):
        R.watch("stuck", f"q{i}", input_text="nothing new", store=store)
        R.settle(f"q{i}", 0.1, member="stuck", store=store)
    g = R.growth("stuck", store)
    assert g["trend"] in ("flat", "declining")
    assert g["stale"] is True
    # and it sorts to the front of the roster so it cannot hide
    assert R.roster(store)[0]["member"] == "stuck"


def test_promotion_gate_needs_landed_useful_input(store):
    R.watch("obs-a", "q1", input_text="a useful detail", used=True, store=store)
    assert R.ready_to_promote("obs-a", store) is False  # not yet scored
    R.settle("q1", 0.8, member="obs-a", store=store)
    assert R.ready_to_promote("obs-a", store) is True


def test_training_material_only_for_trainable_models(store):
    R.watch("frozen", "q1", input_text="good", used=True, trainable=False, store=store)
    R.settle("q1", 0.9, member="frozen", store=store)
    assert R.lessons_for_training("frozen", store) == []  # frozen API model: memory only, never fake training data
    R.watch("local", "q1", input_text="good", used=True, trainable=True, store=store)
    R.settle("q1", 0.9, member="local", store=store)
    assert len(R.lessons_for_training("local", store)) == 1
