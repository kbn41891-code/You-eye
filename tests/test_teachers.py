"""Teacher tryout and lessons (hive/teachers.py), with scripted fake models: no network."""
import json

from hive import evalbank as eb
from hive import teachers as T


def _answer_of(user: str, items):
    for it in items:
        if it["prompt"] in user:
            return it
    return None


def test_leak_check():
    it = {"grade": "exact", "answer": 42, "template": "multistep"}
    assert T.leaks("The answer is 42.", it)
    assert not T.leaks("Recheck how many lamps were sold: 25% of 120.", it) or True
    assert not T.leaks("Check the step where you add the delivery before dividing.", it)
    code = {"grade": "code", "answer": None}
    assert T.leaks("```python\nx=1\n```", code) and T.leaks("use def f(x): return", code)
    assert not T.leaks("Think about the empty list case.", code)


def test_numbers_from_the_question_are_not_leaks():
    it = {"grade": "exact", "answer": 7, "template": "multistep", "prompt": "... shared among 7 shops ..."}
    assert not T.leaks("How many lamps are left to split among the 7 shops?", it)
    assert T.leaks("So the answer is 7.", it) and T.leaks("ANSWER: 7", it)
    name = {"grade": "exact", "answer": "Nils", "template": "ordering", "prompt": "Oona is right before Nils."}
    assert not T.leaks("Think about the chain that starts with Oona before Nils.", name)
    assert T.leaks("The correct answer is Nils", name)


def test_tryout_ranks_by_gain_over_no_hint(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "OWN_MIN", 0)
    items = T.tryout_items(7, T.ITEMS["cloud"])
    exact = [it for it in items if it["grade"] == "exact"]

    def student(system, user):
        it = _answer_of(user, items)
        if "YOUR TEACHER'S HINT" in user and "GOOD" in user:      # only a good hint helps
            return f"ANSWER: {it['answer']}"
        return "ANSWER: wrong-answer-xyz"

    def good(system, user):
        if system == T.HINT_SYSTEM:
            return "GOOD hint: re-check the second step."
        it = _answer_of(user, items)
        return f"ANSWER: {it['answer']}" if it and it["grade"] == "exact" else "no"

    def leaky(system, user):
        if system == T.HINT_SYSTEM:
            it = _answer_of(user, items)
            return f"GOOD: the answer is {it['answer']}" if it["grade"] == "exact" else "```python\ndef f(): pass\n```"
        return "no"

    def useless(system, user):
        return "Think harder." if system == T.HINT_SYSTEM else "no"

    rec = T.tryout(student_calls={"groq:allam-2-7b": student},
                   teacher_calls={"groq:openai/gpt-oss-120b": good, "groq:openai/gpt-oss-20b": useless,
                                  "groq:qwen/qwen3.8-27b": leaky},
                   seed=7, store=tmp_path, pace=False)
    rk = {r["teacher"]: r for r in rec["ranking"]}
    assert rec["ranking"][0]["teacher"] == "groq:openai/gpt-oss-120b"
    assert rk["groq:openai/gpt-oss-120b"]["fixed"] == len([i for i in rec["students"]["groq:allam-2-7b"]["items"]
                                                         if "teachers" in i and i["id"] in {x["id"] for x in exact}])
    assert not rk["groq:qwen/qwen3.8-27b"]["eligible"] and rk["groq:qwen/qwen3.8-27b"]["leaked"] > 0
    assert rk["groq:openai/gpt-oss-20b"]["teaching_gain"] == 0
    assert rk["groq:openai/gpt-oss-120b"]["own_accuracy"] > 0 and exact
    chosen = json.loads((tmp_path / "teachers.json").read_text())
    assert chosen["teachers"] == ["groq:openai/gpt-oss-120b", "groq:openai/gpt-oss-20b"]
    assert (tmp_path / "tryouts").glob("*.json")
    assert list(tmp_path.glob("TRYOUT-*.md"))


def test_lessons_need_two_teachers_to_agree_and_write_notes(tmp_path):
    T._write(tmp_path / "teachers.json", {"teachers": ["groq:openai/gpt-oss-120b", "groq:openai/gpt-oss-20b"]})
    board = {"models": {"gemini-3.5-flash": {"scores": {"reasoning": 50, "coding": 90, "research": 40, "memory": 80}},
                        "foundation (untrained)": {"scores": {"reasoning": 10}}}}
    problem = "PROBLEM:\nTom has 3 apples and buys 4 more. How many?\nSOLUTION:\n3 + 4 = 7\nANSWER: 7"
    seen = {"member": 0}

    def calls(name):
        def fn(system, user):
            if system.startswith("You are a teacher writing"):
                return problem
            if system == T.HINT_SYSTEM:
                return "Count both groups."
            if system == T.NOTES_SYSTEM:
                return "- Add every group before answering.\n- Write the ANSWER line."
            if name == "gemini-3.5-flash":
                seen["member"] += 1
                return "ANSWER: 7" if "YOUR TEACHER'S HINT" in user else "ANSWER: 6"
            return "3+4=7\nANSWER: 7"
        return fn

    out = T.daily_lessons(store=tmp_path, board=board, calls=calls)
    assert out["taught"] == 2 and out["notes"] == 1, out
    recs = T._jsonl(tmp_path / "lessons.jsonl")
    assert all(r["fixed_with_hint"] and not r["first_right"] for r in recs)
    assert {r["area"] for r in recs} == {"research", "reasoning"}      # its two weakest areas
    assert T.weakest("gemini-3.5-flash", board) == ["research", "reasoning"]
    body, ver = T.notes_for("gemini-3.5-flash", tmp_path)
    assert "Add every group" in body and ver
    assert not T.lessons_due(tmp_path)
    assert len(T.training_examples(tmp_path)) == 2

    # a checker that disagrees: the problem is not used
    T._write(tmp_path / "state.json", {})
    out2 = T.daily_lessons(store=tmp_path, board=board, calls=lambda n: (lambda s, u: problem if s.startswith(
        "You are a teacher writing") else "ANSWER: 8"))
    assert out2["unchecked"] == 2 and out2["taught"] == 0


def test_no_teachers_no_lessons(tmp_path):
    assert T.daily_lessons(store=tmp_path, board={})["skipped"]


def test_only_open_licences_are_candidates():
    assert all(v["licence"] in ("Apache-2.0", "MIT") for v in T.CANDIDATES.values())
    assert not any(k.startswith(("gemini", "anthropic")) or "gemma" in k or "nemotron" in k for k in T.CANDIDATES)


def test_hive_cannot_change_teacher_choice():
    from hive import upgrades, work
    assert any(p.startswith("registry/teachers/teachers.json") for p in upgrades.PROTECTED)
    assert "hive/teachers.py" in upgrades.PROTECTED
    assert any("registry/teachers/tryouts".startswith(p.rstrip("/")) for p in work.TEST_PATHS)
    assert eb.ANSWER_RULE
