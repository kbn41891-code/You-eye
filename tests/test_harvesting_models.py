"""Energy-harvesting models (lab/library/harvesting.py), each checked against a published value or limit."""
import math

import numpy as np
import pytest

from lab import engine
from lab.library import harvesting as hv
from lab.models import MODELS

PIEZO = {"force_factor": {"value": 1.0, "unit": "mN/V"}, "clamped_capacitance": {"value": 50, "unit": "nF"},
         "displacement_amplitude": {"value": 0.5, "unit": "mm"}, "frequency": 50.0,
         "load_resistance": {"value": 100, "unit": "kohm"}, "inversion_factor": 0.8}
SI = {"force_factor": 1e-3, "clamped_capacitance": 50e-9, "displacement_amplitude": 0.5e-3, "frequency": 50.0,
      "load_resistance": 1e5, "inversion_factor": 0.8}


def _m(r, key):
    return next(m for m in r.models if m.model == key)


def test_extraction_circuits_match_the_published_closed_forms():
    # Lefeuvre et al., Sensors and Actuators A 126 (2006) 405: plain rectifier P_max = alpha^2 w u^2 / (2 pi C0) at
    # R = pi / (2 C0 w); SECE = 4 x that, at any load; parallel SSHI max = 2 / (1 - gamma) x that.
    a, c0, u, w = 1e-3, 50e-9, 0.5e-3, 2 * math.pi * 50
    p_std_max = a * a * w * u * u / (2 * math.pi * c0)
    r = engine.run("piezo_extraction", PIEZO, mc=False)
    std, sece, sshi = _m(r, "piezo_standard"), _m(r, "piezo_sece"), _m(r, "piezo_sshi_parallel")
    assert std.outputs["optimal_load"]["value"] == pytest.approx(math.pi / (2 * c0 * w))
    assert std.outputs["max_power"]["value"] == pytest.approx(p_std_max)
    assert sece.outputs["power"]["value"] == pytest.approx(4 * p_std_max)
    assert sshi.outputs["max_power"]["value"] == pytest.approx(2 / (1 - 0.8) * p_std_max)
    # Guyomar et al., IEEE TUFFC 52 (2005) 584: "the electrical harvested power may be increased above 900 %"
    assert sshi.outputs["max_power"]["value"] / p_std_max - 1 >= 9 - 1e-9
    # gamma = -1 (no inversion) is exactly the plain rectifier
    assert hv._std(SI, -1.0)["power"] == pytest.approx(std.outputs["power"]["value"])


@pytest.mark.parametrize("mode,model,extra", [("standard", "piezo_standard", {"load_resistance": 3.3e5}),
                                              ("sshi", "piezo_sshi_parallel", {"inversion_factor": 0.5}),
                                              ("sece", "piezo_sece", {})])
def test_circuit_simulation_agrees_independently_at_other_operating_points(mode, model, extra):
    x = SI | extra
    p_formula = MODELS[model].compute(x)["power"]
    p_sim, w_mech = hv.simulated_power(x, mode)
    assert p_sim == pytest.approx(p_formula, rel=2e-3)
    assert w_mech >= p_sim * (1 - 3e-3)           # never more out than the vibration put in


def test_weak_coupling_is_checked_not_assumed():
    plain = _m(engine.run("piezo_extraction", PIEZO, mc=False), "piezo_sece")
    assert any(c["ok"] is None and "weak coupling" in c["name"] for c in plain.checks)
    stiff = _m(engine.run("piezo_extraction", PIEZO | {"mechanical_damping": 5.0, "drive_force": 2.0}, mc=False),
               "piezo_sece")
    assert stiff.valid
    weak = _m(engine.run("piezo_extraction", PIEZO | {"mechanical_damping": 0.05, "drive_force": 0.02}, mc=False),
              "piezo_sece")
    assert not weak.valid and any(c["ok"] is False and "weak coupling" in c["name"] for c in weak.checks)


def test_single_resonator_reaches_the_williams_yates_limit_and_no_more():
    # Williams & Yates, Sensors and Actuators A 52 (1996) 8: at resonance the harvested power peaks at F^2 / (8 c_m)
    # when the electrical damping equals the mechanical damping, and half the input is harvested.
    m, f0, cm, F = 0.01, 50.0, 0.02, 0.01
    base = {"mass": m, "stiffness": m * (2 * math.pi * f0) ** 2, "mechanical_damping": cm, "electrical_damping": cm,
            "drive_force": F, "frequency": f0}
    y = MODELS["resonator_single_harvest"].compute(base)
    assert y["harvested_power"] == pytest.approx(F * F / (8 * cm), rel=1e-9)
    assert y["efficiency"] == pytest.approx(0.5)
    for ce in (0.3 * cm, 0.7 * cm, 1.5 * cm, 4 * cm):
        assert MODELS["resonator_single_harvest"].compute(base | {"electrical_damping": ce})["harvested_power"] < \
            y["harvested_power"]
    r = engine.run("resonator_single_harvest", base, mc=False).models[0]
    assert r.valid and all(c["ok"] is not False for c in r.checks)


def test_coupled_resonators_normal_modes_and_energy_ledger():
    # Thomson & Dahleh, Theory of Vibration, ch. 5: two equal masses m, springs k to ground, coupling kc:
    # w1 = sqrt(k / m), w2 = sqrt((k + 2 kc) / m)
    m, k, kc = 0.01, 0.01 * (2 * math.pi * 50) ** 2, 50.0
    x = {"mass": m, "stiffness": k, "mechanical_damping": 0.02, "electrical_damping": 0.02, "drive_force": 0.01,
         "frequency": 51.0, "second_mass": m, "second_stiffness": k, "coupling_stiffness": kc}
    y = MODELS["resonators_coupled_harvest"].compute(x)
    assert y["mode_frequency_1"] == pytest.approx(math.sqrt(k / m) / (2 * math.pi))
    assert y["mode_frequency_2"] == pytest.approx(math.sqrt((k + 2 * kc) / m) / (2 * math.pi))
    r = engine.run("resonators_coupled_harvest", x, mc=False).models[0]
    assert all(c["ok"] is not False for c in r.checks) and r.valid


def test_coupling_changes_bandwidth_not_the_fraction_harvested():
    # Every resonator has the same c_e / c_m, so harvested / input = c_e / (c_e + c_m) at every frequency and
    # coupling: no arrangement of linear resonators turns more of the input into electricity than that ratio allows.
    m, k = 0.01, 0.01 * (2 * math.pi * 50) ** 2
    x = {"mass": m, "stiffness": k, "mechanical_damping": 0.01, "electrical_damping": 0.03, "drive_force": 0.01,
         "second_mass": 0.7 * m, "second_stiffness": 1.3 * k}
    for kc in (1.0, 50.0, 400.0):
        for f in np.linspace(40, 70, 7):
            y = MODELS["resonators_coupled_harvest"].compute(x | {"coupling_stiffness": kc, "frequency": float(f)})
            assert y["efficiency"] == pytest.approx(0.75, rel=1e-9)


def test_vanishing_coupling_reduces_to_the_single_resonator():
    m, k = 0.01, 0.01 * (2 * math.pi * 50) ** 2
    base = {"mass": m, "stiffness": k, "mechanical_damping": 0.02, "electrical_damping": 0.02, "drive_force": 0.01,
            "frequency": 49.0}
    single = MODELS["resonator_single_harvest"].compute(base)["harvested_power"]
    weak = MODELS["resonators_coupled_harvest"].compute(base | {"second_mass": m, "second_stiffness": k,
                                                               "coupling_stiffness": 1e-9})["harvested_power"]
    assert weak == pytest.approx(single, rel=1e-6)


def test_linear_coupling_moves_power_between_frequencies_but_never_adds_to_the_total():
    # For a force on a mass m1, the driving-point admittance obeys  integral_0^inf Re Y(w) dw = pi / (2 m1)
    # whatever the springs, dampers or extra resonators (the white-noise input-power result of statistical energy
    # analysis; Lyon & DeJong, Theory and Application of SEA, 2nd ed. 1995). So the harvested power summed over all
    # frequencies is c_e / (c_e + c_m) * F^2 / (8 m1) (in W*Hz) for one resonator and for any linear coupling.
    m, k, F, cm, ce = 0.01, 0.01 * (2 * math.pi * 50) ** 2, 0.01, 0.02, 0.02
    expected = ce / (ce + cm) * F * F / (8 * m)
    fs = np.concatenate([np.linspace(0.5, 40, 4000), np.linspace(40, 70, 60001)[1:], np.linspace(70, 4000, 40000)[1:]])
    base = {"mass": m, "stiffness": k, "mechanical_damping": cm, "electrical_damping": ce, "drive_force": F}
    cases = [("resonator_single_harvest", base)] + [
        ("resonators_coupled_harvest", base | {"second_mass": 0.6 * m, "second_stiffness": 1.2 * k,
                                               "coupling_stiffness": kc}) for kc in (5.0, 60.0, 300.0)]
    for key, x in cases:
        p = np.array([MODELS[key].compute(x | {"frequency": float(f)})["harvested_power"] for f in fs])
        total = float(np.sum(0.5 * (p[1:] + p[:-1]) * np.diff(fs)))
        assert total == pytest.approx(expected, rel=0.01), key


# ---------------------------------------------------------------- stage 2: harvesting may slow the vibration

M2, F2, CM2, C02 = 0.01, 0.00785, 0.05, 50e-9
K2 = M2 * (2 * math.pi * 50) ** 2
ZETA2 = CM2 / (2 * math.sqrt(K2 * M2))
LIMIT2 = F2 * F2 / (8 * CM2)


def _cx(k2_over_zeta, **kw):
    alpha = math.sqrt(k2_over_zeta * ZETA2 * K2 * C02)
    return {"mass": M2, "stiffness": K2, "mechanical_damping": CM2, "drive_force": F2, "frequency": 50.0,
            "force_factor": alpha, "clamped_capacitance": C02, "inversion_factor": 0.8} | kw


def _best(key, x):
    if key == "piezo_coupled_sece":
        return MODELS[key].compute(x)["power"]
    return max(MODELS[key].compute(x | {"load_resistance": float(r)})["power"] for r in np.geomspace(1e3, 1e8, 300))


def test_circuit_action_reduces_to_open_and_short_circuit_and_conserves_energy():
    kn, cn, _ = hv.harmonic_coefficients("standard", 1e9)
    assert kn == pytest.approx(1, abs=1e-6) and cn == pytest.approx(0, abs=1e-6)   # open: stiffening alpha^2 / C0
    kn, cn, _ = hv.harmonic_coefficients("standard", 1e-9)
    assert kn == pytest.approx(0, abs=1e-6) and cn == pytest.approx(0, abs=1e-6)   # short circuit: no action
    for rho in (0.05, 0.7, math.pi / 2, 4.0, 60.0):
        _, cn, s = hv.harmonic_coefficients("standard", rho)
        assert 2 * s * s / (rho * cn) == pytest.approx(1, rel=1e-9)               # all drawn power is delivered
        g = 0.65
        _, cn, s = hv.harmonic_coefficients("sshi", rho, g)
        assert (2 * s * s / rho + s * s * (1 - g * g) / math.pi) / cn == pytest.approx(1, rel=1e-9)  # + switching loss


@pytest.mark.parametrize("mode,coupled,fixed", [("standard", "piezo_coupled_standard", "piezo_standard"),
                                                 ("sshi", "piezo_coupled_sshi_parallel", "piezo_sshi_parallel"),
                                                 ("sece", "piezo_coupled_sece", "piezo_sece")])
def test_coupled_model_equals_the_fixed_amplitude_formula_at_the_amplitude_it_finds(mode, coupled, fixed):
    x = _cx(2.0, load_resistance=2.2e5)
    y = MODELS[coupled].compute(x)
    at_u0 = MODELS[fixed].compute(x | {"displacement_amplitude": y["displacement_amplitude"]})["power"]
    assert y["power"] == pytest.approx(at_u0, rel=1e-9)


def test_weak_coupling_recovers_the_textbook_gains():
    # Lefeuvre et al. 2006 (fixed amplitude): SECE 4 x, parallel SSHI 2 / (1 - gamma) x the plain rectifier's best
    x = _cx(1e-4)
    std = _best("piezo_coupled_standard", x)
    assert _best("piezo_coupled_sece", x) / std == pytest.approx(4, rel=0.01)
    assert _best("piezo_coupled_sshi_parallel", x) / std == pytest.approx(2 / (1 - 0.8), rel=0.02)
    free = F2 / (CM2 * 2 * math.pi * 50)
    assert MODELS["piezo_coupled_sece"].compute(x)["displacement_amplitude"] == pytest.approx(free, rel=1e-3)


def test_strong_coupling_reproduces_the_published_behaviour():
    x = _cx(20.0)
    std, sshi, sece = (_best(k, x) for k in ("piezo_coupled_standard", "piezo_coupled_sshi_parallel",
                                               "piezo_coupled_sece"))
    assert std >= 0.95 * LIMIT2              # Shu & Lien 2006: a strongly coupled harvester nears the maximum
    assert sshi == pytest.approx(std, rel=0.05)   # Shu, Lien & Wu 2007: ideal SSHI ~ standard when strongly coupled
    assert sece < 0.5 * std                  # Tang & Yang 2011: SECE loses power at resonance when coupling matters


def test_no_circuit_or_coupling_beats_the_source_limit():
    rng = np.random.default_rng(7)
    for _ in range(300):
        x = _cx(float(10 ** rng.uniform(-2, 1.5)), frequency=float(rng.uniform(40, 65)),
                load_resistance=float(10 ** rng.uniform(3, 8)), inversion_factor=float(rng.uniform(0, 0.95)))
        for key in ("piezo_coupled_standard", "piezo_coupled_sshi_parallel", "piezo_coupled_sece"):
            y = MODELS[key].compute(x)
            assert 0 < y["power"] <= LIMIT2 * (1 + 1e-9) and y["efficiency"] < 1


@pytest.mark.parametrize("key", ["piezo_coupled_standard", "piezo_coupled_sshi_parallel", "piezo_coupled_sece"])
def test_time_domain_simulation_confirms_the_harmonic_balance(key):
    r = engine.run(key, _cx(2.5, load_resistance=1e5), mc=False).models[0]
    assert r.valid and all(c["ok"] is not False for c in r.checks), r.checks
