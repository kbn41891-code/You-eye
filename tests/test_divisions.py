from hive import divisions as dv

POOL = [{"id": "gemini-x", "provider": "gemini", "capability": "text", "status": "passed"},
        {"id": "openai/gpt-oss-120b", "provider": "groq", "capability": "text", "status": "passed"},
        {"id": "broken", "provider": "groq", "capability": "text", "status": "quota"}]
ACTS = {"Qwen/Qwen2.5-Coder-7B-Instruct": {"passed": True, "tests": [{"passed": True}] * 3},
        "black-forest-labs/FLUX.2-klein-base-4B": {"kind": "image", "passed": True, "tests": [{"passed": True}] * 3},
        "Qwen/Qwen3-VL-8B-Instruct": {"kind": "vision", "passed": False, "tests": [{"passed": True}] * 2 + [{"passed": False}]},
        "Systran/faster-whisper-small": {"passed": True}, "hexgrad/Kokoro-82M": {"passed": True},
        "Tongyi-MAI/Z-Image": {"kind": "image", "passed": False}}
SEATS = {"Qwen/Qwen2.5-Coder-7B-Instruct": "seat", "black-forest-labs/FLUX.2-klein-base-4B": "seat",
         "Qwen/Qwen3-VL-8B-Instruct": "observer", "Systran/faster-whisper-small": "seat", "hexgrad/Kokoro-82M": "seat"}


REC = {"openai/gpt-oss-120b": {"used": 3, "answers": 4}}


def ms():
    return dv.members(POOL, ACTS, SEATS, REC)


def test_membership_from_evidence_only():
    names = {m.name for m in ms()}
    assert "broken" not in names and "Tongyi-MAI/Z-Image" not in names      # no seat, no membership
    ros = dv.roster(ms())
    assert [m.name for m in ros["image"]] == ["black-forest-labs/FLUX.2-klein-base-4B"]
    vision = ros["vision"]
    assert "vision" not in next(m for m in vision if m.name == "Qwen/Qwen3-VL-8B-Instruct").proven_in  # observer
    assert "Qwen/Qwen2.5-Coder-7B-Instruct" in [m.name for m in ros["code"]]
    assert [m.name for m in ros["speech_in"]] == ["Systran/faster-whisper-small"]


def test_review_chain_peers_then_checkers_then_claude():
    ch = dv.review_chain("image", "black-forest-labs/FLUX.2-klein-base-4B", ms())
    assert ch["peers"] == []                                                # no other image member yet
    assert "gemini-x" in ch["checkers"] and ch["automatic"].startswith("CLIP") and ch["final"] == "claude"
    ch = dv.review_chain("code", "Qwen/Qwen2.5-Coder-7B-Instruct", ms())
    assert "Qwen/Qwen2.5-Coder-7B-Instruct" not in ch["peers"] + ch["checkers"]  # never reviews itself
    assert ch["peers"] and ch["automatic"].startswith("full test suite")
    ch = dv.review_chain("speech_out", "hexgrad/Kokoro-82M", ms())
    assert ch["checkers"] == ["Systran/faster-whisper-small"]


def test_proof_is_per_division():
    by = {m.name: m for m in ms()}
    assert by["gemini-x"].proven_in == []                                 # reachable is not proof of skill
    assert by["openai/gpt-oss-120b"].proven_in == ["reasoning", "writing"]   # council answers that were used
    assert "code" not in by["openai/gpt-oss-120b"].proven_in               # no approved code yet
    assert by["Qwen/Qwen2.5-Coder-7B-Instruct"].proven_in == ["code"]
    assert dv.roster(ms())["reasoning"][0].name in ("openai/gpt-oss-120b", "Qwen/Qwen2.5-Coder-7B-Instruct")


def test_best_for_prefers_proven_then_probation():
    assert dv.best_for("image", ms()).name == "black-forest-labs/FLUX.2-klein-base-4B"
    assert dv.best_for("code", ms()).name == "Qwen/Qwen2.5-Coder-7B-Instruct"
    assert dv.best_for("vision", ms()).name in ("gemini-x", "Qwen/Qwen3-VL-8B-Instruct")   # nobody proven: probation


def test_track_records_from_upgrades():
    props = [{"author": "hive:gemini/g", "state": "approved", "tests_passed": True},
             {"author": "hive:gemini/g", "state": "denied", "tests_passed": False}]
    r = dv.track_records(None, props)["g"]
    assert r == {"used": 0, "answers": 0, "approved": 1, "denied": 1, "failed_tests": 1}
