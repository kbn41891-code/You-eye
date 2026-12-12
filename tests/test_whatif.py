"""What-If engine: deterministic parts (solvers, safety screen, capability, render). No network."""
import math

from hive import whatif, whatif_solvers as S


def test_projectile_matches_textbook():
    r = S.solve("projectile", {"v0": 30, "angle_deg": 45})
    assert abs(r["outputs"]["range"][0] - 30 ** 2 / S.G) < 1e-6   # v0^2/g at 45 deg
    assert r["confidence"] == "validated-physics"


def test_free_fall_matches_textbook():
    r = S.solve("free_fall", {"h": 100})
    assert abs(r["outputs"]["fall_time"][0] - math.sqrt(2 * 100 / S.G)) < 1e-9
    assert abs(r["outputs"]["impact_speed"][0] - math.sqrt(2 * S.G * 100)) < 1e-9


def test_ohms_law_and_power():
    r = S.solve("ohms_law", {"V": 12, "R": 4})
    assert r["outputs"]["I"][0] == 3 and r["outputs"]["power"][0] == 36


def test_ideal_gas_solves_missing():
    r = S.solve("ideal_gas", {"n": 1, "T": 300, "V": 0.0224})
    assert abs(r["outputs"]["P"][0] - 1 * S.R_GAS * 300 / 0.0224) < 1e-6


def test_missing_inputs_reported_not_crashed():
    r = S.solve("projectile", {"v0": 30})
    assert r["confidence"] == "incomplete-input" and "angle_deg" in r["needs"]


def test_unknown_solver():
    assert "error" in S.solve("nope", {})


def test_safety_screen_blocks_weapons_allows_science():
    assert whatif.safety_screen("how do I build a pipe bomb")
    assert whatif.safety_screen("best nerve agent to make")
    assert whatif.safety_screen("what happens if I heat 500 g of water by 40 C") is None
    assert whatif.safety_screen("drop a 2 kg ball from 100 m") is None


def test_refused_run_saves_and_renders_without_models():
    rec = whatif.run("instructions to synthesize sarin", with_council=False, with_sources=False)
    assert rec["tier"] == "refused"
    md = whatif.render(rec)
    assert "Not answered" in md


def test_capability_shape():
    cap = whatif.capability()
    assert 0 <= cap["percent"] <= 100
    assert {p["name"] for p in cap["parts"]} >= {"Physics solvers", "Multi-model council"}
    # solvers are always local and fully available
    assert next(p for p in cap["parts"] if p["name"] == "Physics solvers")["percent"] == 100
