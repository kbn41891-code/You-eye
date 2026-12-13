"""Observer retention keeps what was watched, scores it, and measures growth honestly.

Each test below pins one behaviour the creator asked for, or one bug Manus found in review (2026-12-13), so it
cannot quietly come back.
"""
from __future__ import annotations

import math
import multiprocessing as mp

import pytest

from hive import retention as R


@pytest.fixture
def store(tmp_path):
    return tmp_path / "retention"


# ---- core behaviour ----------------------------------------------------------------------------------------

def test_watch_then_settle_feeds_memory(store):
    R.watch("obs", "q1", division="coding", watched="off-by-one in a loop", input_text="loop runs once too many",
            used=True, store=store)
    R.settle("q1", 0.9, outcome="confirmed by tests", member="obs", store=store)
    block = R.memory_block("obs", store=store)
    assert "loop runs once too many" in block
    assert "off-by-one in a loop" in block          # the lesson carries the situation it came from


def test_unscored_watching_is_not_learning(store):
    R.watch("obs", "q1", input_text="a point", store=store)
    g = R.growth("obs", store=store)
    assert g["scored"] == 0 and g["value_avg"] is None
    assert R.memory_block("obs", store=store) == ""


# ---- Manus C1: re-recording must not destroy data ----------------------------------------------------------

def test_bare_rewatch_is_non_destructive(store):
    R.watch("obs", "q1", division="coding", watched="FULL DEBATE text", input_text="check the units",
            used=True, store=store)
    R.watch("obs", "q1", store=store)               # a bare touch
    ep = R.load("obs", store=store)["episodes"][0]
    assert ep["used"] is True and ep["division"] == "coding" and ep["watched"] == "FULL DEBATE text"
    R.settle("q1", 0.8, member="obs", store=store)
    assert R.ready_to_promote("obs", store=store) is True


# ---- Manus C2: concurrent writers must not lose episodes ---------------------------------------------------

def _writer(args):
    store, wid, n = args
    for i in range(n):
        R.watch("shared-obs", f"w{wid}-{i}", input_text=f"p{i}", store=store)


def test_concurrent_writers_keep_every_episode(store):
    store.mkdir(parents=True, exist_ok=True)
    with mp.get_context("fork").Pool(3) as pool:
        pool.map(_writer, [(store, w, 25) for w in range(3)])
    assert len(R.load("shared-obs", store=store)["episodes"]) == 75


# ---- Manus C3: a corrupt line must not wipe the history ----------------------------------------------------

def test_torn_line_loses_only_itself(store):
    for i in range(5):
        R.watch("obs", f"q{i}", input_text="x", store=store)
    p = R._file("obs", store)
    with open(p, "a") as f:
        f.write('{"ev": "watch", "id": "broken"')   # a torn write
    R.watch("obs", "q9", input_text="y", store=store)
    ids = {e["id"] for e in R.load("obs", store=store)["episodes"]}
    assert {"q0", "q1", "q2", "q3", "q4", "q9"} <= ids


# ---- Manus C4: invalid scores are rejected, never turned into 1.0 ------------------------------------------

@pytest.mark.parametrize("bad", [float("nan"), float("inf"), 90, 50, -3, 1.0001, True])
def test_invalid_scores_rejected(store, bad):
    R.watch("obs", "q1", input_text="x", store=store)
    with pytest.raises(ValueError):
        R.settle("q1", bad, member="obs", store=store)


# ---- Manus C5: distinct names never merge ------------------------------------------------------------------

def test_slug_collisions_do_not_merge(store):
    R.watch("a/b", "q1", input_text="from a/b", store=store)
    R.watch("a:b", "q1", input_text="from a:b", store=store)
    assert R._file("a/b", store) != R._file("a:b", store)
    assert R.load("a/b", store=store)["episodes"][0]["input"] == "from a/b"
    assert R.load("a:b", store=store)["episodes"][0]["input"] == "from a:b"


# ---- Manus H1/C6: a silent observer is never credited ------------------------------------------------------

def test_silent_observer_not_credited(store):
    R.watch("speaker", "shared", input_text="a real point", store=store)
    R.watch("mute", "shared", input_text="", store=store)
    hits = R.settle("shared", 0.9, store=store)     # shared settle, no member
    assert {h["member"] for h in hits} == {"speaker"}
    assert R.growth("mute", store=store)["scored"] == 0
    assert R.ready_to_promote("mute", store=store) is False


# ---- Manus H2: a frozen API model can never be handed training data ----------------------------------------

@pytest.mark.parametrize("api_name", ["gemini/gemini-3.8-flash", "groq:openai/gpt-oss-120b",
                                       "claude-opus-api", "manus/max", "openrouter:x/y:free"])
def test_api_models_never_trainable_even_if_claimed(store, api_name):
    R.watch(api_name, "q1", input_text="good", used=True, trainable=True, store=store)  # caller lies
    R.settle("q1", 0.9, member=api_name, store=store)
    assert R.load(api_name, store=store)["trainable"] is False
    assert R.lessons_for_training(api_name, store=store) == []


def test_unknown_local_model_uses_claim(store):
    R.watch("my-local-model", "q1", input_text="good", used=True, trainable=True, store=store)
    R.settle("q1", 0.9, member="my-local-model", store=store)
    assert len(R.lessons_for_training("my-local-model", store=store)) == 1


# ---- Manus H3: noise is not reported as growth -------------------------------------------------------------

def _scores(store, name, vals):
    for i, v in enumerate(vals):
        R.watch(name, f"q{i}", input_text=f"point {i}", store=store)
        R.settle(f"q{i}", v, member=name, store=store)


def test_alternating_noise_reads_flat(store):
    _scores(store, "noisy", [0.9, 0.1, 0.9, 0.1, 0.9, 0.1])
    assert R.growth("noisy", store=store)["trend"] == "flat"


def test_tiny_shift_reads_flat(store):
    _scores(store, "tiny", [0.50, 0.50, 0.50, 0.56, 0.56, 0.56])
    assert R.growth("tiny", store=store)["trend"] == "flat"


def test_real_improvement_reads_improving(store):
    _scores(store, "rise", [0.1, 0.1, 0.2, 0.2, 0.9, 0.9, 1.0, 1.0])
    g = R.growth("rise", store=store)
    assert g["trend"] == "improving" and g["needs_attention"] is False


def test_too_few_scores_no_trend(store):
    _scores(store, "few", [0.8, 0.8, 0.8])
    assert "not enough judged input" in R.growth("few", store=store)["trend"]


# ---- Manus H4: memory genuinely accumulates (not just the last few) ----------------------------------------

def test_memory_keeps_old_useful_lessons(store):
    R.watch("obs", "early", input_text="the very first useful insight", division="reasoning", store=store)
    R.settle("early", 1.0, member="obs", store=store)
    for i in range(40):                              # lots of later, weaker input
        R.watch("obs", f"later{i}", input_text=f"meh {i}", store=store)
        R.settle(f"later{i}", 0.2, member="obs", store=store)
    assert "the very first useful insight" in R.memory_block("obs", store=store)


# ---- Manus H6/M1: the ghost and the stuck observer both surface -------------------------------------------

def test_ghost_observer_is_flagged_and_surfaces(store):
    for i in range(30):                              # watches a lot, never judged — the six-month case
        R.watch("ghost", f"q{i}", input_text="something", store=store)
    _scores(store, "good", [0.8] * 6)
    g = R.growth("ghost", store=store)
    assert g["needs_scoring"] and g["needs_attention"]
    assert "none judged" in g["trend"]
    assert R.roster(store=store)[0]["member"] == "ghost"   # it cannot hide at the bottom


def test_stuck_observer_is_flagged(store):
    _scores(store, "stuck", [0.1] * 10)
    g = R.growth("stuck", store=store)
    assert g["stale"] and g["needs_attention"]


def test_long_silence_since_last_score_is_stale(store):
    _scores(store, "old", [0.8] * 6)
    future = __import__("time").time() + 60 * 86400  # 60 days later, nothing new judged
    assert R.growth("old", store=store, now=future)["stale"] is True


# ---- Manus C9/H7: re-scoring keeps an audit trail ----------------------------------------------------------

def test_rescore_keeps_history(store):
    R.watch("obs", "q1", input_text="x", store=store)
    R.settle("q1", 0.9, outcome="creator: key insight", member="obs", by="creator", store=store)
    R.settle("q1", 0.2, outcome="later: wrong after all", member="obs", by="council", store=store)
    ep = R.load("obs", store=store)["episodes"][0]
    assert [s["value"] for s in ep["scores"]] == [0.9, 0.2]       # both kept
    assert ep["value"] == 0.2 and ep["scored_by"] == "council"    # current = latest, with who


# ---- Manus H5: "used" verified against the final draft when given ------------------------------------------

def test_used_verified_against_draft(store):
    R.watch("obs", "q1", input_text="the unit is newtons", used=True,
            draft="Final: the force is 12 and THE UNIT IS NEWTONS.", store=store)
    R.watch("obs", "q2", input_text="use a bigger cache", used=True,
            draft="Final: nothing about caching here.", store=store)
    eps = {e["id"]: e for e in R.load("obs", store=store)["episodes"]}
    assert eps["q1"]["used_verified"] is True
    assert eps["q2"]["used_verified"] is False
    R.settle("q2", 0.9, member="obs", store=store)
    assert R.ready_to_promote("obs", store=store) is False        # claimed used, but not in the draft


# ---- Manus C7: store must be passed by keyword (no positional trap) ----------------------------------------

def test_store_is_keyword_only(store):
    with pytest.raises(TypeError):
        R.memory_block("obs", 12, store)   # a third positional arg is no longer accepted
    with pytest.raises(TypeError):
        R.growth("obs", store)
