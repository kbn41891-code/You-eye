"""Vibration energy harvesting: how much of the mechanical energy becomes electricity, and what limits it.

Started for the research project "multi-resonant energy recovery" (docs/lab/research/resonant-energy-recovery.md).

Three questions, each with competing models:

piezo_extraction  How much power the electronics draw from a piezoelectric element that vibrates with a given
                  displacement amplitude: a plain rectifier (standard), synchronous electric charge extraction (SECE),
                  or parallel synchronized switch harvesting on inductor (SSHI). Closed forms: Guyomar et al. 2005,
                  Lefeuvre et al. 2006. Each is checked by an independent cycle-by-cycle circuit simulation. They all
                  assume the vibration amplitude does not drop when energy is taken out (weak coupling); the check
                  says when that fails (Shu & Lien 2006; Tang & Yang 2011 show SECE can then even lose power).

piezo_coupled_harvest  (stage 2) The same three circuits on a force-driven resonator, where taking energy out
                  is allowed to slow the vibration (strong coupling). First-harmonic balance (Shu & Lien 2006; SSHI:
                  Shu, Lien & Wu 2007; SECE: Tang & Yang 2011): the circuit acts on the structure as an added
                  stiffness and damping, computed exactly from the circuit's voltage waveform. Checked against a full
                  time-domain simulation of structure and circuit together.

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


# ------------------------------------------------------------------ stage 2: strongly coupled piezoelectric harvester

SOURCES_COUPLED = ("Y. C. Shu, I. C. Lien, Smart Mater. Struct. 15, 1499-1512 (2006) doi:10.1088/0964-1726/15/6/001 "
                   "(plain rectifier); Y. C. Shu, I. C. Lien, W. J. Wu, Smart Mater. Struct. 16, 2253 (2007) "
                   "doi:10.1088/0964-1726/16/6/028 (SSHI); L. Tang, Y. Yang, Smart Mater. Struct. 20, 085022 (2011) "
                   "doi:10.1088/0964-1726/20/8/085022 (SECE)")
_COUPLED_IN = {"mass": ("kg", "effective moving mass of the harvester"),
               "stiffness": ("N/m", "short-circuit stiffness"),
               "mechanical_damping": ("N*s/m", "mechanical loss (air, material, clamping)"),
               "drive_force": ("N", "amplitude of the sinusoidal driving force (for base excitation: mass x base "
                                    "acceleration)"),
               "frequency": ("Hz", "driving frequency"),
               "force_factor": _PIEZO_IN["force_factor"], "clamped_capacitance": _PIEZO_IN["clamped_capacitance"]}
_COUPLED_OUT = {"power": "W", "displacement_amplitude": "m", "input_power": "W", "efficiency": "1",
                "coupling_strength": "1", "source_limit": "W"}


def _waveform(mode: str, rho: float, gamma: float):
    """The element's voltage over half a cycle, per unit open-circuit swing A = alpha u0 / C0, with the displacement
    u = -u0 cos(theta), theta from 0 to pi (the next half is the same with opposite sign). rho = R C0 w.
    Returns (V(theta) as a function, s = clamp voltage / A)."""
    if mode == "sece":
        return (lambda th: 1 - math.cos(th)), 0.0
    s = 2 * rho / (math.pi + rho * (1 - gamma))
    cb = 1 - s * (1 - gamma)               # cos of the angle at which the rectifier starts to conduct

    def v(th):
        return min(gamma * s + 1 - math.cos(th), s) if math.cos(th) > cb else s
    return v, s


def harmonic_coefficients(mode: str, rho: float = 0.0, gamma: float = -1.0):
    """The circuit's action on the structure, as added stiffness and damping, from the first harmonic of the
    voltage waveform:  k_e = (alpha^2 / C0) * kn,  c_e = (alpha^2 / (C0 w)) * cn.  Also s (clamp voltage / A).
    Exact closed forms (piecewise integrals of the waveform above)."""
    if mode == "sece":
        return 1.0, 4 / math.pi, 0.0
    s = 2 * rho / (math.pi + rho * (1 - gamma))
    cb = 1 - s * (1 - gamma)
    tb = math.acos(max(-1.0, min(1.0, cb)))
    sb = math.sin(tb)
    a1 = (2 / math.pi) * ((gamma * s + 1) * sb - (tb / 2 + math.sin(2 * tb) / 4) - s * sb)
    b1 = (2 / math.pi) * ((gamma * s + 1) * (1 - cb) - 0.5 * sb * sb + s * (1 + cb))
    return -a1, b1, s


def _coupled(mode):
    def compute(x):
        m, k, cm, f0 = x["mass"], x["stiffness"], x["mechanical_damping"], x["drive_force"]
        a, c0 = x["force_factor"], x["clamped_capacitance"]
        w = 2 * math.pi * x["frequency"]
        gamma = x.get("inversion_factor", 0.0) if mode == "sshi" else -1.0
        if mode == "sshi" and not 0 <= gamma < 1:
            raise ValueError(f"inversion factor must be between 0 and 1, got {gamma:.3g}")
        rho = x["load_resistance"] * c0 * w if mode != "sece" else 0.0
        kn, cn, s = harmonic_coefficients(mode, rho, gamma)
        ke, ce = a * a / c0 * kn, a * a / (c0 * w) * cn
        u_ph = f0 / complex(k + ke - m * w * w, w * (cm + ce))      # displacement phasor for F cos(wt)
        u0 = abs(u_ph)
        drawn = 0.5 * ce * w * w * u0 * u0                          # taken from the structure by the circuit
        p_in = 0.5 * (cm + ce) * w * w * u0 * u0
        if mode == "sece":
            p = drawn
            volt = {"peak_voltage": 2 * a * u0 / c0}
        else:
            vc = s * a * u0 / c0
            p = vc * vc / x["load_resistance"]
            volt = {"dc_voltage": vc}
        zeta = cm / (2 * math.sqrt(k * m))
        return {"power": p, "displacement_amplitude": u0, "input_power": p_in, "efficiency": p / p_in,
                "coupling_strength": a * a / (k * c0) / zeta, "source_limit": f0 * f0 / (8 * cm),
                "_drawn": drawn, "_phase": cmath.phase(u_ph)} | volt
    return compute


def simulate_coupled(x, mode: str, y: dict, steps: int = 600, max_cycles: int = 400):
    """Structure and circuit integrated together in time (no harmonic approximation), started from the
    harmonic-balance state and run until the cycle-averaged result stops changing. The DC side is held at the
    harmonic-balance voltage (an ideal large smoothing capacitor), so the test is: does the simulated rectified
    current equal V_DC / R (or the extracted energy equal the SECE power)? Also returns the energy ledger."""
    m, k, cm, f0 = x["mass"], x["stiffness"], x["mechanical_damping"], x["drive_force"]
    a, c0 = x["force_factor"], x["clamped_capacitance"]
    fr = x["frequency"]
    w, T = 2 * math.pi * fr, 1 / fr
    h = T / steps
    gamma = x.get("inversion_factor", 0.0) if mode == "sshi" else -1.0
    rho = x["load_resistance"] * c0 * w if mode != "sece" else 0.0
    vfun, s = _waveform(mode, rho, gamma)
    u0, ph = y["displacement_amplitude"], y["_phase"]
    big_a = a * u0 / c0
    vc = s * big_a
    th = (ph + math.pi) % (2 * math.pi)          # u = u0 cos(wt + ph) = -u0 cos(theta)
    v = big_a * vfun(th) if th <= math.pi else -big_a * vfun(th - math.pi)
    u, ud, t = u0 * math.cos(ph), -u0 * w * math.sin(ph), 0.0

    def acc(t, u, ud, v):
        return (f0 * math.cos(w * t) - cm * ud - k * u - a * v) / m

    def stored(u, ud, v):
        return 0.5 * m * ud * ud + 0.5 * k * u * u + 0.5 * c0 * v * v

    e0 = stored(u, ud, v)
    w_in = loss = harvested = switch_loss = 0.0
    history = []
    for cyc in range(max_cycles):
        q_c = e_c = 0.0
        for _ in range(steps):
            # RK4 on (u, u', V) with the element open-circuit; the rectifier clamp is applied after the step
            def der(t, u, ud, v):
                return ud, acc(t, u, ud, v), a * ud / c0
            k1 = der(t, u, ud, v)
            k2 = der(t + h / 2, u + h / 2 * k1[0], ud + h / 2 * k1[1], v + h / 2 * k1[2])
            k3 = der(t + h / 2, u + h / 2 * k2[0], ud + h / 2 * k2[1], v + h / 2 * k2[2])
            k4 = der(t + h, u + h * k3[0], ud + h * k3[1], v + h * k3[2])
            du = h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
            dud = h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
            dv = h / 6 * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
            ud_mid = ud + dud / 2
            w_in += f0 * math.cos(w * (t + h / 2)) * du
            loss += cm * ud_mid * ud_mid * h
            ud_old = ud
            u, ud, v, t = u + du, ud + dud, v + dv, t + h
            if mode != "sece":
                if v > vc:
                    q_c += c0 * (v - vc)
                    v = vc
                elif v < -vc:
                    q_c += c0 * (-vc - v)
                    v = -vc
            if ud_old * ud < 0:                  # a displacement extreme: switch
                if mode == "sshi":
                    switch_loss += 0.5 * c0 * v * v * (1 - gamma * gamma)
                    v = -gamma * v
                elif mode == "sece":
                    e_c += 0.5 * c0 * v * v
                    v = 0.0
        p_cycle = (q_c * vc + e_c) * fr
        harvested += (q_c * vc + e_c)
        history.append(p_cycle)
        if cyc >= 20 and abs(history[-1] - history[-11]) <= 1e-4 * abs(history[-1]):
            break
    ledger = abs(w_in - loss - harvested - switch_loss - (stored(u, ud, v) - e0)) / max(abs(w_in), 1e-300)
    return {"power": history[-1], "cycles": len(history), "ledger_residual": ledger,
            "settled": len(history) < max_cycles}


def _coupled_checks(mode):
    def checks(x, y):
        sim = simulate_coupled(x, mode, y)
        err = abs(sim["power"] - y["power"]) / y["power"] if y["power"] > 0 else 0.0
        return [
            Check("first-harmonic approximation holds (full time-domain simulation agrees within 3 %)",
                  bool(err < 0.03 and sim["settled"]),
                  f"simulated {sim['power']:.4g} W vs {y['power']:.4g} W ({err * 100:.2f} %) after "
                  f"{sim['cycles']} cycles; fails when the motion is far from sinusoidal (heavy damping, strong "
                  "coupling off resonance)", "numerical"),
            Check("energy conserved (work in = mechanical loss + harvested + switching loss + stored change)",
                  bool(sim["ledger_residual"] < 1e-2), f"relative residual {sim['ledger_residual']:.1e} (the "
                  "rectifier clamp is booked once per time step, so a residual near 1e-3 is expected)",
                  "conservation"),
            Check("below the source's available power F^2/(8c)", bool(y["power"] <= y["source_limit"] * (1 + 1e-9)),
                  f"{y['power']:.4g} W vs at most {y['source_limit']:.4g} W", "conservation"),
            Check("ideal diodes and switches", None, "not checkable from inputs: real diodes drop 0.2-0.7 V and real "
                  "switches lose energy, which matters most at low voltage"),
        ]
    return checks


_COUPLED_ASSUME = ["one vibration mode (single degree of freedom)", "sinusoidal driving force",
                   "first-harmonic balance (motion close to sinusoidal)", "linear piezoelectric element",
                   "ideal diodes and switches", "DC side smoothed (large storage capacitor)", "steady state"]
register(Model(
    "piezo_coupled_standard", "piezo_coupled_harvest", "electromechanics",
    "Coupled piezoelectric harvester, plain rectifier (harvesting may slow the vibration)",
    "M u'' + c u' + K u + alpha V = F cos(wt);  rectifier -> added stiffness k_e and damping c_e from the first "
    "harmonic of V;  u0 = F / |K + k_e - M w^2 + i w (c + c_e)|;  P = V_DC^2 / R",
    _COUPLED_IN | _LOAD, _COUPLED_OUT | {"dc_voltage": "V"}, _coupled("standard"), _coupled_checks("standard"),
    _COUPLED_ASSUME, SOURCES_COUPLED, cost="numerical"))
register(Model(
    "piezo_coupled_sece", "piezo_coupled_harvest", "electromechanics",
    "Coupled piezoelectric harvester, synchronous electric charge extraction (SECE)",
    "k_e = alpha^2 / C0;  c_e = 4 alpha^2 / (pi C0 w);  u0 = F / |K + k_e - M w^2 + i w (c + c_e)|;  "
    "P = c_e w^2 u0^2 / 2", _COUPLED_IN, _COUPLED_OUT | {"peak_voltage": "V"}, _coupled("sece"),
    _coupled_checks("sece"), _COUPLED_ASSUME + ["extraction converter lossless"], SOURCES_COUPLED, cost="numerical"))
register(Model(
    "piezo_coupled_sshi_parallel", "piezo_coupled_harvest", "electromechanics",
    "Coupled piezoelectric harvester, parallel SSHI",
    "as the plain rectifier, with the voltage inverted (V -> -gamma V) at each displacement extreme",
    _COUPLED_IN | _LOAD | _GAMMA, _COUPLED_OUT | {"dc_voltage": "V"}, _coupled("sshi"), _coupled_checks("sshi"),
    _COUPLED_ASSUME, SOURCES_COUPLED, cost="numerical"))
