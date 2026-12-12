"""Structural mechanics: cantilever beams (Euler-Bernoulli vs Timoshenko)."""
from __future__ import annotations

from ..models import POSITIVE_INPUTS, Check, Model, register

_IN = {"length": ("m", "span from the fixed end to the load"), "width": ("m", "rectangular section width"),
       "depth": ("m", "rectangular section depth (in the bending direction)"),
       "youngs_modulus": ("Pa", "Young's modulus"), "load": ("N", "point load at the free end"),
       "yield_strength": ("Pa", "yield strength")}
POSITIVE_INPUTS.update({"width", "depth", "youngs_modulus", "load", "yield_strength", "poisson"})


def _section(x):
    i = x["width"] * x["depth"] ** 3 / 12
    return i, x["load"] * x["length"] * (x["depth"] / 2) / i


def _eb(x):
    i, stress = _section(x)
    return {"tip_deflection": x["load"] * x["length"] ** 3 / (3 * x["youngs_modulus"] * i), "max_stress": stress}


def _timo(x):
    y = _eb(x)
    g = x["youngs_modulus"] / (2 * (1 + x["poisson"]))
    shear = x["load"] * x["length"] / (5 / 6 * g * x["width"] * x["depth"])
    return {"tip_deflection": y["tip_deflection"] + shear, "max_stress": y["max_stress"]}


def _checks(x, y):
    return [
        Check("small deflection (tip deflection < 10 % of span)", y["tip_deflection"] < 0.1 * x["length"],
              f"deflection / span = {y['tip_deflection'] / x['length']:.3g}"),
        Check("elastic (max bending stress below yield)", y["max_stress"] < x["yield_strength"],
              f"stress {y['max_stress'] / 1e6:.4g} MPa vs yield {x['yield_strength'] / 1e6:.4g} MPa; above it the "
              "beam bends permanently and these formulas no longer apply"),
    ]


def _eb_checks(x, y):
    slender = x["length"] / x["depth"]
    return _checks(x, y) + [Check("slender beam (span/depth > 10; shear deformation negligible)", slender > 10,
                                  f"span/depth = {slender:.3g}")]


_ASSUME = ["linear elastic, isotropic material", "rectangular cross-section", "fixed end perfectly rigid",
           "self-weight ignored"]
register(Model(
    "cantilever_euler_bernoulli", "cantilever", "structures", "Cantilever, Euler-Bernoulli beam theory",
    "delta = F L^3 / (3 E I);  I = b h^3 / 12;  sigma_max = F L (h/2) / I", _IN,
    {"tip_deflection": "m", "max_stress": "Pa"}, _eb, _eb_checks, _ASSUME + ["plane sections stay plane (no shear)"],
    "Gere & Goodno, Mechanics of Materials, 8th ed., ch. 9 (Table G-1, case 4)"))
register(Model(
    "cantilever_timoshenko", "cantilever", "structures", "Cantilever, Timoshenko beam (with shear deformation)",
    "delta = F L^3 / (3 E I) + F L / (kappa G A);  kappa = 5/6, G = E / (2 (1 + nu))",
    _IN | {"poisson": ("1", "Poisson's ratio")}, {"tip_deflection": "m", "max_stress": "Pa"}, _timo, _checks,
    _ASSUME + ["shear correction factor 5/6 (rectangle)"],
    "Timoshenko, Phil. Mag. 41, 744 (1921); Timoshenko & Gere, Mechanics of Materials, sec. 9.11"))
