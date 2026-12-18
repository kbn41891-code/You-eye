"""The growing model library (lab/library), each model checked against a published or independently known value."""
import math

import pytest

from lab import engine
from lab.library.fluids import colebrook
from lab.models import MODELS


def _model(r, key):
    return next(m for m in r.models if m.model == key)


def test_every_model_declares_source_checks_and_si_units():
    from lab import units
    for m in MODELS.values():
        assert m.source and m.assumptions and m.equations, m.key
        for name, (si, _) in m.inputs.items():
            assert si in units.UNITS or si in ("mol",), f"{m.key}.{name}: unit {si} unknown"


def test_cantilever_handbook_case_and_shear_correction():
    # Gere & Goodno Table G-1 case 4: delta = F L^3 / 3EI. F = 1 kN, L = 2 m, 50 x 100 mm steel -> 3.2 mm, 24 MPa
    raw = {"length": 2.0, "width": {"value": 50, "unit": "mm"}, "depth": {"value": 100, "unit": "mm"},
           "youngs_modulus": {"value": 200, "unit": "GPa"}, "load": {"value": 1, "unit": "kN"},
           "yield_strength": {"material": "steel", "property": "yield_strength"}, "poisson": 0.29}
    r = engine.run("cantilever", raw, mc=False)
    eb = _model(r, "cantilever_euler_bernoulli")
    assert eb.outputs["tip_deflection"]["value"] == pytest.approx(3.2e-3, rel=1e-9)
    assert eb.outputs["max_stress"]["value"] == pytest.approx(24e6, rel=1e-9)
    assert eb.valid
    ti = _model(r, "cantilever_timoshenko")
    assert 0 < ti.outputs["tip_deflection"]["value"] / eb.outputs["tip_deflection"]["value"] - 1 < 0.01
    short = engine.run("cantilever", raw | {"length": 0.3, "load": {"value": 100, "unit": "kN"}}, mc=False)
    sb = _model(short, "cantilever_euler_bernoulli")
    assert not sb.valid   # span/depth 3 and above yield: both flagged


def test_oscillator_period_energy_and_damping_flag():
    raw = {"mass": 1.0, "stiffness": 4 * math.pi ** 2, "amplitude": 0.1, "time": 2.3, "damping": 0.5}
    r = engine.run("oscillator", raw, mc=False)
    und, dmp = _model(r, "oscillator_undamped"), _model(r, "oscillator_damped")
    assert und.outputs["period"]["value"] == pytest.approx(1.0)
    zeta = 0.5 / (2 * 2 * math.pi)
    assert dmp.outputs["period"]["value"] == pytest.approx(1 / math.sqrt(1 - zeta ** 2))
    assert all(c["ok"] is not False for c in dmp.checks)
    assert not und.valid   # zeta ~0.04 > 0.01
    over = engine.run("oscillator_damped", raw | {"damping": 50.0}, mc=False)
    assert not over.models[0].ran and "not oscillating" in over.models[0].error


def test_wall_resistances_sum_and_films_matter():
    raw = {"thickness": 0.2, "conductivity": 0.7, "area": 10.0, "t_inside": {"value": 20, "unit": "degC"},
           "t_outside": {"value": 0, "unit": "degC"}, "h_inside": 8.0, "h_outside": 25.0}
    r = engine.run("wall_heat", raw, mc=False)
    assert _model(r, "wall_conduction").outputs["heat_flow"]["value"] == pytest.approx(700)
    films = _model(r, "wall_with_films")
    assert films.outputs["heat_flow"]["value"] == pytest.approx(20 / (1 / 80 + 0.2 / 7 + 1 / 250))
    assert films.valid and not _model(r, "wall_conduction").valid


def test_radiative_cooling_reduces_to_newton_cooling_without_radiation():
    copper = {k: {"material": "copper", "property": k} for k in ("density", "specific_heat", "conductivity")}
    raw = copper | {"radius": {"value": 1, "unit": "cm"}, "h": 10.0, "t_initial": 353.15, "t_ambient": 293.15,
                    "time": 600.0}
    base = MODELS["lumped_cooling"].compute({**{k: v for k, v in {
        "density": 8960, "specific_heat": 385, "conductivity": 398}.items()}, "radius": 0.01, "h": 10.0,
        "t_initial": 353.15, "t_ambient": 293.15, "time": 600.0})
    r = engine.run("lumped_cooling_radiation", raw | {"emissivity": 0.0}, mc=False)
    assert r.models[0].outputs["temperature"]["value"] == pytest.approx(base["temperature"], rel=1e-7)
    hot = engine.run("lumped_cooling_radiation", raw | {"emissivity": 0.9}, mc=False).models[0]
    assert hot.outputs["temperature"]["value"] < base["temperature"] and hot.valid


def test_pipe_flow_against_moody_chart_and_laminar_agreement():
    # Moody / Colebrook: smooth Re 1e5 -> f = 0.0180; eps/D = 0.001, Re 1e5 -> f = 0.0222 (White, Fig. 6.13)
    assert colebrook(1e5, 0.0) == pytest.approx(0.0180, abs=2e-4)
    assert colebrook(1e5, 0.001) == pytest.approx(0.0222, abs=3e-4)
    lam = {"diameter": {"value": 2, "unit": "mm"}, "length": 1.0, "flow_rate": {"value": 0.05, "unit": "L/min"},
           "fluid_density": {"material": "water", "property": "density"},
           "fluid_viscosity": {"material": "water", "property": "viscosity"}, "roughness": {"value": 1.5, "unit": "um"}}
    r = engine.run("pipe_flow", lam, mc=False)
    hp, dw = _model(r, "pipe_hagen_poiseuille"), _model(r, "pipe_darcy_weisbach")
    assert hp.outputs["pressure_drop"]["value"] == pytest.approx(dw.outputs["pressure_drop"]["value"], rel=1e-9)
    turb = engine.run("pipe_flow", lam | {"flow_rate": {"value": 5, "unit": "L/min"}, "diameter": {"value": 20, "unit": "mm"}}, mc=False)
    assert not _model(turb, "pipe_hagen_poiseuille").valid and _model(turb, "pipe_darcy_weisbach").valid


def test_gps_orbit_period_is_half_a_sidereal_day():
    # GPS semi-major axis 26 560 km; period 11 h 58 min = 43 082 s (half a sidereal day)
    r = engine.run("orbit", {"gm": {"constant": "GM_earth"}, "body_radius": {"constant": "R_earth"},
                             "altitude": {"value": 26560 - 6371, "unit": "km"}}, mc=False)
    assert r.models[0].outputs["period"]["value"] == pytest.approx(43082, rel=1e-3)


def test_solenoid_finite_length_correction():
    r = engine.run("solenoid_field", {"turns": 1000.0, "current": 2.0, "length": 1.0, "radius": {"value": 1, "unit": "cm"}}, mc=False)
    ideal, fin = _model(r, "solenoid_ideal"), _model(r, "solenoid_finite")
    assert ideal.outputs["field_center"]["value"] == pytest.approx(4 * math.pi * 1e-7 * 2000, rel=1e-6)
    assert ideal.valid
    short = engine.run("solenoid_field", {"turns": 100.0, "current": 1.0, "length": 0.02, "radius": 0.02}, mc=False)
    assert not _model(short, "solenoid_ideal").valid
    assert _model(short, "solenoid_finite").outputs["field_center"]["value"] == pytest.approx(
        4e-7 * math.pi * 100 / math.sqrt(0.02 ** 2 + 4 * 0.02 ** 2), rel=1e-6)


def test_arrhenius_ten_degree_rule():
    # Ea = 50 kJ/mol near room temperature roughly doubles the rate per 10 K (the classic rule of thumb)
    f = MODELS["arrhenius_first_order"].compute
    x = {"pre_exponential": 1e10, "activation_energy": 50e3, "time": 1.0}
    ratio = f(x | {"temperature": 310.0})["rate_constant"] / f(x | {"temperature": 300.0})["rate_constant"]
    assert ratio == pytest.approx(1.909, abs=0.005)


def test_iceberg_floats_about_90_percent_submerged():
    r = engine.run("flotation", {"object_density": {"material": "ice", "property": "density"},
                                 "fluid_density": {"material": "seawater", "property": "density"}})
    out = r.models[0].outputs["submerged_fraction"]
    assert out["value"] == pytest.approx(0.8946, abs=1e-3) and out["std_mc"] > 0


def test_column_aisc_transition_slenderness_and_euler_johnson_tangency():
    # AISC ASD 9th ed. (1989), Chapter E: C_c = sqrt(2 pi^2 E / F_y) = 126.1 for A36 (F_y 36 ksi, E 29 000 ksi)
    col = {"length": 3.0, "effective_length_factor": 1.0, "area": {"value": 50, "unit": "cm^2"},
           "second_moment": {"value": 400, "unit": "cm^4"}, "youngs_modulus": {"value": 29000, "unit": "ksi"},
           "yield_strength": {"value": 36, "unit": "ksi"}}
    r = engine.run("column_buckling", col, mc=False)
    eu, jo = _model(r, "column_euler"), _model(r, "column_johnson")
    assert eu.outputs["transition_slenderness"]["value"] == pytest.approx(126.1, abs=0.05)
    # Euler: P = pi^2 E I / (K L)^2 (Gere & Goodno eq. 11-15); fixed-free (K = 2) carries a quarter of it
    e = 29000 * 6894.757e3
    assert eu.outputs["critical_load"]["value"] == pytest.approx(math.pi ** 2 * e * 400e-8 / 9, rel=1e-9)
    assert all(c["ok"] for c in eu.checks if c["kind"] == "numerical")
    # r = sqrt(400 / 50) cm = 2.83 cm, KL/r = 106 < 126: intermediate, Euler flagged, Johnson valid and lower
    assert not eu.valid and jo.valid
    assert jo.outputs["critical_load"]["value"] < eu.outputs["critical_load"]["value"]
    # the parabola is tangent to Euler at C_c, where both give F_y / 2
    cc = eu.outputs["transition_slenderness"]["value"]
    at = col | {"length": cc * math.sqrt(400 / 50) / 100}
    ys = {m: MODELS[m].compute({"length": at["length"], "effective_length_factor": 1.0, "area": 50e-4,
                                "second_moment": 400e-8, "youngs_modulus": e, "yield_strength": 36 * 6894.757e3})
          for m in ("column_euler", "column_johnson")}
    for y in ys.values():
        assert y["critical_stress"] == pytest.approx(18 * 6894.757e3, rel=1e-9)
    long = _model(engine.run("column_buckling", col | {"effective_length_factor": 2.0}, mc=False), "column_euler")
    assert long.valid and not _model(engine.run("column_buckling", col | {"effective_length_factor": 2.0}, mc=False),
                                     "column_johnson").valid


def test_counterflow_effectiveness_table_values_and_amtd_bias():
    from lab.library.heat_exchangers import counterflow_effectiveness
    # Kays & London / Incropera Table 11.3: counterflow, C_r = 1, NTU = 1 -> eps = 0.5; C_r = 0 -> 1 - exp(-NTU)
    assert counterflow_effectiveness(1.0, 1.0) == pytest.approx(0.5)
    assert counterflow_effectiveness(2.0, 0.0) == pytest.approx(1 - math.exp(-2))
    assert counterflow_effectiveness(2.0, 0.5) == pytest.approx(0.7746, abs=1e-4)   # Incropera Table 11.3 relation
    hx = {"ua": 2000.0, "t_hot_in": {"value": 100, "unit": "degC"}, "t_cold_in": {"value": 20, "unit": "degC"},
          "c_hot": 1000.0, "c_cold": 1000.0}
    r = engine.run("heat_exchanger", hx, mc=False)
    ntu, am = _model(r, "hx_counterflow_entu"), _model(r, "hx_counterflow_amtd")
    # balanced counterflow: end differences equal, so arithmetic mean = log mean and both give eps = 2/3
    assert ntu.outputs["heat_flow"]["value"] == pytest.approx(80000 * 2 / 3, rel=1e-9)
    assert am.outputs["heat_flow"]["value"] == pytest.approx(ntu.outputs["heat_flow"]["value"], rel=1e-9)
    assert ntu.valid and am.valid
    skew = engine.run("heat_exchanger", hx | {"c_cold": 4000.0, "ua": 3000.0}, mc=False)
    n2, a2 = _model(skew, "hx_counterflow_entu"), _model(skew, "hx_counterflow_amtd")
    assert n2.valid and not a2.valid
    assert a2.outputs["heat_flow"]["value"] > n2.outputs["heat_flow"]["value"]


def test_wire_heating_copper_resistivity_and_runaway():
    from lab.library.joule import resistance_at
    # CRC Handbook, electrical resistivity of pure copper: 1.725 uohm cm at 300 K, 2.402 at 400 K (ratio 1.3925);
    # the linear 0.00393/K model referred to 20 degC must reproduce it within ~1 %
    ratio = resistance_at(1.0, 3.93e-3, 293.15, 400.0) / resistance_at(1.0, 3.93e-3, 293.15, 300.0)
    assert ratio == pytest.approx(2.402 / 1.725, rel=0.01)
    wire = {"current": 10.0, "resistance": 0.05, "h": 15.0, "area": {"value": 50, "unit": "cm^2"},
            "t_ambient": {"value": 20, "unit": "degC"}, "t_ref": {"value": 20, "unit": "degC"},
            "temp_coeff_resistance": {"material": "copper", "property": "temp_coeff_resistance"}}
    r = engine.run("wire_heating", wire, mc=False)
    const, lin = _model(r, "wire_joule_constant_r"), _model(r, "wire_joule_linear_r")
    assert const.outputs["temperature"]["value"] == pytest.approx(293.15 + 5 / 0.075, rel=1e-12)
    dt = 5 / (0.075 - 5 * 3.93e-3)   # analytic fixed point of I^2 R0 (1 + a dT) = h A dT
    assert lin.outputs["temperature"]["value"] == pytest.approx(293.15 + dt, rel=1e-12)
    assert lin.valid and not const.valid   # resistance rises ~35 %: the constant-R answer is flagged
    flat = engine.run("wire_heating", wire | {"temp_coeff_resistance": 0.0}, mc=False)
    assert _model(flat, "wire_joule_linear_r").outputs["temperature"]["value"] == pytest.approx(
        _model(flat, "wire_joule_constant_r").outputs["temperature"]["value"], rel=1e-12)
    hot = engine.run("wire_joule_linear_r", wire | {"current": 20.0}, mc=False).models[0]
    assert not hot.ran and "runaway" in hot.error


def test_heat_engines_against_curzon_ahlborn_table():
    # Curzon & Ahlborn, Am. J. Phys. 43, 22 (1975), Table I: West Thurrock coal plant (UK), T_c 25 degC,
    # T_h 565 degC: Carnot 0.64, max-power 0.40, observed 0.36; Larderello geothermal (80 / 250 degC): 0.32, 0.175, 0.16
    for tc, th, carnot, ca in [(25, 565, 0.64, 0.40), (80, 250, 0.32, 0.175)]:
        r = engine.run("heat_engine_efficiency", {"t_cold": {"value": tc, "unit": "degC"},
                                                  "t_hot": {"value": th, "unit": "degC"},
                                                  "heat_input": {"value": 1, "unit": "MW"}}, mc=False)
        c, m = _model(r, "engine_carnot"), _model(r, "engine_curzon_ahlborn")
        assert c.outputs["efficiency"]["value"] == pytest.approx(carnot, abs=0.006)
        assert m.outputs["efficiency"]["value"] == pytest.approx(ca, abs=0.006)
        assert c.valid and m.valid
        assert c.outputs["entropy_generation"]["value"] == pytest.approx(0, abs=1e-9)   # reversible
        assert m.outputs["entropy_generation"]["value"] > 0
    cold = engine.run("engine_carnot", {"t_cold": 300.0, "t_hot": 290.0, "heat_input": 1.0}, mc=False).models[0]
    assert not cold.ran


def test_fresnel_glass_four_percent_brewster_and_critical_angle():
    from lab.library.optics import fresnel_rs_rp
    # Hecht, Optics, sec. 4.6: air-glass (n = 1.5) at normal incidence reflects 4 %
    r = engine.run("reflectance", {"n_incident": 1.0, "n_transmitted": 1.5, "incidence_angle": 0.0}, mc=False)
    for m in r.models:
        assert m.outputs["reflectance"]["value"] == pytest.approx(0.04, rel=1e-9) and m.valid
    # Brewster (1815): tan(theta_B) = n2 / n1 -> 56.31 deg, p-polarised reflectance vanishes
    rs, rp, _ = fresnel_rs_rp(1.0, 1.5, math.atan(1.5))
    assert rp == pytest.approx(0, abs=1e-15) and rs == pytest.approx(0.1479, abs=1e-4)
    oblique = engine.run("reflectance", {"n_incident": 1.0, "n_transmitted": 1.5,
                                         "incidence_angle": {"value": 70, "unit": "deg"}}, mc=False)
    assert not _model(oblique, "reflectance_normal").valid and _model(oblique, "reflectance_fresnel").valid
    # glass to air: critical angle asin(1/1.5) = 41.81 deg; beyond it everything is reflected
    assert fresnel_rs_rp(1.5, 1.0, math.radians(41.7))[0] < 1
    tir = engine.run("reflectance_fresnel", {"n_incident": 1.5, "n_transmitted": 1.0,
                                             "incidence_angle": {"value": 42, "unit": "deg"}}, mc=False).models[0]
    assert tir.outputs["reflectance"]["value"] == 1.0 and tir.valid


def test_lc_resonance_and_rlc_energy_balance():
    # f0 = 1 / (2 pi sqrt(LC)): 1 mH with 1 uF rings at 5.033 kHz (Halliday, Resnick & Walker, ch. 31)
    raw = {"inductance": {"value": 1, "unit": "mH"}, "capacitance": {"value": 1, "unit": "uF"}, "v0": 10.0,
           "time": {"value": 1, "unit": "ms"}, "resistance": 2.0}
    r = engine.run("lc_circuit", raw, mc=False)
    lc, rlc = _model(r, "circuit_lc_ideal"), _model(r, "circuit_rlc_series")
    assert lc.outputs["resonant_frequency"]["value"] == pytest.approx(5032.92, abs=0.01)
    # Q = sqrt(L/C) / R = 31.6 / 2 = 15.8; damped frequency w0 sqrt(1 - 1/(4Q^2))
    assert rlc.outputs["quality_factor"]["value"] == pytest.approx(math.sqrt(1e3) / 2)
    assert rlc.outputs["resonant_frequency"]["value"] == pytest.approx(
        5032.92 * math.sqrt(1 - 1 / (4 * 250)), abs=0.01)
    assert rlc.valid and all(c["ok"] for c in rlc.checks if c["kind"] in ("conservation", "numerical"))
    assert not lc.valid   # envelope after 1 ms: exp(-1000 * 1e-3) = 37 %
    low = engine.run("lc_circuit", raw | {"resistance": 0.001}, mc=False)
    assert _model(low, "circuit_lc_ideal").valid   # envelope exp(-0.5 * 1e-3) = 99.95 %
    over = engine.run("circuit_rlc_series", raw | {"resistance": 100.0}, mc=False).models[0]
    assert not over.ran and "not oscillating" in over.error


def test_speed_of_sound_laplace_matches_measurement_newton_does_not():
    # measured: 331.29 m/s in dry air at 0 degC (Cramer, J. Acoust. Soc. Am. 93, 2510, 1993); Newton's isothermal
    # formula is the historical ~15 % underestimate (280 m/s) that Laplace corrected with sqrt(gamma)
    air = {k: {"material": "air", "property": k} for k in ("molar_mass", "heat_capacity_ratio", "thermal_diffusivity")}
    r = engine.run("speed_of_sound", air | {"temperature": {"value": 0, "unit": "degC"},
                                            "frequency": {"value": 1, "unit": "kHz"}}, mc=False)
    nw, lp = _model(r, "sound_newton_isothermal"), _model(r, "sound_laplace_adiabatic")
    assert lp.outputs["speed"]["value"] == pytest.approx(331.29, rel=1e-3) and lp.valid
    assert nw.outputs["speed"]["value"] == pytest.approx(280.0, abs=0.5) and not nw.valid


def test_wind_betz_limit_and_momentum_breakdown():
    # Betz (1920); Burton et al., Wind Energy Handbook sec. 3.2: Cp_max = 16/27 at a = 1/3, Ct = 8/9 there
    raw = {"wind_speed": 10.0, "area": 1.0, "fluid_density": 1.225}
    r = engine.run("wind_turbine_power", raw | {"induction_factor": 1 / 3}, mc=False)
    betz, disc = _model(r, "wind_betz_limit"), _model(r, "wind_actuator_disc")
    assert betz.outputs["power_coefficient"]["value"] == pytest.approx(16 / 27)
    assert betz.outputs["power"]["value"] == pytest.approx(16 / 27 * 0.5 * 1.225 * 1000)   # 363 W per m^2
    assert betz.outputs["thrust"]["value"] == pytest.approx(8 / 9 * 0.5 * 1.225 * 100)
    assert disc.outputs["power"]["value"] == pytest.approx(betz.outputs["power"]["value"]) and disc.valid
    f = MODELS["wind_actuator_disc"].compute
    best = max((f(raw | {"induction_factor": a / 1000})["power_coefficient"], a / 1000) for a in range(0, 1001))
    assert best[1] == pytest.approx(1 / 3, abs=1e-3)
    heavy = engine.run("wind_actuator_disc", raw | {"induction_factor": 0.5}, mc=False).models[0]
    assert not heavy.valid


def test_decay_chain_technetium_generator_and_radon_ingrowth():
    # Mo-99 (65.98 h) -> Tc-99m (6.007 h), 87.6 % branching: Tc-99m activity peaks ~23 h after elution and
    # settles near 0.96 of the Mo-99 activity (Cherry, Sorenson & Phelps, Physics in Nuclear Medicine, ch. 5)
    gen = {"parent_half_life": {"value": 65.98, "unit": "h"}, "daughter_half_life": {"value": 6.007, "unit": "h"},
           "branching_ratio": 0.876, "initial_activity": {"value": 10, "unit": "GBq"}}
    f = MODELS["decay_bateman_chain"].compute
    si = {"parent_half_life": 65.98 * 3600, "daughter_half_life": 6.007 * 3600, "branching_ratio": 0.876,
          "initial_activity": 1e10}
    peak = max((f(si | {"time": m * 60.0})["daughter_activity"], m / 60) for m in range(0, 48 * 60))
    assert peak[1] == pytest.approx(23, abs=0.5)
    late = engine.run("radioactive_decay", gen | {"time": {"value": 72, "unit": "h"}}, mc=False)
    ch = _model(late, "decay_bateman_chain")
    ratio = ch.outputs["daughter_activity"]["value"] / ch.outputs["parent_activity"]["value"]
    assert ratio == pytest.approx(0.96, abs=0.01) and ch.valid
    assert not _model(late, "decay_parent_only").valid
    # Ra-226 (1600 y) -> Rn-222 (3.8235 d) in a sealed source: after 30 days radon is in secular equilibrium
    ra = {"parent_half_life": {"value": 1600, "unit": "y"}, "daughter_half_life": {"value": 3.8235, "unit": "day"},
          "branching_ratio": 1.0, "initial_activity": {"value": 1, "unit": "Ci"}, "time": {"value": 30, "unit": "day"}}
    r = engine.run("radioactive_decay", ra, mc=False)
    rn = _model(r, "decay_bateman_chain")
    # secular-equilibrium ingrowth 1 - 2^(-t / T_Rn); exact Bateman differs by l_Ra / l_Rn ~ 7e-6
    assert rn.outputs["daughter_activity"]["value"] / rn.outputs["parent_activity"]["value"] == pytest.approx(
        1 - 2 ** (-30 / 3.8235), rel=2e-5)
    assert all(c["ok"] for c in rn.checks if c["kind"] == "numerical")
