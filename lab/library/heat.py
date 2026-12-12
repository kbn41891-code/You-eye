"""Heat transfer: conduction through a wall (with and without surface films), cooling with radiation."""
from __future__ import annotations

import math

import numpy as np

from ..constants import CONSTANTS
from ..models import POSITIVE_INPUTS, Check, Model, register
from ..solvers import integrate

SIGMA = CONSTANTS["sigma_SB"].value
POSITIVE_INPUTS.update({"thickness", "area", "h_inside", "h_outside", "emissivity"})

_WALL = {"thickness": ("m", "wall thickness"), "conductivity": ("W/mK", "wall conductivity"),
         "area": ("m^2", "wall area"), "t_inside": ("K", "inside air temperature"),
         "t_outside": ("K", "outside air temperature")}


def _wall_bare(x):
    q = x["conductivity"] * x["area"] * (x["t_inside"] - x["t_outside"]) / x["thickness"]
    return {"heat_flow": q, "u_value": x["conductivity"] / x["thickness"]}


def _wall_films(x):
    a = x["area"]
    r = [1 / (x["h_inside"] * a), x["thickness"] / (x["conductivity"] * a), 1 / (x["h_outside"] * a)]
    q = (x["t_inside"] - x["t_outside"]) / sum(r)
    return {"heat_flow": q, "u_value": 1 / (sum(r) * a), "surface_inside": x["t_inside"] - q * r[0],
            "surface_outside": x["t_outside"] + q * r[2], "_r": r}


def _bare_checks(x, y):
    if "h_inside" not in x or "h_outside" not in x:
        return [Check("surface film resistance negligible", None,
                      "not checkable: give h_inside and h_outside (still indoor air ~8, outdoor wind ~25 W/m^2K)")]
    films = 1 / x["h_inside"] + 1 / x["h_outside"]
    share = films / (films + x["thickness"] / x["conductivity"])
    return [Check("surface film resistance negligible (< 5 % of total)", share < 0.05,
                  f"films are {share * 100:.1f} % of the total resistance; ignoring them overstates heat flow")]


def _films_checks(x, y):
    r = y["_r"]
    flows = [(x["t_inside"] - y["surface_inside"]) / r[0],
             (y["surface_inside"] - y["surface_outside"]) / r[1], (y["surface_outside"] - x["t_outside"]) / r[2]]
    spread = (max(flows) - min(flows)) / max(abs(y["heat_flow"]), 1e-300)
    return [Check("energy conserved (same heat flow through every layer)", spread < 1e-9,
                  f"relative spread {spread:.1e}", "conservation"),
            Check("steady state, one-dimensional", None,
                  "not checkable: thermal bridges (studs, frames) and changing outdoor temperature are not modelled")]


register(Model(
    "wall_conduction", "wall_heat", "thermodynamics", "Wall heat loss, conduction only (Fourier)",
    "Q = k A (T_in - T_out) / L", _WALL, {"heat_flow": "W", "u_value": "W/m^2K"}, _wall_bare, _bare_checks,
    ["steady, one-dimensional conduction", "surfaces at air temperature"],
    "Fourier (1822); Incropera et al., Fundamentals of Heat and Mass Transfer, ch. 3.1",
    params={"also_needs": ["h_inside", "h_outside"]}))
register(Model(
    "wall_with_films", "wall_heat", "thermodynamics", "Wall heat loss with surface films (thermal resistances)",
    "Q = (T_in - T_out) / (1/(h_i A) + L/(k A) + 1/(h_o A))",
    _WALL | {"h_inside": ("W/m^2K", "inside surface coefficient"),
             "h_outside": ("W/m^2K", "outside surface coefficient")},
    {"heat_flow": "W", "u_value": "W/m^2K", "surface_inside": "K", "surface_outside": "K"}, _wall_films,
    _films_checks, ["steady, one-dimensional", "constant film coefficients (they include radiation)"],
    "Incropera et al., Fundamentals of Heat and Mass Transfer, ch. 3.1.2-3.1.4; ISO 6946 surface resistances"))


def _cool_rad(x):
    r = x["radius"]
    vol, area = 4 / 3 * math.pi * r ** 3, 4 * math.pi * r * r
    cap = x["density"] * x["specific_heat"] * vol
    ta = x["t_ambient"]

    def f(t, s):
        temp = s[0]
        loss = x["h"] * area * (temp - ta) + x["emissivity"] * SIGMA * area * (temp ** 4 - ta ** 4)
        return np.array([-loss / cap, loss])

    tau = cap / (x["h"] * area)
    res = integrate(f, [x["t_initial"], 0.0], x["time"], min(tau, x["time"]) / 100,
                    lambda sol: {"T": float(sol.y[-1, 0])}, rtol=1e-8)
    temp, lost = res.solution.y[-1]
    rad0 = x["emissivity"] * SIGMA * (x["t_initial"] ** 4 - ta ** 4)
    conv0 = x["h"] * (x["t_initial"] - ta)
    return {"temperature": float(temp), "heat_released": cap * (x["t_initial"] - temp),
            "radiation_share_initial": rad0 / (rad0 + conv0) if rad0 + conv0 else 0.0,
            "biot": x["h"] * (vol / area) / x["conductivity"], "_lost": float(lost), "_converged": res.converged}


def _cool_rad_checks(x, y):
    resid = abs(y["_lost"] - y["heat_released"]) / max(abs(y["heat_released"]), 1e-300)
    return [Check("lumped capacitance valid (Biot number < 0.1)", y["biot"] < 0.1, f"Bi = {y['biot']:.3g}"),
            Check("energy conserved (heat lost to surroundings = drop in stored heat)", bool(resid < 1e-6),
                  f"relative residual {resid:.1e}", "conservation"),
            Check("integration converged", bool(y["_converged"]), "step halving", "numerical")]


register(Model(
    "lumped_cooling_radiation", "cooling", "thermodynamics", "Cooling of a sphere, convection + thermal radiation",
    "rho c V dT/dt = -h A (T - T_inf) - eps sigma A (T^4 - T_inf^4)",
    {"radius": ("m", "sphere radius"), "density": ("kg/m^3", "density"), "specific_heat": ("J/kgK", "specific heat"),
     "conductivity": ("W/mK", "conductivity"), "h": ("W/m^2K", "convective coefficient (convection only)"),
     "emissivity": ("1", "surface emissivity"), "t_initial": ("K", "initial temperature"),
     "t_ambient": ("K", "ambient and surroundings temperature"), "time": ("s", "elapsed")},
    {"temperature": "K", "heat_released": "J", "radiation_share_initial": "1", "biot": "1"}, _cool_rad,
    _cool_rad_checks, ["uniform internal temperature (Bi < 0.1)", "grey diffuse surface", "large surroundings at "
                       "ambient temperature", "constant h"],
    "Incropera et al., Fundamentals of Heat and Mass Transfer, ch. 5.3 (general lumped analysis) and ch. 1.2.3",
    cost="numerical"))
