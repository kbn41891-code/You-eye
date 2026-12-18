"""Speed of sound in an ideal gas: Newton's isothermal estimate (1687, ~15 % low for air) vs Laplace's adiabatic
correction (1816), with a check of which regime the sound wave is actually in."""
from __future__ import annotations

import math

from ..constants import CONSTANTS
from ..models import POSITIVE_INPUTS, Check, Model, register

R = CONSTANTS["R"].value
POSITIVE_INPUTS.update({"molar_mass", "heat_capacity_ratio", "frequency", "thermal_diffusivity"})
_IN = {"temperature": ("K", "gas temperature"), "molar_mass": ("kg/mol", "molar mass (dry air 28.96 g/mol)")}
_GAMMA = {"heat_capacity_ratio": ("1", "cp / cv (air 1.40, helium 1.67, CO2 1.29)")}
_OUT = {"speed": "m/s"}


def _newton(x):
    return {"speed": math.sqrt(R * x["temperature"] / x["molar_mass"])}


def _laplace(x):
    return {"speed": math.sqrt(x["heat_capacity_ratio"] * R * x["temperature"] / x["molar_mass"])}


def _regime(x, y):
    """Isothermal needs heat to diffuse across a wavelength within a period: diffusion length per cycle
    sqrt(D / (pi f)) compared with lambda / (2 pi). Returns that ratio or None."""
    if "frequency" not in x or "thermal_diffusivity" not in x:
        return None
    lam = y["speed"] / x["frequency"]
    return math.sqrt(x["thermal_diffusivity"] / (math.pi * x["frequency"])) / (lam / (2 * math.pi))


_IDEAL = Check("ideal gas, no dispersion or absorption", None,
               "not checkable from inputs: humidity raises the speed by up to ~0.5 % in warm air; dense gases "
               "near condensation deviate from the ideal-gas law")


def _newton_checks(x, y):
    ratio = _regime(x, y)
    if ratio is None:
        return [Check("compressions isothermal (heat diffuses across a wavelength each cycle)", None,
                      "not checkable: give frequency and the gas's thermal_diffusivity"), _IDEAL]
    return [Check("compressions isothermal (heat diffuses across a wavelength each cycle)", ratio > 1,
                  f"diffusion length per cycle / (wavelength / 2 pi) = {ratio:.3g}; audible sound in air is far "
                  "too fast for heat to flow, so it is adiabatic"), _IDEAL]


def _laplace_checks(x, y):
    ratio = _regime(x, y)
    if ratio is None:
        return [Check("compressions adiabatic", None, "not checkable: give frequency and thermal_diffusivity"),
                _IDEAL]
    return [Check("compressions adiabatic (heat cannot diffuse across a wavelength)", ratio < 0.1,
                  f"diffusion length per cycle / (wavelength / 2 pi) = {ratio:.3g}"), _IDEAL]


register(Model(
    "sound_newton_isothermal", "speed_of_sound", "acoustics", "Speed of sound, Newton (isothermal)",
    "c = sqrt(R T / M)", _IN, _OUT, _newton, _newton_checks, ["ideal gas", "isothermal compressions"],
    "Newton, Principia (1687), Book II, Props. 48-50; Kinsler et al., Fundamentals of Acoustics, 4th ed., ch. 5",
    params={"also_needs": ["frequency", "thermal_diffusivity"]}))
register(Model(
    "sound_laplace_adiabatic", "speed_of_sound", "acoustics", "Speed of sound, Laplace (adiabatic)",
    "c = sqrt(gamma R T / M)", _IN | _GAMMA, _OUT, _laplace, _laplace_checks,
    ["ideal gas", "adiabatic, reversible compressions"],
    "Laplace, Ann. Chim. Phys. 3, 238 (1816); Kinsler et al., Fundamentals of Acoustics, 4th ed., ch. 5; "
    "measured value for comparison: Cramer, J. Acoust. Soc. Am. 93, 2510 (1993)",
    params={"also_needs": ["frequency", "thermal_diffusivity"]}))
