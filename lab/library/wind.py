"""Wind turbine power from momentum (actuator-disc) theory: the Betz limit vs a rotor at a given axial induction."""
from __future__ import annotations

from ..models import POSITIVE_INPUTS, Check, Model, register

POSITIVE_INPUTS.update({"wind_speed", "area"})
_IN = {"wind_speed": ("m/s", "free-stream wind speed"), "area": ("m^2", "rotor swept area (pi R^2)"),
       "fluid_density": ("kg/m^3", "air density (1.225 at sea level, 15 degC)")}
_OUT = {"power": "W", "power_coefficient": "1", "thrust": "N"}
BETZ = 16 / 27


def _disc(x, a):
    q = 0.5 * x["fluid_density"] * x["area"] * x["wind_speed"] ** 2
    cp, ct = 4 * a * (1 - a) ** 2, 4 * a * (1 - a)
    return {"power": cp * q * x["wind_speed"], "power_coefficient": cp, "thrust": ct * q, "_a": a}


def _betz(x):
    return _disc(x, 1 / 3)


def _actuator(x):
    return _disc(x, x["induction_factor"])


def _momentum(x, y):
    # independent energy check: power extracted = thrust x air speed through the disc, U (1 - a)
    via_thrust = y["thrust"] * x["wind_speed"] * (1 - y["_a"])
    resid = abs(via_thrust - y["power"]) / max(abs(y["power"]), 1e-300)
    return [Check("energy consistent (P = thrust x velocity at the disc)", bool(resid < 1e-12),
                  f"relative residual {resid:.1e}", "conservation"),
            Check("power coefficient within the Betz limit 16/27", y["power_coefficient"] <= BETZ + 1e-12,
                  f"Cp = {y['power_coefficient']:.4g} vs 0.593", "conservation")]


_REAL = Check("ideal rotor (no wake rotation, tip or drag losses)", None,
              "not checkable from inputs: real large turbines reach Cp ~0.45-0.50, small ones ~0.3-0.4")


def _betz_checks(x, y):
    return _momentum(x, y) + [_REAL]


def _actuator_checks(x, y):
    a = x["induction_factor"]
    return _momentum(x, y) + [
        Check("momentum theory valid (0 <= a < 0.4; above it the wake turns turbulent)", 0 <= a < 0.4,
              f"axial induction a = {a:.3g}; above ~0.4 measured thrust departs from 4a(1-a) (Glauert)"), _REAL]


_ASSUME = ["steady, uniform, incompressible flow through a thin disc", "no wake rotation"]
register(Model(
    "wind_betz_limit", "wind_turbine_power", "fluids", "Wind turbine, Betz limit (ideal rotor at a = 1/3)",
    "P = (16/27) (1/2) rho A U^3;  T = (8/9) (1/2) rho A U^2", _IN, _OUT, _betz, _betz_checks,
    _ASSUME + ["optimal loading (a = 1/3)"],
    "Betz, Z. ges. Turbinenwesen 26, 307 (1920); Burton et al., Wind Energy Handbook, 2nd ed. (2011), sec. 3.2; "
    "Manwell, McGowan & Rogers, Wind Energy Explained, 2nd ed., sec. 3.2"))
register(Model(
    "wind_actuator_disc", "wind_turbine_power", "fluids", "Wind turbine, actuator disc at a given induction",
    "Cp = 4a(1-a)^2;  Ct = 4a(1-a);  P = Cp (1/2) rho A U^3", _IN | {
        "induction_factor": ("1", "axial induction a: fractional slowing of the wind at the rotor")},
    _OUT, _actuator, _actuator_checks, _ASSUME,
    "Rankine (1865), Froude (1889); Burton et al., Wind Energy Handbook, 2nd ed., sec. 3.2; Glauert, "
    "'Airplane Propellers', in Durand (ed.), Aerodynamic Theory, vol. IV (1935)"))
