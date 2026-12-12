"""Counterflow heat exchanger rating: effectiveness-NTU (exact for constant U and cp) vs arithmetic-mean
temperature difference (the old shortcut, which overstates the duty when the end temperature differences differ)."""
from __future__ import annotations

import math

from ..models import POSITIVE_INPUTS, Check, Model, register

POSITIVE_INPUTS.update({"ua", "c_hot", "c_cold"})
_IN = {"ua": ("W/K", "overall conductance U x area"), "t_hot_in": ("K", "hot stream inlet temperature"),
       "t_cold_in": ("K", "cold stream inlet temperature"),
       "c_hot": ("W/K", "hot stream capacity rate (mass flow x cp)"),
       "c_cold": ("W/K", "cold stream capacity rate (mass flow x cp)")}
_OUT = {"heat_flow": "W", "t_hot_out": "K", "t_cold_out": "K", "effectiveness": "1"}


def _outlets(x, q):
    return {"heat_flow": q, "t_hot_out": x["t_hot_in"] - q / x["c_hot"], "t_cold_out": x["t_cold_in"] + q / x["c_cold"],
            "effectiveness": q / (min(x["c_hot"], x["c_cold"]) * (x["t_hot_in"] - x["t_cold_in"]))}


def counterflow_effectiveness(ntu: float, cr: float) -> float:
    if abs(1 - cr) < 1e-9:
        return ntu / (1 + ntu)
    e = math.exp(-ntu * (1 - cr))
    return (1 - e) / (1 - cr * e)


def _entu(x):
    if x["t_hot_in"] <= x["t_cold_in"]:
        raise ValueError("hot inlet must be warmer than cold inlet")
    cmin, cmax = sorted((x["c_hot"], x["c_cold"]))
    eps = counterflow_effectiveness(x["ua"] / cmin, cmin / cmax)
    return _outlets(x, eps * cmin * (x["t_hot_in"] - x["t_cold_in"]))


def _amtd(x):
    if x["t_hot_in"] <= x["t_cold_in"]:
        raise ValueError("hot inlet must be warmer than cold inlet")
    dt = x["t_hot_in"] - x["t_cold_in"]
    q = x["ua"] * dt / (1 + x["ua"] / 2 * (1 / x["c_hot"] + 1 / x["c_cold"]))
    return _outlets(x, q)


def _ends(y, x):
    return x["t_hot_in"] - y["t_cold_out"], y["t_hot_out"] - x["t_cold_in"]


def _lmtd(d1, d2):
    return d1 if abs(d1 - d2) < 1e-12 * max(abs(d1), 1e-300) else (d1 - d2) / math.log(d1 / d2)


def _second_law(x, y):
    d1, d2 = _ends(y, x)
    return Check("second law (no temperature cross, effectiveness <= 1)", d1 > 0 and d2 > 0 and y["effectiveness"] <= 1,
                 f"end differences {d1:.4g} K and {d2:.4g} K, effectiveness {y['effectiveness']:.4g}", "conservation")


_CONST = Check("constant U and specific heats, no phase change, no heat loss to surroundings", None,
               "not checkable from inputs: U varies with temperature and fouling grows with time")


def _entu_checks(x, y):
    d1, d2 = _ends(y, x)
    out = [_second_law(x, y)]
    if d1 > 0 and d2 > 0:
        lm = _lmtd(d1, d2)
        diff = abs(x["ua"] * lm - y["heat_flow"]) / y["heat_flow"]
        out.append(Check("rate equation consistent (Q = UA x LMTD of the outlet temperatures)", bool(diff < 1e-9),
                         f"relative difference {diff:.1e}", "numerical"))
    return out + [_CONST]


def _amtd_checks(x, y):
    d1, d2 = _ends(y, x)
    out = [_second_law(x, y)]
    if d1 > 0 and d2 > 0:
        err = ((d1 + d2) / 2) / _lmtd(d1, d2) - 1
        out.append(Check("end temperature differences similar (arithmetic mean within 1 % of log mean)", err < 0.01,
                         f"ratio of end differences {max(d1, d2) / min(d1, d2):.3g}; arithmetic mean exceeds the log "
                         f"mean by {err * 100:.2g} %"))
    return out + [_CONST]


_ASSUME = ["counterflow", "steady state", "constant U and cp", "adiabatic shell"]
register(Model(
    "hx_counterflow_entu", "heat_exchanger", "thermodynamics", "Counterflow heat exchanger, effectiveness-NTU",
    "NTU = UA / C_min;  C_r = C_min/C_max;  eps = (1 - exp(-NTU(1-C_r))) / (1 - C_r exp(-NTU(1-C_r))) "
    "(C_r = 1: NTU/(1+NTU));  Q = eps C_min (T_h,in - T_c,in)", _IN, _OUT, _entu, _entu_checks, _ASSUME,
    "Kays & London, Compact Heat Exchangers, 3rd ed. (1984), ch. 2; Incropera et al., Fundamentals of Heat and "
    "Mass Transfer, 7th ed., sec. 11.4, Table 11.3"))
register(Model(
    "hx_counterflow_amtd", "heat_exchanger", "thermodynamics",
    "Counterflow heat exchanger, arithmetic-mean temperature difference",
    "Q = UA (dT_1 + dT_2) / 2 with outlet temperatures from the energy balance (solved in closed form)",
    _IN, _OUT, _amtd, _amtd_checks, _ASSUME + ["arithmetic instead of logarithmic mean temperature difference"],
    "Kern, Process Heat Transfer (1950); Incropera et al., sec. 11.3 (the log-mean method this approximates)"))
