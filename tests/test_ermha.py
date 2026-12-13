"""ERMHA first-pass models: energy is conserved, nothing beats the ceiling, and the magnet and coil physics reduce to
the textbook limits they must reduce to."""
import math

import numpy as np
import pytest

from lab.ermha import model as M
from lab.ermha import __main__ as run


def test_single_tone_at_resonance_reaches_the_ceiling_and_balances():
    arr = M.Array.make([0.01], [50.0], 50.0)               # matched load by default
    r = arr.tone(50.0, 1.0)
    assert r["P_elec"] == pytest.approx(arr.ceiling([(50.0, 1.0)]), rel=1e-6)
    assert r["P_elec"] == pytest.approx(M.tone_power(0.01, 1.0, 50.0, 50.0), rel=1e-6)
    assert abs(r["residual"]) < 1e-12 * r["P_in"] + 1e-18


@pytest.mark.parametrize("k_couple", [0.0, 15.0, 150.0])
def test_coupled_arrays_conserve_energy_and_stay_under_the_ceiling(k_couple):
    rng = np.random.default_rng(3)
    arr = M.Array.make([0.006] * 5, [5, 10, 20, 30, 50], 50.0, k_couple=k_couple)
    for f in rng.uniform(3, 60, 40):
        r = arr.tone(f, 1.0)
        assert abs(r["residual"]) <= 1e-9 * max(r["P_in"], 1e-12)
        assert r["P_elec"] <= arr.ceiling([(f, 1.0)]) * (1 + 1e-9)


def test_no_array_beats_the_best_single_oscillator_on_tones():
    """E-H2 and E-H3: same total mass, same source; splitting the mass never wins."""
    for src in (run.SOURCES["S1 one tone: 50 Hz, 1 m/s^2"],
                run.SOURCES["S2 three tones: 14 Hz 0.3, 30 Hz 0.5, 50 Hz 1.0 m/s^2"]):
        best = run.run_config((run.best_frequency(src),), src)["P_elec"]
        for freqs in [(14, 30, 50), (5, 10, 20, 30, 50), (50, 50, 50)]:
            assert run.run_config(freqs, src)["P_elec"] <= best * 1.0001


def test_white_noise_power_is_half_of_pi_m_s0_and_does_not_depend_on_tuning():
    S0 = 1e-3
    for f in (20.0, 35.0):
        arr = M.Array.make([0.01], [f], 50.0)
        r = arr.random(lambda w: S0, 2 * math.pi * 1, 2 * math.pi * 400, n=3000)
        assert r["P_elec"] == pytest.approx(math.pi * 0.01 * S0 / 2, rel=0.02)
        assert r["P_in"] == pytest.approx(math.pi * 0.01 * S0, rel=0.02)
        assert abs(r["residual"]) < 1e-3 * r["P_in"]


def test_magnet_force_tends_to_the_point_dipole_far_away_and_is_unstable_sideways():
    s = M.Spring()
    assert s.frequency(0.08) == pytest.approx(s.point_dipole_frequency(0.08), rel=0.02)
    assert s.frequency(0.012) < s.point_dipole_frequency(0.012)       # finite size softens the close-range force
    row = s.tuning_curve([0.02])[0]
    assert row["radial_k_N_per_m"] == pytest.approx(-row["k_N_per_m"] / 2)


def test_two_magnet_end_assembly_is_superposition_and_a_weak_tuner():
    s = M.Spring()
    far = M.end_assembly(s, 0.02, 1.0)                     # outer magnet a metre away: plain spring
    assert far["f_Hz"] == pytest.approx(s.frequency(0.02), rel=1e-3)
    near = M.end_assembly(s, 0.02, 0.006)
    assert near["f_Hz"] < far["f_Hz"]                      # the outer magnet attracts and softens the spring
    assert near["f_Hz"] > 0.75 * far["f_Hz"]               # ... but only a little
    assert near["screw_load_N"] > 10                       # while the pair push apart hard
    assert M.end_assembly(s, 0.03, 0.2)["f_Hz"] < 0.5 * M.end_assembly(s, 0.02, 0.2)["f_Hz"]


def test_coil_damping_does_not_depend_on_wire_gauge():
    s = M.Spring()
    rows = [M.wire_check(s.moment, 6.5e-3, 12e-3, 8e-3, 6e-3, d) for d in (0.1e-3, 0.2e-3, 0.4e-3)]
    assert rows[0]["ce_max"] == pytest.approx(rows[2]["ce_max"], rel=1e-9)
    assert rows[0]["turns"] > 10 * rows[2]["turns"]


def test_coil_output_never_exceeds_the_mechanical_ceiling():
    s = M.Spring()
    c = M.wire_check(s.moment, 6.5e-3, 12e-3, 10e-3, 6e-3, 0.1e-3)
    for f in (10, 20, 50, 100):
        p = M.load_power(s.mass, f, 1.0, 50.0, c["Bl_V_per_mps"], c["R_ohm"])
        assert 0 < p["P_load_W"] <= p["ceiling_W"] * (1 + 1e-9)


def test_guide_friction_can_stop_a_magnetic_spring():
    s = M.Spring()
    k = s.stiffness(0.02)
    assert not M.earnshaw_friction(k, 2e-4, 0.2, s.mass, 1.0)["moves"]
    assert M.earnshaw_friction(k, 5e-5, 0.05, s.mass, 1.0)["power_factor"] > 0.7


def test_unknown_tone_average_does_not_depend_on_tuning_or_splitting():
    """E-H4 refinement: a matched linear oscillator's power curve has area pi m A^2 / 8 (rad/s), whatever its tuning,
    so over a uniformly unknown tone frequency the average is m A^2 / 16 per hertz of range."""
    m, A, lo, hi = 0.03, 1.0, 5.0, 50.0
    sites = np.arange(lo, hi, 0.01)
    expect = m * A ** 2 / 16 / (hi - lo)
    for freqs in [(27.0,), (16, 24, 32)]:
        n = len(freqs)
        arr = M.Array.make([m / n] * n, freqs, 50.0)
        avg = np.mean([arr.tone(f, A)["P_elec"] for f in sites])
        assert avg == pytest.approx(expect, rel=0.03)


def test_schumann_and_earth_hum_are_not_usable_sources():
    srcs = {s["source"]: s for s in M.sources()}
    schumann = next(v for k, v in srcs.items() if k.startswith("Schumann"))
    assert max(v for k, v in schumann["best_W"].items() if "turns" in k or "core" in k) < 1e-12
    hum = next(v for k, v in srcs.items() if "free oscillations" in k)
    assert max(hum["best_W"].values()) < 1e-15


def test_vented_air_drag_is_negligible_and_a_sealed_piston_is_not():
    s = M.Spring()
    cm = s.mass * 2 * math.pi * 50 / 50
    d = M.air_damping(s.radius, s.length, 50.0, 0.25e-3, gap=0.1e-3)
    assert d["vented_c"] < 0.01 * cm
    assert d["sealed_squeeze_c"] > cm
