"""The scout's self-growing research agenda (hive/scout_topics.py)."""
import json
import time

from hive import scout_topics as ag
from hive.providers import ScriptedProvider

NOW = 1_800_000_000.0   # fixed clock
DAY = 86400


def _papers(days_old=3, n=5):
    d = time.strftime("%Y-%m-%d", time.gmtime(NOW - days_old * DAY))
    return [{"id": f"p{i}", "published": d, "title": f"t{i}"} for i in range(n)]


def test_migrates_first_format_and_adopts_creator_lines(tmp_path):
    p = tmp_path / "topics.json"
    p.write_text(json.dumps({"topics": ["metamaterial", "my own idea topic"], "next": 5}))
    t = ag.load(p, ["metamaterial", "high-entropy alloy"], NOW)
    assert [(e["name"], e["origin"]) for e in t["topics"]] == [("metamaterial", "seed"), ("my own idea topic", "creator")]
    t["topics"].append("ocean wave energy")        # the creator types a plain line into the new format
    ag.save(p, t)
    t = ag.load(p, ["metamaterial"], NOW)
    assert t["topics"][-1]["origin"] == "creator" and t["version"] == 2


def test_choose_prefers_unvisited_then_productive_and_stale(tmp_path):
    t = ag.load(tmp_path / "x.json", ["a b", "c d", "e f"], NOW)
    a, c, e = t["topics"]
    ag.record_visit(a, [2.0], 0, NOW - 10 * 3600)
    ag.record_visit(c, [9.0], 0, NOW - 10 * 3600)
    assert ag.choose(t, 1, NOW)[0]["name"] == "e f"          # never visited first
    ag.record_visit(e, [2.0], 0, NOW - 10 * 3600)
    assert ag.choose(t, 1, NOW)[0]["name"] == "c d"          # same staleness: higher yield comes round sooner
    ag.record_visit(c, [9.0], 0, NOW)
    assert ag.choose(t, 1, NOW)[0]["name"] in ("a b", "e f")


def test_rest_only_unproductive_grown_topics_and_revive_later(tmp_path):
    t = ag.load(tmp_path / "x.json", ["seed topic"], NOW)
    g = ag._entry("grown topic", "grown", NOW)
    t["topics"].append(g)
    for e in t["topics"]:
        for _ in range(4):
            ag.record_visit(e, [3.0, 2.0, 4.0, 1.0], 0, NOW)
    log = tmp_path / "log.jsonl"
    assert ag.rest(t, log, NOW) == ["grown topic"]
    assert t["topics"][0]["status"] == "active"              # seeds never rest on their own
    assert ag.rest(t, log, NOW + (ag.REVIVE_DAYS + 1) * DAY) == ["grown topic"]
    assert g["status"] == "active" and g["stats"]["visits"] == 0
    assert [json.loads(l)["action"] for l in log.read_text().splitlines()] == ["rested", "revived"]


def test_validate_rules(tmp_path):
    t = ag.load(tmp_path / "x.json", ["solid-state battery electrolyte"], NOW)
    ok = lambda q, n: _papers()
    assert ag.validate("sodium-ion battery cathode", t, ok, NOW) is None
    assert "search phrase" in ag.validate("batteries", t, ok, NOW)
    assert "too close" in ag.validate("solid state battery electrolytes", t, ok, NOW)
    assert "harm screen" in ag.validate("nerve agent synthesis", t, ok, NOW)
    assert "too little" in ag.validate("obscure niche phrase", t, lambda q, n: _papers(n=1), NOW)
    assert "no new paper" in ag.validate("stale field topic", t, lambda q, n: _papers(days_old=400), NOW)


def test_grow_adds_checked_topics_once_a_day_and_logs_rejections(tmp_path):
    t = ag.load(tmp_path / "x.json", ["perovskite solar cell efficiency"], NOW)
    screened = tmp_path / "screened.jsonl"
    screened.write_text(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(NOW - DAY)),
                                    "topic": "perovskite solar cell efficiency", "title": "Tandem cell 35%",
                                    "screens": [{"score": 8, "claim": "35 % tandem"}]}) + "\n")
    seen_prompts = []

    def propose(role, system, user):
        seen_prompts.append(user)
        return json.dumps({"topics": [{"name": "perovskite silicon tandem stability", "why": "follows the 8/10 paper"},
                                      {"name": "perovskite solar cell efficiencies", "why": "dup"},
                                      {"name": "direct air capture sorbent", "why": "gap: climate"},
                                      {"name": "x", "why": "bad"}]})

    model = ScriptedProvider("groq", propose)
    log = tmp_path / "log.jsonl"
    from hive.scout import _ask_json
    added = ag.grow(t, model, screened_log=screened, log=log, arxiv=lambda q, n: _papers(), ask_json=_ask_json, now=NOW)
    assert added == ["perovskite silicon tandem stability", "direct air capture sorbent"]
    assert "Tandem cell 35%" in seen_prompts[0]            # guided by what the scout found promising
    assert all(e["origin"] == "grown" and e["proposer"] == "groq:scripted:groq" for e in t["topics"][1:])
    actions = [json.loads(l)["action"] for l in log.read_text().splitlines()]
    assert actions.count("added") == 2 and actions.count("rejected") == 2
    assert ag.grow(t, model, screened_log=screened, log=log, arxiv=lambda q, n: _papers(), ask_json=_ask_json,
                   now=NOW + 3600) == []                    # once per interval
    ag.render(t, tmp_path / "doc.md")
    assert "direct air capture sorbent" in (tmp_path / "doc.md").read_text()


def test_grow_respects_the_active_cap(tmp_path, monkeypatch):
    monkeypatch.setattr(ag, "MAX_ACTIVE", 1)
    t = ag.load(tmp_path / "x.json", ["only topic here"], NOW)
    model = ScriptedProvider("groq", lambda *a: '{"topics": [{"name": "another good topic", "why": "w"}]}')
    from hive.scout import _ask_json
    assert ag.grow(t, model, screened_log=tmp_path / "s", log=tmp_path / "l", arxiv=lambda q, n: _papers(),
                   ask_json=_ask_json, now=NOW) == []


def test_seed_batch_is_added_once_and_skips_near_duplicates(tmp_path):
    t = ag.load(tmp_path / "x.json", ["antimicrobial resistance phage"], NOW)
    log = tmp_path / "l.jsonl"
    assert ag.add_seed_batch(t, 2, ["antimicrobial resistance", "mRNA vaccine"], log, NOW) == ["mRNA vaccine"]
    assert ag.add_seed_batch(t, 2, ["malaria vaccine"], log, NOW) == []
    ag.save(tmp_path / "x.json", t)
    assert ag.load(tmp_path / "x.json", [], NOW)["seed_version"] == 2


def test_a_creator_project_batch_is_permanent_creator_topics(tmp_path, monkeypatch):
    from hive import scout
    monkeypatch.setattr(scout, "TOPICS_FILE", tmp_path / "topics.json")
    monkeypatch.setattr(scout, "TOPIC_LOG", tmp_path / "log.jsonl")
    t = scout.topics()
    mine = [e for e in t["topics"] if e["name"] in scout.RESONANT_PROJECT_SEEDS]
    assert len(mine) == len(scout.RESONANT_PROJECT_SEEDS) and t["seed_version"] >= 6
    qerx = [e["name"] for e in t["topics"] if e["origin"] == "creator" and "QER-X" in e.get("why", "")]
    assert qerx, "the QER-X Stage 2 batch joins too (near-duplicates of existing topics are skipped)"
    assert all(e["origin"] == "creator" and "multi-resonant energy recovery" in e["why"] for e in mine)
