"""Vibration energy harvesting: how much of the mechanical energy becomes electricity, and what limits it.

Started for the research project "multi-resonant energy recovery" (docs/lab/research/resonant-energy-recovery.md).

Two questions, each with competing models:

piezo_extraction  How much power the electronics draw from a piezoelectric element that vibrates with a given
                  displacement amplitude: a plain rectifier (standard), synchronous electric charge extraction (SECE),
                  or parallel synchronized switch harvesting on inductor (SSHI). Closed forms: Guyomar et al. 2005,
                  Lefeuvre et al. 2006. Each is checked by an independent cycle-by-cycle circuit simulation. They all
                  assume the vibration amplitude does not drop when energy is taken out (weak coupling); the check
                  says when that fails (Shu & Lien 2006; Tang & Yang 2011 show SECE can then even lose power).

resonant_harvest  A force-driven resonator with mechanical loss and an electrical (harvesting) damper, alone or
                  coupled to a second resonator. Steady-state power, input power and the fraction harvested, each
                  checked by integrating the equations of motion with a full energy ledger:
                  work in = harvested + mechanical loss + change in stored energy.

Physical limits the checks enforce rather than assume away:
  - No configuration delivers more power than the source supplies (energy ledger).
  - A resonator driven by a force of amplitude F with mechanical damping c can deliver at most F^2 / (8 c), whatever
    the load or electronics (impedance matching; Williams & Yates 1996). Synchronized switching raises power only
    while the coupling is weak; it cannot pass this limit.
  - With the same ratio of electrical to mechanical damping on every resonator, the fraction of input that becomes
    electricity is c_e / (c_e + c_m) whatever the coupling: coupling changes bandwidth and how much power the
    source pushes in, not that fraction.
"""
from __future__ import annotations

import cmath
import math

import numpy as np

from ..models import POSITIVE_INPUTS, Check, Model, register
from ..solvers import rk4

POSITIVE_INPUTS.update({"force_factor", "clamped_capacitance", "displacement_amplitude", "frequency",
                        "load_resistance", "inversion_factor", "mechanical_damping", "electrical_damping",
                        "drive_force", "second_mass", "second_stiffness", "coupling_stiffness"})

SOURCES_PIEZO = ("D. Guyomar, A. Badel, E. Lefeuvre, C. Richard, IEEE Trans. UFFC 52(4), 584-595 (2005) "
                 "doi:10.1109/TUFFC.2005.1428041; E. Lefeuvre, A. Badel, C. Richard, L. Petit, D. Guyomar, "
                 "Sensors and Actuators A 126, 405-416 (2006) doi:10.1016/j.sna.2005.10.043")
SOURCE_LIMIT = ("C. B. Williams, R. B. Yates, Sensors and Actuators A 52, 8-11 (1996): maximum power when electrical "
                "damping equals mechanical damping")

# ------------------------------------------------------------------ piezoelectric extraction circuits

_PIEZO_IN = {"force_factor": ("N/V", "piezoelectric force factor alpha (force per volt; equals charge per metre)"),
             "clamped_capacitance": ("F", "clamped capacitance C0 of the piezoelectric element"),
             "displacement_amplitude": ("m", "vibration amplitude u_M, assumed unchanged by the harvesting"),
             "frequency": ("Hz", "vibration frequency")}
_LOAD = {"load_resistance": ("ohm", "load resistance after the rectifier")}
_GAMMA = {"inversion_factor": ("1", "voltage inversion factor gamma of the switched inductor (0 to 1; typical 0.6-0.9)")}
_PIEZO_OUT = {"power": "W", "dc_voltage": "V", "optimal_load": "ohm", "max_power": "W", "mechanical_power_drawn": "W"}
_STEPS = 2000   # per vibration cycle in the circuit simulation


def _std(x, gamma=-1.0):
    """Charge balance per half cycle: 2 alpha u_M = C0 V_DC (1 - gamma) + Q_load. gamma = -1 is the plain rectifier."""
    a, c0, u, w, r = x["force_factor"], x["clamped_capacitance"], x["displacement_amplitude"], \
        2 * math.pi * x["frequency"], x["load_resistance"]
    k = 1 - gamma
    vdc = 2 * r * a * w * u / (math.pi + r * c0 * w * k)
    r_opt = math.pi / (c0 * w * k)
    p_max = a * a * w * u * u / (math.pi * c0 * k)
    p = vdc * vdc / r
    inv_loss = 0.0 if gamma <= -1 else (w / math.pi) * 0.5 * c0 * vdc * vdc * (1 - gamma * gamma)
    return {"power": p, "dc_voltage": vdc, "optimal_load": r_opt, "max_power": p_max,
            "mechanical_power_drawn": p + inv_loss}


def _sshi(x):
    g = x["inversion_factor"]
    if not 0 <= g < 1:
        raise ValueError(f"inversion factor must be between 0 and 1, got {g:.3g}")
    return _std(x, g)


def _sece(x):
    a, c0, u, w = x["force_factor"], x["clamped_capacitance"], x["displacement_amplitude"], 2 * math.pi * x["frequency"]
    vm = 2 * a * u / c0           # voltage reached between two extractions (open circuit over half a cycle)
    p = 2 * a * a * w * u * u / (math.pi * c0)
    return {"power": p, "peak_voltage": vm, "max_power": p, "mechanical_power_drawn": p}


def simulate_cycle(x, mode: str, vdc: float = 0.0, cycles: int = 3):
    """Cycle-by-cycle circuit simulation at a prescribed displacement u = u_M sin(phase), independent of the closed
    forms. Returns (charge delivered to the DC side, energy extracted, mechanical work by the element) over the last
    cycle. mode: standard | sshi | sece. Switching events happen at the displacement extremes."""
    a, c0, u = x["force_factor"], x["clamped_capacitance"], x["displacement_amplitude"]
    g = x.get("inversion_factor", 0.0)
    ph = np.linspace(-math.pi / 2, 1.5 * math.pi, _STEPS + 1)
    du = u * np.diff(np.sin(ph))
    half = _STEPS // 2
    v = 0.0
    for _ in range(cycles):
        q = e_out = w_mech = 0.0
        for i, d in enumerate(du):
            if i in (0, half):            # a displacement extreme
                if mode == "sshi":
                    v = -g * v
                elif mode == "sece":
                    e_out += 0.5 * c0 * v * v
                    v = 0.0
            v_old = v
            v += a * d / c0
            if mode in ("standard", "sshi"):
                if v > vdc:
                    q += c0 * (v - vdc)
                    v = vdc
                elif v < -vdc:
                    q += c0 * (-vdc - v)
                    v = -vdc
            w_mech += a * 0.5 * (v_old + v) * d   # work the vibration does against the piezoelectric force
    return q, e_out + q * vdc, w_mech


def simulated_power(x, mode: str):
    """Steady state found numerically: the DC voltage at which the simulated rectified current equals V_DC / R."""
    f = x["frequency"]
    if mode == "sece":
        _, e, wm = simulate_cycle(x, "sece")
        return e * f, wm * f
    r = x["load_resistance"]
    lo, hi = 0.0, 2 * x["force_factor"] * x["displacement_amplitude"] / x["clamped_capacitance"] / (1 - x.get(
        "inversion_factor", 0.0) if mode == "sshi" else 1.0) * 1.01
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        q, _, _ = simulate_cycle(x, mode, mid)
        lo, hi = (mid, hi) if q * f > mid / r else (lo, mid)
    vdc = 0.5 * (lo + hi)
    _, e, wm = simulate_cycle(x, mode, vdc)
    return vdc * vdc / r, wm * f


def _piezo_checks(mode):
    def checks(x, y):
        p_sim, wm_sim = simulated_power(x, mode)
        err = abs(p_sim - y["power"]) / y["power"]
        out = [Check("closed form matches cycle-by-cycle circuit simulation", bool(err < 2e-3),
                     f"simulated {p_sim:.4g} W vs formula {y['power']:.4g} W ({err * 100:.2f} %)", "numerical"),
               Check("energy conserved (mechanical work = harvested + switching loss)",
                     bool(abs(wm_sim - y["mechanical_power_drawn"]) <= 3e-3 * y["mechanical_power_drawn"]),
                     f"work done by the vibration {wm_sim:.4g} W, harvested plus inversion loss "
                     f"{y['mechanical_power_drawn']:.4g} W", "conservation")]
        cm = x.get("mechanical_damping")
        w = 2 * math.pi * x["frequency"]
        if cm is None:
            out.append(Check("weak coupling: harvesting does not reduce the vibration", None,
                             "not checkable: needs the structure's mechanical damping (N*s/m)"))
        else:
            # equivalent viscous damping the electronics add: energy per cycle = pi c w u^2
            ce = y["mechanical_power_drawn"] / (0.5 * w * w * x["displacement_amplitude"] ** 2)
            out.append(Check("weak coupling: harvesting does not reduce the vibration (added damping < 10 % of the "
                             "structure's)", bool(ce < 0.1 * cm),
                             f"the electronics add damping {ce:.3g} N*s/m vs mechanical {cm:.3g} N*s/m; above about "
                             "10 % the amplitude drops and the gains over the plain rectifier shrink or reverse"))
        f_drive = x.get("drive_force")
        if f_drive is None or cm is None:
            out.append(Check("below the source's available power F^2/(8c)", None,
                             "not checkable: needs the driving force amplitude and the mechanical damping"))
        else:
            limit = f_drive ** 2 / (8 * cm)
            out.append(Check("below the source's available power F^2/(8c)", bool(y["power"] <= limit),
                             f"{y['power']:.4g} W vs at most {limit:.4g} W from this source at resonance: a result "
                             "above it means the fixed-amplitude assumption cannot hold", "conservation"))
        return out
    return checks


_PIEZO_ASSUME = ["displacement amplitude fixed (not reduced by harvesting: weak coupling)", "sinusoidal vibration",
                 "ideal diodes and switches (no forward voltage drop)", "linear piezoelectric element (alpha, C0)",
                 "steady state", "switching exactly at the displacement extremes"]
register(Model(
    "piezo_standard", "piezo_extraction", "electromechanics", "Piezoelectric harvester with a plain rectifier",
    "V_DC = 2 R alpha w u_M / (pi + 2 R C0 w);  P = V_DC^2 / R;  P_max = alpha^2 w u_M^2 / (2 pi C0) at "
    "R = pi / (2 C0 w)", _PIEZO_IN | _LOAD, _PIEZO_OUT, _std, _piezo_checks("standard"), _PIEZO_ASSUME,
    SOURCES_PIEZO, cost="numerical", params={"also_needs": ["mechanical_damping", "drive_force"]}))
register(Model(
    "piezo_sece", "piezo_extraction", "electromechanics",
    "Piezoelectric harvester with synchronous electric charge extraction (SECE)",
    "all charge extracted at each displacement extreme;  P = 2 alpha^2 w u_M^2 / (pi C0)  (4 x the plain "
    "rectifier's maximum, independent of the load)", _PIEZO_IN,
    {"power": "W", "peak_voltage": "V", "max_power": "W", "mechanical_power_drawn": "W"}, _sece, _piezo_checks("sece"),
    _PIEZO_ASSUME + ["extraction converter lossless"], SOURCES_PIEZO, cost="numerical",
    params={"also_needs": ["mechanical_damping", "drive_force"]}))
register(Model(
    "piezo_sshi_parallel", "piezo_extraction", "electromechanics",
    "Piezoelectric harvester with parallel synchronized switch harvesting on inductor (SSHI)",
    "voltage inverted (V -> -gamma V) at each displacement extreme;  V_DC = 2 R alpha w u_M / (pi + R C0 w (1 - "
    "gamma));  P_max = alpha^2 w u_M^2 / (pi C0 (1 - gamma))  (2 / (1 - gamma) x the plain rectifier's)",
    _PIEZO_IN | _LOAD | _GAMMA, _PIEZO_OUT, _sshi, _piezo_checks("sshi"), _PIEZO_ASSUME, SOURCES_PIEZO,
    cost="numerical", params={"also_needs": ["mechanical_damping", "drive_force"]}))

# ------------------------------------------------------------------ resonators: alone or coupled

_RES_IN = {"mass": ("kg", "moving mass of the driven resonator"), "stiffness": ("N/m", "its spring constant"),
           "mechanical_damping": ("N*s/m", "mechanical loss (air, material, clamping) per resonator"),
           "electrical_damping": ("N*s/m", "damping by the harvesting transducer per resonator (energy harvested)"),
           "drive_force": ("N", "amplitude of the sinusoidal driving force on the first resonator"),
           "frequency": ("Hz", "driving frequency")}
_COUPLED_IN = {"second_mass": ("kg", "mass of the second resonator"),
               "second_stiffness": ("N/m", "spring constant of the second resonator to ground"),
               "coupling_stiffness": ("N/m", "spring (or magnetic) stiffness linking the two resonators")}
_RES_OUT = {"harvested_power": "W", "input_power": "W", "efficiency": "1", "amplitude": "m",
            "mode_frequency_1": "Hz"}


def _matrices(x, coupled):
    m1, k1 = x["mass"], x["stiffness"]
    c = x["mechanical_damping"] + x["electrical_damping"]
    if not coupled:
        return np.array([[m1]]), np.array([[k1]]), np.array([[c]])
    m2, k2, kc = x["second_mass"], x["second_stiffness"], x["coupling_stiffness"]
    return (np.diag([m1, m2]), np.array([[k1 + kc, -kc], [-kc, k2 + kc]]), np.diag([c, c]))


def _steady(x, coupled):
    w = 2 * math.pi * x["frequency"]
    m, k, c = _matrices(x, coupled)
    f = np.zeros(len(m), complex)
    f[0] = x["drive_force"]
    amp = np.linalg.solve(k - w * w * m + 1j * w * c, f)          # complex displacement amplitudes
    v2 = (w * np.abs(amp)) ** 2                                   # squared velocity amplitudes
    ce, cm = x["electrical_damping"], x["mechanical_damping"]
    p_h = 0.5 * ce * float(v2.sum())
    p_in = 0.5 * x["drive_force"] * w * float((1j * amp[0]).real)  # mean of F cos(wt) * velocity
    modes = sorted(math.sqrt(max(e.real, 0)) / (2 * math.pi) for e in np.linalg.eigvals(np.linalg.solve(m, k)))
    out = {"harvested_power": p_h, "input_power": p_in, "efficiency": p_h / p_in, "amplitude": float(abs(amp[0])),
           "mode_frequency_1": modes[0], "_amp": amp}
    if coupled:
        out |= {"amplitude_2": float(abs(amp[1])), "mode_frequency_2": modes[1]}
    out["_loss"] = 0.5 * cm * float(v2.sum())
    return out


def _single(x):
    return {k: v for k, v in _steady(x, False).items() if not k.startswith("_")}


def _coupled(x):
    return {k: v for k, v in _steady(x, True).items() if not k.startswith("_")}


def _ledger(x, coupled, cycles=5, per_cycle=400):
    """Integrate the equations of motion from the steady state for a few cycles, with the energy ledger."""
    s = _steady(x, coupled)
    m, k, c = _matrices(x, coupled)
    n = len(m)
    minv = np.linalg.inv(m)
    w = 2 * math.pi * x["frequency"]
    ce, f0 = x["electrical_damping"], x["drive_force"]

    def f(t, y):
        pos, vel = y[:n], y[n:2 * n]
        force = np.zeros(n)
        force[0] = f0 * math.cos(w * t)
        acc = minv @ (force - c @ vel - k @ pos)
        return np.concatenate([vel, acc, [force[0] * vel[0], ce * float(vel @ vel),
                                          (c[0, 0] - ce) * float(vel @ vel)]])

    amp = s["_amp"]
    y0 = np.concatenate([amp.real, (1j * w * amp).real, [0.0, 0.0, 0.0]])
    t_end = cycles / x["frequency"]
    sol = rk4(f, y0, t_end, 1 / (x["frequency"] * per_cycle))
    ye = sol.y[-1]

    def stored(y):
        pos, vel = y[:n], y[n:2 * n]
        return 0.5 * float(vel @ m @ vel) + 0.5 * float(pos @ k @ pos)

    w_in, e_h, e_loss = ye[2 * n:]
    resid = abs(w_in - e_h - e_loss - (stored(ye) - stored(y0))) / max(abs(w_in), 1e-300)
    return {"residual": resid, "p_h": e_h / t_end, "p_in": w_in / t_end, "drift": float(np.max(np.abs(ye[:n] - y0[:n])))
            / max(float(np.max(np.abs(amp))), 1e-300)}


def _res_checks(coupled):
    def checks(x, y):
        led = _ledger(x, coupled)
        err = abs(led["p_h"] - y["harvested_power"]) / y["harvested_power"]
        out = [Check("energy conserved (work in = harvested + mechanical loss + stored change)",
                     bool(led["residual"] < 1e-6), f"relative residual {led['residual']:.1e}", "conservation"),
               Check("steady state matches integration of the equations of motion", bool(err < 1e-4 and
                                                                                         led["drift"] < 1e-4),
                     f"harvested power differs by {err:.1e}, motion after 5 cycles by {led['drift']:.1e} of the "
                     "amplitude", "numerical")]
        limit = x["drive_force"] ** 2 / (8 * x["mechanical_damping"])
        if not coupled:
            out.append(Check("below the source's available power F^2/(8c)", bool(y["harvested_power"] <= limit * (1 + 1e-12)),
                             f"{y['harvested_power']:.4g} W vs at most {limit:.4g} W", "conservation"))
        out.append(Check("linear springs (no magnetic nonlinearity, so no internal resonance)", None,
                         "not checkable from inputs: magnet-coupled resonators are nonlinear; 1:1 and 2:1 internal "
                         "resonance (Sensors 22, 7657, 2022) needs a nonlinear model, not built yet"))
        return out
    return checks


_RES_ASSUME = ["linear springs and viscous damping", "harvesting transducer modelled as a viscous damper "
               "(electromagnetic with a resistive load)", "sinusoidal force on the first resonator", "steady state"]
register(Model(
    "resonator_single_harvest", "resonant_harvest", "electromechanics", "One resonator with a harvesting damper",
    "m x'' + (c_m + c_e) x' + k x = F cos(w t);  P_h = c_e w^2 |X|^2 / 2;  efficiency = c_e / (c_m + c_e)",
    _RES_IN, _RES_OUT, _single, _res_checks(False), _RES_ASSUME, SOURCE_LIMIT + "; Thomson & Dahleh, Theory of "
    "Vibration with Applications, 5th ed., ch. 3 (forced damped vibration)", cost="numerical"))
register(Model(
    "resonators_coupled_harvest", "resonant_harvest", "electromechanics",
    "Two coupled resonators, each with a harvesting damper",
    "M x'' + C x' + K x = F;  K = [[k1 + kc, -kc], [-kc, k2 + kc]];  P_h = c_e w^2 (|X1|^2 + |X2|^2) / 2",
    _RES_IN | _COUPLED_IN, _RES_OUT | {"amplitude_2": "m", "mode_frequency_2": "Hz"}, _coupled, _res_checks(True),
    _RES_ASSUME + ["same mechanical and electrical damping on both resonators"],
    "Thomson & Dahleh, Theory of Vibration with Applications, 5th ed., ch. 5 (two degrees of freedom); "
    + SOURCE_LIMIT, cost="numerical"))
