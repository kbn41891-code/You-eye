"""Radioactive decay: parent alone vs parent-daughter chain (Bateman), e.g. a Mo-99 / Tc-99m generator or radon
growing into a sealed radium source."""
from __future__ import annotations

import math

import numpy as np

from ..models import POSITIVE_INPUTS, Check, Model, register
from ..solvers import rk4

LN2 = math.log(2)
POSITIVE_INPUTS.update({"parent_half_life", "daughter_half_life", "initial_activity", "branching_ratio"})
_IN = {"parent_half_life": ("s", "parent half-life"), "initial_activity": ("Bq", "parent activity at t = 0"),
       "time": ("s", "elapsed time")}
_D = {"daughter_half_life": ("s", "daughter half-life"),
      "branching_ratio": ("1", "fraction of parent decays that feed the daughter (Mo-99 -> Tc-99m: 0.876)")}
_OUT = {"parent_activity": "Bq", "daughter_activity": "Bq", "total_activity": "Bq"}


def _parent(x):
    a = x["initial_activity"] * math.exp(-LN2 / x["parent_half_life"] * x["time"])
    return {"parent_activity": a, "daughter_activity": 0.0, "total_activity": a}


def daughter_activity(a0, tp, td, br, t):
    """Bateman solution for a daughter starting at zero; equal half-lives use the limiting form."""
    lp, ld = LN2 / tp, LN2 / td
    if abs(ld - lp) < 1e-9 * ld:
        return br * a0 * ld * t * math.exp(-lp * t)
    return br * a0 * ld / (ld - lp) * (math.exp(-lp * t) - math.exp(-ld * t))


def _chain(x):
    p = _parent(x)["parent_activity"]
    d = daughter_activity(x["initial_activity"], x["parent_half_life"], x["daughter_half_life"],
                          x["branching_ratio"], x["time"])
    return {"parent_activity": p, "daughter_activity": d, "total_activity": p + d}


_FURTHER = Check("granddaughter and later members ignored", None,
                 "not checkable from inputs: if the daughter is itself radioactive into a short-lived chain (radon -> "
                 "polonium ...), those add activity too")


def _parent_checks(x, y):
    if "daughter_half_life" not in x:
        return [Check("daughter activity negligible", None, "not checkable: give daughter_half_life "
                      "(a stable daughter adds nothing)")]
    d = daughter_activity(x["initial_activity"], x["parent_half_life"], x["daughter_half_life"],
                          x.get("branching_ratio", 1.0), x["time"])
    share = d / (d + y["parent_activity"]) if d + y["parent_activity"] > 0 else 0
    return [Check("daughter activity negligible (< 1 % of total)", share < 0.01,
                  f"radioactive daughter is {share * 100:.3g} % of the total activity at this time")]


def _chain_checks(x, y):
    lp, ld, br = LN2 / x["parent_half_life"], LN2 / x["daughter_half_life"], x["branching_ratio"]
    t = x["time"]
    # independent check: integrate dNp/dt = -lp Np, dNd/dt = br lp Np - ld Nd with RK4 (at most 20 000 steps)
    if t <= 0:
        return [Check("branching ratio between 0 and 1", 0 <= br <= 1, f"{br:.4g}"), _FURTHER]
    steps = min(20000, math.ceil(t / (min(1 / lp, 1 / ld) / 200)))
    h = t / steps
    if h * max(lp, ld) > 0.5:
        num_check = Check("Bateman solution matches numerical integration", None,
                          f"skipped: {t * max(lp, ld):.3g} decay constants elapsed, too many for the step budget")
    else:
        f = lambda _, s: np.array([-lp * s[0], br * lp * s[0] - ld * s[1]])
        n = rk4(f, [x["initial_activity"] / lp, 0.0], t, h).y[-1]
        diff = abs(ld * n[1] - y["daughter_activity"]) / max(y["daughter_activity"], 1e-12 * x["initial_activity"])
        num_check = Check("Bateman solution matches numerical integration", bool(diff < 1e-5),
                          f"difference {diff:.1e}", "numerical")
    return [Check("branching ratio between 0 and 1", 0 <= br <= 1, f"{br:.4g}"),
            num_check,
            _FURTHER]


_ASSUME = ["exponential decay with constant half-lives", "daughter absent at t = 0", "nothing removed (sealed)"]
register(Model(
    "decay_parent_only", "radioactive_decay", "nuclear", "Radioactive decay, parent only",
    "A(t) = A0 exp(-ln2 t / T_half)", _IN, _OUT, _parent, _parent_checks, _ASSUME + ["daughter stable or ignored"],
    "Rutherford & Soddy, Phil. Mag. 4, 370 (1902); Krane, Introductory Nuclear Physics (1988), ch. 6",
    params={"also_needs": ["daughter_half_life", "branching_ratio"]}))
register(Model(
    "decay_bateman_chain", "radioactive_decay", "nuclear", "Radioactive decay, parent-daughter chain (Bateman)",
    "A_d(t) = b A0 l_d / (l_d - l_p) (exp(-l_p t) - exp(-l_d t));  l = ln2 / T_half", _IN | _D, _OUT, _chain,
    _chain_checks, _ASSUME,
    "Bateman, Proc. Cambridge Phil. Soc. 15, 423 (1910); Cherry, Sorenson & Phelps, Physics in Nuclear Medicine, "
    "4th ed., ch. 5 (Mo-99 / Tc-99m generator)"))
