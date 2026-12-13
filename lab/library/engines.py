"""Heat-engine efficiency: Carnot (reversible limit, reached only at zero power) vs Curzon-Ahlborn (endoreversible
engine run at maximum power), with first- and second-law checks."""
from __future__ import annotations

import math

from ..models import POSITIVE_INPUTS, Check, Model, register

POSITIVE_INPUTS.update({"t_hot", "t_cold", "heat_input"})
_IN = {"t_hot": ("K", "hot reservoir temperature (e.g. steam or combustion gas)"),
       "t_cold": ("K", "cold reservoir temperature (cooling water or ambient air)"),
       "heat_input": ("W", "heat drawn from the hot reservoir")}
_OUT = {"efficiency": "1", "power": "W", "heat_rejected": "W", "entropy_generation": "W/K"}


def _result(x, eta):
    if x["t_hot"] <= x["t_cold"]:
        raise ValueError("no engine: hot reservoir must be hotter than cold reservoir")
    w = eta * x["heat_input"]
    qc = x["heat_input"] - w
    return {"efficiency": eta, "power": w, "heat_rejected": qc,
            "entropy_generation": qc / x["t_cold"] - x["heat_input"] / x["t_hot"]}


def _carnot(x):
    return _result(x, 1 - x["t_cold"] / x["t_hot"])


def _ca(x):
    return _result(x, 1 - math.sqrt(x["t_cold"] / x["t_hot"]))


def _laws(x, y):
    resid = abs(y["power"] + y["heat_rejected"] - x["heat_input"]) / x["heat_input"]
    s = y["entropy_generation"] * x["t_cold"] / x["heat_input"]  # dimensionless
    return [Check("first law (power + rejected heat = heat input)", bool(resid < 1e-12), f"residual {resid:.1e}",
                  "conservation"),
            Check("second law (entropy generation >= 0)", s >= -1e-12,
                  f"entropy generation {y['entropy_generation']:.4g} W/K", "conservation")]


def _carnot_checks(x, y):
    return _laws(x, y) + [Check("reversible operation is attainable", None,
                                "not checkable as a prediction: the Carnot efficiency is an upper bound reached only "
                                "with infinitely slow heat transfer, i.e. zero power; real plants reach 50-75 % of it")]


def _ca_checks(x, y):
    return _laws(x, y) + [Check("endoreversible engine at maximum power, Newtonian heat transfer", None,
                                "not checkable from inputs: internal friction and leaks lower it further; plants not "
                                "run at maximum power can exceed it (it is not a bound)")]


register(Model(
    "engine_carnot", "heat_engine_efficiency", "thermodynamics", "Heat engine, Carnot (reversible) limit",
    "eta = 1 - T_c / T_h;  P = eta Q_h;  Q_c = Q_h - P", _IN, _OUT, _carnot, _carnot_checks,
    ["reservoirs at fixed temperature", "reversible cycle"],
    "Carnot (1824); Cengel & Boles, Thermodynamics: An Engineering Approach, 8th ed., ch. 6 (Carnot heat engine)"))
register(Model(
    "engine_curzon_ahlborn", "heat_engine_efficiency", "thermodynamics",
    "Heat engine at maximum power, Curzon-Ahlborn (endoreversible)",
    "eta = 1 - sqrt(T_c / T_h);  P = eta Q_h;  Q_c = Q_h - P", _IN, _OUT, _ca, _ca_checks,
    ["reservoirs at fixed temperature", "reversible inner cycle, finite-rate heat transfer proportional to dT",
     "operated at maximum power"],
    "Curzon & Ahlborn, Am. J. Phys. 43, 22 (1975); Novikov, J. Nucl. Energy 7, 125 (1958)"))
