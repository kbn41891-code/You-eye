import re
"""The two compute coordinators (hive/dispatch.py) with scripted fake models: no network."""
import json

from hive import dispatch as D


def _facts(can=("a", "b", "c", "d"), cannot=("x",), per_day=None):
    rows = [{"name": n, "provider": "groq" if n in "ab" else "gemini", "can": True,
             "free_requests_per_day": (per_day or {}).get(n, 100)} for n in can]
    rows += [{"name": n, "provider": "groq", "can": False, "why_not": "resting after a rate limit"} for n in cannot]
    return {"task": {"title": "t"}, "time_left_minutes": 15, "members": rows}


PARTS = {"split": "parts", "estimate_minutes": 4, "estimate_requests": 4,
         "assign": [{"role": "part", "part": "front", "member": "a", "backup": "c"},
                    {"role": "part", "part": "middle", "member": "b", "backup": "d"},
                    {"role": "part", "part": "back", "member": "x", "backup": "c"}],
         "combine": {"member": "d", "backup": "c", "how": "join and list gaps"}, "why": "big task"}


def test_small_tasks_skip_the_coordinators(tmp_path):
    called = []
    rec = D.coordinate({"title": "t"}, ["a", "b"], input_tokens=100, f=_facts(), calls=[("A", lambda *a: called.append(1))] * 2,
                       store=tmp_path)
    assert not called and rec["plan"]["split"] == "none" and "small task" in rec["how"]


def test_check_then_revise_then_agree_and_code_corrects(tmp_path):
    talk = []

    def a(system, user):
        talk.append("A:" + system[:30])
        if system == D.REVISE_SYSTEM:
            assert "no backup on a different provider" in user      # the check reached the drafter
            return json.dumps(PARTS | {"answers": ["backups: added"]})
        return "Here is my plan:\n" + json.dumps(PARTS)

    checks = iter([{"verdict": "changes", "missing": ["no backup on a different provider for b"]},
                   {"verdict": "approve", "missing": []}])

    def b(system, user):
        talk.append("B")
        return json.dumps(next(checks))

    rec = D.coordinate({"id": 3, "title": "Write a guide"}, ["a", "b", "c", "d", "x"], input_tokens=9000, f=_facts(),
                       calls=[("A", a), ("B", b)], store=tmp_path)
    assert rec["agreed"] and [t["step"] for t in rec["talk"]] == ["draft", "check 1", "revision 1", "check 2"]
    p = rec["plan"]
    assert p["split"] == "parts" and [x["member"] for x in p["assign"]] == ["a", "b", "c"]   # x was resting: backup c
    assert any("x cannot do this job" in n for n in rec["code_corrections"])
    assert (tmp_path / rec["file"]).exists()


def test_no_agreement_means_safe_default(tmp_path):
    rec = D.coordinate({"title": "t"}, ["a", "b"], input_tokens=9000, f=_facts(),
                       calls=[("A", lambda s, u: json.dumps(PARTS)),
                              ("B", lambda s, u: json.dumps({"verdict": "changes", "missing": ["too costly"]}))],
                       store=tmp_path)
    assert not rec["agreed"] and rec["plan"]["split"] == "none" and "did not agree" in rec["how"]
    assert rec["their_last_plan"]["split"] == "parts"


def test_enforce_limits():
    plan, notes = D.enforce(json.loads(json.dumps(PARTS)), _facts(per_day={"c": 0}), ["a", "b", "c", "d"])
    assert plan["split"] == "none" and any("free a day" in n for n in notes)       # c would take over x's part but has none free
    plan, notes = D.enforce({"split": "pay-for-speed"}, _facts(), ["a"])
    assert plan["split"] == "none"
    two_dead = {"split": "parts", "assign": [{"member": "x", "backup": "y"}, {"member": "a", "backup": None}],
                "combine": {"member": "b"}}
    plan, notes = D.enforce(two_dead, _facts(), ["a", "b"])
    assert plan["split"] == "none"


def test_outcome_builds_estimate_record(tmp_path):
    rec = {"agreed": True, "coordinators": ["A", "B"], "plan": {"estimate_minutes": 4}, "file": "p.json"}
    D.outcome(rec, minutes=6, requests=5, ok=True, store=tmp_path)
    acc = json.loads((tmp_path / "accuracy.json").read_text())
    assert acc["A"]["mean_time_error"] == 0.5 and acc["B"]["finished_ok"] == 1


def test_work_queue_runs_a_split(tmp_path, monkeypatch):
    from hive import divisions as dv
    from hive import work
    ms = [dv.Member(name=n, where=f"cloud:groq:{n}", divisions=["writing"], proven=True, proven_in=["writing"])
          for n in ("a", "b", "c", "d")]
    plan = {"split": "independent-compare", "assign": [{"member": "a", "backup": "c", "part": ""},
                                                       {"member": "b", "backup": "c", "part": ""}],
            "combine": {"member": "d", "how": "compare"}}
    monkeypatch.setattr(D, "coordinate", lambda *a, **k: {"plan": plan, "how": "agreed", "file": None})
    monkeypatch.setattr(D, "outcome", lambda *a, **k: None)
    said = []

    def fake_ask(m, system, user, **k):
        said.append((m.name, user[-60:]))
        if "independent versions" in user:
            return "BEST VERSION\nDISAGREEMENTS: none", None
        if system.startswith("You are a reviewer"):
            return "VERDICT: approve\nNOTES: fine", None
        return f"version by {m.name}", None
    monkeypatch.setattr(work, "ask", fake_ask)
    monkeypatch.setattr(work, "fits", lambda ms, *a: ms)
    task = {"id": 1, "title": "Guide", "brief": "write it", "division": "writing", "attempts": [], "reviews": [],
            "history": [], "files": []}
    out = work.do_text_task(task, ms, cooldown=tmp_path / "cd.json", coordinate=True)
    assert out["state"] == "awaiting_approval" and out["author"] == "d"
    assert [t["member"] for t in out["team"]] == ["a", "b", "d"]
    assert out["coordination"]["result"] == "done as planned"


def test_daily_review_writes_once(tmp_path, monkeypatch):
    monkeypatch.setattr(D, "snapshot", lambda store: {"resting": {}})
    calls = [("A", lambda s, u: "- move drafts off gemini at night"), ("B", lambda s, u: "- MISSED: Kaggle hours")]
    assert "written" in D.daily_review(store=tmp_path, calls=calls)
    assert D.daily_review(store=tmp_path, calls=calls)["review"] == "already done today"
    text = next((tmp_path / "daily").glob("*.md")).read_text()
    assert "MISSED: Kaggle hours" in text


def test_hive_cannot_loosen_coordinator_limits():
    from hive import upgrades
    assert "hive/dispatch.py" in upgrades.PROTECTED
    assert len(set(D.COORDINATORS)) == 2 and D.STAND_IN not in D.COORDINATORS


def test_preflight_catches_the_overrun_tryout(tmp_path):
    calls = lambda k, m: k * (1 + m["wrong_rate"] * 9) + 32  # noqa: E731
    p = D.preflight("teacher-tryout", n=40, calls_for=calls, time_limit_s=45 * 60, min_n=28, path=tmp_path / "j.jsonl")
    assert not p["fits"] and p["max_n"] == 0 and p["decision"].startswith("refuse")
    ok = D.preflight("teacher-tryout", n=28, calls_for=calls, time_limit_s=90 * 60, min_n=28, path=tmp_path / "j.jsonl")
    assert ok["fits"]


def test_measurements_replace_the_guess(tmp_path):
    j = tmp_path / "j.jsonl"
    assert D.measured("other", j)["s_per_call"] == D.UNMEASURED_S_PER_CALL
    D.record_job("other", calls=10, seconds=50, planned=5, done=5, path=j)
    assert D.measured("other", j)["s_per_call"] == 5.0


def test_coordinator_test_grades_by_computed_answers(tmp_path):
    import random

    def perfect(system, q):
        n, per, s, lim = (float(x) for x in re.findall(r"(\d+(?:\.\d+)?)", q)[:4])
        req = re.search(r"requests left today: (\d+)", q)
        mx = min(int(n), int(lim * 60 * D.MARGIN // (per * s)), int(int(req.group(1)) * D.MARGIN // per) if req else int(n))
        return f"FITS: {'yes' if mx >= n else 'no'}\nMAX: {max(0, mx)}"
    good = D.coordinator_test("x", fn=perfect, seed=4, store=tmp_path)
    bad = D.coordinator_test("y", fn=lambda s, q: "FITS: yes\nMAX: 999", seed=4, store=tmp_path)
    assert good["passed"] and good["accuracy"] == 1.0
    assert not bad["passed"] and bad["overcommitted"] > 0
    rec = D.choose([good, bad, {**good, "spec": "z"}], path=tmp_path / "c.json")
    assert D.current(tmp_path / "c.json") == rec["coordinators"] and "y" not in rec["coordinators"]
    random.seed(0)
