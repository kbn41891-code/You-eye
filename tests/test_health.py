import json

from hive import health, notices

NOW = 1797100000.0   # 2026-12-12 ~19:46 UTC
ACTIONS = {"GITHUB_ACTIONS": "true", "HF_TOKEN": "x", "GEMINI_API_KEY": "x", "GROQ_API_KEY": "x",
           "OPENROUTER_API_KEY": "x"}


def test_keys_are_checked_only_inside_the_runner_and_never_by_value():
    assert health.keys({}) == {"checked": False, "why": "only checked inside the scheduled runner"}
    k = health.keys(ACTIONS)
    assert k["missing"] == ["KAGGLE_API_TOKEN", "MANUS_API_KEY"] and "x" not in json.dumps(k)


def test_findings_cover_keys_training_lab_scout_and_gpu():
    s = {"keys": health.keys(ACTIONS), "probe": {"groq-free": "error"},
         "training": {"apprentice": {"trained": 1, "score": 42.9, "foundation_score": 63.1, "examples": 7, "pairs": 6},
                      "teachers": {"tryouts": 2, "assigned": []},
                      "lab": {"pending_job": "youeye-lab-002-s1", "pending_hours": 18.5},
                      "tests": {"hours_since": 40}},
         "research": {"screened_total": 10, "screened_24h": 0, "last": "2026-12-11T10:00:00Z"},
         "resources": {"gpu_hours_left": 27.9, "gpu_refresh": "2026-12-14T00:00:00Z"}}
    f = {x["key"]: x for x in health.findings(s, {"error": "Kaggle 401"}, now=NOW)}
    assert f["health:key:KAGGLE_API_TOKEN"]["kind"] == "action" and f["health:key:MANUS_API_KEY"]["kind"] == "update"
    assert {"health:probe:groq-free", "health:lab:stranded", "health:train:apprentice-flat", "health:train:no-teachers",
            "health:tests:stale", "health:scout:idle", "health:gpu:unused"} <= set(f)
    assert "42.9" in f["health:train:apprentice-flat"]["summary"]


def test_run_posts_then_resolves_when_the_check_passes(tmp_path, monkeypatch):
    monkeypatch.setattr(health, "REG", tmp_path / "registry")
    out = tmp_path / "latest.json"
    r1 = health.run(probe={"groq-free": "error"}, env=ACTIONS, now=NOW, out=out)
    assert "Groq not answering" in r1["problems"] and "Add KAGGLE_API_TOKEN to GitHub" in r1["problems"]
    assert json.loads(out.read_text())["keys"]["missing"] == ["KAGGLE_API_TOKEN", "MANUS_API_KEY"]
    n_open = len([n for n in notices.all_notices() if notices.is_open(n)])
    health.run(probe={"groq-free": "error"}, env=ACTIONS, now=NOW, out=out)
    assert len([n for n in notices.all_notices() if notices.is_open(n)]) == n_open          # no duplicates
    r3 = health.run(probe={"groq-free": "ok"}, env={**ACTIONS, "KAGGLE_API_TOKEN": "t"}, now=NOW, out=out)
    titles = {n["title"]: n for n in notices.all_notices()}
    assert len(r3["resolved"]) == 2 and titles["Groq not answering"]["resolved"]
    assert titles["Add KAGGLE_API_TOKEN to GitHub"]["resolved"]
    assert notices.is_open(titles["MANUS_API_KEY not set (paid, your choice)"])
    health.run(probe={}, env={}, now=NOW, out=out)      # a pass that cannot see keys never clears key notices
    again = {n["title"]: n for n in notices.all_notices()}
    assert notices.is_open(again["MANUS_API_KEY not set (paid, your choice)"])
    assert notices.load() == []                          # health writes only the runner's file
