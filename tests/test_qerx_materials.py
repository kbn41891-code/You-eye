"""QER-X materials study: the fluid-filled mass model reduces to known cases and its energy books close."""
import math

import numpy as np
import pytest

from lab.qerx import limits, materials, sim, verify
from lab.qerx.studies import PHYS, SEED, W0


def test_a_rigid_fill_is_just_a_heavier_mass_and_reaches_the_ceiling():
    # liquid moving with the mass (tiny sloshing share, stiff sloshing), matched harvesting, tuned to 50 Hz
    x = [0.7, 0.02, 50.0, 0.0, 100.0, math.log10(0.002), -1.0]
    score, det = materials.evaluate_filled("mercury", x, [50.0], "same-Q")
    M = det["mass_kg"][0]
    assert M == pytest.approx(materials.VOLUME * (0.3 * materials.STEEL + 0.7 * 13530), rel=1e-12)
    assert score[0] == pytest.approx(limits.single_tuned(M, PHYS["A"], PHYS["zeta"], W0), rel=2e-2)
    assert det["above_rigid_ceiling"] == 0


def test_energy_books_close_with_a_sloshing_liquid_and_a_liquid_transducer():
    rng = np.random.default_rng(3)
    for fluid in ("ferrofluid", "mercury"):
        b = np.array(materials.bounds(fluid, [50.0]))
        X = b[:, 0] + rng.random((12, len(b))) * (b[:, 1] - b[:, 0])
        d = materials.build_filled(fluid, X, [50.0], "fixed-loss")
        r = sim.steady_resolved(d, SEED, 120, 40, 48)
        ok = ~r["diverged"]
        assert np.all(r["residual"][ok] < 1e-4)
        assert np.all(r["harvested"][ok] >= 0)


def test_independent_solver_agrees_on_a_sloshing_design():
    x = [0.6, 0.5, 49.0, 0.3, 47.0, math.log10(0.02), 0.5]      # liquid tuned near the mass, harvesting both
    d = materials.build_filled("galinstan", x, [50.0], "same-Q")
    r = sim.steady_resolved(d, SEED, 150, 50, 64)
    p = verify.from_design(d, 0)
    v = verify.simulate(p, 150 * 2 * math.pi / p["omega"], 50 * 2 * math.pi / p["omega"], seed=SEED)
    assert v["residual"] < 1e-5
    assert v["harvested"] == pytest.approx(float(r["harvested"][0]), rel=5e-3)


def test_non_transducing_liquids_harvest_nothing_from_their_own_motion():
    d = materials.build_filled("water", [0.5, 0.5, 50, 0, 30, -2, 1.5], [50.0], "same-Q")
    assert d.cer[0] == 0.0 and d.cr[0] > 0


def test_nitinol_heating_estimate_is_the_textbook_formula():
    assert materials.heating_power_w(0.25e-3, 0.05, 30, 25) == pytest.approx(25 * math.pi * 0.25e-3 * 0.05 * 30)


def test_sloshing_liquid_beats_rigid_ceiling_only_through_its_own_low_loss():
    """The first materials run's best mercury design (low-loss sloshing, liquid as transducer) harvests above the
    rigid ceiling but never above the full ceiling that counts the liquid's own loss; with the liquid as lossy as
    the structure, the full ceiling falls back toward the rigid one."""
    from lab.qerx import materials as mt
    x = np.array([[0.7, 0.992, 56.316, -1.282, 100.0, math.log10(0.002), 1.304]])
    fs = [50.0]
    score, det = mt.evaluate_filled("mercury", x, fs, "same-Q")
    assert det["ok"][0]
    assert det["harvested"][0, 0] > 1.3 * det["rigid_ceiling"][0, 0]
    assert det["harvested"][0, 0] <= det["full_ceiling"][0, 0]
    assert det["above_full_ceiling"] == 0
    lossy = x.copy(); lossy[0, 5] = math.log10(0.01)
    _, det2 = mt.evaluate_filled("mercury", lossy, fs, "same-Q")
    assert det2["full_ceiling"][0, 0] < det["full_ceiling"][0, 0]


def test_variants_limit_the_liquid():
    from lab.qerx import materials as mt
    free, fair, real = (mt.bounds("mercury", [50.0], v) for v in ("free", "fair-loss", "realistic"))
    assert free[5][0] < fair[5][0] == real[5][0] == math.log10(0.01)
    assert real[4][1] == 25.0 < fair[4][1]


def test_nested_gain_depends_on_the_loss_law():
    """Finding 7: a nested steel resonator beats one tuned resonator of the same mass only when a stiff inner spring
    is allowed to lose less than a spring-material loss factor gives; with the loss-factor law the same design
    falls below the single resonator. Never above the full ceiling either way."""
    from lab.qerx import materials as mt
    single = limits.single_tuned(mt.REF_MASS, PHYS["A"], PHYS["zeta"], W0)
    x = np.array([[0.98, 60.03, 89.26, 0.17, 0.19]])
    s_v, full_v, _ = mt.evaluate_nested(x, "viscous")
    s_h, full_h, _ = mt.evaluate_nested(x, "loss-factor")
    assert s_v[0] > 1.4 * single and s_v[0] <= full_v[0]
    assert 0 < s_h[0] < single and s_h[0] <= full_h[0]
