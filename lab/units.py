"""Unit conversion to SI with dimension checks.

Small on purpose: every model declares the SI unit of each input, and an experiment may give a value in any unit
of the same dimension. Mixing dimensions (seconds where metres are expected) is an error, never a silent guess.
"""
from __future__ import annotations

import math

# name -> (dimension, factor to SI, offset to SI)
UNITS: dict[str, tuple[str, float, float]] = {
    "1": ("none", 1, 0),
    "m": ("length", 1, 0), "cm": ("length", 1e-2, 0), "mm": ("length", 1e-3, 0), "km": ("length", 1e3, 0),
    "s": ("time", 1, 0), "ms": ("time", 1e-3, 0), "min": ("time", 60, 0), "h": ("time", 3600, 0),
    "kg": ("mass", 1, 0), "g": ("mass", 1e-3, 0),
    "rad": ("angle", 1, 0), "deg": ("angle", math.pi / 180, 0),
    "m/s": ("speed", 1, 0), "km/h": ("speed", 1 / 3.6, 0),
    "m/s^2": ("acceleration", 1, 0),
    "m^2": ("area", 1, 0), "cm^2": ("area", 1e-4, 0), "mm^2": ("area", 1e-6, 0),
    "m^3": ("volume", 1, 0), "cm^3": ("volume", 1e-6, 0), "L": ("volume", 1e-3, 0),
    "kg/m^3": ("density", 1, 0), "g/cm^3": ("density", 1e3, 0),
    "ohm": ("resistance", 1, 0), "kohm": ("resistance", 1e3, 0), "Mohm": ("resistance", 1e6, 0),
    "F": ("capacitance", 1, 0), "uF": ("capacitance", 1e-6, 0), "nF": ("capacitance", 1e-9, 0),
    "V": ("voltage", 1, 0), "mV": ("voltage", 1e-3, 0),
    "J": ("energy", 1, 0),
    "K": ("temperature", 1, 0), "degC": ("temperature", 1, 273.15),
    "W/m^2K": ("heat_transfer_coeff", 1, 0),
    "W/mK": ("conductivity", 1, 0),
    "J/kgK": ("specific_heat", 1, 0),
    "Pa*s": ("viscosity", 1, 0), "mPa*s": ("viscosity", 1e-3, 0), "cP": ("viscosity", 1e-3, 0),
    "mol": ("amount", 1, 0), "mmol": ("amount", 1e-3, 0),
    "Pa": ("pressure", 1, 0), "kPa": ("pressure", 1e3, 0), "bar": ("pressure", 1e5, 0), "atm": ("pressure", 101325, 0),
    "W": ("power", 1, 0), "kJ": ("energy", 1e3, 0), "mJ": ("energy", 1e-3, 0),
    "A": ("current", 1, 0), "mA": ("current", 1e-3, 0),
    "degF": ("temperature", 5 / 9, 273.15 - 32 * 5 / 9),
}


class UnitError(ValueError):
    pass


def dimension(unit: str) -> str:
    if unit not in UNITS:
        raise UnitError(f"unknown unit {unit!r}; known: {', '.join(sorted(UNITS))}")
    return UNITS[unit][0]


def to_si(value: float, unc: float, unit: str, si_unit: str) -> tuple[float, float]:
    """Convert (value, standard uncertainty) to the model's SI unit. Offsets apply to values, never to uncertainties."""
    if dimension(unit) != dimension(si_unit):
        raise UnitError(f"{unit!r} is {dimension(unit)}, but this input needs {dimension(si_unit)} ({si_unit})")
    _, f, off = UNITS[unit]
    _, fs, offs = UNITS[si_unit]
    return ((value * f + off) - offs) / fs, abs(unc) * f / fs
