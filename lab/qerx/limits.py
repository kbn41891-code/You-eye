"""The ceiling no passive design can pass under sinusoidal base excitation (pre-registered hypothesis G-H1).

A base vibrating with acceleration A cos(w t) acts on each mass m_i as the force m_i A cos(w t). Over a long time
that force only exchanges net work with the part of the mass's velocity at the driving frequency, amplitude V_i:
work in = sum_i (m_i A V_i cos phi_i) / 2 <= sum_i m_i A V_i / 2. Mechanical loss is at least sum_i cm_i V_i^2 / 2
(every other frequency component, sub-harmonics from internal resonance included, only adds loss). Harvested
power = work in - losses - change in stored energy (zero on average) <= sum_i (m_i A V_i - cm_i V_i^2) / 2, whose
largest value over V_i is

    P_ceiling = sum_i (m_i A)^2 / (8 cm_i)

whatever the springs, couplings (linear or nonlinear) and electronics. With mass-proportional mechanical damping
(cm_i = 2 zeta m_i w0 for every resonator) it equals M A^2 / (16 zeta w0): exactly what one resonator holding all the
mass M, tuned to w0 with matched harvesting damping, delivers (Williams & Yates 1996). Same argument for a force:
Liao & Liang, Smart Mater. Struct. 27, 075053 (2018) for any circuit; Halvorsen, Phys. Rev. E 87, 042129 (2013) for
broadband (white-noise) excitation, where a suitably tuned linear harvester also reaches the bound.
"""
from __future__ import annotations

import numpy as np


def ceiling(m: np.ndarray, cm: np.ndarray, A) -> np.ndarray:
    """sum_i (m_i A)^2 / (8 cm_i); arrays (B, N) -> (B,)."""
    return ((np.asarray(m) * np.asarray(A)[..., None]) ** 2 / (8 * np.asarray(cm))).sum(-1)


def single_tuned(M: float, A: float, zeta: float, w0: float) -> float:
    """One resonator of mass M tuned to the driving frequency, harvesting damping equal to mechanical damping."""
    return M * A * A / (16 * zeta * w0)
