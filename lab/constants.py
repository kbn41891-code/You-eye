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
    "mu_0": Value(1.25663706212e-6, 0.00000000019e-6, "N/A^2", f"vacuum magnetic permeability, {CODATA}"),
    "GM_earth": Value(3.986004418e14, 8e5, "m^3/s^2", "geocentric gravitational constant (IERS Conventions 2010)"),
    "R_earth": Value(6.3710e6, 1e3, "m", "mean Earth radius (IUGG); the planet is not a sphere: +-11 km"),
    "GM_sun": Value(1.32712440041e20, 1e10, "m^3/s^2", "heliocentric gravitational constant (IAU 2015 / DE440)"),
    "GM_moon": Value(4.9028e12, 1e8, "m^3/s^2", "lunar gravitational parameter (NASA JPL GRAIL)"),
    "R_moon": Value(1.7374e6, 1e3, "m", "mean lunar radius (IAU)"),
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
        "molar_mass": Value(28.9645e-3, 0.0005e-3, "kg/mol", "dry air, U.S. Standard Atmosphere 1976 / ISO 2533 "
                            "(28.9644-28.9647 g/mol); humid air is lighter"),
        "heat_capacity_ratio": Value(1.400, 0.002, "1", HANDBOOK + "; dry air 0-100 degC (1.4005 at 0 degC); "
                                     "falls slowly with temperature, 1.39 near 200 degC"),
        "thermal_diffusivity": Value(2.12e-5, 0.05e-5, "m^2/s", HANDBOOK + "; k / (rho cp) from the values above"),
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
        "youngs_modulus": Value(117e9, 8e9, "Pa", HANDBOOK),
        "poisson": Value(0.34, 0.01, "1", HANDBOOK),
        "yield_strength": Value(70e6, 40e6, "Pa", HANDBOOK + "; annealed; cold-worked up to ~300 MPa"),
        "emissivity": Value(0.1, 0.07, "1", HANDBOOK + "; oxidised up to ~0.7"),
        "resistivity": Value(1.68e-8, 0.03e-8, "ohm*m", HANDBOOK + "; annealed pure copper at 20 degC (CRC: "
                             "1.678 uohm cm at 293 K); alloys and cold work are higher"),
        "temp_coeff_resistance": Value(3.93e-3, 0.05e-3, "1/K", HANDBOOK + "; referred to 20 degC (CRC; IEC 60028 "
                                       "annealed copper standard 0.00393/K); linear fit, within ~1 % of CRC tabulated "
                                       "resistivity from 273 to 400 K, ~1.5 % low at 500 K"),
    },
    "aluminium": {
        "density": Value(2700, 30, "kg/m^3", HANDBOOK),
        "specific_heat": Value(897, 10, "J/kgK", HANDBOOK),
        "conductivity": Value(220, 25, "W/mK", HANDBOOK + "; pure ~237, common alloys 120-200"),
        "youngs_modulus": Value(69e9, 3e9, "Pa", HANDBOOK),
        "poisson": Value(0.33, 0.01, "1", HANDBOOK),
        "yield_strength": Value(150e6, 100e6, "Pa", HANDBOOK + "; alloy and temper dependent: 1100-O ~35, 6061-T6 ~276, 7075-T6 ~500 MPa"),
        "emissivity": Value(0.1, 0.07, "1", HANDBOOK + "; bare; anodised ~0.8"),
    },
    "steel": {
        "density": Value(7850, 50, "kg/m^3", HANDBOOK + "; carbon steel"),
        "specific_heat": Value(470, 20, "J/kgK", HANDBOOK + "; carbon steel"),
        "conductivity": Value(45, 8, "W/mK", HANDBOOK + "; carbon steel; stainless ~15"),
        "youngs_modulus": Value(200e9, 8e9, "Pa", HANDBOOK + "; carbon steel"),
        "poisson": Value(0.29, 0.01, "1", HANDBOOK + "; carbon steel"),
        "yield_strength": Value(250e6, 40e6, "Pa", HANDBOOK + "; structural carbon steel (A36/S235); grades range 200-1500 MPa"),
        "emissivity": Value(0.6, 0.2, "1", HANDBOOK + "; oxidised; polished ~0.1, painted ~0.9"),
    },
    "glass": {
        "density": Value(2500, 50, "kg/m^3", HANDBOOK + "; soda-lime"),
        "specific_heat": Value(840, 30, "J/kgK", HANDBOOK + "; soda-lime"),
        "conductivity": Value(1.0, 0.1, "W/mK", HANDBOOK + "; soda-lime"),
        "youngs_modulus": Value(70e9, 4e9, "Pa", HANDBOOK + "; soda-lime"),
        "poisson": Value(0.22, 0.01, "1", HANDBOOK + "; soda-lime"),
        "emissivity": Value(0.92, 0.03, "1", HANDBOOK + "; soda-lime"),
    },
    "wood_pine": {
        "density": Value(500, 80, "kg/m^3", HANDBOOK + "; dry; species and moisture dependent"),
        "conductivity": Value(0.12, 0.03, "W/mK", HANDBOOK + "; across the grain"),
        "youngs_modulus": Value(9e9, 2e9, "Pa", HANDBOOK + "; along the grain"),
    },
    "concrete": {
        "density": Value(2400, 100, "kg/m^3", HANDBOOK),
        "conductivity": Value(1.4, 0.4, "W/mK", HANDBOOK),
        "specific_heat": Value(880, 60, "J/kgK", HANDBOOK),
    },
    "ice": {
        "density": Value(917, 2, "kg/m^3", HANDBOOK + "; at 0 degC"),
    },
    "seawater": {
        "density": Value(1025, 3, "kg/m^3", HANDBOOK + "; salinity ~35 g/kg"),
        "viscosity": Value(1.08e-3, 0.03e-3, "Pa*s", HANDBOOK),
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
