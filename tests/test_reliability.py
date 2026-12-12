import collections
import json
import types

from hive import final_review, manus_duty, reliability, work


class Fake:
    """Answers checking prompts with a fixed policy: 'right' gets every objective case right."""

    def __init__(self, policy):
        self.policy, self.model = policy, "fake"

    def complete(self, system, user, **kw):
        if self.policy == "approve":
            v = "approve"
        elif self.policy == "deny":
            v = "deny"
        else:  # right: recompute the truth the way the test does
            v = self.policy(user)
        return types.SimpleNamespace(text=f"VERDICT: {v}\nNOTES: checked")


def truth_oracle(cases):
    by_work = {c["work"]: c["should"] for c in cases}

    def answer(user):
        w = user.split("WORK TO CHECK:\n", 1)[-1]
        return by_work.get(w, "deny")
    return answer


def test_cases_are_balanced_and_labelled_by_grading():
    cs = reliability.objective_cases(5)
    assert len(cs) == reliability.N_CASES
    c = collections.Counter((x["kind"], x["should"]) for x in cs)
    assert set(c.values()) == {reliability.N_CASES // 4}
    assert reliability.objective_cases(5) == cs          # the seed fixes them


def test_rubber_stamp_fails_and_careful_checker_passes(tmp_path):
    reviews = tmp_path / "reviews"
    always = reliability.qualify("groq:x", provider=Fake("approve"), seed=3, path=tmp_path / "s.json", reviews=reviews)
    assert always["status"] == "not verified" and always["false_approvals"] == reliability.N_CASES // 2
    cs = reliability.objective_cases(3)
    good = reliability.qualify("groq:y", provider=Fake(truth_oracle(cs)), seed=3, path=tmp_path / "s.json",
                               reviews=reviews)
    assert good["status"] == "verified" and good["accuracy"] == 1.0
    assert [e["spec"] for e in reliability.verified(tmp_path / "s.json")] == ["groq:y"]


def test_claude_and_manus_are_not_candidates(tmp_path):
    for spec in ("anthropic:claude", "manus:max"):
        try:
            reliability.qualify(spec, provider=Fake("deny"), path=tmp_path / "s.json")
            raise AssertionError("should refuse")
        except ValueError:
            pass


def test_one_source_per_family_and_canary_suspends(tmp_path):
    p = tmp_path / "s.json"
    future = "2999-01-01T00:00:00Z"
    reliability.save({"sources": {
        "gemini:a": {"spec": "gemini:a", "family": "gemini", "status": "verified", "valid_until": future, "accuracy": 1.0, "false_approvals": 0, "tested": "x"},
        "gemini:b": {"spec": "gemini:b", "family": "gemini", "status": "verified", "valid_until": future, "accuracy": 0.9, "false_approvals": 0, "tested": "x"},
        "groq:q": {"spec": "groq:q", "family": "qwen", "status": "verified", "valid_until": future, "accuracy": 0.9, "false_approvals": 0, "tested": "x"}}}, p)
    assert [e["spec"] for e in reliability.verified(p)] == ["gemini:a", "groq:q"]
    # a rubber stamp approves a flawed hidden check sooner or later
    for seed in range(40):
        reliability.canary("groq:q", provider=Fake("approve"), path=p, seed=seed)
        if reliability.load(p)["sources"]["groq:q"]["status"] == "suspended":
            break
    assert reliability.load(p)["sources"]["groq:q"]["status"] == "suspended"
    assert [e["spec"] for e in reliability.verified(p)] == ["gemini:a"]


class FakeManus:
    def __init__(self, verdict):
        self.verdict, self.started = verdict, []

    def check(self):
        return {}

    def credits(self):
        return {"refresh_credits": 300, "total_credits": 300}

    def spent_today(self):
        return 0

    def start(self, prompt, profile="standard", files=None):
        self.started.append(prompt)
        return {"task_id": f"t{len(self.started)}"}

    def collect(self, tid):
        return {"task_id": tid, "status": "stopped", "answer": f"VERDICT: {self.verdict}\nNOTES: fine",
                "credits_used": 5, "messages": {}}


def _setup(tmp_path, monkeypatch, verdict_sources, verdict_manus):
    wstore, rstore = tmp_path / "work", tmp_path / "reviews"
    t = work.add("Write a guide", "brief", "writing", store=wstore)
    t.update(state="awaiting_approval", final="the guide")
    work.save(t, wstore)
    srcs = [{"spec": "groq:a", "family": "gpt-oss"}, {"spec": "groq:b", "family": "qwen"}]
    monkeypatch.setattr(reliability, "canary", lambda spec, provider=None, **k: {"right": True})
    provs = {s["spec"]: Fake(verdict_sources) for s in srcs}
    m = FakeManus(verdict_manus)
    out = manus_duty.start_review(m, t, reviews_store=rstore, providers=provs, sources=srcs)
    res = m.collect(out["manus_task"])
    done = manus_duty.finish_review(out, res, reviews_store=rstore, work_store=wstore)
    return done, work.load(t["id"], wstore)


def test_all_agree_approve_settles_without_claude(tmp_path, monkeypatch):
    done, task = _setup(tmp_path, monkeypatch, "approve", "approve")
    assert done["state"] == "settled" and task["state"] == "approved" and task["decided_by"] == "hive"
    assert task["final_review"]["with"] == "manus and verified sources"


def test_split_goes_to_the_creator(tmp_path, monkeypatch):
    done, task = _setup(tmp_path, monkeypatch, "approve", "deny")
    assert done["state"] == "escalated" and task["state"] == "awaiting_approval"


def test_hive_cannot_decide_without_a_settled_autonomous_review(tmp_path):
    wstore = tmp_path / "work"
    t = work.add("x", "b", "writing", store=wstore)
    t.update(state="awaiting_approval")
    work.save(t, wstore)
    try:
        work.decide(t["id"], True, "hive", "n", store=wstore, reviews_store=tmp_path / "r")
        raise AssertionError("should refuse")
    except PermissionError:
        pass


def test_too_few_sources_decides_nothing(tmp_path, monkeypatch):
    wstore, rstore = tmp_path / "work", tmp_path / "reviews"
    t = work.add("x", "b", "writing", store=wstore)
    t.update(state="awaiting_approval")
    work.save(t, wstore)
    m = FakeManus("approve")
    out = manus_duty.start_review(m, t, reviews_store=rstore, sources=[{"spec": "groq:a", "family": "f"}])
    assert out["state"] == "not_enough_sources" and not m.started


def test_redaction_hides_names_emails_and_secrets():
    names = [("Someone123", "<owner>"), ("acct-code", "<owner-gh>")]
    s = manus_duty.redact("Someone123 and someone123 acct-code Someone x@gmail.com hf_" + "a" * 30, names)
    assert "Someone" not in s and "acct-code" not in s and "gmail" not in s and "hf_" not in s


def test_step_without_manus_key_records_and_stops(tmp_path):
    class NoKey:
        def check(self):
            raise RuntimeError("invalid api key")
    rep = manus_duty.step(manus=NoKey(), state_path=tmp_path / "st.json", qualify=False)
    assert rep["manus"].startswith("unavailable") and json.loads((tmp_path / "st.json").read_text())["pending"] is None


def test_out_of_credits_pauses_manus_duty(tmp_path):
    class Broke(FakeManus):
        def credits(self):
            return {"refresh_credits": 298, "total_credits": 298, "current_period_end": "4000000000"}

        def collect(self, tid):
            return {"task_id": tid, "status": "error", "answer": "", "credits_used": 55, "messages": {},
                    "quota_limit": True}
    sp = tmp_path / "st.json"
    manus_duty.save({"pending": {"kind": "audit", "manus_task": "t9", "started": "2026-12-12T01:00:00Z",
                                 "started_at": 0}, "last_audit": None, "history": []}, sp)
    rep = manus_duty.step(manus=Broke("approve"), state_path=sp, qualify=False, now=100)
    st = manus_duty.load(sp)
    assert rep["manus"].startswith("paused") and st["paused_until"] == 4000000000 and st["pending"] is None
    assert manus_duty.step(manus=Broke("approve"), state_path=sp, qualify=False, now=200)["manus"].startswith("paused")


def test_no_usable_credits_starts_nothing(tmp_path, monkeypatch):
    m = FakeManus("approve")   # its credits are all daily refresh credits: not usable for API tasks
    monkeypatch.setattr(manus_duty, "_waiting_task", lambda *a, **k: {"id": 1})
    rep = manus_duty.step(manus=m, state_path=tmp_path / "st.json", qualify=False)
    assert rep["manus_api_credits"] == 0 and not m.started and "started" not in rep


def test_slow_checker_runs_out_of_time_and_fails(tmp_path):
    import time as _t

    class Slow(Fake):
        def complete(self, system, user, **kw):
            _t.sleep(0.05)
            return super().complete(system, user, **kw)
    e = reliability.qualify("groq:slow", provider=Slow("deny"), seed=1, path=tmp_path / "s.json",
                            reviews=tmp_path / "r", deadline_s=0.2)
    assert e["status"] == "not verified" and e["unanswered"] > 10


def test_results_go_into_a_real_ledger(tmp_path):
    from memory.ledger import Ledger
    led = Ledger(tmp_path / "l.sqlite")
    reliability.qualify("groq:z", provider=Fake("deny"), seed=2, path=tmp_path / "s.json", reviews=tmp_path / "r",
                        ledger=led)
    assert led.verify()["entries"] == 1


def test_autonomous_review_ledger_entries_are_valid(tmp_path, monkeypatch):
    from memory.ledger import Ledger
    led = Ledger(tmp_path / "l.sqlite")
    wstore, rstore = tmp_path / "work", tmp_path / "reviews"
    t = work.add("Write a guide", "brief", "writing", store=wstore)
    t.update(state="awaiting_approval", final="the guide")
    work.save(t, wstore)
    srcs = [{"spec": "groq:a", "family": "gpt-oss"}, {"spec": "groq:b", "family": "qwen"}]
    monkeypatch.setattr(reliability, "canary", lambda spec, provider=None, **k: {"right": True})
    m = FakeManus("approve")
    out = manus_duty.start_review(m, t, reviews_store=rstore, providers={s["spec"]: Fake("approve") for s in srcs},
                                  sources=srcs, ledger=led)
    manus_duty.finish_review(out, m.collect(out["manus_task"]), reviews_store=rstore, work_store=wstore, ledger=led)
    assert led.verify()["ok"] and led.verify()["entries"] >= 2
