"""HIVE Experimental Intelligence lab (lab/) and discovery alerts (hive/discovery.py), against known results."""
import json
import math

import pytest

from lab import engine, units
from lab.models import MODELS
from lab.solvers import agm, golden_max, integrate
from lab.uncertainty import propagate


def test_units_convert_and_refuse_mixed_dimensions():
    assert units.to_si(25, 0.1, "degC", "K") == pytest.approx((298.15, 0.1))
    assert units.to_si(212, 1.8, "degF", "K") == pytest.approx((373.15, 1.0))
    assert units.to_si(3.35, 0.05, "cm", "m") == pytest.approx((0.0335, 0.0005))
    with pytest.raises(units.UnitError):
        units.to_si(1, 0, "s", "m")


def test_exact_pendulum_matches_elliptic_integral_values():
    # T/T0 = 2K(sin(theta/2))/pi; at 90 deg K(1/sqrt2) = 1.854075 -> 1.180341 (Abramowitz & Stegun 17.3)
    x = {"length": 1.0, "g": 9.80665, "amplitude": math.pi / 2}
    t0 = 2 * math.pi * math.sqrt(1 / 9.80665)
    assert MODELS["pendulum_exact"].compute(x)["period"] / t0 == pytest.approx(1.180341, rel=1e-6)
    th = math.radians(20)   # independent check: the series 1 + th^2/16 + 11 th^4/3072 + 173 th^6/737280
    series = 1 + th ** 2 / 16 + 11 * th ** 4 / 3072 + 173 * th ** 6 / 737280
    assert 1 / agm(1, math.cos(th / 2)) == pytest.approx(series, rel=1e-6)


def test_small_angle_flagged_only_outside_its_range():
    r = engine.run("pendulum_period", {"length": 1.0, "g": {"constant": "g_n"},
                                       "amplitude": {"value": 5, "unc": 0, "unit": "deg"}}, mc=False)
    small = next(m for m in r.models if m.model == "pendulum_small_angle")
    assert small.valid
    r = engine.run("pendulum_period", {"length": 1.0, "g": {"constant": "g_n"},
                                       "amplitude": {"value": 60, "unc": 0, "unit": "deg"}}, mc=False)
    small = next(m for m in r.models if m.model == "pendulum_small_angle")
    assert not small.valid and r.best == "pendulum_exact"
    assert r.spread["period"]["exceeds_uncertainty"]


def test_rk4_with_step_halving_reproduces_vacuum_projectile():
    g, v, a = 9.80665, 20.0, math.radians(30)
    import numpy as np
    f = lambda t, s: np.array([s[2], s[3], 0.0, -g])
    res = integrate(f, [0, 0, v * math.cos(a), v * math.sin(a)], 10, 0.05,
                    lambda sol: {"range": float(sol.y_event[0])}, event=lambda t, s: s[1], rtol=1e-9)
    assert res.converged
    assert res.solution.y_event[0] == pytest.approx(v * v * math.sin(2 * a) / g, rel=1e-9)


def test_drag_model_conserves_energy_and_lowers_optimum_angle():
    raw = {"speed": 30.0, "angle": {"value": 45, "unc": 0, "unit": "deg"}, "height": 0.0, "g": 9.80665,
           "mass": {"value": 57.7, "unit": "g"}, "radius": {"value": 3.35, "unit": "cm"},
           "fluid_density": {"material": "air", "property": "density"},
           "fluid_viscosity": {"material": "air", "property": "viscosity"}, "drag_coefficient": 0.55}
    r = engine.run("projectile", raw, mc=False)
    drag = next(m for m in r.models if m.model == "projectile_quadratic_drag")
    assert all(c["ok"] for c in drag.checks)
    vac = next(m for m in r.models if m.model == "projectile_vacuum")
    assert drag.outputs["range"]["value"] < vac.outputs["range"]["value"]
    assert engine.optimize("projectile_vacuum", raw, "angle", "range", 10, 80, "deg")["optimum"] == pytest.approx(45, abs=1e-3)
    assert engine.optimize("projectile_quadratic_drag", raw, "angle", "range", 10, 80, "deg")["optimum"] < 43


def test_linear_and_monte_carlo_agree_for_a_linear_model():
    p = propagate(lambda x: {"y": 3 * x["a"] - 2 * x["b"]}, {"a": 1.0, "b": 2.0}, {"a": 0.1, "b": 0.2}, set())
    expected = math.hypot(0.3, 0.4)
    assert p["y"].std_linear == pytest.approx(expected, rel=1e-6)
    assert p["y"].std_mc == pytest.approx(expected, rel=0.05)
    assert not p["y"].nonlinear
    assert p["y"].shares["b"] == pytest.approx(0.64, rel=1e-6)


def test_stokes_and_schiller_naumann_agree_in_creeping_flow():
    r = engine.run("settling", {"radius": {"value": 1, "unc": 0, "unit": "mm"},
                                "sphere_density": {"material": "steel", "property": "density"},
                                "fluid_density": {"material": "glycerol", "property": "density"},
                                "fluid_viscosity": {"material": "glycerol", "property": "viscosity"},
                                "g": {"constant": "g_n"}}, mc=False)
    assert r.spread["terminal_velocity"]["relative"] < 0.02
    assert any("container" in v for v in r.missing_variables)


def test_rc_energy_balance_and_missing_inputs_reported():
    r = engine.run("rc_discharge", {"resistance": {"value": 10, "unit": "kohm"}, "capacitance": {"value": 100, "unit": "uF"},
                                    "v0": 5.0, "time": 1.0}, mc=False)
    m = r.models[0]
    assert m.outputs["voltage"]["value"] == pytest.approx(5 * math.exp(-1))
    assert next(c for c in m.checks if c["kind"] == "conservation")["ok"]
    r = engine.run("rc_discharge", {"resistance": 10.0, "v0": 5.0, "time": 1.0}, mc=False)
    assert not r.models[0].ran and r.models[0].missing == ["capacitance"]


def test_van_der_waals_vs_ideal_and_biot_check():
    r = engine.run("gas_pressure", {"gas": "CO2", "moles": 1.0, "volume": {"value": 1, "unit": "L"}, "temperature": 300.0}, mc=False)
    ideal = next(m for m in r.models if m.model == "gas_ideal")
    assert ideal.outputs["pressure"]["value"] == pytest.approx(8.314462618 * 300 / 1e-3)
    assert not ideal.valid
    copper = {k: {"material": "copper", "property": p} for k, p in
              (("density", "density"), ("specific_heat", "specific_heat"), ("conductivity", "conductivity"))}
    r = engine.run("cooling", {**copper, "radius": {"value": 1, "unit": "cm"}, "h": 10.0, "t_initial": {"value": 80, "unit": "degC"},
                               "t_ambient": {"value": 20, "unit": "degC"}, "time": {"value": 10, "unit": "min"}}, mc=False)
    assert r.models[0].outputs["biot"]["value"] < 0.1 and r.models[0].valid


def test_validation_verdicts():
    r = engine.run("rc_discharge", {"resistance": 1000.0, "capacitance": 1e-3, "v0": 10.0, "time": 1.0}, mc=False)
    pred = 10 * math.exp(-1)
    ok = engine.compare(r, {"voltage": {"value": pred + 0.05, "unc": 0.05, "unit": "V"}})[0]
    bad = engine.compare(r, {"voltage": {"value": pred + 0.5, "unc": 0.05, "unit": "V"}})[0]
    assert ok["verdict"] == "consistent" and bad["verdict"] == "contradiction"


def test_bridge_maps_whatif_parse_and_reports_missing():
    from lab import bridge
    lab = bridge.check({"solver": "projectile", "params": {"v0": 40, "angle_deg": 45}})
    drag = next(m for m in lab["models"] if m["model"] == "projectile_quadratic_drag")
    assert not drag["ran"] and set(drag["needs"]) == {"mass", "radius"}
    assert bridge.check({"solver": "ohms_law", "params": {"V": 1, "R": 2}}) is None


# ---- discovery alerts ----------------------------------------------------------------------------
def _lit(**kw):
    return {"kind": "literature", "key": "2612.00001", "title": "A claimed result", "screen_scores": [9, 9.5],
            "screeners": ["groq:a", "openrouter:b"], "skeptic_disqualifies": False} | kw


def test_discovery_gate_is_conservative():
    from hive import discovery as d
    assert d.assess(_lit()) == "major"
    assert d.assess(_lit(screeners=["groq:a", "groq:b"])) == "interesting"   # not independent providers
    assert d.assess(_lit(screen_scores=[9, 6])) is None                       # one screener unconvinced
    assert d.assess(_lit(skeptic_disqualifies=True, screen_scores=[7, 7.5])) is None
    assert d.assess(_lit(retracted=True)) is None
    assert d.assess({"kind": "lab_anomaly", "z": 4, "model_valid": True, "measurement_source": "tape"}) == "interesting"
    assert d.assess({"kind": "lab_anomaly", "z": 6, "model_valid": True, "measurement_source": "tape",
                     "replications": 2}) == "major"
    assert d.assess({"kind": "lab_anomaly", "z": 6, "model_valid": False, "measurement_source": "tape"}) is None


def test_discovery_alert_own_topic_symbol_dedup_and_cap(tmp_path, monkeypatch):
    from hive import discovery as d
    sent = []
    pub = lambda topic, body, headers: sent.append((topic, body, headers))
    store, docs = tmp_path / "s", tmp_path / "d"
    rec = d.record(_lit(), store=store, docs=docs)
    assert rec["tier"] == "major" and d.record(_lit(), store=store, docs=docs) is None  # duplicate
    assert d.alert(rec, "yeh-abc", publish=pub, store=store)
    topic, body, headers = sent[0]
    assert topic == "yeh-abc-disc"                      # never the widget's count topic
    assert body.startswith("🔭‼️") and "UNVERIFIED" in body
    assert headers["Tags"].startswith("telescope") and headers["Priority"] == "5"
    for i in range(5):
        r = d.record(_lit(key=f"k{i}", title=f"t{i}", screeners=["groq:a"], screen_scores=[8]), store=store, docs=docs)
        d.alert(r, "yeh-abc", publish=pub, store=store)
    assert len(sent) == d.MAX_PER_DAY
    assert len(d.pending(store)) == 6 - d.MAX_PER_DAY
    assert (docs / "README.md").exists()


def test_lab_headline_does_not_leak_private_work():
    from hive import discovery as d
    h = d.headline({"kind": "lab_anomaly", "tier": "interesting", "title": "my secret rig result"})
    assert "secret" not in h and h.startswith("🔭")


def test_scout_screens_records_and_alerts(tmp_path, monkeypatch):
    from hive import scout
    from hive.providers import ScriptedProvider
    for name, val in (("DIR", tmp_path), ("TOPICS_FILE", tmp_path / "t.json"), ("SEEN_FILE", tmp_path / "seen.json"),
                      ("LOG", tmp_path / "log.jsonl"), ("TOPIC_LOG", tmp_path / "topic_log.jsonl"),
                      ("QUOTA_FILE", tmp_path / "quota.json")):
        monkeypatch.setattr(scout, name, val)
    feed = """<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://arxiv.org/abs/2612.11111v1</id>
      <title>Big claim</title><summary>We report X.</summary><published>2026-12-11T00:00:00Z</published></entry>
      <entry><id>http://arxiv.org/abs/2612.22222v1</id><title>Small step</title><summary>Y.</summary>
      <published>2026-12-11T00:00:00Z</published></entry></feed>"""

    def get(url):
        if "arxiv" in url:
            return feed.encode()
        return json.dumps({"results": [{"id": "W1", "is_retracted": False, "cited_by_count": 0}]}).encode()

    def judge(role, system, user):
        if "skeptic" in system:
            return '{"explanation": "could be calibration", "prior_work": "none", "checks": ["c"], "disqualifies": false}'
        return '{"score": %d, "claim": "c", "why": "w", "red_flags": []}' % (9 if "Big claim" in user else 3)

    models = [ScriptedProvider("groq", judge), ScriptedProvider("openrouter", judge)]
    sent = []
    rep = scout.step(60, models=models, notify_topic="yeh-x", get=get,
                     publish=lambda *a: sent.append(a), store=tmp_path / "s", docs=tmp_path / "d")
    assert rep["screened"] == 2 and rep["candidates"] == 1 and rep["alerts"] == 1
    assert sent[0][0] == "yeh-x-disc" and "Big claim" in sent[0][1]
    rep2 = scout.step(60, models=models, notify_topic="yeh-x", get=get, publish=lambda *a: sent.append(a),
                      store=tmp_path / "s", docs=tmp_path / "d")
    assert rep2["new_papers"] == 0   # already seen


def test_scout_reads_europe_pmc_with_peer_review_retraction_and_filters():
    import time as _t
    from hive import scout
    today = _t.strftime("%Y-%m-%d", _t.gmtime())
    long_abs = "We report a randomised controlled trial. " * 10
    epmc = {"resultList": {"result": [
        {"id": "1", "source": "MED", "doi": "10.1/x", "title": "Drug A cuts sepsis deaths", "abstractText": long_abs,
         "firstPublicationDate": today, "pubTypeList": {"pubType": ["Journal Article", "Retracted Publication"]},
         "journalInfo": {"journal": {"title": "The Lancet"}}},
        {"id": "PPR9", "source": "PPR", "title": "Li&lt;sub&gt;2&lt;/sub&gt;S cathode", "abstractText": long_abs,
         "firstPublicationDate": today, "pubTypeList": {"pubType": ["Preprint"]},
         "bookOrReportDetails": {"publisher": "bioRxiv"}},
        {"id": "2", "source": "MED", "title": "A review of everything", "abstractText": long_abs,
         "firstPublicationDate": today, "pubTypeList": {"pubType": ["Review"]}},
        {"id": "3", "source": "MED", "title": "No abstract here", "abstractText": "",
         "firstPublicationDate": today, "pubTypeList": {"pubType": ["Journal Article"]}},
        {"id": "4", "source": "MED", "title": "Old finding", "abstractText": long_abs,
         "firstPublicationDate": "2020-01-01", "pubTypeList": {"pubType": ["Journal Article"]},
         "journalInfo": {"journal": {"title": "J"}}}]}}
    feed = f"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://arxiv.org/abs/2612.1v1</id>
      <title>Drug A cuts sepsis deaths</title><summary>dup</summary><published>{today}T00:00:00Z</published></entry></feed>"""
    get = lambda url: feed.encode() if "arxiv" in url else json.dumps(epmc).encode()
    papers, errors = scout.fetch_new("sepsis treatment", 4, get=get, max_age_days=120)
    assert errors == []
    by_title = {p["title"]: p for p in papers}
    assert set(by_title) == {"Drug A cuts sepsis deaths", "Li2S cathode"}   # review, no-abstract, old dropped; dup merged
    li = by_title["Li2S cathode"]
    assert not li["peer_reviewed"] and "bioRxiv" in li["source"]
    assert by_title["Drug A cuts sepsis deaths"]["source"] == "arXiv preprint"      # first source wins the merge
    lancet = scout.europepmc_new("sepsis treatment", 4, get=get)[0]
    assert lancet["peer_reviewed"] and lancet["retracted"] and "The Lancet" in lancet["source"]
    assert 'TITLE_ABS:"sepsis"' in scout.epmc_query("sepsis treatment")


def test_scout_reads_chemistry_engineering_via_openalex_and_shares_the_cap_fairly():
    import time as _t
    from hive import scout
    today = _t.strftime("%Y-%m-%d", _t.gmtime())
    words = ("We report a stable nickel iron catalyst for alkaline water electrolysis measured over 1000 hours "
             "at industrial current density with certified efficiency and full data.").split()
    inv = {}
    for i, w in enumerate(words * 2):
        inv.setdefault(w, []).append(i)

    def work(i, title, **kw):
        return {"id": f"https://openalex.org/W{i}", "doi": f"https://doi.org/10.1/{i}", "display_name": title,
                "publication_date": today, "abstract_inverted_index": inv, "is_retracted": False,
                "primary_location": {"source": {"display_name": "ACS Catalysis",
                                                "host_organization_name": "American Chemical Society"}}} | kw

    journals = {"results": [work(1, "NiFe anode for electrolysis", is_retracted=True),
                            work(2, "No abstract (Elsevier)", abstract_inverted_index=None)] +
                           [work(10 + i, f"Journal paper {i}") for i in range(8)]}
    preprints = {"results": [work(30 + i, f"Preprint {i}",
                                  primary_location={"source": {"display_name": "ChemRxiv"}}) for i in range(8)]}

    physics = {"results": [work(50, "Exoplanet atmosphere retrieval",
                                primary_location={"source": {"display_name": "The Astrophysical Journal",
                                                             "host_organization_name": "IOP Publishing"}})]}

    def get(url):
        if "openalex" in url:
            assert "from_publication_date" in url and "to_publication_date:" + today in url
            if "fields/31" in url:
                return json.dumps(physics).encode()
            return json.dumps(preprints if "S4393918830" in url else journals).encode()
        if "arxiv" in url:
            return b'<feed xmlns="http://www.w3.org/2005/Atom"></feed>'
        raise OSError("Europe PMC down")

    papers, errors = scout.fetch_new("water electrolysis catalyst", 8, get=get, max_age_days=120, cap=10,
                                     skip=lambda p: p["title"] == "Journal paper 0")
    assert errors == ["Europe PMC water electrolysis catalyst: OSError"]   # one source failing stops nothing
    assert len(papers) == 10
    kinds = [p["peer_reviewed"] for p in papers]
    assert kinds[:4] == [True, False, True, True]                          # sources take turns under the cap
    assert papers[2]["source"] == "journal: The Astrophysical Journal, IOP Publishing (via OpenAlex)"
    nife = papers[0]
    assert nife["title"] == "NiFe anode for electrolysis" and nife["retracted"] and nife["id"] == "OA:W1"
    assert "ACS Catalysis, American Chemical Society (via OpenAlex)" in nife["source"]
    assert nife["abstract"].startswith("We report a stable nickel iron catalyst")
    pre = next(p for p in papers if not p["peer_reviewed"])
    assert pre["source"] == "preprint server: ChemRxiv (via OpenAlex)"
    titles = {p["title"] for p in papers}
    assert "No abstract (Elsevier)" not in titles and "Journal paper 0" not in titles


def test_scout_remembers_a_used_up_daily_quota_until_tomorrow(tmp_path, monkeypatch):
    from hive import scout
    from hive.providers import ScriptedProvider
    monkeypatch.setattr(scout, "QUOTA_FILE", tmp_path / "quota.json")

    def out_of_quota(role, system, user):
        raise RuntimeError("openrouter: HTTP 429: Rate limit exceeded: free-models-per-day")

    def slow(role, system, user):
        raise TimeoutError("timed out")

    ok = ScriptedProvider("groq", lambda *a: '{"score": 4, "claim": "c", "why": "w", "red_flags": []}')
    spent, flaky = ScriptedProvider("openrouter", out_of_quota), ScriptedProvider("gemini", slow)
    models = [spent, flaky, ok]
    paper = {"title": "T", "abstract": "A" * 300, "published": "2026-12-12", "source": "arXiv preprint"}
    sc = scout.screen(paper, models, want=2)
    assert [s.get("score") for s in sc if "score" in s] == [4.0] and models == [ok]
    assert scout.quota_out() == {"openrouter:scripted:openrouter"}       # a timeout is not a used-up quota
    (tmp_path / "quota.json").write_text('{"date": "2000-01-01", "models": ["openrouter:scripted:openrouter"]}')
    assert scout.quota_out() == set()                                    # a new day: tried again
