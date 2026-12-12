"""Physical constants and material properties, each with its source and standard uncertainty.

Constants: CODATA 2018 recommended values (NIST, https://physics.nist.gov/cuu/Constants/). Values the SI defines
exactly have zero uncertainty.

Materials: typical handbook values near 20 degC and 1 atm (CRC Handbook of Chemistry and Physics; NIST WebBook for
fluids). Real samples differ (alloy, purity, temperature), so each property carries a deliberately wide standard
uncertainty that says how far a sample "of that name" may plausibly be from the listed value. These are not
measurements of the creator's sample: a report must say so, and a measured value always replaces them.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Value:
    value: float
    unc: float  # standard uncertainty (1 sigma)
    unit: str
    source: str


CODATA = "CODATA 2018 (NIST)"
CONSTANTS: dict[str, Value] = {
    "g_n": Value(9.80665, 0.0, "m/s^2", "standard acceleration of gravity, exact by definition (CGPM 1901)"),
    "R": Value(8.314462618, 0.0, "J/molK", f"molar gas constant, exact, {CODATA}"),
    "k_B": Value(1.380649e-23, 0.0, "J/K", f"Boltzmann constant, exact, {CODATA}"),
    "sigma_SB": Value(5.670374419e-8, 0.0, "W/m^2K^4", f"Stefan-Boltzmann constant, exact, {CODATA}"),
    "G": Value(6.67430e-11, 0.00015e-11, "m^3/kgs^2", f"Newtonian constant of gravitation, {CODATA}"),
    "c": Value(299792458.0, 0.0, "m/s", f"speed of light in vacuum, exact, {CODATA}"),
}

HANDBOOK = "typical handbook value at ~20 degC, 1 atm (CRC Handbook / NIST WebBook); not a measurement of your sample"
# material -> property -> Value
MATERIALS: dict[str, dict[str, Value]] = {
    "water": {
        "density": Value(998.2, 0.5, "kg/m^3", HANDBOOK),
        "viscosity": Value(1.002e-3, 0.02e-3, "Pa*s", HANDBOOK),
        "specific_heat": Value(4182, 5, "J/kgK", HANDBOOK),
        "conductivity": Value(0.598, 0.01, "W/mK", HANDBOOK),
    },
    "air": {
        "density": Value(1.204, 0.02, "kg/m^3", HANDBOOK),
        "viscosity": Value(1.81e-5, 0.03e-5, "Pa*s", HANDBOOK),
        "specific_heat": Value(1005, 5, "J/kgK", HANDBOOK),
        "conductivity": Value(0.0257, 0.0005, "W/mK", HANDBOOK),
    },
    "glycerol": {
        "density": Value(1261, 3, "kg/m^3", HANDBOOK),
        # viscosity falls ~7 %/K near room temperature and with absorbed water: wide on purpose
        "viscosity": Value(1.41, 0.15, "Pa*s", HANDBOOK + "; strongly temperature- and water-content dependent"),
    },
    "copper": {
        "density": Value(8960, 30, "kg/m^3", HANDBOOK),
        "specific_heat": Value(385, 3, "J/kgK", HANDBOOK),
        "conductivity": Value(398, 10, "W/mK", HANDBOOK + "; alloys are much lower"),
    },
    "aluminium": {
        "density": Value(2700, 30, "kg/m^3", HANDBOOK),
        "specific_heat": Value(897, 10, "J/kgK", HANDBOOK),
        "conductivity": Value(220, 25, "W/mK", HANDBOOK + "; pure ~237, common alloys 120-200"),
    },
    "steel": {
        "density": Value(7850, 50, "kg/m^3", HANDBOOK + "; carbon steel"),
        "specific_heat": Value(470, 20, "J/kgK", HANDBOOK + "; carbon steel"),
        "conductivity": Value(45, 8, "W/mK", HANDBOOK + "; carbon steel; stainless ~15"),
    },
    "glass": {
        "density": Value(2500, 50, "kg/m^3", HANDBOOK + "; soda-lime"),
        "specific_heat": Value(840, 30, "J/kgK", HANDBOOK + "; soda-lime"),
        "conductivity": Value(1.0, 0.1, "W/mK", HANDBOOK + "; soda-lime"),
    },
}

# Van der Waals constants (CRC Handbook, converted to SI): a in Pa m^6/mol^2, b in m^3/mol.
VAN_DER_WAALS: dict[str, tuple[float, float]] = {
    "CO2": (0.3640, 4.267e-5),
    "N2": (0.1370, 3.87e-5),
    "O2": (0.1382, 3.19e-5),
    "H2O": (0.5536, 3.049e-5),
    "He": (0.00346, 2.38e-5),
    "CH4": (0.2283, 4.278e-5),
}
