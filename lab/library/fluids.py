"""Internal flow: pressure drop in a straight round pipe (Hagen-Poiseuille vs Darcy-Weisbach + Colebrook)."""
from __future__ import annotations

import math

from ..models import POSITIVE_INPUTS, Check, Model, register

POSITIVE_INPUTS.update({"diameter", "flow_rate", "roughness"})
_IN = {"diameter": ("m", "inner diameter"), "length": ("m", "pipe length"), "flow_rate": ("m^3/s", "volume flow"),
       "fluid_density": ("kg/m^3", "fluid density"), "fluid_viscosity": ("Pa*s", "dynamic viscosity")}


def _re(x):
    v = x["flow_rate"] / (math.pi * x["diameter"] ** 2 / 4)
    return v, x["fluid_density"] * v * x["diameter"] / x["fluid_viscosity"]


def _hp(x):
    v, re = _re(x)
    dp = 128 * x["fluid_viscosity"] * x["length"] * x["flow_rate"] / (math.pi * x["diameter"] ** 4)
    return {"pressure_drop": dp, "reynolds": re, "mean_velocity": v}


def colebrook(re: float, rel_rough: float) -> float:
    """Darcy friction factor from the Colebrook-White equation (fixed-point iteration from Haaland's estimate)."""
    f = (-1.8 * math.log10((rel_rough / 3.7) ** 1.11 + 6.9 / re)) ** -2
    for _ in range(100):
        new = (-2 * math.log10(rel_rough / 3.7 + 2.51 / (re * math.sqrt(f)))) ** -2
        if abs(new - f) < 1e-14 * f:
            return new
        f = new
    return f


def _dw(x):
    v, re = _re(x)
    f = 64 / re if re < 2300 else colebrook(re, x["roughness"] / x["diameter"])
    dp = f * x["length"] / x["diameter"] * x["fluid_density"] * v * v / 2
    return {"pressure_drop": dp, "reynolds": re, "mean_velocity": v, "friction_factor": f}


def _hp_checks(x, y):
    re = y["reynolds"]
    return [Check("laminar flow (Re < 2000)", re < 2000, f"Re = {re:.4g}; turbulence raises the pressure drop "
                  "well above this formula"),
            Check("fully developed (length > 0.06 Re D)", x["length"] > 0.06 * re * x["diameter"],
                  f"entry length ~{0.06 * re * x['diameter']:.3g} m vs pipe {x['length']:.3g} m")]


def _dw_checks(x, y):
    re = y["reynolds"]
    ok = re < 2000 or re > 4000
    return [Check("not in the laminar-turbulent transition (2000 < Re < 4000 is unpredictable)", ok,
                  f"Re = {re:.4g}"),
            Check("Colebrook range (laminar uses 64/Re; turbulent 4e3 < Re < 1e8)", re < 2300 or 4e3 < re < 1e8,
                  f"Re = {re:.4g}"),
            Check("fully developed turbulent flow (length > 10 D)", x["length"] > 10 * x["diameter"],
                  f"L/D = {x['length'] / x['diameter']:.3g}")]


register(Model(
    "pipe_hagen_poiseuille", "pipe_flow", "fluids", "Pipe flow, Hagen-Poiseuille (laminar)",
    "dp = 128 mu L Q / (pi D^4)", _IN, {"pressure_drop": "Pa", "reynolds": "1", "mean_velocity": "m/s"}, _hp,
    _hp_checks, ["laminar, fully developed, incompressible, Newtonian", "smooth straight round pipe"],
    "Hagen (1839), Poiseuille (1840); White, Fluid Mechanics, 7th ed., sec. 6.4"))
register(Model(
    "pipe_darcy_weisbach", "pipe_flow", "fluids", "Pipe flow, Darcy-Weisbach with Colebrook friction",
    "dp = f (L/D) rho v^2 / 2;  1/sqrt(f) = -2 log10(eps/(3.7 D) + 2.51/(Re sqrt(f)));  f = 64/Re if laminar",
    _IN | {"roughness": ("m", "absolute wall roughness (drawn tubing ~1.5 um, commercial steel ~45 um)")},
    {"pressure_drop": "Pa", "reynolds": "1", "mean_velocity": "m/s", "friction_factor": "1"}, _dw, _dw_checks,
    ["fully developed, incompressible, Newtonian", "straight round pipe, no fittings",
     "Colebrook correlation (~5-10 % scatter vs. measurement; Moody 1944)"],
    "Colebrook, J. ICE 11, 133 (1939); Moody, Trans. ASME 66, 671 (1944); White, Fluid Mechanics, sec. 6.6"))
