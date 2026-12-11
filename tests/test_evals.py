import datetime as dt
import json
import random

import pytest

from hive import evalbank as eb
from hive import evals as ev

GOOD = {
    "run_length": "def run_length(s):\n    out=''\n    i=0\n    while i<len(s):\n        j=i\n        while j<len(s) and s[j]==s[i]:\n            j+=1\n        out+=s[i]+str(j-i)\n        i=j\n    return out\n",
    "balanced": "def balanced(s):\n    st=[]\n    for c in s:\n        if c in '([{': st.append(c)\n        elif c in ')]}':\n            if not st or st.pop()!='([{'[')]}'.index(c)]: return False\n    return not st\n",
    "rotate": "def rotate(xs,k):\n    if not xs: return []\n    k%=len(xs)\n    return xs[-k:]+xs[:-k] if k else list(xs)\n",
    "parse_pairs": "def parse_pairs(s):\n    d={}\n    for p in s.split(';'):\n        if p.strip():\n            k,v=p.split('=')\n            d[k.strip()]=int(v)\n    return d\n",
    "long_words": "def long_words(t,n):\n    return sorted({w.lower() for w in t.split() if len(w)>n})\n",
    "sum_evens": "def sum_evens(xs):\n    return sum(x for x in xs if x%2==0)\n",
    "max_gap": "def max_gap(xs):\n    return max([xs[i+1]-xs[i] for i in range(len(xs)-1)]+[0])\n",
    "count_vowels": "def count_vowels(s):\n    return sum(c in 'aeiouAEIOU' for c in s)\n",
    "middle": "def middle(xs):\n    s=sorted(xs)\n    n=len(s)\n    return s[n//2] if n%2 else (s[n//2-1]+s[n//2])/2\n",
}


def perfect(it):
    if it["grade"] == "code":
        return f"Here:\n```python\n{GOOD[it['func']]}```"
    if it["grade"] == "panel":
        return "A clever idea."
    return f"Reasoning...\nANSWER: {it['answer']}"


def test_every_generator_is_answerable_and_graded_right():
    for g in eb.GENERATORS:
        for seed in range(40):
            it = eb.make(g, seed)
            if it["grade"] == "panel":
                continue
            ok, note = ev.grade(it, perfect(it))
            assert ok, (g, seed, note)
            assert not ev.grade(it, "ANSWER: 123456789")[0] or it["answer"] == 123456789
            assert ev.grade(it, "no final line")[0] in (None, False)


def test_buggy_code_fails_hidden_tests():
    it = next(eb.make("fix", s) for s in range(50) if eb.make("fix", s)["func"] == "sum_evens")
    bug = "def sum_evens(xs):\n    return sum(x for x in xs if x % 2 == 1)\n"
    assert ev.grade(it, f"```python\n{bug}```")[0] is False
    assert ev.grade(it, "```python\nimport time\nwhile True: pass\n```")[0] is False


def test_slots_follow_central_time_including_daylight_saving():
    winter = dt.datetime(2026, 12, 11, 12, 20, tzinfo=dt.UTC)   # 6:20 CST
    summer = dt.datetime(2026, 7, 1, 11, 20, tzinfo=dt.UTC)     # 6:20 CDT
    assert ev.slot_for(winter) == ("morning", "2026-12-11")
    assert ev.slot_for(summer) == ("morning", "2026-07-01")
    assert ev.slot_for(dt.datetime(2026, 12, 11, 4, 30, tzinfo=dt.UTC)) == ("evening", "2026-12-10")   # 22:30 CST
    assert ev.slot_for(dt.datetime(2026, 12, 11, 17, 0, tzinfo=dt.UTC))[0] is None                    # 11:00 CST


def test_change_needs_more_than_chance():
    assert ev.change({"score": 50, "k": 5, "n": 10}, {"score": 60, "k": 6, "n": 10})[0] == "no measurable change"
    assert ev.change({"score": 30, "k": 30, "n": 100}, {"score": 60, "k": 60, "n": 100})[0] == "improved"
    assert ev.change({"score": 90, "k": 90, "n": 100}, {"score": 50, "k": 50, "n": 100})[0] == "declined"


def test_rotation_keeps_tests_inside_the_free_share():
    lim = {"groq:big": {"requests_per_day": 1000}}
    every = ev.rotation(["groq:big", "gemini-x", "openrouter:a:free", "openrouter:b:free"], lim)
    assert every["groq:big"] == 1
    assert every["gemini-x"] > 1                         # unknown limit: assume low, test in turns
    assert every["openrouter:a:free"] == every["openrouter:b:free"] > every["gemini-x"]   # one shared allowance
    form, every2 = ev.schedule(["groq:big", "gemini-x", "openrouter:a:free", "openrouter:b:free"], lim, latency={})
    assert form["groq:big"] == "full" and form["openrouter:a:free"] == "short"
    assert every2["openrouter:a:free"] < every["openrouter:a:free"]


def _fake(models):
    def asker(name, prompt):
        it = ITEMS[prompt.split("\n\nYou answered:")[0]] if "You answered:" in prompt else ITEMS.get(prompt)
        if it is None:
            return {"error": "unknown prompt"}
        q = models[name]
        text = perfect(it) if q == "perfect" else ("ANSWER: 0" if random.random() < 0.8 else perfect(it))
        if q == "limit":
            return {"error": "HTTP 429 quota"}
        return {"text": text, "in": 100, "out": 120, "s": 0.1}
    return asker


ITEMS: dict = {}


@pytest.fixture
def patched(monkeypatch, tmp_path):
    monkeypatch.setattr(ev, "save_evidence", lambda rec, items, results: rec.update(evidence="test"))
    monkeypatch.setattr(ev, "software_changes", lambda since: {})
    monkeypatch.setattr(ev, "resources_snapshot", lambda: {"minutes": {}})
    monkeypatch.setattr(ev, "minutes_used", lambda store=None: {"tests": 0, "runner": 0})
    orig = ev.build_items

    def build(seed, bank):
        items = orig(seed, bank)
        ITEMS.clear()
        ITEMS.update({it["prompt"]: it for it in items})
        return items
    monkeypatch.setattr(ev, "build_items", build)
    return tmp_path


def test_full_run_writes_append_only_results_baseline_and_report(patched):
    store = patched / "evals"
    docs = store / "dashboard"
    bank = {"items": [{"id": f"fixed-{i + 1}", "gen": g, "seed": 1000 + i} for i, g in enumerate(ev.FIXED_GENS)]}
    models = {"groq:openai/gpt-oss-120b": "perfect", "groq:qwen/qwen3.8-27b": "weak", "groq:allam-2-7b": "limit"}
    lim = {n: {"requests_per_day": 1000} for n in models}
    panel = lambda g, s, u: json.dumps({"scores": {"Answer A": {"originality": 6, "usefulness": 6, "feasibility": 6}}})  # noqa: E731
    t = dt.datetime(2026, 12, 11, 12, 10, tzinfo=dt.UTC)
    rec = ev.run(slot="auto", store=store, now=t, names=list(models), asker=_fake(models), panel_call=panel, bank=bank,
                 limits=lim, deadline_s=60, latency={})
    assert rec["id"] == "2026-12-11-morning" and rec["slot"] == "morning"
    good = rec["models"]["groq:openai/gpt-oss-120b"]["scores"]
    assert good["reasoning"]["score"] == 100 and good["coding"]["score"] == 100 and good["retention"]["score"] == 100
    assert rec["models"]["groq:allam-2-7b"]["usage"]["not_reached"] > 0          # stopped at its limit, not marked wrong
    assert any("free limit" in p["type"] for p in rec["problems"])
    assert (store / "runs" / "2026-12-11-morning.json").exists()
    assert (store / "baseline" / "hive.json").exists()
    report = (store / "reports" / "2026-12-11-morning.md").read_text()
    for part in ("1. Overall hive performance", "2. Individual members", "Compared with the baseline",
                 "10. Is training producing real improvements", "11. Resources used", "12. Problems found",
                 "13. Recommended adjustments"):
        assert part in report
    assert (docs / "SCOREBOARD.md").exists() and (docs / "charts" / "hive.svg").exists()
    # the same slot again is a duplicate: skipped and recorded
    assert "skipped" in ev.run(slot="auto", store=store, now=t, names=list(models), asker=_fake(models), bank=bank,
                               limits=lim, latency={})
    base = (store / "baseline" / "hive.json").read_text()
    # a later run: the baseline never changes, missed slots are recorded, comparisons appear
    t2 = dt.datetime(2026, 12, 12, 4, 5, tzinfo=dt.UTC)   # 22:05 Central on the 11th
    models["groq:qwen/qwen3.8-27b"] = "perfect"
    rec2 = ev.run(slot="auto", store=store, now=t2, names=list(models), asker=_fake(models), panel_call=panel, bank=bank,
                  limits=lim, deadline_s=60, latency={})
    assert rec2["id"] == "2026-12-11-evening"
    assert (store / "baseline" / "hive.json").read_text() == base
    log = (store / "schedule.jsonl").read_text()
    assert '"missed"' in log and '"afternoon"' in log and "duplicate skipped" in log
    rep2 = (store / "reports" / "2026-12-11-evening.md").read_text()
    assert "Against run 2026-12-11-morning" in rep2
    assert not ev.write_once(store / "runs" / "2026-12-11-morning.json", {"fake": 1})


def test_off_slot_start_is_recorded_not_run(tmp_path):
    out = ev.run(slot="auto", store=tmp_path, now=dt.datetime(2026, 12, 11, 17, 0, tzinfo=dt.UTC), names=[])
    assert out == {"skipped": "off-slot"}
    assert "off-slot" in (tmp_path / "schedule.jsonl").read_text()


def test_panel_never_lets_a_family_grade_itself():
    seen = []

    def call(g, s, u):
        seen.append((g, u))
        return json.dumps({"scores": {"Answer A": {"originality": 9, "usefulness": 9, "feasibility": 9},
                                      "Answer B": {"originality": 9, "usefulness": 9, "feasibility": 9}}})
    task = eb.make("invent", 1)
    res = ev.panel_grade(task, {"groq:qwen/qwen3.8-27b": "idea q", "gemini-3.5-flash": "idea g"},
                         ["groq:qwen/qwen3.8-27b", "gemini-3.5-flash", "claude-x"], seed=1, call=call)
    for g, u in seen:
        assert g != "claude-x"
        assert ("idea q" in u) != ("qwen" in g)
    assert res["gemini-3.5-flash"]["graders"] == ["groq:qwen/qwen3.8-27b"]


def test_work_tasks_cannot_reach_the_tests(tmp_path):
    from hive import work
    with pytest.raises(ValueError):
        work.add("peek", "read the answers", "code", files=["hive/evalbank.py"], store=tmp_path)


def test_results_reach_the_ledger_once(tmp_path):
    from memory.ledger import Ledger
    store = tmp_path / "evals"
    ev.write_once(store / "runs" / "2026-12-11-morning.json",
                  {"id": "2026-12-11-morning", "started": "2026-12-11T12:05:00Z", "hive": {"overall": {"score": 70}},
                   "problems": [{"what": "x failed", "type": "software issue"}], "models": {}})
    led = Ledger(tmp_path / "l.sqlite")
    assert ev.sync_ledger(led, store) == 1 and ev.sync_ledger(led, store) == 0
    assert sorted(e.kind for e in led.entries()) == ["evidence", "failure"]
