"""QER-X Stage 2 simulator (lab/qerx): ceiling, energy ledger, independent solver, bounded potential, optimisers."""
import math

import numpy as np
import pytest

from lab.qerx import limits, optimize, sim, studies, verify

M, W0, A, Z = 0.01, 2 * math.pi * 50, 1.0, 0.01


def _single(ce_ratio=1.0, f=50.0):
    one = lambda v: np.array([v])
    cm = 2 * Z * M * W0
    return sim.Design(m=np.array([[M]]), k=np.array([[M * (2 * math.pi * f) ** 2]]), k3=np.zeros((1, 1)),
                      cm=np.array([[cm]]), ce=np.array([[cm * ce_ratio]]), kc=one(0.0), kappa=one(0.0),
                      beta=one(0.0), A=one(A), omega=one(W0))


def test_single_tuned_resonator_reaches_the_williams_yates_maximum_and_the_ceiling():
    r = sim.steady(_single(), 0.0, settle=150, window=40, steps=48)
    best = limits.single_tuned(M, A, Z, W0)
    assert r["harvested"][0] == pytest.approx(best, rel=1e-4)
    assert limits.ceiling(np.array([[M]]), np.array([[2 * Z * M * W0]]), np.array([A]))[0] == pytest.approx(best)
    assert r["residual"][0] < 1e-5 and r["converged"][0]
    for ratio in (0.5, 2.0):
        assert sim.steady(_single(ratio), 0.0, settle=150, window=40, steps=48)["harvested"][0] < best


@pytest.mark.parametrize("config", ["two_independent", "two_linear", "two_nonlinear", "ir_2to1"])
@pytest.mark.parametrize("law", ["mass", "q"])
def test_no_random_design_beats_the_ceiling_and_every_ledger_closes(config, law):
    # pre-registered hypothesis G-H1: sum_i (m_i A)^2 / (8 cm_i) bounds every passive design, nonlinear included
    rng = np.random.default_rng(3)
    b = np.array(studies.bounds(config, [50.0]))
    X = b[:, 0] + rng.random((24, len(b))) * (b[:, 1] - b[:, 0])
    d = studies.build(config, X, [50.0], law)
    r = sim.steady_resolved(d, studies.SEED, settle=150, window=40, steps=48, xcap=0.1)
    ok = ~r["diverged"]
    ceil = limits.ceiling(d.m, d.cm, d.A)
    assert ok.sum() >= 20
    assert np.all(r["harvested"][ok] <= ceil[ok] * 1.02)
    assert np.all(r["residual"][ok] < 1e-4)


def test_independent_solver_agrees_on_an_active_internal_resonance():
    # 2:1 internal resonance with the low mode clearly excited: the case where an error would most likely hide
    x = np.array([0.5, 25.0, 50.0, 0.0, 0.0, -1.5, 0.0])
    d = studies.build("ir_2to1", x[None, :], [50.0], "q")
    r = sim.steady(d, studies.SEED, settle=200, window=40, steps=64)
    assert r["xmax"][0, 0] > 2 * r["xmax"][0, 1]     # the low mode (driven only through the coupling) dominates
    T = 2 * math.pi / W0
    v = verify.simulate(verify.from_design(d, 0), 200 * T, 40 * T, seed=studies.SEED, rtol=1e-8)
    assert v["harvested"] == pytest.approx(r["harvested"][0], rel=5e-3)
    assert v["residual"] < 1e-5


def test_internal_resonance_designs_always_have_a_bounded_potential():
    rng = np.random.default_rng(5)
    b = np.array(studies.bounds("ir_2to1", [50.0]))
    X = b[:, 0] + rng.random((50, len(b))) * (b[:, 1] - b[:, 0])
    d = studies.build("ir_2to1", X, [50.0], "mass")
    assert np.all(d.k3[:, 0] > 2 * d.beta ** 2 / d.k[:, 1])     # U has a minimum: no escape to infinity


def test_optimisers_find_a_known_optimum():
    target = np.array([0.3, -0.7, 0.55])
    f = lambda X: -((X - target) ** 2).sum(1)
    bounds = [(-1, 1)] * 3
    x, fx, hist = optimize.differential_evolution(f, bounds, pop=20, gens=60, seed=0)
    assert np.allclose(x, target, atol=0.02) and hist == sorted(hist)
    xr, fr = optimize.random_search(f, bounds, batch=20, batches=61, seed=0)
    assert fr <= fx + 1e-12


def test_adaptive_ideal_equals_the_ceiling_with_mass_proportional_loss():
    fs = list(np.linspace(45, 55, 9))
    assert studies.adaptive_ideal(fs, "mass") == pytest.approx(limits.single_tuned(M, A, Z, W0))


def test_energy_flow_separates_returned_energy_and_balances():
    flow = studies.energy_flow("single_conventional", np.zeros(0), [45.0, 50.0], "mass")
    for e in flow:
        assert e["returned_to_source_w"] >= 0 and e["gross_from_source_w"] >= e["net_input_w"]
        assert e["net_input_w"] == pytest.approx(e["mechanical_loss_w"] + e["harvested_w"], rel=1e-4)
    off, on = flow
    assert on["returned_to_source_w"] < 1e-3 * on["gross_from_source_w"]      # at resonance: in phase, ~nothing back
    assert off["returned_to_source_w"] > 0.3 * off["gross_from_source_w"]     # off resonance most of it goes back


def test_sensitivity_reads_linear_designs_as_amplitude_independent():
    s = studies.sensitivity("single_conventional", None, "drift10-q", samples=4)
    assert s["accel_x0.5_per_a2"] == pytest.approx(1.0, rel=1e-3)
    assert s["accel_x2_per_a2"] == pytest.approx(1.0, rel=1e-3)
    assert s["loss_x0.8"] > 1.0 > s["loss_x1.25"]               # less mechanical loss, more harvested
    assert s["builds_counted"] == 4 and s["builds_worst"] <= s["builds_mean"]


def test_wide_search_ranges_contain_the_standard_ones():
    for config in studies.OPTIMISED:
        for fs in ([50.0], list(np.linspace(37.5, 62.5, 11))):
            for (lo, hi), (wlo, whi) in zip(studies.bounds(config, fs), studies.bounds(config, fs, wide=True)):
                assert wlo <= lo and whi >= hi
