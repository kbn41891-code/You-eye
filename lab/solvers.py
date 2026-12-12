"""Numerical solvers with built-in convergence checks.

`integrate` runs classical RK4 at step h and again at h/2. The difference between the two, scaled by Richardson
extrapolation for a 4th-order method (diff / 15), is reported as the numerical error estimate. If it exceeds the
requested tolerance the step is halved again, up to a limit; the result always states whether it converged.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np

Deriv = Callable[[float, np.ndarray], np.ndarray]
Event = Callable[[float, np.ndarray], float]  # integration stops when this crosses zero going negative


@dataclass
class Solution:
    t: np.ndarray
    y: np.ndarray           # shape (len(t), n)
    t_event: float | None   # time the event fired, linearly interpolated
    y_event: np.ndarray | None
    steps: int


def rk4(f: Deriv, y0, t_end: float, h: float, event: Event | None = None, max_steps: int = 2_000_000) -> Solution:
    y = np.asarray(y0, dtype=float)
    t = 0.0
    ts, ys = [t], [y.copy()]
    for _ in range(max_steps):
        if t >= t_end - 1e-15:
            break
        step = min(h, t_end - t)
        k1 = f(t, y)
        k2 = f(t + step / 2, y + step / 2 * k1)
        k3 = f(t + step / 2, y + step / 2 * k2)
        k4 = f(t + step, y + step * k3)
        y_new = y + step / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        t_new = t + step
        if event is not None and t > 0 and event(t, y) >= 0 > event(t_new, y_new):
            # cubic Hermite would be nicer; linear interpolation error is checked by the h/2 comparison anyway
            e0, e1 = event(t, y), event(t_new, y_new)
            frac = e0 / (e0 - e1)
            te = t + frac * step
            ye = y + frac * (y_new - y)
            ts.append(te)
            ys.append(ye)
            return Solution(np.array(ts), np.array(ys), te, ye, len(ts) - 1)
        t, y = t_new, y_new
        ts.append(t)
        ys.append(y.copy())
    return Solution(np.array(ts), np.array(ys), None, None, len(ts) - 1)


@dataclass
class Converged:
    solution: Solution
    h: float
    error_estimate: dict[str, float]  # per reported quantity
    converged: bool
    refinements: int


def integrate(f: Deriv, y0, t_end: float, h0: float, quantities: Callable[[Solution], dict[str, float]],
              event: Event | None = None, rtol: float = 1e-6, max_refinements: int = 8) -> Converged:
    """Integrate, halving the step until every reported quantity changes by less than rtol (relative)."""
    h = h0
    coarse = rk4(f, y0, t_end, h, event)
    qc = quantities(coarse)
    for r in range(1, max_refinements + 1):
        fine = rk4(f, y0, t_end, h / 2, event)
        qf = quantities(fine)
        err = {k: abs(qf[k] - qc[k]) / 15 for k in qf}
        ok = all(err[k] <= rtol * max(abs(qf[k]), 1e-300) for k in qf)
        if ok:
            return Converged(fine, h / 2, err, True, r)
        h, coarse, qc = h / 2, fine, qf
    return Converged(coarse, h, err, False, max_refinements)


def agm(a: float, b: float, tol: float = 1e-15) -> float:
    """Arithmetic-geometric mean (used for the exact pendulum period via the complete elliptic integral)."""
    for _ in range(100):
        a, b = (a + b) / 2, (a * b) ** 0.5
        if abs(a - b) <= tol * a:
            break
    return a


def golden_max(fn: Callable[[float], float], lo: float, hi: float, tol: float = 1e-6) -> tuple[float, float]:
    """Maximise a unimodal function on [lo, hi]. Returns (x, fn(x))."""
    gr = (5 ** 0.5 - 1) / 2
    a, b = lo, hi
    c, d = b - gr * (b - a), a + gr * (b - a)
    fc, fd = fn(c), fn(d)
    while abs(b - a) > tol * max(1.0, abs(a) + abs(b)):
        if fc > fd:
            b, d, fd = d, c, fc
            c = b - gr * (b - a)
            fc = fn(c)
        else:
            a, c, fc = c, d, fd
            d = a + gr * (b - a)
            fd = fn(d)
    x = (a + b) / 2
    return x, fn(x)
