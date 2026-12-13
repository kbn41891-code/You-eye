"""The council-seat exam (backlog 0b): blind, machine-marked, same questions for every model, no Claude grading."""
import itertools
import json
import random
import re

import pytest

from hive import seat_exam as S
from hive.providers import ProviderError, ScriptedProvider


def test_every_candidate_gets_the_same_questions_and_a_new_seed_gives_new_ones():
    a, b, c = S.build(42), S.build(42), S.build(43)
    assert [q["prompt"] if "prompt" in q else q["case"]["work"] for q in a] == \
           [q["prompt"] if "prompt" in q else q["case"]["work"] for q in b]
    assert [q.get("prompt") for q in a] != [q.get("prompt") for q in c]
    cats = {q["cat"] for q in a}
    assert {"review: approve or reject", "review: find the wrong step", "logic", "code reading", "counting",
            "routes", "calendar", "reasoning set", "writing and fixing code"} <= cats


ORD = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth"]


@pytest.mark.parametrize("seed,gen", [(s, S.hard_order) for s in range(6)] + [(s, S.logic8) for s in range(3)])
def test_each_logic_puzzle_has_exactly_one_answer(seed, gen):
    q = gen(random.Random(seed))
    people = re.search(r"\((.*?)\)", q["prompt"]).group(1).split(", ")
    k = ORD.index(re.search(r"Who finished (\w+)\?", q["prompt"]).group(1))
    clues = re.findall(r"^- (.*)$", q["prompt"], re.M)

    def ok(order):
        p = {n: i for i, n in enumerate(order)}
        for c in clues:
            if m := re.fullmatch(r"(\w+) finished somewhere before (\w+)\.", c):
                good = p[m[1]] < p[m[2]]
            elif m := re.fullmatch(r"(\w+) finished immediately before (\w+)\.", c):
                good = p[m[1]] + 1 == p[m[2]]
            elif m := re.fullmatch(r"(\w+) and (\w+) did not finish next to each other\.", c):
                good = abs(p[m[1]] - p[m[2]]) > 1
            elif m := re.fullmatch(r"(\w+) finished somewhere between (\w+) and (\w+)\.", c):
                good = min(p[m[2]], p[m[3]]) < p[m[1]] < max(p[m[2]], p[m[3]])
            elif m := re.fullmatch(r"(\w+) and (\w+) finished next to each other\.", c):
                good = abs(p[m[1]] - p[m[2]]) == 1
            elif m := re.fullmatch(r"Exactly (\d+) runners? finished between (\w+) and (\w+)\.", c):
                good = abs(p[m[2]] - p[m[3]]) == int(m[1]) + 1
            elif m := re.fullmatch(r"(\w+) did not finish (\w+)\.", c):
                good = p[m[1]] != ORD.index(m[2])
            else:
                raise AssertionError(c)
            if not good:
                return False
        return True
    fits = [o for o in itertools.permutations(people) if ok(o)]
    assert len(fits) == 1 and fits[0][k] == q["answer"]      # checked independently of the generator


@pytest.mark.parametrize("seed", range(8))
def test_the_wrong_step_answer_is_the_first_step_whose_arithmetic_is_wrong(seed):
    q = S.wrong_step(random.Random(seed))
    first_bad = 0
    for i, line in enumerate(re.findall(r"^Step \d+ \(.*?\): (.*)$", q["prompt"], re.M), 1):
        nums = [int(x) for x in re.findall(r"\d+", line)]
        if " x " in line:
            right = nums[0] * nums[1] == nums[2]
        elif " - " in line:
            right = nums[0] - nums[1] == nums[2]
        elif " / " in line:
            right = nums[0] // nums[1] == nums[2]
        else:
            right = nums[0] + nums[1] == nums[2]
        if not right:
            first_bad = i
            break
    assert str(first_bad) == q["answer"]


def test_marking_is_strict_on_the_answer_and_fair_on_the_format():
    assert S.mark_exact("21", "blah\nANSWER: 21") is True
    assert S.mark_exact("21", "ANSWER: **21**") is True
    assert S.mark_exact("21", "ANSWER: 22") is False
    assert S.mark_exact("21", "I think 21") is None                       # no ANSWER line: counted wrong
    assert S.mark_exact("Gia", "ANSWER: gia") is True
    d = "Tuesday, 4 January 2033"
    assert S.mark_exact(d, "ANSWER: Tuesday, January 4th, 2033", "date") is True
    assert S.mark_exact(d, "ANSWER: Tuesday, 5 January 2033", "date") is False
    assert S.mark_exact(d, "ANSWER: Wednesday, 4 January 2033", "date") is False


def _oracle(qs):
    """A model that knows every answer: the exam must give it full marks."""
    by_prompt, tables = {}, {}
    for q in qs:
        if q["kind"] == "review":
            by_prompt[q["case"]["work"]] = f"VERDICT: {q['case']['should']}\nNOTES: checked"
        elif q["kind"] == "code":   # the same task can come twice with different hidden tests: one table for both
            it = q["item"]
            tables.setdefault(q["prompt"], {}).update({json.dumps(a): w for a, w in it["tests"]})
            by_prompt[q["prompt"]] = ("```python\nimport json\n_T = " + repr(tables[q["prompt"]]) + "\n"
                                      f"def {it['func']}(*a):\n    return _T[json.dumps(list(a))]\n```")
        else:
            by_prompt[q["prompt"]] = f"ANSWER: {q['answer']}"

    def reply(role, system, user):
        for key, ans in sorted(by_prompt.items(), key=lambda kv: -len(kv[0])):   # the most specific match
            if key in user:
                return ans
        return "ANSWER: ?"
    return reply


def test_a_model_that_knows_every_answer_scores_full_marks_and_takes_the_recommendation(tmp_path):
    qs = S.build(7, per=2)
    oracle = _oracle(qs)
    guess = lambda r, s, u: "VERDICT: approve\nANSWER: 1"   # noqa: E731
    out = S.run(["x:oracle", "x:guesser"], seed=7, per=2, store=tmp_path,
                make=lambda spec: ScriptedProvider(spec, oracle if "oracle" in spec else guess))
    top = out["ranking"][0]
    assert top["spec"] == "x:oracle" and top["overall"] == 1.0
    assert out["ranking"][1]["overall"] < 0.6
    assert out["recommended"] == "x:oracle"
    assert json.loads((tmp_path / "latest.json").read_text())["recommended"] == "x:oracle"


def test_an_unreachable_model_is_not_ranked_or_marked_wrong(tmp_path, monkeypatch):
    monkeypatch.setattr(S.time, "sleep", lambda s: None)

    def down(r, s, u):
        raise ProviderError("429 too many requests")
    out = S.run(["x:down"], seed=3, per=1, store=tmp_path, make=lambda spec: ScriptedProvider(spec, down))
    assert out["ranking"] == [] and "x:down" in out["not_ranked"] and out["recommended"] is None
    assert all(x["right"] is None for x in out["detail"]["x:down"]["results"])


def test_nobody_below_the_bar_takes_the_seat(tmp_path):
    out = S.run(["x:weak"], seed=5, per=1, store=tmp_path,
                make=lambda spec: ScriptedProvider(spec, lambda r, s, u: "VERDICT: deny\nANSWER: 0"))
    assert out["ranking"] and out["ranking"][0]["overall"] < S.MIN_SCORE
    assert out["recommended"] is None and "seat stays empty" in out["why"]


def test_the_council_members_are_never_candidates(tmp_path):
    pool = tmp_path / "pool.json"
    pool.write_text(json.dumps({"results": [
        {"id": "groq:openai/gpt-oss-120b", "provider": "groq", "capability": "text", "status": "passed"},
        {"id": "gemini-3.8-flash", "provider": "gemini", "capability": "text", "status": "passed"},
        {"id": "anthropic:claude-x", "provider": "anthropic", "capability": "text", "status": "passed"},
        {"id": "gemini-embedding-2", "provider": "gemini", "capability": "embedding", "status": "passed"},
        {"id": "groq:allam", "provider": "groq", "capability": "text", "status": "unavailable"}]}))
    assert S.candidates(pool) == ["groq:openai/gpt-oss-120b", "gemini:gemini-3.8-flash"]


def test_a_model_with_a_small_daily_limit_finishes_the_same_exam_later(tmp_path, monkeypatch):
    monkeypatch.setattr(S.time, "sleep", lambda s: None)
    qs = S.build(11, per=1)
    oracle = _oracle(qs)
    calls = {"n": 0}

    def limited(r, s, u):
        calls["n"] += 1
        if calls["n"] > 10:
            raise ProviderError("429 daily limit")
        return oracle(r, s, u)
    first = S.run(["x:small"], seed=11, per=1, store=tmp_path, make=lambda spec: ScriptedProvider(spec, limited))
    assert "x:small" in first["not_ranked"]
    calls["n"] = -1000                                            # the next day: the limit has reset
    second = S.run(["x:small"], seed=11, per=1, store=tmp_path, make=lambda spec: ScriptedProvider(spec, limited))
    assert second["ranking"][0]["overall"] == 1.0
    assert calls["n"] - (-1000) == len(qs) - 10                   # only the questions not yet answered were asked


def test_a_model_with_a_smaller_answer_limit_is_asked_within_it(monkeypatch):
    monkeypatch.setattr(S.time, "sleep", lambda s: None)
    seen = []

    class Small:
        def complete(self, system, user, max_tokens=0, role=""):
            seen.append(max_tokens)
            if max_tokens > 4096:
                raise ProviderError("groq: HTTP 400: `max_tokens` must be less than or equal to `4096`")
            return type("R", (), {"text": "ANSWER: 1"})()
    assert S._complete(Small(), "s", "u") == "ANSWER: 1" and seen == [8000, 4096]


@pytest.mark.parametrize("seed", range(40))
def test_the_harder_wrong_step_question_is_checked_with_exact_money_arithmetic(seed):
    from decimal import Decimal
    q = S.subtle_step(random.Random(seed))
    first = 0
    for i, line in enumerate(re.findall(r"^Step \d \(.*?\): (.*)$", q["prompt"], re.M), 1):
        a, op, b, c = re.match(r"([\d.]+) ([x+]) ([\d.]+) = ([\d.]+)", line).groups()
        v = Decimal(a) * Decimal(b) if op == "x" else Decimal(a) + Decimal(b)
        if v.quantize(Decimal("0.01")) != Decimal(c):
            first = i
            break
    assert str(first) == q["answer"]


def test_probability_answers_are_exact_fractions_never_trick_zeros():
    from fractions import Fraction
    for seed in range(30):
        q = S.probability(random.Random(seed))
        assert 0 < Fraction(q["answer"]) < 1
    assert S.mark_exact("3/8", "ANSWER: 3/8", "fraction") is True
    assert S.mark_exact("3/8", "ANSWER: 6/16", "fraction") is False          # the question asks for lowest terms
    assert S.mark_exact("3/8", "ANSWER: 0.375", "fraction") is False


def test_the_final_round_is_only_the_harder_questions():
    qs = S.build(9, per=2, level="final")
    assert len(qs) == 10 and {q["cat"] for q in qs} == set(S.FINAL)
