"""Joule heating of a current-carrying wire cooled by convection: constant resistance vs resistance rising
linearly with temperature (which can run away when the cooling cannot keep up)."""
from __future__ import annotations

from ..models import POSITIVE_INPUTS, Check, Model, register

POSITIVE_INPUTS.update({"current", "area"})
_IN = {"current": ("A", "current through the wire"),
       "resistance": ("ohm", "wire resistance at the reference temperature"),
       "h": ("W/m^2K", "convective heat transfer coefficient (still air ~5-25, forced air 25-250)"),
       "area": ("m^2", "cooled surface area (pi x diameter x length)"),
       "t_ambient": ("K", "surrounding air temperature")}
_TC = {"temp_coeff_resistance": ("1/K", "temperature coefficient of resistance (copper 0.00393/K at 20 degC)"),
       "t_ref": ("K", "temperature at which the resistance is given")}
_OUT = {"temperature": "K", "power": "W", "resistance_hot": "ohm"}


def resistance_at(r_ref: float, alpha: float, t_ref: float, t: float) -> float:
    return r_ref * (1 + alpha * (t - t_ref))


def _const(x):
    p = x["current"] ** 2 * x["resistance"]
    return {"temperature": x["t_ambient"] + p / (x["h"] * x["area"]), "power": p, "resistance_hot": x["resistance"]}


def _linear(x):
    p0, g, a = x["current"] ** 2 * x["resistance"], x["h"] * x["area"], x["temp_coeff_resistance"]
    if g <= p0 * a:
        raise ValueError(f"thermal runaway: heating grows {p0 * a:.3g} W/K faster than cooling {g:.3g} W/K; "
                         "no steady temperature (the wire heats until something melts or fuses)")
    dt = p0 * (1 + a * (x["t_ambient"] - x["t_ref"])) / (g - p0 * a)
    t = x["t_ambient"] + dt
    r = resistance_at(x["resistance"], a, x["t_ref"], t)
    return {"temperature": t, "power": x["current"] ** 2 * r, "resistance_hot": r}


_UNIFORM = Check("uniform wire temperature, constant h, radiation negligible", None,
                 "not checkable from inputs: natural-convection h rises with temperature and a hot bare wire also "
                 "radiates; insulated wire is hotter inside")


def _balance(x, y):
    gen, lost = y["power"], x["h"] * x["area"] * (y["temperature"] - x["t_ambient"])
    resid = abs(gen - lost) / max(gen, 1e-300)
    return Check("energy balance (Joule heat = convected heat)", bool(resid < 1e-9), f"relative residual {resid:.1e}",
                 "conservation")


def _const_checks(x, y):
    out = [_balance(x, y)]
    if "temp_coeff_resistance" in x and "t_ref" in x:
        change = x["temp_coeff_resistance"] * (y["temperature"] - x["t_ref"])
        out.append(Check("resistance change with temperature negligible (< 2 %)", abs(change) < 0.02,
                         f"at {y['temperature'] - 273.15:.4g} degC the resistance differs by {change * 100:.3g} % "
                         "from its reference value"))
    else:
        out.append(Check("resistance change with temperature negligible", None,
                         "not checkable: give temp_coeff_resistance and t_ref"))
    return out + [_UNIFORM]


def _linear_checks(x, y):
    span = y["temperature"] - x["t_ref"]
    return [_balance(x, y),
            Check("linear R(T) within its fitted range (|T - T_ref| < 180 K, ~1-2 % for copper)", abs(span) < 180,
                  f"T - T_ref = {span:.4g} K"),
            _UNIFORM]


register(Model(
    "wire_joule_constant_r", "wire_heating", "electromagnetism+thermodynamics",
    "Joule-heated wire, constant resistance", "P = I^2 R;  T = T_amb + P / (h A)", _IN, _OUT, _const, _const_checks,
    ["steady state", "resistance independent of temperature"],
    "Joule (1841); Incropera et al., Fundamentals of Heat and Mass Transfer, 7th ed., sec. 3.5 (conduction with energy generation)",
    params={"also_needs": ["temp_coeff_resistance", "t_ref"]}))
register(Model(
    "wire_joule_linear_r", "wire_heating", "electromagnetism+thermodynamics",
    "Joule-heated wire, resistance rising with temperature",
    "I^2 R0 (1 + alpha (T - T_ref)) = h A (T - T_amb)  ->  T - T_amb = I^2 R0 (1 + alpha (T_amb - T_ref)) / "
    "(h A - I^2 R0 alpha);  runaway if h A <= I^2 R0 alpha", _IN | _TC, _OUT, _linear, _linear_checks,
    ["steady state", "linear temperature coefficient of resistance"],
    "Incropera et al., sec. 3.5; temperature coefficient: CRC Handbook of Chemistry and Physics, 'Electrical "
    "resistivity of pure metals'; IEC 60028 (annealed copper 0.00393/K)"))
