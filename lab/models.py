"""Physical models with declared inputs, checked assumptions, conservation checks and sources.

A model is never just an equation: it carries the conditions under which the equation holds. `check_assumptions`
evaluates each condition on the actual inputs and outputs, so a report can say "the small-angle formula is
outside its range here (amplitude 40 deg, error 3 %)" instead of silently returning a number.

Competing models for the same question share a `question` key; the engine runs all of them and reports the
spread as model uncertainty (preserving every hypothesis rather than picking one quietly).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from .constants import CONSTANTS, VAN_DER_WAALS
from .solvers import agm, integrate

G = CONSTANTS["g_n"].value


@dataclass
class Check:
    """One assumption or conservation test on a computed case."""
    name: str
    ok: bool | None  # None: cannot be checked from the given inputs (a missing variable)
    detail: str
    kind: str = "assumption"  # assumption | conservation | numerical


@dataclass
class Model:
    key: str
    question: str            # models answering the same question compete
    domain: str
    title: str
    equations: str
    inputs: dict[str, tuple[str, str]]   # name -> (SI unit, meaning)
    outputs: dict[str, str]              # name -> SI unit
    compute: Callable[[dict], dict]
    checks: Callable[[dict, dict], list[Check]]
    assumptions: list[str]
    source: str
    cost: str = "analytic"   # analytic | numerical (drives Monte Carlo sample counts)
    params: dict = field(default_factory=dict)


MODELS: dict[str, Model] = {}
POSITIVE_INPUTS: set[str] = set()   # inputs that cannot be negative (Monte Carlo reflects them at zero)


def register(m: Model) -> Model:
    MODELS[m.key] = m
    return m


# ---------------------------------------------------------------- pendulum (mechanics)
def _pend_small(x):
    return {"period": 2 * math.pi * math.sqrt(x["length"] / x["g"])}


def _pend_exact(x):
    t0 = 2 * math.pi * math.sqrt(x["length"] / x["g"])
    return {"period": t0 / agm(1.0, math.cos(x["amplitude"] / 2))}


def _pend_checks_small(x, y):
    exact = _pend_exact(x)["period"]
    err = abs(y["period"] - exact) / exact
    return [Check("small amplitude (sin(theta) ~ theta)", err < 0.005,
                  f"amplitude {math.degrees(x['amplitude']):.1f} deg -> formula error {err * 100:.2f} % vs exact")]


def _pend_checks_exact(x, y):
    return [Check("amplitude below 180 deg", abs(x["amplitude"]) < math.pi,
                  f"amplitude {math.degrees(x['amplitude']):.1f} deg")]


_PEND_COMMON = ["point mass on a massless, inextensible string", "no air drag or pivot friction",
                "uniform gravity", "planar motion"]
register(Model(
    "pendulum_small_angle", "pendulum_period", "mechanics", "Simple pendulum, small-angle approximation",
    "T = 2*pi*sqrt(L/g)", {"length": ("m", "string length to centre of mass"), "g": ("m/s^2", "gravity"),
                           "amplitude": ("rad", "release angle")},
    {"period": "s"}, _pend_small, _pend_checks_small, _PEND_COMMON + ["sin(theta) ~ theta"],
    "any introductory mechanics text, e.g. Halliday, Resnick & Walker, Fundamentals of Physics, ch. 15"))
register(Model(
    "pendulum_exact", "pendulum_period", "mechanics", "Simple pendulum, exact (elliptic integral)",
    "T = 2*pi*sqrt(L/g) / AGM(1, cos(theta0/2))",
    {"length": ("m", "string length to centre of mass"), "g": ("m/s^2", "gravity"),
     "amplitude": ("rad", "release angle")},
    {"period": "s"}, _pend_exact, _pend_checks_exact, _PEND_COMMON,
    "complete elliptic integral of the first kind via the arithmetic-geometric mean; Carvalhaes & Suppes, "
    "Am. J. Phys. 76, 1150 (2008)"))


# ---------------------------------------------------------------- projectile with quadratic drag (mechanics + fluids)
def _proj_vacuum(x):
    v, a, h = x["speed"], x["angle"], x["height"]
    vx, vy = v * math.cos(a), v * math.sin(a)
    tf = (vy + math.sqrt(vy * vy + 2 * x["g"] * h)) / x["g"]
    return {"range": vx * tf, "flight_time": tf, "max_height": h + vy * vy / (2 * x["g"]),
            "impact_speed": math.sqrt(v * v + 2 * x["g"] * h)}


def _proj_drag(x, rtol=1e-7):
    m, r, rho, cd, g = x["mass"], x["radius"], x["fluid_density"], x["drag_coefficient"], x["g"]
    k = 0.5 * rho * cd * math.pi * r * r / m  # drag deceleration per (m/s)^2

    def f(t, s):
        _, _, vx, vy, _ = s
        sp = math.hypot(vx, vy)
        return np.array([vx, vy, -k * sp * vx, -g - k * sp * vy, m * k * sp ** 3])  # last: work done by drag

    v, a = x["speed"], x["angle"]
    y0 = [0.0, x["height"], v * math.cos(a), v * math.sin(a), 0.0]
    t_scale = 2 * v / g + math.sqrt(2 * max(x["height"], 1e-9) / g)

    def q(sol):
        ye = sol.y_event if sol.y_event is not None else sol.y[-1]
        return {"range": float(ye[0]), "flight_time": float(sol.t_event or sol.t[-1]),
                "max_height": float(sol.y[:, 1].max())}

    res = integrate(f, y0, 10 * t_scale, t_scale / 200, q, event=lambda t, s: s[1], rtol=rtol)
    sol = res.solution
    ye = sol.y_event if sol.y_event is not None else sol.y[-1]
    e0 = 0.5 * m * v * v + m * g * x["height"]
    e_end = 0.5 * m * (ye[2] ** 2 + ye[3] ** 2) + m * g * ye[1] + ye[4]
    out = q(sol) | {"impact_speed": math.hypot(ye[2], ye[3]),
                    "_energy_residual": float(abs(e_end - e0) / e0), "_numerical_error": max(res.error_estimate.values()),
                    "_converged": res.converged, "_hit_ground": sol.t_event is not None,
                    "_reynolds_launch": 2 * r * v * rho / x["fluid_viscosity"]}
    return out


def _proj_checks_vacuum(x, y):
    if not all(k in x for k in ("mass", "radius", "fluid_density", "fluid_viscosity", "drag_coefficient")):
        return [Check("drag negligible", None, "not checkable: needs mass, radius, air density/viscosity, Cd")]
    drag = _proj_drag(x, rtol=1e-6)
    err = abs(y["range"] - drag["range"]) / drag["range"]
    return [Check("drag negligible", bool(err < 0.01),
                  f"with drag the range is {drag['range']:.4g} m; ignoring drag overstates it by {err * 100:.1f} %")]


def _proj_checks_drag(x, y):
    re = y["_reynolds_launch"]
    return [
        Check("quadratic drag regime (1e3 < Re < 2e5, constant Cd)", 1e3 < re < 2e5,
              f"Reynolds number at launch {re:.3g}; Cd falls sharply above ~2e5 (drag crisis) and the drag "
              "becomes linear below ~1"),
        Check("energy conserved (KE + PE + drag work)", bool(y["_energy_residual"] < 1e-6),
              f"relative residual {y['_energy_residual']:.2e}", "conservation"),
        Check("integration converged", y["_converged"],
              f"step-halving error estimate {y['_numerical_error']:.2e}", "numerical"),
        Check("projectile landed", y["_hit_ground"], "ground reached within the simulated time", "numerical"),
    ]


_PROJ_IN = {"speed": ("m/s", "launch speed"), "angle": ("rad", "launch angle above horizontal"),
            "height": ("m", "launch height above landing level"), "g": ("m/s^2", "gravity")}
_PROJ_OUT = {"range": "m", "flight_time": "s", "max_height": "m", "impact_speed": "m/s"}
register(Model(
    "projectile_vacuum", "projectile", "mechanics", "Projectile without air resistance",
    "x(t) = v cos(a) t;  y(t) = h + v sin(a) t - g t^2 / 2", _PROJ_IN, _PROJ_OUT, _proj_vacuum,
    _proj_checks_vacuum, ["no air resistance", "uniform gravity", "flat ground", "no spin or lift"],
    "Halliday, Resnick & Walker, Fundamentals of Physics, ch. 4",
    params={"also_needs": ["mass", "radius", "fluid_density", "fluid_viscosity", "drag_coefficient"]}))
register(Model(
    "projectile_quadratic_drag", "projectile", "mechanics+fluids", "Projectile with quadratic air drag (sphere)",
    "m dv/dt = -m g y_hat - (1/2) rho Cd A |v| v;  solved with RK4 + step halving",
    _PROJ_IN | {"mass": ("kg", "projectile mass"), "radius": ("m", "sphere radius"),
                "fluid_density": ("kg/m^3", "air density"), "fluid_viscosity": ("Pa*s", "air viscosity"),
                "drag_coefficient": ("1", "drag coefficient (smooth sphere ~0.47)")},
    _PROJ_OUT, _proj_drag, _proj_checks_drag,
    ["sphere, no spin (no Magnus lift)", "constant Cd (quadratic regime)", "still air", "uniform gravity",
     "flat ground"],
    "drag equation: Batchelor, An Introduction to Fluid Dynamics (1967); smooth-sphere Cd ~0.47: Hoerner, "
    "Fluid-Dynamic Drag (1965)", cost="numerical"))


# ---------------------------------------------------------------- sphere settling in a fluid (fluids)
def _stokes(x):
    d_rho = x["sphere_density"] - x["fluid_density"]
    v = 2 * d_rho * x["g"] * x["radius"] ** 2 / (9 * x["fluid_viscosity"])
    return {"terminal_velocity": v, "reynolds": 2 * x["radius"] * abs(v) * x["fluid_density"] / x["fluid_viscosity"]}


def _cd_schiller_naumann(re):
    return 24 / re * (1 + 0.15 * re ** 0.687) if re < 1000 else 0.44


def _settle_general(x):
    d_rho = x["sphere_density"] - x["fluid_density"]
    r, rho, mu, g = x["radius"], x["fluid_density"], x["fluid_viscosity"], x["g"]
    sign = 1 if d_rho >= 0 else -1

    def residual(v):  # buoyant weight - drag, per unit volume of sphere
        re = 2 * r * v * rho / mu
        return abs(d_rho) * g - 0.75 * _cd_schiller_naumann(max(re, 1e-12)) * rho * v * v / (2 * r)

    lo, hi = 1e-15, max(_stokes(x)["terminal_velocity"] * sign, 1e-12)  # drag >= Stokes drag, so v <= v_Stokes
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if residual(mid) > 0 else (lo, mid)
    v = sign * math.sqrt(lo * hi)
    return {"terminal_velocity": v, "reynolds": 2 * r * abs(v) * rho / mu}


def _stokes_checks(x, y):
    return [Check("creeping flow (Re < 0.1 for <2 % error; ~10 % at Re = 1)", y["reynolds"] < 0.1,
                  f"Re = {y['reynolds']:.3g}"),
            Check("container far wider than sphere (wall effect ignored)", None,
                  "not checkable without container size: list it as a missing variable", "assumption")]


def _settle_checks(x, y):
    return [Check("Schiller-Naumann correlation range (Re < 800; Newton Cd 0.44 to 2e5)", y["reynolds"] < 2e5,
                  f"Re = {y['reynolds']:.3g}")]


_SETTLE_IN = {"radius": ("m", "sphere radius"), "sphere_density": ("kg/m^3", "sphere density"),
              "fluid_density": ("kg/m^3", "fluid density"), "fluid_viscosity": ("Pa*s", "fluid viscosity"),
              "g": ("m/s^2", "gravity")}
register(Model(
    "settling_stokes", "settling", "fluids", "Sphere settling, Stokes' law",
    "v = 2 (rho_s - rho_f) g r^2 / (9 mu)", _SETTLE_IN, {"terminal_velocity": "m/s", "reynolds": "1"},
    _stokes, _stokes_checks, ["creeping flow", "rigid smooth sphere", "unbounded fluid", "steady state"],
    "Stokes (1851); Batchelor, An Introduction to Fluid Dynamics, sec. 4.9"))
register(Model(
    "settling_schiller_naumann", "settling", "fluids", "Sphere settling, Schiller-Naumann drag",
    "(rho_s - rho_f) g = (3/4) Cd(Re) rho_f v^2 / (2 r);  Cd = 24/Re (1 + 0.15 Re^0.687), 0.44 for Re > 1000",
    _SETTLE_IN, {"terminal_velocity": "m/s", "reynolds": "1"}, _settle_general, _settle_checks,
    ["rigid smooth sphere", "unbounded fluid", "steady state", "empirical Cd correlation (~5 % scatter)"],
    "Schiller & Naumann, Z. Ver. Dtsch. Ing. 77, 318 (1933); Clift, Grace & Weber, Bubbles, Drops and Particles "
    "(1978)"))


# ---------------------------------------------------------------- RC discharge (electromagnetism)
def _rc(x):
    tau = x["resistance"] * x["capacitance"]
    v = x["v0"] * math.exp(-x["time"] / tau)
    c = x["capacitance"]
    return {"voltage": v, "tau": tau, "energy_dissipated": 0.5 * c * (x["v0"] ** 2 - v ** 2),
            "_energy_stored": 0.5 * c * v ** 2, "_energy_initial": 0.5 * c * x["v0"] ** 2}


def _rc_checks(x, y):
    # independent numeric check: integrate the resistor power V^2/R over time
    n = 4000
    ts = np.linspace(0, x["time"], n + 1)
    p = (x["v0"] * np.exp(-ts / y["tau"])) ** 2 / x["resistance"]
    heat = float(np.sum((p[1:] + p[:-1]) / 2) * (ts[1] - ts[0]))
    resid = abs(heat + y["_energy_stored"] - y["_energy_initial"]) / y["_energy_initial"]
    return [Check("energy conserved (stored + heat in R = initial)", resid < 1e-4,
                  f"relative residual {resid:.1e} (trapezoid integration of V^2/R)", "conservation"),
            Check("ideal components (no leakage, ESR << R)", None,
                  "not checkable from inputs: capacitor leakage and ESR are missing variables")]


register(Model(
    "rc_discharge", "rc_discharge", "electromagnetism", "RC capacitor discharge",
    "V(t) = V0 exp(-t / (R C))", {"resistance": ("ohm", "resistance"), "capacitance": ("F", "capacitance"),
                                  "v0": ("V", "initial voltage"), "time": ("s", "elapsed time")},
    {"voltage": "V", "tau": "s", "energy_dissipated": "J"}, _rc, _rc_checks,
    ["ideal resistor and capacitor", "no capacitor leakage", "lumped circuit (no inductance)"],
    "Kirchhoff's laws; Horowitz & Hill, The Art of Electronics, 3rd ed., sec. 1.4"))


# ---------------------------------------------------------------- lumped cooling (thermodynamics)
def _cool(x):
    r = x["radius"]
    vol, area = 4 / 3 * math.pi * r ** 3, 4 * math.pi * r * r
    tau = x["density"] * x["specific_heat"] * vol / (x["h"] * area)
    t = x["t_ambient"] + (x["t_initial"] - x["t_ambient"]) * math.exp(-x["time"] / tau)
    return {"temperature": t, "tau": tau, "biot": x["h"] * (vol / area) / x["conductivity"],
            "heat_released": x["density"] * vol * x["specific_heat"] * (x["t_initial"] - t)}


def _cool_checks(x, y):
    return [Check("lumped capacitance valid (Biot number < 0.1)", y["biot"] < 0.1, f"Bi = {y['biot']:.3g}"),
            Check("constant h (no radiation, steady convection)", None,
                  "h is usually the least known input; radiation adds ~5-8 W/m^2K near room temperature")]


register(Model(
    "lumped_cooling", "cooling", "thermodynamics", "Newton cooling of a sphere, lumped capacitance",
    "T(t) = T_inf + (T0 - T_inf) exp(-t / tau);  tau = rho c V / (h A)",
    {"radius": ("m", "sphere radius"), "density": ("kg/m^3", "density"), "specific_heat": ("J/kgK", "specific heat"),
     "conductivity": ("W/mK", "thermal conductivity"), "h": ("W/m^2K", "convective heat-transfer coefficient"),
     "t_initial": ("K", "initial temperature"), "t_ambient": ("K", "ambient temperature"), "time": ("s", "elapsed")},
    {"temperature": "K", "tau": "s", "biot": "1", "heat_released": "J"}, _cool, _cool_checks,
    ["uniform temperature inside the body (Bi < 0.1)", "constant h and properties", "constant ambient"],
    "Incropera, DeWitt, Bergman & Lavine, Fundamentals of Heat and Mass Transfer, ch. 5.1-5.2"))


# ---------------------------------------------------------------- gas state (chemistry / thermodynamics)
def _ideal(x):
    return {"pressure": x["moles"] * CONSTANTS["R"].value * x["temperature"] / x["volume"]}


def _vdw(x):
    a, b = VAN_DER_WAALS[x["gas"]]
    n, v, t = x["moles"], x["volume"], x["temperature"]
    return {"pressure": n * CONSTANTS["R"].value * t / (v - n * b) - a * n * n / (v * v)}


def _ideal_checks(x, y):
    if x.get("gas") not in VAN_DER_WAALS:
        return [Check("dilute gas", None, "no van der Waals data for this gas")]
    real = _vdw(x)["pressure"]
    dev = abs(y["pressure"] - real) / abs(real)
    return [Check("ideal behaviour (within 1 % of van der Waals)", dev < 0.01, f"deviation {dev * 100:.2f} %")]


def _vdw_checks(x, y):
    a, b = VAN_DER_WAALS[x["gas"]]
    vm = x["volume"] / x["moles"]
    return [Check("molar volume well above b (no condensed phase)", vm > 3 * b, f"V/n = {vm:.3g} m^3/mol, b = {b:.3g}"),
            _phase_check(a, b, x["temperature"])]


def _phase_check(a, b, t):
    tc = 8 * a / (27 * CONSTANTS["R"].value * b)
    if t > tc:
        return Check("single gas phase (above the critical temperature)", True,
                     f"T = {t:.1f} K > Tc(vdW) = {tc:.1f} K")
    return Check("single gas phase (above the critical temperature)", None,
                 f"T = {t:.1f} K is below Tc(vdW) = {tc:.1f} K: the gas may condense; whether it does depends on "
                 "its vapour pressure, which is not modelled (a van der Waals isotherm here needs a Maxwell "
                 "construction)")


_GAS_IN = {"moles": ("mol", "amount of gas"), "volume": ("m^3", "container volume"),
           "temperature": ("K", "temperature")}
register(Model(
    "gas_ideal", "gas_pressure", "chemistry", "Ideal gas law", "p = n R T / V", _GAS_IN, {"pressure": "Pa"},
    _ideal, _ideal_checks, ["no intermolecular forces", "point molecules"], "Clapeyron (1834); CODATA R",
    params={"text_inputs": ["gas"]}))
register(Model(
    "gas_van_der_waals", "gas_pressure", "chemistry", "Van der Waals gas",
    "p = n R T / (V - n b) - a n^2 / V^2", _GAS_IN, {"pressure": "Pa"}, _vdw, _vdw_checks,
    ["two-parameter mean-field correction", "single-phase gas"],
    "van der Waals (1873); a, b from CRC Handbook of Chemistry and Physics", params={"text_inputs": ["gas"]}))


def by_question(question: str) -> list[Model]:
    return [m for m in MODELS.values() if m.question == question]


# The growing model library: every module in lab/library registers its models on import.
from . import library  # noqa: E402,F401
