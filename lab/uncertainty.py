"""Uncertainty propagation and sensitivity analysis.

Two independent methods, compared on every run:
- Linear (GUM, JCGM 100:2008): first-order Taylor expansion with central-difference sensitivity coefficients.
  Also gives each input's share of the output variance (the sensitivity analysis).
- Monte Carlo (GUM Supplement 1, JCGM 101:2008): sample the inputs, run the model, read the spread.
  Inputs are independent normals, truncated where the physics needs a positive value.

When the two disagree by more than 10 % the model is non-linear over the input spread: the report says so and
the Monte Carlo interval is the one to trust. Monte Carlo samples are added in batches until the output standard
deviation is known to about 1.5 % (relative standard error 1/sqrt(2(n-1))) or the batch budget is spent (resource objective: no more
samples than the answer needs).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass
class Propagated:
    mean: float
    std_linear: float
    std_mc: float
    p2_5: float
    p97_5: float
    samples: int
    shares: dict[str, float]   # input -> fraction of linear variance
    coefficients: dict[str, float]  # d output / d input
    nonlinear: bool
    failures: int              # Monte Carlo samples where the model raised (outside its domain)


def _public(y: dict) -> dict[str, float]:
    return {k: float(v) for k, v in y.items() if not k.startswith("_") and isinstance(v, (int, float))}


def propagate(fn, values: dict[str, float], uncs: dict[str, float], positive: set[str], *,
              seed: int = 0, batch: int = 400, max_batches: int = 25,
              std_rtol: float = 0.015) -> dict[str, Propagated]:
    base = _public(fn(values))
    outs = list(base)
    varying = [k for k, u in uncs.items() if u > 0]

    coeffs: dict[str, dict[str, float]] = {o: {} for o in outs}
    for k in varying:
        h = uncs[k] * 1e-3 or 1e-9
        up, dn = dict(values), dict(values)
        up[k] += h
        dn[k] -= h
        yu, yd = _public(fn(up)), _public(fn(dn))
        for o in outs:
            coeffs[o][k] = (yu[o] - yd[o]) / (2 * h)

    rng = np.random.default_rng(seed)
    samples: dict[str, list[float]] = {o: [] for o in outs}
    failures = 0
    for b in range(max_batches):
        draws = {k: rng.normal(values[k], uncs[k], batch) for k in varying}
        for k in [v for v in varying if v in positive]:
            draws[k] = np.abs(draws[k])  # reflect at zero: a negative length or mass is not a physical sample
        for i in range(batch):
            x = dict(values)
            for k in varying:
                x[k] = float(draws[k][i])
            try:
                y = _public(fn(x))
            except (ValueError, ZeroDivisionError, OverflowError, KeyError):
                failures += 1
                continue
            for o in outs:
                samples[o].append(y[o])
        n = len(samples[outs[0]]) if outs else 0
        # relative standard error of a sample standard deviation is ~1/sqrt(2(n-1))
        if not varying or (n > 1 and 1 / math.sqrt(2 * (n - 1)) < std_rtol):
            break

    result = {}
    for o in outs:
        var_terms = {k: (coeffs[o][k] * uncs[k]) ** 2 for k in varying}
        var = sum(var_terms.values())
        arr = np.asarray(samples[o]) if samples[o] else np.asarray([base[o]])
        std_mc = float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0
        std_lin = math.sqrt(var)
        scale = max(abs(base[o]), 1e-300)
        if std_mc < 1e-10 * scale:   # floating-point noise from inputs this output does not depend on
            std_mc = 0.0
        if std_lin < 1e-10 * scale:
            std_lin = 0.0
        nonlin = std_lin > 0 and abs(std_mc - std_lin) / std_lin > 0.10
        result[o] = Propagated(
            mean=base[o], std_linear=std_lin, std_mc=std_mc,
            p2_5=float(np.percentile(arr, 2.5)), p97_5=float(np.percentile(arr, 97.5)), samples=len(arr),
            shares={k: (t / var if var else 0.0) for k, t in var_terms.items()},
            coefficients=coeffs[o], nonlinear=nonlin, failures=failures)
    return result
