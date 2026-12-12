"""The AI lab (hive/lab.py) with a fake Kaggle and fake licence lookups: no network."""
import datetime as dt
import json

from hive import lab


class FakeKaggle:
    USER = "u"

    class KaggleGuard(Exception):
        pass

    def __init__(self, answer):
        self.answer, self.pushed, self.status = answer, [], "complete"
        self.paid = False

    def slugify(self, s):
        return s.lower()

    def quota(self):
        return {"pay_to_scale": self.paid, "gpu_hours_left": 20}

    def check(self, h):
        if self.paid:
            raise self.KaggleGuard("paid")

    def _req(self, method, path, body=None, raw=False):
        if path == "/kernels/push":
            self.pushed.append(body)
            return {}
        if path.startswith("/kernels/status"):
            return {"status": self.status}
        if path.startswith("/kernels/output"):
            return {"files": [{"fileName": "result.json", "url": "R"}]}
        if path == "R":
            import ast
            spec = json.loads(ast.literal_eval(self.pushed[-1]["text"].split("S = json.loads(", 1)[1].split(")\nres =", 1)[0]))
            return json.dumps(self.answer(spec)).encode()
        raise AssertionError(path)


def OPEN(url):
    repo = url.split("/api/models/", 1)[1]
    base = {"Qwen/Qwen2.5-Math-1.5B-Instruct": "Qwen/Qwen2.5-Math-1.5B"}.get(repo)
    return {"cardData": {"license": "mit" if "deepseek" in repo else "apache-2.0", "base_model": base}}
BOARD = {"hive": {"reasoning": [82.1], "coding": [76.9], "research": [92.3], "memory": [62.5], "creativity": [53.3]}}


def _answers(spec, good_merged=True):
    items = {it["id"]: it for it in lab.session_items(int(_answers.seed))}
    out = {}
    for name in ["merged", *spec["parents"]]:
        rep = {}
        for q in spec["questions"]:
            it = items[q["id"]]
            right = (name == "merged") == good_merged
            if it["grade"] == "code" and right:
                rep[q["id"]] = "```python\n" + "def wrong(): pass\n```"
            else:
                rep[q["id"]] = f"ANSWER: {it['answer']}" if right else "ANSWER: zzz"
        out[name] = rep
    return {"replies": out, "sha256": {"merged": "abc"}, "errors": []}


def test_plan_reasons_about_weak_skills(tmp_path):
    exp = lab.plan_next(BOARD, tmp_path)
    assert exp["family"] == "qwen2.5-math-1.5b" and len(exp["parents"]) == 2   # never the retired family
    assert "memory (62.5)" in exp["reasoning"] and "creativity" not in exp["reasoning"].split("Method")[0]
    assert abs(sum(p["weight"] for p in exp["parents"]) - 1) < 0.02
    cfg = lab.merge_config(exp)
    assert "merge_method: ties" in cfg and "base_model: Qwen/Qwen2.5-Math-1.5B" in cfg


def test_parents_from_different_bases_are_refused(tmp_path):
    exp = lab.plan_next(BOARD, tmp_path)
    exp["family"], exp["parents"] = "qwen2.5-1.5b", [{"repo": "Qwen/Qwen2.5-1.5B-Instruct", "weight": .5},
                                                      {"repo": "Qwen/Qwen2.5-Math-1.5B-Instruct", "weight": .5}]
    lab.save(exp, tmp_path)
    k = FakeKaggle(lambda s: {})
    fetch = lambda url: {"cardData": {"license": "apache-2.0", "base_model": {
        "Qwen/Qwen2.5-1.5B-Instruct": "Qwen/Qwen2.5-1.5B"}.get(url.split("models/")[1], "Qwen/Qwen2.5-Math-1.5B")}}
    r = lab.push(exp, tmp_path, kaggle=k, fetch=fetch)
    assert "refused" in r and not k.pushed
    assert "different bases" in lab.experiments(tmp_path)[0]["refused"]["why"]


def test_unreadable_merge_stops_the_trial(tmp_path, monkeypatch):
    def garbage(spec):
        out = _answers(spec, good_merged=False)
        out["replies"]["merged"] = {q: "   ro  ro roex   ro  ro  ro   roex   ro ro ro ro ro ro ro ro ro ro ro ro ro"
                                    for q in out["replies"]["merged"]}
        return out
    k = FakeKaggle(garbage)
    orig = lab.session_items
    monkeypatch.setattr(lab, "session_items", lambda seed: (setattr(_answers, "seed", seed), orig(seed))[1])
    lab.step(store=tmp_path, board=BOARD, kaggle=k, fetch=OPEN)
    lab.step(store=tmp_path, board=BOARD, kaggle=k, fetch=OPEN)
    exp = json.loads((tmp_path / "experiments" / "lab-001.json").read_text())
    assert exp["status"] == "broken" and "unreadable" in exp["verdict"]["call"]
    assert exp["sessions"][0]["merged_samples"]


def test_licence_refusal(tmp_path):
    exp = lab.plan_next(BOARD, tmp_path)
    lab.save(exp, tmp_path)
    k = FakeKaggle(lambda s: {})
    r = lab.push(exp, tmp_path, kaggle=k, fetch=lambda url: {"cardData": {"license": "other"}})
    assert "refused" in r and not k.pushed
    assert lab.experiments(tmp_path)[0]["status"] == "refused"


def test_no_jobs_when_paid_time_possible(tmp_path):
    exp = lab.plan_next(BOARD, tmp_path)
    lab.save(exp, tmp_path)
    k = FakeKaggle(lambda s: {})
    k.paid = True
    assert "refused" in lab.push(exp, tmp_path, kaggle=k, fetch=OPEN) and not k.pushed


def test_trial_runs_over_days_then_judges(tmp_path, monkeypatch):
    k = FakeKaggle(lambda spec: _answers(spec, good_merged=True))
    day = [dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)]
    monkeypatch.setattr(lab, "_now", lambda: day[0])
    seeds = []
    orig = lab.session_items

    def spy(seed):
        seeds.append(seed)
        _answers.seed = seed
        return orig(seed)
    monkeypatch.setattr(lab, "session_items", spy)
    r = lab.step(store=tmp_path, board=BOARD, kaggle=k, fetch=OPEN)
    assert r["planned"] == "lab-001" and "pushed" in r["push"]
    assert "DeepSeek-R1-Distill-Qwen-1.5B" in k.pushed[0]["text"] and not k.pushed[0]["enableGpu"]
    assert "ANSWER: " not in k.pushed[0]["text"].split("questions", 1)[1].split("prompt")[0]   # no answers sent
    k.status = "running"
    assert "waiting" in lab.step(store=tmp_path, board=BOARD, kaggle=k, fetch=OPEN)["collect"]
    k.status = "complete"
    for i in range(lab.TRIAL_SESSIONS):
        r = lab.step(store=tmp_path, board=BOARD, kaggle=k, fetch=OPEN)
        assert r["collect"]["graded"], r
        day[0] += dt.timedelta(days=1)
        if i < lab.TRIAL_SESSIONS - 1:
            r2 = lab.step(store=tmp_path, board=BOARD, kaggle=k, fetch=OPEN)
            assert "push" in r2 or "collect" in r2
    exp = json.loads((tmp_path / "experiments" / "lab-001.json").read_text())
    v = exp["verdict"]
    assert v["final"] and v["better_than_best_parent"] and exp["status"] == "recommended", v["call"]
    assert "creator decides" in v["call"]
    assert (tmp_path / "docs" / "LAB.md").read_text().count("Session") >= lab.TRIAL_SESSIONS
    # the next step plans a new, different combination
    assert (tmp_path / "experiments" / "lab-002.json").exists()
    nxt = json.loads((tmp_path / "experiments" / "lab-002.json").read_text())
    assert (nxt["family"], nxt["method"]) != (exp["family"], exp["method"]) or nxt["parents"] != exp["parents"]


def test_worse_merge_is_retired(tmp_path, monkeypatch):
    k = FakeKaggle(lambda spec: _answers(spec, good_merged=False))
    day = [dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)]
    monkeypatch.setattr(lab, "_now", lambda: day[0])
    orig = lab.session_items

    def spy(seed):
        _answers.seed = seed
        return orig(seed)
    monkeypatch.setattr(lab, "session_items", spy)
    lab.step(store=tmp_path, board=BOARD, kaggle=k, fetch=OPEN)
    for _ in range(lab.TRIAL_SESSIONS):
        lab.step(store=tmp_path, board=BOARD, kaggle=k, fetch=OPEN)
        day[0] += dt.timedelta(days=1)
        lab.step(store=tmp_path, board=BOARD, kaggle=k, fetch=OPEN) if not json.loads(
            (tmp_path / "experiments" / "lab-001.json").read_text())["verdict"]["final"] else None
    exp = json.loads((tmp_path / "experiments" / "lab-001.json").read_text())
    assert exp["status"] == "finished" and "retired" in exp["verdict"]["call"]


def test_hive_cannot_seat_or_change_lab():
    from hive import upgrades
    assert "hive/lab.py" in upgrades.PROTECTED


def test_job_uses_main_parents_tokenizer_and_stops_at_family_end_tokens(tmp_path):
    exp = lab.plan_next(BOARD, tmp_path)
    main = max(exp["parents"], key=lambda p: p["weight"])["repo"]
    assert lab.chat_parent(exp) == main
    code = lab.job_code(exp, lab.session_items(7), 7)
    compile(code, "job", "exec")                                   # the %-formatted job is valid Python
    spec = json.loads(eval(code.split("S = json.loads(")[1].split(")\nres =")[0]))
    assert spec["chat_parent"] == main and "<|im_end|>" in spec["end_tokens"]
    assert "logits_processor=stop" in code and 'S.get("chat_parent")' in code


def test_void_session_is_kept_but_not_counted(tmp_path):
    exp = lab.plan_next(BOARD, tmp_path)
    exp["status"] = "on trial"
    exp["sessions"] = [{"at": "2026-12-12T19:00:00+00:00", "void": "pipeline fault", "graded": {"merged": {
        "skills": {"reasoning": [0, 6]}, "trust": {"right": 0, "asked": 8, "consistent": 0, "repeats": 4}}}}]
    assert lab.verdict(exp)["sessions"] == 0 and lab.session_due(exp)
    lab.save(exp, tmp_path)
    assert lab.measured(tmp_path)["parents"] == {}
    assert "VOID (not counted): pipeline fault" in lab.notebook(tmp_path)


def test_claude_sessions_leave_the_lab_to_the_runner_once_it_has_kaggle(monkeypatch):
    import datetime as dt
    from hive import health
    now = dt.datetime(2026, 12, 12, 20, 0, tzinfo=dt.timezone.utc)
    seen = {"updated": "2026-12-12T16:47:00+00:00", "keys": {"checked": True, "present": ["KAGGLE_API_TOKEN"]}}
    monkeypatch.setattr(health, "load", lambda: seen)
    assert lab.runner_has_kaggle(env={}, now=now)
    assert not lab.runner_has_kaggle(env={"GITHUB_ACTIONS": "true"}, now=now)       # the runner itself always runs
    assert not lab.runner_has_kaggle(env={}, now=now + dt.timedelta(hours=13))      # runner stalled: sessions take over
    seen["keys"] = {"checked": True, "present": [], "missing": ["KAGGLE_API_TOKEN"]}
    assert not lab.runner_has_kaggle(env={}, now=now)
    monkeypatch.setattr(health, "load", lambda: None)
    assert not lab.runner_has_kaggle(env={}, now=now)
