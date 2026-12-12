"""Mass-spring oscillators: undamped vs viscously damped, with an energy balance check."""
from __future__ import annotations

import math

import numpy as np

from ..models import POSITIVE_INPUTS, Check, Model, register
from ..solvers import rk4

POSITIVE_INPUTS.update({"stiffness", "damping"})
_IN = {"mass": ("kg", "moving mass"), "stiffness": ("N/m", "spring constant"),
       "amplitude": ("m", "initial displacement, released from rest"), "time": ("s", "elapsed time")}


def _undamped(x):
    w = math.sqrt(x["stiffness"] / x["mass"])
    return {"period": 2 * math.pi / w, "displacement": x["amplitude"] * math.cos(w * x["time"])}


def _damped(x):
    m, k, c, x0, t = x["mass"], x["stiffness"], x["damping"], x["amplitude"], x["time"]
    w0 = math.sqrt(k / m)
    zeta = c / (2 * math.sqrt(k * m))
    if zeta >= 1:
        raise ValueError(f"not oscillating: damping ratio {zeta:.3g} >= 1 (critically or over-damped)")
    wd = w0 * math.sqrt(1 - zeta * zeta)
    xt = x0 * math.exp(-zeta * w0 * t) * (math.cos(wd * t) + zeta / math.sqrt(1 - zeta * zeta) * math.sin(wd * t))
    return {"period": 2 * math.pi / wd, "displacement": xt, "damping_ratio": zeta,
            "quality_factor": 1 / (2 * zeta) if zeta > 0 else float("inf")}


def _undamped_checks(x, y):
    if "damping" not in x:
        return [Check("damping negligible", None, "not checkable: damping coefficient not given")]
    zeta = x["damping"] / (2 * math.sqrt(x["stiffness"] * x["mass"]))
    return [Check("damping negligible (ratio < 0.01)", zeta < 0.01, f"damping ratio {zeta:.3g}")]


def _damped_checks(x, y):
    # independent numerical check: integrate m x'' + c x' + k x = 0 and the energy dissipated by the damper
    m, k, c = x["mass"], x["stiffness"], x["damping"]
    f = lambda t, s: np.array([s[1], -(c * s[1] + k * s[0]) / m, c * s[1] ** 2])
    h = y["period"] / 400
    sol = rk4(f, [x["amplitude"], 0.0, 0.0], x["time"], h)
    xe, ve, lost = sol.y[-1]
    e0 = 0.5 * k * x["amplitude"] ** 2
    resid = abs(0.5 * k * xe ** 2 + 0.5 * m * ve ** 2 + lost - e0) / e0
    match = abs(xe - y["displacement"]) / x["amplitude"]
    return [Check("energy conserved (spring + kinetic + damper loss)", bool(resid < 1e-6),
                  f"relative residual {resid:.1e}", "conservation"),
            Check("analytic solution matches numerical integration", bool(match < 1e-6),
                  f"difference {match:.1e} of the amplitude", "numerical"),
            Check("linear spring and viscous damping", None,
                  "not checkable from inputs: real springs stiffen and real friction is often dry (Coulomb)")]


_ASSUME = ["linear spring (Hooke's law)", "point mass", "one degree of freedom"]
register(Model(
    "oscillator_undamped", "oscillator", "mechanics", "Mass on a spring, undamped",
    "T = 2 pi sqrt(m / k);  x(t) = x0 cos(w0 t)", _IN, {"period": "s", "displacement": "m"}, _undamped,
    _undamped_checks, _ASSUME + ["no damping"], "Halliday, Resnick & Walker, Fundamentals of Physics, ch. 15",
    params={"also_needs": ["damping"]}))
register(Model(
    "oscillator_damped", "oscillator", "mechanics", "Mass on a spring with viscous damping",
    "m x'' + c x' + k x = 0;  zeta = c / (2 sqrt(k m));  T_d = 2 pi / (w0 sqrt(1 - zeta^2))",
    _IN | {"damping": ("N*s/m", "viscous damping coefficient")},
    {"period": "s", "displacement": "m", "damping_ratio": "1", "quality_factor": "1"}, _damped, _damped_checks,
    _ASSUME + ["viscous damping proportional to velocity", "under-damped (zeta < 1)"],
    "Thomson & Dahleh, Theory of Vibration with Applications, 5th ed., ch. 2"))
