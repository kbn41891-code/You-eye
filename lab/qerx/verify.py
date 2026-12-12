"""Independent implementation for adversarial checks (directive Section 12): one design at a time, adaptive
Dormand-Prince 5(4) integration, and forces taken as the numerical gradient of a separately written potential
energy, so an error in sim.py's hand-written forces, its fixed time step or its ledger would show as disagreement.
Shares no code with sim.py.
"""
from __future__ import annotations

import math

import numpy as np

_C = [0, 1 / 5, 3 / 10, 4 / 5, 8 / 9, 1, 1]
_A = [[], [1 / 5], [3 / 40, 9 / 40], [44 / 45, -56 / 15, 32 / 9],
      [19372 / 6561, -25360 / 2187, 64448 / 6561, -212 / 729],
      [9017 / 3168, -355 / 33, 46732 / 5247, 49 / 176, -5103 / 18656],
      [35 / 384, 0, 500 / 1113, 125 / 192, -2187 / 6784, 11 / 84]]
_B5 = np.array([35 / 384, 0, 500 / 1113, 125 / 192, -2187 / 6784, 11 / 84, 0])
_B4 = np.array([5179 / 57600, 0, 7571 / 16695, 393 / 640, -92097 / 339200, 187 / 2100, 1 / 40])


def energy(p: dict, x: np.ndarray) -> float:
    """Potential energy, written from the physical description (springs, hardening, couplings)."""
    e = sum(0.5 * p["k"][i] * x[i] ** 2 + 0.25 * p["k3"][i] * x[i] ** 4 for i in range(len(x)))
    if len(x) == 2:
        s = x[0] - x[1]
        e += 0.5 * p["kc"] * s * s + 0.25 * p["kappa"] * s ** 4 + p["beta"] * x[0] * x[0] * x[1]
    return e


def _grad(p, x):
    g = np.empty_like(x)
    for i in range(len(x)):
        d = 1e-6 * max(abs(x[i]), 1e-6)
        xp, xm = x.copy(), x.copy()
        xp[i] += d
        xm[i] -= d
        g[i] = (energy(p, xp) - energy(p, xm)) / (2 * d)
    return g


def simulate(p: dict, t_settle: float, t_window: float, seed: float = 0.0, rtol: float = 1e-9) -> dict:
    """p: m, k, k3, cm, ce (lists), kc, kappa, beta, A, omega (floats), optionally cr and cer (damping and harvesting
    on the relative motion of two masses, e.g. a liquid sloshing inside a moving mass). Returns harvested and input
    power averaged over the window, and the window's energy residual."""
    n = len(p["m"])
    m, cm, ce = (np.asarray(p[q], float) for q in ("m", "cm", "ce"))
    cr, cer = float(p.get("cr", 0.0)), float(p.get("cer", 0.0))

    def f(t, y):
        x, v = y[:n], y[n:2 * n]
        fa = p["A"] * math.cos(p["omega"] * t)
        force = m * fa - (cm + ce) * v - _grad(p, x)
        loss, harv = float((cm * v * v).sum()), float((ce * v * v).sum())
        if n == 2 and (cr or cer):
            w = v[0] - v[1]                       # relative velocity: the liquid moving inside the mass
            force = force + np.array([-(cr + cer) * w, (cr + cer) * w])
            loss, harv = loss + cr * w * w, harv + cer * w * w
        return np.concatenate([v, force / m, [float((m * v).sum()) * fa, loss, harv]])

    y = np.zeros(2 * n + 3)
    y[0] = seed
    t, h = 0.0, 2 * math.pi / p["omega"] / 50
    marks = {}
    for t_end in (t_settle, t_settle + t_window):
        while t < t_end - 1e-15:
            h = min(h, t_end - t)
            k = [f(t, y)]
            for j in range(1, 7):
                k.append(f(t + _C[j] * h, y + h * sum(a * kk for a, kk in zip(_A[j], k))))
            k = np.array(k)
            y5 = y + h * (_B5 @ k)
            err = h * ((_B5 - _B4) @ k)
            scale = 1e-14 + rtol * np.maximum(np.abs(y), np.abs(y5))
            e = float(np.max(np.abs(err[:2 * n]) / scale[:2 * n]))
            if e <= 1:
                t, y = t + h, y5
            h *= min(4.0, max(0.2, 0.9 * (e if e > 0 else 1e-10) ** -0.2))
        marks[t_end] = (t, y.copy())
    (t0, y0), (t1, y1) = marks[t_settle], marks[t_settle + t_window]

    def stored(y):
        return 0.5 * float((m * y[n:2 * n] ** 2).sum()) + energy(p, y[:n])

    w_in, loss, harv = y1[2 * n:] - y0[2 * n:]
    resid = abs(w_in - loss - harv - (stored(y1) - stored(y0))) / max(abs(w_in), 1e-300)
    return {"harvested": harv / (t1 - t0), "input": w_in / (t1 - t0), "residual": resid}


def from_design(d, i: int) -> dict:
    """Row i of a sim.Design as a plain dict for simulate()."""
    return {"m": d.m[i].tolist(), "k": d.k[i].tolist(), "k3": d.k3[i].tolist(), "cm": d.cm[i].tolist(),
            "ce": d.ce[i].tolist(), "kc": float(d.kc[i]), "kappa": float(d.kappa[i]), "beta": float(d.beta[i]),
            "A": float(d.A[i]), "omega": float(d.omega[i]), "cr": float(d.cr[i]), "cer": float(d.cer[i])}
