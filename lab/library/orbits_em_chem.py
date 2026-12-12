"""Circular orbits, solenoid fields, Arrhenius kinetics, flotation."""
from __future__ import annotations

import math

from ..constants import CONSTANTS
from ..models import POSITIVE_INPUTS, Check, Model, register

POSITIVE_INPUTS.update({"gm", "body_radius", "turns", "current", "pre_exponential", "activation_energy",
                        "object_density"})
MU0 = CONSTANTS["mu_0"].value
R = CONSTANTS["R"].value


# ---- circular orbit -------------------------------------------------------------------------------
def _orbit(x):
    r = x["body_radius"] + x["altitude"]
    return {"period": 2 * math.pi * math.sqrt(r ** 3 / x["gm"]), "speed": math.sqrt(x["gm"] / r),
            "escape_speed": math.sqrt(2 * x["gm"] / r)}


def _orbit_checks(x, y):
    return [Check("above the surface", x["altitude"] > 0, f"altitude {x['altitude'] / 1e3:.4g} km"),
            Check("atmospheric drag negligible", None, "not checkable: depends on the body's atmosphere; for Earth "
                  "below ~300 km drag decays an orbit within weeks"),
            Check("point-mass gravity (no oblateness)", None,
                  "not checkable: Earth's J2 shifts low-orbit periods by ~0.1 %")]


register(Model(
    "orbit_circular", "orbit", "astrodynamics", "Circular orbit (two-body Newtonian gravity)",
    "T = 2 pi sqrt(r^3 / GM);  v = sqrt(GM / r);  r = R + altitude",
    {"gm": ("m^3/s^2", "gravitational parameter of the central body"), "body_radius": ("m", "central body radius"),
     "altitude": ("m", "orbit altitude above the surface")},
    {"period": "s", "speed": "m/s", "escape_speed": "m/s"}, _orbit, _orbit_checks,
    ["two bodies, satellite mass negligible", "circular orbit", "spherical central body"],
    "Kepler's third law; Curtis, Orbital Mechanics for Engineering Students, 4th ed., ch. 2"))


# ---- solenoid --------------------------------------------------------------------------------------
_SOL = {"turns": ("1", "number of turns"), "current": ("A", "current"), "length": ("m", "coil length"),
        "radius": ("m", "coil radius")}


def _sol_inf(x):
    return {"field_center": MU0 * x["turns"] * x["current"] / x["length"]}


def _sol_fin(x):
    return {"field_center": MU0 * x["turns"] * x["current"] / math.sqrt(x["length"] ** 2 + 4 * x["radius"] ** 2)}


def _sol_inf_checks(x, y):
    err = 1 - _sol_fin(x)["field_center"] / y["field_center"]
    return [Check("long coil (overstates the field by < 1 %)", abs(err) < 0.01,
                  f"length/radius = {x['length'] / x['radius']:.3g}; the ideal-solenoid formula is {abs(err) * 100:.2g} % high")]


def _sol_fin_checks(x, y):
    return [Check("air core (no iron)", None, "not checkable: an iron core multiplies the field and saturates"),
            Check("thin winding (single layer)", None, "not checkable: multi-layer coils need the mean radius")]


register(Model(
    "solenoid_ideal", "solenoid_field", "electromagnetism", "Solenoid field, ideal (infinitely long)",
    "B = mu0 N I / L", _SOL, {"field_center": "T"}, _sol_inf, _sol_inf_checks, ["infinitely long, tightly wound"],
    "Ampere's law; Griffiths, Introduction to Electrodynamics, 4th ed., ex. 5.9"))
register(Model(
    "solenoid_finite", "solenoid_field", "electromagnetism", "Solenoid field at the centre, finite length",
    "B = mu0 N I / sqrt(L^2 + 4 R^2)", _SOL, {"field_center": "T"}, _sol_fin, _sol_fin_checks,
    ["tightly wound single layer", "field on the axis at the centre"],
    "Biot-Savart integrated over the coil; Griffiths, Introduction to Electrodynamics, problem 5.11"))


# ---- Arrhenius first-order kinetics ----------------------------------------------------------------
def _arr(x):
    k = x["pre_exponential"] * math.exp(-x["activation_energy"] / (R * x["temperature"]))
    return {"rate_constant": k, "conversion": 1 - math.exp(-k * x["time"]), "half_life": math.log(2) / k}


def _arr_checks(x, y):
    return [Check("Arrhenius parameters measured near this temperature", None,
                  "not checkable: extrapolating A and Ea far outside their measured range is a common large error"),
            Check("first-order, irreversible, isothermal", None,
                  "not checkable from inputs: reversible or heat-releasing reactions deviate")]


register(Model(
    "arrhenius_first_order", "reaction_rate", "chemistry", "First-order reaction, Arrhenius rate",
    "k = A exp(-Ea / (R T));  conversion = 1 - exp(-k t);  t_1/2 = ln 2 / k",
    {"pre_exponential": ("1/s", "pre-exponential factor"), "activation_energy": ("J/mol", "activation energy"),
     "temperature": ("K", "temperature"), "time": ("s", "reaction time")},
    {"rate_constant": "1/s", "conversion": "1", "half_life": "s"}, _arr, _arr_checks,
    ["first-order kinetics", "constant temperature", "irreversible"],
    "Arrhenius, Z. Phys. Chem. 4, 226 (1889); Atkins & de Paula, Physical Chemistry, 11th ed., ch. 17"))


# ---- flotation -------------------------------------------------------------------------------------
def _float(x):
    return {"submerged_fraction": x["object_density"] / x["fluid_density"]}


def _float_checks(x, y):
    f = y["submerged_fraction"]
    return [Check("floats (fraction below 1)", f < 1, f"{f * 100:.1f} % submerged" if f < 1 else
                  f"it sinks: density ratio {f:.3g}")]


register(Model(
    "flotation", "flotation", "fluids", "Floating body (Archimedes)", "V_sub / V = rho_object / rho_fluid",
    {"object_density": ("kg/m^3", "mean density of the object"), "fluid_density": ("kg/m^3", "fluid density")},
    {"submerged_fraction": "1"}, _float, _float_checks, ["static", "uniform fluid density", "rigid body"],
    "Archimedes, On Floating Bodies; any hydrostatics text"))
