"""Observer retention keeps what was watched, scores it, and measures growth honestly.

Every test pins either a behaviour the creator asked for or a bug Manus reproduced in its two reviews (2026-12-13),
so none of them can quietly come back.
"""
from __future__ import annotations

import multiprocessing as mp
import time

import json

import pytest

from hive import retention as R


@pytest.fixture
def store(tmp_path):
    return tmp_path / "retention"


def _scores(store, name, vals, start=0):
    for i, v in enumerate(vals, start):
        R.watch(name, f"q{i}", input_text=f"distinct contribution number {i} about topic {i}", store=store)
        R.settle(f"q{i}", v, member=name, store=store)


# ---- core --------------------------------------------------------------------------------------------------------

def test_watch_then_settle_feeds_memory(store):
    R.watch("obs", "q1", division="coding", watched="seats argued about an off-by-one in the loop",
            input_text="the loop runs once too many", used=True, store=store)
    R.settle("q1", 0.9, outcome="confirmed by tests", member="obs", store=store)
    block = R.memory_block("obs", store=store)
    assert "the loop runs once too many" in block and "off-by-one" in block


def test_unscored_watching_is_not_learning(store):
    R.watch("obs", "q1", input_text="a point", store=store)
    g = R.growth("obs", store=store)
    assert g["scored"] == 0 and g["value_avg"] is None
    assert R.memory_block("obs", store=store) == ""


# ---- C1 / N2: nothing is ever erased by a later record ---------------------------------------------------------

def test_bare_rewatch_is_non_destructive(store):
    R.watch("obs", "q1", division="coding", watched="FULL DEBATE", input_text="check the units carefully here",
            used=True, store=store)
    R.watch("obs", "q1", store=store)
    ep = R.load("obs", store=store)["episodes"][0]
    assert ep["used"] is True and ep["division"] == "coding" and ep["watched"] == "FULL DEBATE"


def test_empty_input_rewatch_does_not_erase_a_lesson(store):
    R.watch("obs", "q1", input_text="the real point about units", store=store)
    R.settle("q1", 0.9, member="obs", store=store)
    R.watch("obs", "q1", input_text="", watched="", store=store)       # the council's silent-observer call
    ep = R.load("obs", store=store)["episodes"][0]
    assert ep["input"] == "the real point about units"
    assert "the real point about units" in R.memory_block("obs", store=store)
    assert R.settle("q1", 0.8, member="obs", store=store)               # still scorable


# ---- C2: the lock is what keeps concurrent writers safe (not a placebo) ----------------------------------------

def _split_writer(f, data):
    half = len(data) // 2
    f.write(data[:half]); f.flush()
    time.sleep(0.0005)
    f.write(data[half:])


def _writer(args):
    store, wid, n, lock = args
    R._write_locked = _split_writer
    if not lock:
        R.fcntl = None
    for i in range(n):
        R.watch("shared-obs", f"w{wid}-{i}", input_text=f"point {i} " + "x" * 300, store=store)


def _run_writers(store, lock):
    store.mkdir(parents=True, exist_ok=True)
    with mp.get_context("fork").Pool(4) as pool:
        pool.map(_writer, [(store, w, 30, lock) for w in range(4)])
    return len(R.load("shared-obs", store=store)["episodes"])


def test_concurrent_split_writes_keep_every_episode_with_the_lock(store):
    assert _run_writers(store, lock=True) == 120


def test_without_the_lock_split_writes_can_lose_episodes(tmp_path):
    got = _run_writers(tmp_path / "nolock", lock=False)
    if got == 120:
        pytest.skip("could not provoke an interleaving this run (the locked test above is the real guarantee)")
    assert got < 120   # proves the locked test is not a placebo


# ---- C3 / N1 / N12: corruption loses only itself; unreadable is reported, never "empty" ------------------------

def test_torn_line_loses_only_itself(store):
    for i in range(5):
        R.watch("obs", f"q{i}", input_text="x", store=store)
    with open(R._file("obs", store), "a") as f:
        f.write('{"ev": "watch", "id": "broken"')
    R.watch("obs", "q9", input_text="y", store=store)
    assert {"q0", "q1", "q2", "q3", "q4", "q9"} <= {e["id"] for e in R.load("obs", store=store)["episodes"]}


def test_invalid_utf8_byte_does_not_destroy_history(store):
    for i in range(3):
        R.watch("obs", f"q{i}", input_text="café résumé naïve", store=store)
    with open(R._file("obs", store), "ab") as f:
        f.write(b"\xc3")                                                  # a crash in the middle of "é"
    R.watch("obs", "q3", input_text="after the crash", store=store)      # must not raise
    ids = {e["id"] for e in R.load("obs", store=store)["episodes"]}
    assert {"q0", "q1", "q2", "q3"} <= ids
    assert R.roster(store=store)


def test_unreadable_record_is_reported_not_empty(store):
    R.watch("healthy", "q1", input_text="fine", store=store)
    R._file("broken", store).mkdir(parents=True)                          # a path that cannot be read as a file
    g = R.growth("broken", store=store)
    assert g["unreadable"] and g["needs_attention"]
    assert "unreadable" in g["trend"]
    assert any(r["member"] == "healthy" for r in R.roster(store=store))  # one bad record never takes down the rest


# ---- C4: only real scores ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("bad", [float("nan"), float("inf"), 90, 50, -3, 1.0001, True, False, "0.9", " 0.5 ",
                                 "1", None, [0.9]])
def test_invalid_scores_rejected(store, bad):
    R.watch("obs", "q1", input_text="x", store=store)
    with pytest.raises(ValueError):
        R.settle("q1", bad, member="obs", store=store)


# ---- C5: distinct names never merge -------------------------------------------------------------------------------

def test_slug_collisions_do_not_merge(store):
    R.watch("a/b", "q1", input_text="from a/b", store=store)
    R.watch("a:b", "q1", input_text="from a:b", store=store)
    assert R._file("a/b", store) != R._file("a:b", store)
    assert R.load("a/b", store=store)["episodes"][0]["input"] == "from a/b"
    assert R.load("a:b", store=store)["episodes"][0]["input"] == "from a:b"


# ---- C8 / N7: type-corrupt lines are skipped, never crash ---------------------------------------------------------

def test_type_corrupt_lines_are_skipped(store):
    R.watch("obs", "good", input_text="valid contribution here", store=store)
    with open(R._file("obs", store), "a") as f:
        f.write('{"ev": "watch", "id": ["x"], "member": "obs"}\n')
        f.write('{"ev": "watch", "id": "y", "member": 5, "input": 5}\n')
        f.write('{"ev": "score", "id": {"a": 1}, "value": 0.9}\n')
        f.write('{"episodes": null}\n')
    st = R.load("obs", store=store)
    assert any(e["id"] == "good" for e in st["episodes"])
    R.growth("obs", store=store); R.memory_block("obs", store=store); R.roster(store=store)
    R.settle("good", 0.8, member="obs", store=store)


def test_ids_and_members_must_be_strings(store):
    with pytest.raises(ValueError):
        R.watch("obs", 5, input_text="x", store=store)
    with pytest.raises(ValueError):
        R.watch(5, "q1", input_text="x", store=store)


# ---- H1 / C6 / N8 / N14: no silent credit, no blanket credit -------------------------------------------------------

def test_silent_observer_not_credited(store):
    R.watch("speaker", "shared", input_text="a real point", store=store)
    R.watch("mute", "shared", input_text="", store=store)
    rep = R.settle("shared", {"speaker": 0.9, "mute": 0.9}, details=True, store=store)
    status = {r["member"]: r["status"] for r in rep}
    assert status == {"speaker": "scored", "mute": "silent"}
    assert R.growth("mute", store=store)["scored"] == 0


def test_shared_settle_needs_a_score_per_observer(store):
    R.watch("a", "shared", input_text="real insight", store=store)
    with pytest.raises(ValueError):
        R.settle("shared", 0.9, store=store)


def test_empty_member_is_refused_not_everyone(store):
    R.watch("a", "q1", input_text="x", store=store)
    with pytest.raises(ValueError):
        R.settle("q1", 0.9, member="", store=store)


def test_settle_reports_not_found_and_duplicate(store):
    R.watch("a", "q1", input_text="x", store=store)
    assert R.settle("nope", 0.9, member="a", details=True, store=store)[0]["status"] == "not_found"
    R.settle("q1", 0.9, member="a", store=store)
    assert R.settle("q1", 0.9, member="a", details=True, store=store)[0]["status"] == "duplicate"
    assert len(R.load("a", store=store)["episodes"][0]["scores"]) == 1


# ---- H1 (trainability): default deny ------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["gemini/gemini-3.8-flash", "groq:openai/gpt-oss-120b", "claude-opus-api",
                                  "manus/max", "google/gemini-3-flash", "gpt-5.2", "deepseek/deepseek-chat",
                                  "x-ai/grok-4", "API:gemini/x", "my-unknown-model"])
def test_unconfirmed_models_never_get_training_data(store, name):
    R.watch(name, "q1", input_text="the cache must be invalidated on every write", used=True, trainable=True,
            draft="Final: invalidate the cache on every write.", store=store)
    R.settle("q1", 0.9, member=name, store=store)
    assert R.load(name, store=store)["trainable"] is False
    assert R.lessons_for_training(name, store=store) == []


def test_trainable_model_gets_only_confirmed_material(store, monkeypatch):
    monkeypatch.setattr(R, "_resolve_trainable", lambda m: True)
    R.watch("local", "ok", input_text="the cache must be invalidated on every write", used=True,
            draft="Final: invalidate the cache on every write.", store=store)
    R.watch("local", "claim-only", input_text="use bigger batches for speed please", used=True, store=store)
    R.settle("ok", 0.9, member="local", store=store)
    R.settle("claim-only", 0.9, member="local", store=store)
    rows = R.lessons_for_training("local", store=store)
    assert [r["input"] for r in rows] == ["the cache must be invalidated on every write"]


# ---- H3: noise is not growth -----------------------------------------------------------------------------------------

def test_alternating_noise_reads_flat(store):
    _scores(store, "noisy", [0.9, 0.1] * 6)
    assert R.growth("noisy", store=store)["trend"] == "flat"


def test_tiny_shift_reads_flat(store):
    _scores(store, "tiny", [0.50] * 6 + [0.56] * 6)
    assert R.growth("tiny", store=store)["trend"] == "flat"


def test_real_improvement_reads_improving(store):
    _scores(store, "rise", [0.1, 0.1, 0.2, 0.2, 0.3, 0.6, 0.9, 0.9, 1.0, 1.0])
    g = R.growth("rise", store=store)
    assert g["trend"] == "improving" and g["needs_attention"] is False


def test_random_scores_rarely_read_as_a_trend():
    """Manus review #3: 8% of pure-noise series read as growth. Measured here on 400 random series per length."""
    import random
    rnd = random.Random(2026)
    for n in (10, 14, 20):
        alarms = sum(R._trend([rnd.random() for _ in range(n)])[0] != "flat" for _ in range(400))
        assert alarms / 400 <= 0.035, (n, alarms)


def test_one_jump_is_not_a_trend():
    assert R._trend([0.2] * 9 + [1.0, 1.0, 1.0, 0.2, 0.2, 0.2, 0.2, 0.2, 1.0])[0] == "flat"


def test_too_few_scores_no_trend(store):
    _scores(store, "few", [0.8, 0.8, 0.8])
    assert "not enough judged input" in R.growth("few", store=store)["trend"]


# ---- N3: re-scoring old episodes cannot fake growth -----------------------------------------------------------------

def test_rescoring_old_episodes_down_is_not_improvement(store):
    _scores(store, "obs", [0.9] * 10)
    for i in range(5):                                                    # "those early points were wrong after all"
        R.settle(f"q{i}", 0.1, member="obs", by="creator", store=store)
    g = R.growth("obs", store=store)
    assert g["trend"] != "improving"
    assert g["recent_value"] <= 0.2


# ---- H4 / N11: memory accumulates and says honestly how much it shows ---------------------------------------------

def test_memory_keeps_old_useful_lessons(store):
    R.watch("obs", "early", input_text="the very first useful insight", division="reasoning", store=store)
    R.settle("early", 1.0, member="obs", store=store)
    for i in range(40):
        R.watch("obs", f"later{i}", input_text=f"meh {i}", store=store)
        R.settle(f"later{i}", 0.2, member="obs", store=store)
    assert "the very first useful insight" in R.memory_block("obs", store=store)


def test_memory_header_matches_what_it_shows(store):
    _scores(store, "obs", [0.9] * 15)
    block = R.memory_block("obs", store=store)
    assert "15 distinct" in block and f"the {R.MEMORY_TOP} strongest" in block
    assert block.count("-> you said:") == R.MEMORY_TOP


# ---- H5 / N6 / N9: the right observers surface, and the clock is UTC -------------------------------------------------

def test_ghost_observer_is_flagged_and_surfaces(store):
    for i in range(6):
        R.watch("ghost", f"q{i}", input_text=f"something {i}", store=store)    # speaks, never judged
    _scores(store, "good", [0.8] * 6)
    g = R.growth("ghost", store=store)
    assert g["needs_scoring"] and g["needs_attention"] and "none judged" in g["trend"]
    assert R.roster(store=store)[0]["member"] == "ghost"


def test_silent_by_design_observer_is_not_a_ghost(store):
    for i in range(9):
        R.watch("quiet", f"s{i}", watched="debate with no deadlock", store=store)  # correctly stayed silent
    R.watch("quiet", "spoke", input_text="a genuinely useful point here", store=store)
    R.settle("spoke", 0.9, member="quiet", store=store)
    g = R.growth("quiet", store=store)
    assert g["needs_scoring"] is False and g["needs_attention"] is False


def test_never_contributing_observer_is_flagged(store):
    for i in range(R.SILENT_FLAG_WATCHES):
        R.watch("wallflower", f"s{i}", watched="debate", store=store)
    g = R.growth("wallflower", store=store)
    assert g["never_contributed"] and g["needs_attention"]


def test_stuck_observer_is_flagged(store):
    _scores(store, "stuck", [0.1] * 10)
    g = R.growth("stuck", store=store)
    assert g["stale"] and g["needs_attention"]


def test_long_silence_since_last_score_is_stale(store):
    _scores(store, "old", [0.8] * 6)
    assert R.growth("old", store=store, now=time.time() + 60 * 86400)["stale"] is True


def test_clock_is_utc_whatever_the_host_zone():
    assert R._epoch("1970-01-02T00:00:00Z") == 86400.0


# ---- C9: judgement history is kept ------------------------------------------------------------------------------------

def test_rescore_keeps_history(store):
    R.watch("obs", "q1", input_text="x", store=store)
    R.settle("q1", 0.9, outcome="creator: key insight", member="obs", by="creator", store=store)
    R.settle("q1", 0.2, outcome="later: wrong after all", member="obs", by="council", store=store)
    ep = R.load("obs", store=store)["episodes"][0]
    assert [s["value"] for s in ep["scores"]] == [0.9, 0.2]
    assert ep["value"] == 0.2 and ep["scored_by"] == "council"


# ---- N4 / N5 / N13 / N10 / C16: promotion is earned, recent, and above a coin flip ------------------------------------

def test_one_word_input_cannot_be_confirmed_as_landed(store):
    R.watch("obs", "q1", input_text="yes", used=False, draft="Yes — the force is 12 N.", store=store)
    R.settle("q1", 0.9, member="obs", store=store)
    assert R.load("obs", store=store)["episodes"][0]["used_verified"] is None
    assert R.ready_to_promote("obs", store=store) is False


def test_paraphrase_counts_as_landed(store):
    R.watch("obs", "q1", input_text="the cache should be invalidated on every write", used=False,
            draft="Invalidate the cache on every write so stale reads cannot happen.", store=store)
    assert R.load("obs", store=store)["episodes"][0]["used_verified"] is True


def test_a_draft_that_leaves_the_idea_out_does_not_promote(store):
    """Manus review #3 (#7): credited by the synthesis but absent from the final draft is not a landing."""
    R.watch("obs", "q1", input_text="prefer an exponential backoff with jitter for retries", used=True,
            draft="Final: nothing about retries here.", store=store)
    R.settle("q1", 0.9, member="obs", store=store)
    assert R.ready_to_promote("obs", store=store) is False


def test_too_short_to_check_is_not_enough_for_a_seat_vote(store):
    """Manus review #4: "I agree with seat 2" style notes cannot be confirmed, so they cannot put an observer up."""
    R.watch("obs", "q1", input_text="use backoff", used=True, draft="Final: use backoff.", store=store)
    R.settle("q1", 0.9, member="obs", store=store)
    assert R.load("obs", store=store)["episodes"][0]["used_verified"] is None
    assert R.ready_to_promote("obs", store=store) is False


@pytest.mark.parametrize("note,draft", [
    ("we should increase the batch size", "We should not increase the batch size."),
    ("increase the batch size to 64", "Do not increase the batch size above 32."),
    ("increase the batch size to 64", "One observer suggested increasing the batch size to 64, but we reject that."),
    ("increase the batch size to 64", "Increase the batch size to 32."),
])
def test_a_turned_down_or_changed_idea_never_becomes_training_data(store, monkeypatch, note, draft):
    monkeypatch.setattr(R, "_resolve_trainable", lambda m: True)
    R.watch("local", "q1", input_text=note, used=True, draft=draft, store=store)
    R.settle("q1", 0.9, member="local", store=store)
    assert R.load("local", store=store)["episodes"][0]["used_verified"] is False
    assert R.lessons_for_training("local", store=store) == []


def test_training_needs_the_credit_and_the_landing(store, monkeypatch):
    monkeypatch.setattr(R, "_resolve_trainable", lambda m: True)
    R.watch("local", "q1", input_text="invalidate the cache on every write", used=False,
            draft="Invalidate the cache on every write so stale reads cannot happen.", store=store)
    R.settle("q1", 0.9, member="local", store=store)
    assert R.load("local", store=store)["episodes"][0]["used_verified"] is True
    assert R.lessons_for_training("local", store=store) == []   # found, but the synthesis did not credit it


def test_memory_is_cut_by_whole_lines_and_keeps_its_rule(store):
    for i in range(12):
        R.watch("long", f"q{i}", input_text=f"lesson {i} " + "x" * 190, store=store)
        R.settle(f"q{i}", 0.9, member="long", store=store)
    for i in range(12, 20):
        R.watch("long", f"q{i}", input_text=f"miss {i} " + "y" * 150, store=store)
        R.settle(f"q{i}", 0.1, member="long", store=store, outcome="w" * 120)
    old = R.MEMORY_MAX_CHARS
    try:
        R.MEMORY_MAX_CHARS = 1500
        b = R.memory_block("long", store=store)
    finally:
        R.MEMORY_MAX_CHARS = old
    assert len(b) <= 1500 and "more line(s) not shown" in b and b.endswith("not already made.")


def test_unreadable_record_is_said_in_memory_not_hidden(store):
    R._file("bad", store).parent.mkdir(parents=True, exist_ok=True)
    R._file("bad", store).mkdir()
    assert "could not be read" in R.memory_block("bad", store=store)


def test_explicit_correction_revokes_confirmation(store):
    R.watch("obs", "q1", input_text="the unit is newtons for this force", used=True,
            draft="Final: the unit is newtons for this force.", store=store)
    R.watch("obs", "q1", used=False, store=store)
    assert R.load("obs", store=store)["episodes"][0]["used_verified"] is None


def test_promotion_expires(store):
    R.watch("obs", "q1", input_text="a strong landed insight here", used=True,
            draft="Final: a strong landed insight here.", store=store)
    R.settle("q1", 0.9, member="obs", store=store)
    assert R.ready_to_promote("obs", store=store) is True
    assert R.ready_to_promote("obs", store=store, now=time.time() + 40 * 86400) is False


def test_coin_flip_score_is_not_useful_and_cannot_promote(store):
    R.watch("obs", "q1", input_text="maybe this matters somewhat", used=True, store=store)
    R.settle("q1", 0.5, member="obs", store=store)
    assert R.growth("obs", store=store)["useful"] == 0
    assert R.ready_to_promote("obs", store=store) is False


# ---- N15 / H6: no phantom episodes; the backlog is a worklist ----------------------------------------------------------

def test_score_for_unwatched_episode_is_not_a_phantom(store):
    R.watch("obs", "real", input_text="x", store=store)
    with open(R._file("obs", store), "a") as f:
        f.write('{"ev": "score", "id": "ghost-ep", "member": "obs", "value": 0.95}\n')
    st = R.load("obs", store=store)
    assert [e["id"] for e in st["episodes"]] == ["real"] and st["orphan_scores"] == 1


def test_pending_episodes_worklist(store):
    R.watch("a", "q1", input_text="needs judging", store=store)
    R.watch("a", "q2", input_text="already judged", store=store)
    R.settle("q2", 0.8, member="a", store=store)
    R.watch("b", "q1", watched="stayed silent", store=store)
    assert [(r["member"], r["episode"]) for r in R.pending_episodes(store=store)] == [("a", "q1")]


# ---- C11: watch stays O(1) as history grows ------------------------------------------------------------------------------

def test_watch_does_not_slow_down_with_history(store):
    def batch(start):
        t = time.perf_counter()
        for i in range(start, start + 200):
            R.watch("big", f"q{i}", input_text="x" * 200, store=store)
        return time.perf_counter() - t
    first = batch(0)
    batch(200); batch(400)
    last = batch(600)
    assert last < first * 4 + 0.5


# ---- C7: store by keyword only ---------------------------------------------------------------------------------------------

def test_store_is_keyword_only(store):
    with pytest.raises(TypeError):
        R.memory_block("obs", store)
    with pytest.raises(TypeError):
        R.growth("obs", store)


# ---- Manus review #3: smaller findings -------------------------------------------------------------------------------

def test_a_second_different_input_is_added_not_replacing(store):
    R.watch("obs", "q1", input_text="check the frame rate on old phones", store=store)
    R.watch("obs", "q1", input_text="also measure battery drain", store=store)
    inp = R.load("obs", store=store)["episodes"][0]["input"]
    assert "frame rate" in inp and "battery drain" in inp


def test_damaged_lines_are_counted_and_flagged(store):
    R.watch("obs", "q1", input_text="a real point here", store=store)
    with open(R._file("obs", store), "ab") as f:
        f.write(b'{"torn json\n[1, 2]\n')
    g = R.growth("obs", store=store)
    assert g["damaged_lines"] == 2 and g["needs_attention"] and "damaged" in g["trend"]
    assert R.growth("obs", store=store)["unreadable"] is None


def test_a_byte_order_mark_does_not_eat_the_first_event(store):
    p = R._file("bom", store)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes("\ufeff".encode() + json.dumps({"ev": "watch", "member": "bom", "id": "q1", "input": "hello there friend"}).encode() + b"\n")
    assert [e["id"] for e in R.load("bom", store=store)["episodes"]] == ["q1"]


def test_settle_needs_to_know_who_judged(store):
    R.watch("obs", "q1", input_text="a real point here", store=store)
    with pytest.raises(ValueError):
        R.settle("q1", 0.9, member="obs", by=None, store=store)


# ---- Manus review #4: the landing check ------------------------------------------------------------------------
from hive.retention import _landed as _landed4  # noqa: E402


@pytest.mark.parametrize("note,draft,want", [
    ("we should never cache the response", "Cache the response for speed.", False),
    ("avoid the slow path for startup", "Use the slow path for startup.", False),
    ("we reject the old engine and check the frame rate on old phones",
     "We reject the suggestion to check the frame rate on old phones.", False),
    ("do not store the key in the repo", "Store the key in the repo for simplicity.", False),
    ("increase the batch size to 64",
     "One observer suggested increasing the batch size to 64, but that is not what we chose.", False),
    ("increase the batch size to 64", "Increasing the batch size to 64 was floated, but we went another way.", False),
    ("increase the batch size to 64", "Increase the batch size to 64? We did not adopt it.", False),
    ("set the timeout to 30", "Set the timeout to 60 seconds.", False),
    ("we should never cache the response", "We never cache the response.", True),
    ("do not store the key in the repo", "Do not store the key in the repo; use secrets.", True),
    ("increase the batch size to 64", "Increase the batch size to 64 so training is faster.", True),
    ("Check the frame rate on old phones.", "Check the frame rate on old phones. We rejected the 3D engine.", True),
    ("cache the whole response body", "Cache the whole response body so stale reads cannot happen.", True),
    ("increase the batch size to 64", "Increase the batch size to 64. That keeps the GPU busy.", True),
    ("[observer moment 1] check the frame rate on old phones\n\n[observer moment 2] measure battery drain in play",
     "Check the frame rate on old phones and measure battery drain in play.", True),
])
def test_landing_follows_what_the_draft_actually_adopts(note, draft, want):
    assert _landed4(draft, note) is want


def test_trend_needs_ten_scores_and_the_thirds_rule_blocks_a_one_off_jump():
    from hive import retention as R
    steady_rise = [0.1, 0.15, 0.2, 0.3, 0.35, 0.45, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9]
    assert R._trend(steady_rise[:9])[0].startswith("not enough")      # nine scores: too few to call
    assert R._trend(steady_rise)[0] == "improving"
    # a jump that then falls back: the halves differ by far more than chance (the shuffle test passes), but the
    # last third is below the middle one, so it did not hold - the thirds rule calls it flat
    jump = [0.0] * 8 + [1.0] * 6 + [0.3] * 4
    assert sum(jump[6:12]) / 6 > sum(jump[12:]) / 6
    assert R._trend(jump)[0] == "flat"
