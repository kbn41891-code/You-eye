"""The creator's standing rule: check every member's limits and credits, then coordinate, before starting."""
import json

import pytest

from hive import planner

STATUS = {"resting": {"openrouter:tired/model:free": "2026-12-12T00:00:00Z"},
          "manus": {"credits_left_today": 30}}
MEMBERS = ["gemini/gemini-3.8-flash", "groq:openai/gpt-oss-120b", "groq:qwen/qwen3.8-27b",
           "openrouter:tired/model:free", "openrouter:nvidia/x:free", "manus"]


def make(roles, tokens, **kw):
    kw.setdefault("perf", {})
    return planner.plan("test", MEMBERS, roles, input_tokens=tokens, status=STATUS, save=False, **kw)


def test_members_who_cannot_do_the_job_are_left_out_with_reasons(monkeypatch, tmp_path):
    monkeypatch.setattr(planner, "LIMITS", tmp_path / "none.json")
    monkeypatch.setattr(planner, "_pool_index", dict)
    p = make({"evaluator": 2}, 12000, output_tokens=12000)
    ex = p["excluded"]
    assert "8,000" in ex["groq:openai/gpt-oss-120b"] and "413" in ex["groq:openai/gpt-oss-120b"]   # today's council
    assert "assumed" in ex["groq:qwen/qwen3.8-27b"]           # unknown Groq ceilings are treated cautiously
    assert "resting" in ex["openrouter:tired/model:free"]
    assert "credits" in ex["manus"]                            # 30 left, needs about 60
    chosen = p["assignments"]["evaluator"]
    assert len(chosen) == 2 and not set(chosen) & set(ex) and p["feasible"]


def test_distinct_providers_first_and_shortfall_blocks_start(monkeypatch):
    monkeypatch.setattr(planner, "_pool_index", dict)
    p = make({"evaluator": 3}, 1000, explore=0)
    assert len({planner.provider_of(m) for m in p["assignments"]["evaluator"]}) == 3
    p = make({"evaluator": 9}, 1000)
    assert not p["feasible"] and "do not start" in p["verdict"]
    with pytest.raises(planner.PlanError):
        planner.require(p)


def test_best_measured_record_wins_when_not_exploring(monkeypatch):
    monkeypatch.setattr(planner, "_pool_index", dict)
    perf = {"code": {"groq:qwen/qwen3.8-27b": {"score": 0.9, "n": 3}, "gemini/gemini-3.8-flash": {"score": 0.4, "n": 3}}}
    p = make({"builder": 1}, 1000, category="code", perf=perf, explore=0)
    assert p["assignments"]["builder"] == ["groq:qwen/qwen3.8-27b"] and "90%" in p["why"]["groq:qwen/qwen3.8-27b"]


def test_limits_are_learned_from_refusals(tmp_path):
    f = tmp_path / "limits.json"
    msg = 'Request too large ... on tokens per minute (TPM): Limit 6000, Requested 9100, please reduce'
    assert planner.learn_from_error("groq:some/model", msg, path=f) == {"request_tokens": 6000}
    assert planner.limits(f)["groq:some/model"]["request_tokens"] == 6000
    assert planner.learn_from_error("groq:some/model", "unrelated error", path=f) is None


def test_plan_is_recorded_before_work(tmp_path, monkeypatch):
    from memory.ledger import Ledger
    monkeypatch.setattr(planner, "_pool_index", dict)
    led = Ledger(tmp_path / "l.db")
    p = planner.plan("job", MEMBERS[:3], {"w": 1}, input_tokens=100, status=STATUS, perf={}, ledger=led,
                     store=tmp_path / "plans")
    saved = json.loads((tmp_path / "plans" / "0001.json").read_text())
    assert saved["ledger_id"] == p["ledger_id"] and led.entries("decision")[0].title.startswith("Plan for job")


def test_record_scores_first_attempts_from_bade(tmp_path):
    (tmp_path / "0001.json").write_text(json.dumps({"teams": {"A": {"members": ["m1", "m2"], "versions": [
        {"tests": "5 failed, 15 passed"}, {"tests": "20 passed"}]}}}))
    r = planner.record(tmp_path)
    assert r["code"]["m1"] == {"n": 1, "score": 0.75}


def test_limits_learned_from_reply_headers(tmp_path):
    from hive import planner
    p = tmp_path / "limits.json"
    h = {"x-ratelimit-limit-tokens": "6000", "x-ratelimit-limit-requests": "7000"}
    assert planner.learn_from_headers("groq:allam-2-7b", h, path=p) == {"request_tokens": 6000, "requests_per_day": 7000}
    assert planner.learn_from_headers("groq:allam-2-7b", h, path=p) is None      # unchanged: not rewritten
    assert planner.limits(p)["groq:allam-2-7b"]["request_tokens"] == 6000
