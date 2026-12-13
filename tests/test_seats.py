"""Observers in the debate, their review by full members, ledger records and promotion (scripted models)."""
import pytest

from hive import seats
from hive.council import Council, split_used
from hive.providers import ScriptedProvider
from memory.ledger import Ledger


def mind(name, endorse=True, agree=True):
    def script(role, system, user):
        if "debate between independent minds" in system:
            review = "\n".join(f"O{i}: {'endorse' if endorse else 'reject'} - checked it" for i in (1, 2) if f"--- O{i} ---" in user)
            return f"I hold my view.\n{review}\nCHANGED: no\nVERDICT: {'agree' if agree else 'disagree'}"
        return f"{name} says: use 2D first."
    return (name, ScriptedProvider(name, script))


def observer(name, note):
    return (name, ScriptedProvider(name, lambda r, s, u: note))


def synth(used_line):
    return ScriptedProvider("synth", lambda r, s, u: f"We recommend 2D.\nUSED: {used_line}")


@pytest.fixture
def led(tmp_path):
    lg = Ledger(tmp_path / "l.sqlite")
    yield lg
    lg.close()


def test_split_used():
    assert split_used("Answer.\n**USED:** Mind 1, O2") == ("Answer.", ["Mind 1", "O2"])
    assert split_used("Answer.\nUSED: none") == ("Answer.", [])


def test_observer_note_reviewed_credited_and_recorded(led):
    led.grant_seat("trainee", "observer", "test")
    c = Council([mind("a"), mind("b")], synth("Mind 1, O1"), debate_rounds=2,
                observers=[observer("trainee", "Check the frame rate on old phones first.")], ledger=led)
    t = c.ask("2D or 3D?")
    info = t.observers["trainee"]
    assert info["endorsed_by"] == ["a", "b"] and info["used"] is True
    assert t.stop == "verdict reached in round 1" and len(t.rounds) == 1
    contrib = {e.actor: e for e in led.entries("contribution")}
    assert contrib["trainee"].data == {"used": True, "endorsed_by": ["a", "b"], "seat": "observer", "counted": True, "score": 2.0}
    assert "REVIEWS BY FULL MEMBERS" in contrib["trainee"].body and "checked it" in contrib["trainee"].body
    assert contrib["a"].data["used"] is True and contrib["b"].data["used"] is False
    assert led.entries("evidence")[0].title.startswith("Seat evaluation trainee: stays observer")  # 1 question is not enough


def test_rejected_unused_note_does_not_count(led):
    led.grant_seat("trainee", "observer", "test")
    c = Council([mind("a", endorse=False), mind("b", endorse=False)], synth("Mind 1"), debate_rounds=1,
                observers=[observer("trainee", "Use 3D, it is always better.")], ledger=led)
    info = c.ask("2D or 3D?").observers["trainee"]
    assert info["rejected_by"] == ["a", "b"] and not info["used"]
    assert seats.stats(led, "trainee")["counted"] == 0


def test_nothing_to_add_is_silence(led):
    c = Council([mind("a"), mind("b")], synth("Mind 1"), observers=[observer("t", "NOTHING TO ADD")], ledger=led)
    assert c.ask("x").observers == {}


def test_a_strong_record_is_noted_but_never_promotes_by_itself(led):
    """The creator (2026-12-13): an observer earns a seat by the seats' vote on its input (tests/test_pipeline.py),
    never by a count."""
    led.grant_seat("trainee", "observer", "test")
    for i in range(3):
        c = Council([mind("a"), mind("b")], synth("Mind 1, O1" if i == 2 else "Mind 2"), debate_rounds=1,
                    observers=[observer("trainee", f"Useful point {i}")], ledger=led)
        c.ask(f"question {i}")
    assert led.seats()["trainee"] == "observer"
    evals = [e for e in led.entries("evidence") if e.title.startswith("Seat evaluation trainee")]
    assert len(evals) == 3 and "strong record" in evals[0].title  # every evaluation kept, newest first
    assert not led.entries("permission", ) or all(e.data["seat"] == "observer" for e in led.entries("permission"))


def test_self_endorsement_and_single_endorser_are_not_enough(led):
    led.grant_seat("t", "observer", "x")
    q = [led.add("evidence", f"q{i}") for i in range(4)]
    for e in q:
        led.contribution("t", e.id, used=False, endorsed_by=["t", "a"], seat="observer")
    r = seats.evaluate(led, "t", record=False)
    assert r["stats"]["counted"] == 4 and r["stats"]["endorsers"] == ["a"]
    assert not r["promoted"]  # only one independent member vouched, and nothing was used


def test_existing_council_behaviour_without_seats_is_unchanged(tmp_path):
    c = Council([mind("a"), mind("b")], ScriptedProvider("s", lambda r, s, u: "Merged."))
    t = c.ask("hello")
    assert t.answer == "Merged." and t.rounds == [] and t.observers == {}


def test_every_observer_outcome_is_recorded(led):
    from hive.providers import ProviderError
    def boom(r, s, u): raise ProviderError("model crashed")
    obs = [observer("silent", "NOTHING TO ADD"), observer("empty", ""), ("broken", ScriptedProvider("broken", boom)),
           observer("helper", "Cap at 30 fps.")]
    Council([mind("a"), mind("b")], synth("Mind 1"), debate_rounds=1, observers=obs, ledger=led).ask("Q?")
    q = [e for e in led.entries("evidence") if e.title.startswith("Hive question")][0]
    out = q.data["observer_outcomes"]
    assert out["silent"] == "nothing to add" and out["empty"].startswith("empty") and out["helper"] == "note"
    assert out["broken"].startswith("error: ") and "crashed" in out["broken"]


def test_observers_are_unloaded_after_their_turn(led):
    freed = []
    class Unloading(ScriptedProvider):
        def unload(self): freed.append(self.model if hasattr(self, "model") else "x")
    obs = [("o1", Unloading("o1", lambda r, s, u: "note one")), ("o2", Unloading("o2", lambda r, s, u: "NOTHING TO ADD"))]
    Council([mind("a"), mind("b")], synth("Mind 1"), debate_rounds=1, observers=obs, ledger=led).ask("Q?")
    assert len(freed) == 2


def test_observers_take_fair_turns(led, tmp_path, monkeypatch):
    sizes = {"big": 900, "small": 100, "mid": 500}
    for n, size in sizes.items():
        (tmp_path / f"{n}.gguf").write_bytes(b"x" * size)
        led.grant_seat(n, "observer", "test")
    monkeypatch.setattr(seats, "model_path", lambda repo: tmp_path / f"{repo}.gguf")
    assert [n for n, _ in seats.pick_observers(led, 2)] == ["small", "mid"]
    led.add("evidence", "Hive question: q1", data={"observers": [], "observer_outcomes": {"small": "note", "mid": "nothing to add"}})
    assert [n for n, _ in seats.pick_observers(led, 2)] == ["big", "small"]


def test_senior_answers_once_and_is_weighted(led):
    calls, seen = [], {}
    def senior_script(role, system, user):
        calls.append(system[:30]); return "Senior view: canvas 2D."
    def synth_script(r, s, u):
        seen["u"] = u; return "We recommend canvas.\nUSED: Mind 3"
    c = Council([mind("a"), mind("b"), ("boss", ScriptedProvider("boss", senior_script))],
                ScriptedProvider("synth", synth_script), debate_rounds=3, ledger=led, senior={"boss"})
    c.ask("Q?")
    assert len(calls) == 1                                # no call spent on debate rounds
    import re
    label = re.search(r"SENIOR MEMBER: (Mind \d)", seen["u"]).group(1)  # minds are numbered in finishing order
    assert f"--- {label} first answer ---\nSenior view: canvas 2D." in seen["u"]


def test_big_observer_skipped_when_memory_is_short(tmp_path, monkeypatch):
    from hive import seats
    from hive.providers import ProviderError
    f = tmp_path / "big.gguf"
    f.write_bytes(b"x" * 1000)
    monkeypatch.setattr(seats, "free_memory_gb", lambda: 1.0)  # less than file + headroom
    m = seats.LocalModel("big/model", f)
    try:
        m.complete("s", "u")
        raise AssertionError("should have refused")
    except ProviderError as e:
        assert "not enough free memory" in str(e) and m._llm is None


def test_local_copy_of_gpu_verified_model_uses_its_settings(tmp_path, monkeypatch):
    import json

    from hive import seats
    f = tmp_path / "phi.gguf"
    f.write_bytes(b"x")
    rec = tmp_path / "recruits.json"
    rec.write_text(json.dumps({"activations": {"big/reasoner": {"passed": True, "gguf_repo": "kaggle:big/reasoner",
        "local": {"path": str(f), "n_ctx": 6144, "max_tokens": 2500, "temperature": 0.8, "top_p": 0.95, "top_k": 50}}}}))
    monkeypatch.setattr(seats, "RECRUITS", rec)
    assert seats.model_path("big/reasoner") == f
    m = seats.LocalModel("big/reasoner", f, opts=seats.local_opts("big/reasoner"))
    seen = {}

    class FakeLlama:
        def create_chat_completion(self, **kw):
            seen.update(kw)
            return {"choices": [{"message": {"content": "<think>hmm</think>Cap at 30 fps."}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 2}}
    m._llm = FakeLlama()
    r = m.complete("s", "u", max_tokens=600)
    assert r.text == "Cap at 30 fps." and m.n_ctx == 6144
    assert seen["max_tokens"] == 2500 and seen["temperature"] == 0.8 and seen["top_p"] == 0.95 and seen["top_k"] == 50


def test_reasoning_model_answer_is_text_after_think(tmp_path):
    pytest.importorskip("llama_cpp")
    from hive import seats
    f = tmp_path / "r.gguf"
    f.write_bytes(b"x")
    m = seats.LocalModel("r/model", f, opts={"reasoning": True, "max_tokens": 50})

    class FakeLlama:
        metadata = {"tokenizer.chat_template": "{% for m in messages %}<|{{m.role}}|>{{m.content}}{% endfor %}<|assistant|>",
                    "tokenizer.ggml.eos_token_id": "0"}
        def detokenize(self, ids, special=False):
            return "".join({0: "<|im_end|>", 1: "<think>", 2: "reasoning 41? no 42", 3: "</think>", 4: "Answer: 42", 5: "<|im_end|>"}[i] for i in ids).encode()
        def tokenize(self, b, add_bos=False, special=False):
            return [9] * 10
        def token_eos(self):
            return 0
        def generate(self, ids, **kw):
            yield from [1, 2, 3, 4, 0]
    m._llm = FakeLlama()
    assert m.complete("s", "u").text == "Answer: 42"

    class Unfinished(FakeLlama):
        def generate(self, ids, **kw):
            yield from [1, 2, 2, 2]
    m._llm = Unfinished()
    assert m.complete("s", "u").text == ""


def test_models_marked_not_live_are_not_picked_for_debates(tmp_path, monkeypatch):
    from hive import seats
    from memory.ledger import Ledger
    a, b = tmp_path / "a.gguf", tmp_path / "b.gguf"
    a.write_bytes(b"x"); b.write_bytes(b"y")
    monkeypatch.setattr(seats, "local_members", lambda led, seat: [
        ("fast", seats.LocalModel("fast", a)), ("slow", seats.LocalModel("slow", b, opts={"live": False}))])
    assert [n for n, _ in seats.pick_observers(Ledger(tmp_path / "l.sqlite"), k=2)] == ["fast"]


def test_slow_full_member_is_not_loaded_into_live_debates(tmp_path, monkeypatch):
    import json

    from hive import seats
    from memory.ledger import Ledger
    f = tmp_path / "slow.gguf"
    f.write_bytes(b"x")
    rec = tmp_path / "recruits.json"
    rec.write_text(json.dumps({"activations": {"slow/model": {"passed": True, "local": {"path": str(f), "live": False}}}}))
    monkeypatch.setattr(seats, "RECRUITS", rec)
    led = Ledger(tmp_path / "l.sqlite")
    led.grant_seat("slow/model", "seat", "test")
    assert [n for n, _ in seats.local_members(led, "seat")] == ["slow/model"]
    assert seats.local_members(led, "seat", live_only=True) == []


def test_seat_rule_pass_is_full_seat_fail_must_beat_observers(tmp_path, monkeypatch):
    import json

    from hive import seats
    from memory.ledger import Ledger
    rec = tmp_path / "recruits.json"
    acts = {"obs/a": {"passed": False, "tests": [{"passed": True}, {"passed": False}, {"passed": False}], "tokens_per_s": 5}}
    rec.write_text(json.dumps({"activations": acts}))
    monkeypatch.setattr(seats, "RECRUITS", rec)
    led = Ledger(tmp_path / "l.sqlite")
    led.grant_seat("obs/a", "observer", "earlier")
    good = {"passed": True, "tests": [{"passed": True}] * 3}
    assert seats.seat_after_test(led, "new/pass", good) == "seat"
    worse = {"passed": False, "tests": [{"passed": True}, {"passed": False}, {"passed": False}], "tokens_per_s": 2}
    assert seats.seat_after_test(led, "new/worse", worse) is None          # not better than obs/a (same share, slower)
    better = {"passed": False, "tests": [{"passed": True}, {"passed": True}, {"passed": False}]}
    assert seats.seat_after_test(led, "new/better", better) == "observer"  # beats every current observer
    assert led.seats() == {"obs/a": "observer", "new/pass": "seat", "new/better": "observer"}
