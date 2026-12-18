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
    "MPa": ("pressure", 1e6, 0), "GPa": ("pressure", 1e9, 0), "psi": ("pressure", 6894.757, 0),
    "N": ("force", 1, 0), "kN": ("force", 1e3, 0), "mN": ("force", 1e-3, 0),
    "N/m": ("stiffness", 1, 0), "kN/m": ("stiffness", 1e3, 0),
    "N*s/m": ("damping", 1, 0),
    "m^3/s": ("flow_rate", 1, 0), "L/s": ("flow_rate", 1e-3, 0), "L/min": ("flow_rate", 1e-3 / 60, 0),
    "m^3/s^2": ("gravitational_parameter", 1, 0),
    "J/mol": ("molar_energy", 1, 0), "kJ/mol": ("molar_energy", 1e3, 0), "eV": ("energy", 1.602176634e-19, 0),
    "1/s": ("rate", 1, 0), "1/min": ("rate", 1 / 60, 0), "Hz": ("rate", 1, 0),
    "T": ("magnetic_field", 1, 0), "mT": ("magnetic_field", 1e-3, 0), "G": ("magnetic_field", 1e-4, 0),
    "W/m^2": ("heat_flux", 1, 0), "day": ("time", 86400, 0), "um": ("length", 1e-6, 0),
    "ksi": ("pressure", 6894.757e3, 0),
    "m^4": ("second_moment", 1, 0), "cm^4": ("second_moment", 1e-8, 0), "mm^4": ("second_moment", 1e-12, 0),
    "W/K": ("thermal_conductance", 1, 0), "kW/K": ("thermal_conductance", 1e3, 0),
    "ohm*m": ("resistivity", 1, 0), "uohm*cm": ("resistivity", 1e-8, 0),
    "1/K": ("temperature_coefficient", 1, 0),
    "N/V": ("force_factor", 1, 0), "mN/V": ("force_factor", 1e-3, 0),
    "pF": ("capacitance", 1e-12, 0), "kHz": ("rate", 1e3, 0),
    "mW": ("power", 1e-3, 0), "uW": ("power", 1e-6, 0),
    "H": ("inductance", 1, 0), "mH": ("inductance", 1e-3, 0), "uH": ("inductance", 1e-6, 0),
    "kW": ("power", 1e3, 0), "MW": ("power", 1e6, 0),
    "y": ("time", 365.25 * 86400, 0),  # Julian year, as used for half-lives (NNDC)
    "Bq": ("activity", 1, 0), "kBq": ("activity", 1e3, 0), "MBq": ("activity", 1e6, 0), "GBq": ("activity", 1e9, 0),
    "Ci": ("activity", 3.7e10, 0), "mCi": ("activity", 3.7e7, 0),
    "kg/mol": ("molar_mass", 1, 0), "g/mol": ("molar_mass", 1e-3, 0),
    "m^2/s": ("diffusivity", 1, 0),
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
