"""Base-excited resonators, one or two, with nonlinear coupling: vectorised RK4 with an energy ledger.

Each resonator i (displacement x_i relative to the vibrating base) obeys

    m_i x_i'' + (cm_i + ce_i) x_i' + dU/dx_i = m_i A cos(w t)

with the potential energy (always written as a potential, so the coupling cannot create energy)

    U = sum_i (k_i x_i^2 / 2 + k3_i x_i^4 / 4)                 springs, with hardening
      + kc (x_0 - x_1)^2 / 2 + kappa (x_0 - x_1)^4 / 4          linear and cubic (hardening) coupling
      + beta x_0^2 x_1                                           quadratic coupling: 2:1 internal resonance
                                                                 when resonator 1 is tuned to twice resonator 0

cm is mechanical loss, ce the harvesting transducer (an electromagnetic coil on a resistive load, or any
harvester acting as viscous damping); power harvested = ce x'^2. Two resonators may also have damping on their
RELATIVE motion (a liquid sloshing inside a moving mass): cr is its loss and cer a transducer on it (a magnetic or
conductive liquid moving past a coil or magnet); they add -(cr + cer)(x_0' - x_1') to resonator 0 and the opposite
to resonator 1, with loss cr (x_0' - x_1')^2 and harvest cer (x_0' - x_1')^2. Every run integrates the ledger
work in = mechanical loss + harvested + change in stored energy (kinetic + U).

Arrays: per-resonator values have shape (B, N), couplings and excitation (B,), so B designs or frequencies run at
once. Runs that leave the physical travel range or stop being finite are marked diverged and never counted.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Design:
    m: np.ndarray       # (B, N) kg
    k: np.ndarray       # (B, N) N/m
    k3: np.ndarray      # (B, N) N/m^3
    cm: np.ndarray      # (B, N) N*s/m, mechanical loss
    ce: np.ndarray      # (B, N) N*s/m, harvesting
    kc: np.ndarray      # (B,) N/m
    kappa: np.ndarray   # (B,) N/m^3
    beta: np.ndarray    # (B,) N/m^2
    A: np.ndarray       # (B,) m/s^2 base acceleration amplitude
    omega: np.ndarray   # (B,) rad/s
    cr: np.ndarray | None = field(default=None)    # (B,) N*s/m, loss on relative motion x_0 - x_1
    cer: np.ndarray | None = field(default=None)   # (B,) N*s/m, harvesting on relative motion

    def __post_init__(self):
        if self.cr is None:
            self.cr = np.zeros(self.m.shape[0])
        if self.cer is None:
            self.cer = np.zeros(self.m.shape[0])

    @property
    def b(self) -> int:
        return self.m.shape[0]

    @property
    def n(self) -> int:
        return self.m.shape[1]

    def rows(self, idx) -> "Design":
        return Design(**{f: getattr(self, f)[idx] for f in self.__dataclass_fields__})


def restoring(x: np.ndarray, d: Design) -> np.ndarray:
    """dU/dx, shape (B, N)."""
    f = d.k * x + d.k3 * x ** 3
    if d.n == 2:
        dx = x[:, 0] - x[:, 1]
        fc = d.kc * dx + d.kappa * dx ** 3
        f[:, 0] += fc + 2 * d.beta * x[:, 0] * x[:, 1]
        f[:, 1] += -fc + d.beta * x[:, 0] ** 2
    return f


def potential(x: np.ndarray, d: Design) -> np.ndarray:
    u = (0.5 * d.k * x ** 2 + 0.25 * d.k3 * x ** 4).sum(1)
    if d.n == 2:
        dx = x[:, 0] - x[:, 1]
        u = u + 0.5 * d.kc * dx ** 2 + 0.25 * d.kappa * dx ** 4 + d.beta * x[:, 0] ** 2 * x[:, 1]
    return u


def stored(x, v, d) -> np.ndarray:
    return 0.5 * (d.m * v * v).sum(1) + potential(x, d)


@dataclass
class State:
    x: np.ndarray
    v: np.ndarray
    t: np.ndarray        # (B,)
    diverged: np.ndarray  # (B,) bool


def start(d: Design, seed: float = 0.0) -> State:
    """At rest, with a small displacement of resonator 0 (an internal resonance cannot start from exactly zero)."""
    x = np.zeros((d.b, d.n))
    x[:, 0] = seed
    return State(x, np.zeros((d.b, d.n)), np.zeros(d.b), np.zeros(d.b, bool))


def run(d: Design, s: State, cycles: int, steps: int = 64, xcap: float = np.inf):
    """Advance every system by `cycles` periods of its own excitation. Returns the ledger over this stretch, columns
    (net work in, mechanical loss, harvested, energy returned to the source) each (B,), the largest |x| per resonator
    (B, N), and the energy residual. "Returned" is the work the masses do back on the vibrating base during the
    parts of each cycle when they push against it; net work in already has it subtracted."""
    h = (2 * np.pi / d.omega / steps)[:, None]
    c = d.cm + d.ce
    x, v, t = s.x.copy(), s.v.copy(), s.t.copy()
    e0 = stored(x, v, d)
    led = np.zeros((d.b, 4))
    xmax = np.abs(x)
    hb = h[:, 0]

    rel = d.n == 2 and bool((d.cr != 0).any() or (d.cer != 0).any())

    def deriv(tt, xx, vv):
        fa = d.A * np.cos(d.omega * tt)
        f = d.m * fa[:, None] - c * vv - restoring(xx, d)
        loss, harv = (d.cm * vv * vv).sum(1), (d.ce * vv * vv).sum(1)
        if rel:
            dv = vv[:, 0] - vv[:, 1]
            fr = (d.cr + d.cer) * dv
            f[:, 0] -= fr
            f[:, 1] += fr
            loss, harv = loss + d.cr * dv * dv, harv + d.cer * dv * dv
        a = f / d.m
        pin = (d.m * vv).sum(1) * fa
        r = np.stack([pin, loss, harv, np.maximum(-pin, 0.0)], 1)
        return vv, a, r

    for i in range(cycles * steps):
        k1x, k1v, k1r = deriv(t, x, v)
        k2x, k2v, k2r = deriv(t + hb / 2, x + h / 2 * k1x, v + h / 2 * k1v)
        k3x, k3v, k3r = deriv(t + hb / 2, x + h / 2 * k2x, v + h / 2 * k2v)
        k4x, k4v, k4r = deriv(t + hb, x + h * k3x, v + h * k3v)
        x = x + h / 6 * (k1x + 2 * k2x + 2 * k3x + k4x)
        v = v + h / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
        led += h / 6 * (k1r + 2 * k2r + 2 * k3r + k4r)
        t = t + hb
        np.maximum(xmax, np.abs(x), out=xmax)      # every step: once per cycle would always sample one phase
        if i % steps == steps - 1:
            bad = ~np.isfinite(x).all(1) | (np.abs(x) > xcap).any(1)
            if bad.any():
                s.diverged = s.diverged | bad
                x[bad], v[bad], led[bad] = 0.0, 0.0, 0.0
    resid = np.abs(led[:, 0] - led[:, 1] - led[:, 2] - (stored(x, v, d) - e0)) / np.maximum(np.abs(led[:, 0]), 1e-300)
    s.x, s.v, s.t = x, v, t
    return led, xmax, resid


def steady(d: Design, seed: float, settle: int = 150, window: int = 50, steps: int = 64, xcap: float = np.inf,
           s: State | None = None) -> dict:
    """Run to steady state, then measure two consecutive windows. 'converged' means the two windows agree within
    0.2 % (a periodic response); otherwise the response is modulated or chaotic and the reported power is the
    average of the last window."""
    s = s or start(d, seed)
    run(d, s, settle, steps, xcap)
    T = 2 * np.pi / d.omega
    l1, _, _ = run(d, s, window, steps, xcap)
    l2, xmax, resid = run(d, s, window, steps, xcap)
    p1, p2 = l1[:, 2] / (window * T), l2[:, 2] / (window * T)
    return {"harvested": p2, "input": l2[:, 0] / (window * T), "mech_loss": l2[:, 1] / (window * T),
            "returned": l2[:, 3] / (window * T),
            "converged": np.abs(p1 - p2) <= 2e-3 * np.maximum(np.abs(p2), 1e-300), "xmax": xmax,
            "residual": resid, "diverged": s.diverged.copy(), "state": s}


def steady_resolved(d: Design, seed: float, settle: int = 150, window: int = 50, steps: int = 64,
                    xcap: float = np.inf, tol: float = 1e-4, refinements: int = 2) -> dict:
    """steady(), then every run whose energy ledger does not close within tol is run again with 4x (then 16x)
    finer steps. Strongly nonlinear designs need it; a ledger that will not close is never counted as power."""
    r = steady(d, seed, settle, window, steps, xcap)
    r["steps"] = np.full(d.b, steps)
    for _ in range(refinements):
        bad = np.where(~r["diverged"] & (r["residual"] >= tol))[0]
        if not len(bad):
            break
        steps *= 4
        rr = steady(d.rows(bad), seed, settle, window, steps, xcap)
        for key in ("harvested", "input", "mech_loss", "returned", "converged", "xmax", "residual", "diverged"):
            r[key][bad] = rr[key]
        r["steps"][bad] = steps
    return r
