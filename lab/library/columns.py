"""Column buckling under axial compression: Euler (elastic) vs Johnson parabola (inelastic, intermediate columns)."""
from __future__ import annotations

import math

import numpy as np

from ..models import POSITIVE_INPUTS, Check, Model, register

POSITIVE_INPUTS.update({"area", "second_moment", "effective_length_factor", "youngs_modulus", "yield_strength"})
_IN = {"length": ("m", "unbraced column length"),
       "effective_length_factor": ("1", "K: 1 pinned-pinned, 0.5 fixed-fixed, 0.7 fixed-pinned, 2 fixed-free"),
       "area": ("m^2", "cross-section area"), "second_moment": ("m^4", "smallest second moment of area I"),
       "youngs_modulus": ("Pa", "Young's modulus"), "yield_strength": ("Pa", "yield strength")}
_OUT = {"critical_load": "N", "critical_stress": "Pa", "slenderness": "1", "transition_slenderness": "1"}


def _geom(x):
    r = math.sqrt(x["second_moment"] / x["area"])
    lam = x["effective_length_factor"] * x["length"] / r
    cc = math.sqrt(2 * math.pi ** 2 * x["youngs_modulus"] / x["yield_strength"])
    return lam, cc


def _euler(x):
    lam, cc = _geom(x)
    p = math.pi ** 2 * x["youngs_modulus"] * x["second_moment"] / (x["effective_length_factor"] * x["length"]) ** 2
    return {"critical_load": p, "critical_stress": p / x["area"], "slenderness": lam, "transition_slenderness": cc}


def _johnson(x):
    lam, cc = _geom(x)
    s = x["yield_strength"] * (1 - lam ** 2 / (2 * cc ** 2))
    return {"critical_load": s * x["area"], "critical_stress": s, "slenderness": lam, "transition_slenderness": cc}


def _fd_euler_load(x, n=400):
    """Independent check: smallest eigenvalue of EI w'' + P w = 0 on the effective (pinned) length, central
    finite differences with n interior points (error ~ (pi h)^2 / 12)."""
    le = x["effective_length_factor"] * x["length"]
    h = le / (n + 1)
    lam_min = np.linalg.eigvalsh(
        (np.diag(np.full(n, 2.0)) - np.diag(np.ones(n - 1), 1) - np.diag(np.ones(n - 1), -1)) / h ** 2)[0]
    return x["youngs_modulus"] * x["second_moment"] * lam_min


_STRAIGHT = Check("initially straight, load on the centroid", None,
                  "not checkable from inputs: real columns are crooked by ~L/1000 and loads are eccentric, which "
                  "lowers the capacity below both formulas (design codes apply further reductions)")


def _euler_checks(x, y):
    fd = _fd_euler_load(x)
    diff = abs(fd - y["critical_load"]) / y["critical_load"]
    lam, cc = y["slenderness"], y["transition_slenderness"]
    return [Check("long column (slenderness above the Johnson transition, stress < yield/2)", lam > cc,
                  f"KL/r = {lam:.4g} vs transition {cc:.4g}; below it the column yields before it buckles "
                  "elastically and Euler overstates the load"),
            Check("buckling stress below yield", y["critical_stress"] < x["yield_strength"],
                  f"{y['critical_stress'] / 1e6:.4g} MPa vs yield {x['yield_strength'] / 1e6:.4g} MPa"),
            Check("closed form matches finite-difference eigenvalue", bool(diff < 1e-4),
                  f"difference {diff:.1e}", "numerical"),
            _STRAIGHT]


def _johnson_checks(x, y):
    lam, cc = y["slenderness"], y["transition_slenderness"]
    return [Check("intermediate column (slenderness at or below the transition)", lam <= cc,
                  f"KL/r = {lam:.4g} vs transition {cc:.4g}; above it the parabola falls below Euler and "
                  "is no longer meant to be used"),
            _STRAIGHT]


_ASSUME = ["prismatic column, homogeneous material", "axial load only", "ideal end conditions via K"]
register(Model(
    "column_euler", "column_buckling", "structures", "Column buckling, Euler (elastic)",
    "P_cr = pi^2 E I / (K L)^2;  slenderness KL/r, r = sqrt(I/A)", _IN, _OUT, _euler, _euler_checks,
    _ASSUME + ["linear elastic up to buckling"],
    "Euler (1744); Gere & Goodno, Mechanics of Materials, 8th ed., ch. 11.3-11.4"))
register(Model(
    "column_johnson", "column_buckling", "structures", "Column buckling, Johnson parabola (inelastic)",
    "sigma_cr = sigma_y (1 - (KL/r)^2 / (2 C_c^2));  C_c = sqrt(2 pi^2 E / sigma_y)", _IN, _OUT, _johnson,
    _johnson_checks, _ASSUME + ["empirical parabola tangent to Euler at sigma_y/2 (residual stresses)"],
    "J. B. Johnson, The Theory and Practice of Modern Framed Structures (1893); Shigley's Mechanical Engineering "
    "Design, 10th ed., sec. 4.13; AISC Specification (ASD, 9th ed., 1989) column formula E2-1 with C_c"))
