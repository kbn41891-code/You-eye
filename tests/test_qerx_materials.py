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
