"""Capacitor ringing through an inductor: ideal LC (lossless) vs series RLC (under-damped), with an energy
balance from independent numerical integration."""
from __future__ import annotations

import math

import numpy as np

from ..models import POSITIVE_INPUTS, Check, Model, register
from ..solvers import rk4

POSITIVE_INPUTS.update({"inductance"})
_IN = {"inductance": ("H", "inductance"), "capacitance": ("F", "capacitance"),
       "v0": ("V", "initial capacitor voltage, zero initial current"), "time": ("s", "elapsed time")}
_OUT = {"resonant_frequency": "Hz", "period": "s", "voltage": "V"}


def _lc(x):
    w = 1 / math.sqrt(x["inductance"] * x["capacitance"])
    return {"resonant_frequency": w / (2 * math.pi), "period": 2 * math.pi / w,
            "voltage": x["v0"] * math.cos(w * x["time"])}


def _rlc(x):
    l, c, r, t = x["inductance"], x["capacitance"], x["resistance"], x["time"]
    w0, a = 1 / math.sqrt(l * c), r / (2 * l)
    if a >= w0:
        raise ValueError(f"not oscillating: R = {r:.4g} ohm >= 2 sqrt(L/C) = {2 * math.sqrt(l / c):.4g} ohm "
                         "(critically or over-damped)")
    wd = math.sqrt(w0 * w0 - a * a)
    v = x["v0"] * math.exp(-a * t) * (math.cos(wd * t) + a / wd * math.sin(wd * t))
    return {"resonant_frequency": wd / (2 * math.pi), "period": 2 * math.pi / wd, "voltage": v,
            "quality_factor": math.sqrt(l / c) / r if r > 0 else float("inf")}


def _lc_checks(x, y):
    if "resistance" not in x:
        return [Check("losses negligible", None, "not checkable: series resistance not given (wire, ESR, coil)")]
    q = math.sqrt(x["inductance"] / x["capacitance"]) / x["resistance"] if x["resistance"] > 0 else float("inf")
    decay = math.exp(-x["resistance"] / (2 * x["inductance"]) * x["time"])
    return [Check("losses negligible over the elapsed time (amplitude kept > 99 %)", decay > 0.99,
                  f"Q = {q:.4g}; after {x['time']:.3g} s the envelope is {decay * 100:.4g} % of the start")]


def _rlc_checks(x, y):
    l, c, r = x["inductance"], x["capacitance"], x["resistance"]
    # state: capacitor voltage, current, energy dissipated in R; i = -C dv/dt
    f = lambda t, s: np.array([-s[1] / c, (s[0] - r * s[1]) / l, r * s[1] ** 2])
    sol = rk4(f, [x["v0"], 0.0, 0.0], x["time"], y["period"] / 400)
    ve, ie, lost = sol.y[-1]
    e0 = 0.5 * c * x["v0"] ** 2
    resid = abs(0.5 * c * ve ** 2 + 0.5 * l * ie ** 2 + lost - e0) / e0
    match = abs(ve - y["voltage"]) / abs(x["v0"])
    return [Check("energy conserved (capacitor + inductor + resistor heat)", bool(resid < 1e-6),
                  f"relative residual {resid:.1e}", "conservation"),
            Check("analytic solution matches numerical integration", bool(match < 1e-6),
                  f"difference {match:.1e} of the initial voltage", "numerical"),
            Check("lumped, linear components", None,
                  "not checkable from inputs: cored inductors saturate, ceramic capacitors lose capacitance with "
                  "voltage, and at high frequency wires radiate and skin effect raises R")]


_ASSUME = ["lumped components", "released from rest (charged capacitor, no current)"]
register(Model(
    "circuit_lc_ideal", "lc_circuit", "electromagnetism", "LC circuit, lossless",
    "f0 = 1 / (2 pi sqrt(L C));  v(t) = V0 cos(w0 t)", _IN, _OUT, _lc, _lc_checks, _ASSUME + ["no resistance"],
    "Thomson (1853); Halliday, Resnick & Walker, Fundamentals of Physics, ch. 31 (LC oscillations)",
    params={"also_needs": ["resistance"]}))
register(Model(
    "circuit_rlc_series", "lc_circuit", "electromagnetism", "Series RLC circuit, under-damped",
    "L q'' + R q' + q/C = 0;  alpha = R/(2L);  w_d = sqrt(1/(LC) - alpha^2);  Q = sqrt(L/C)/R",
    _IN | {"resistance": ("ohm", "total series resistance")}, _OUT | {"quality_factor": "1"}, _rlc, _rlc_checks,
    _ASSUME + ["under-damped (R < 2 sqrt(L/C))"],
    "Halliday, Resnick & Walker, ch. 31 (damped RLC); Nilsson & Riedel, Electric Circuits, 10th ed., ch. 8"))
