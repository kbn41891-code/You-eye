"""Deterministic physics solvers for the What-If engine.

Each solver is a closed-form, textbook model. The language model's only job upstream is to
map free text onto one of these solver names and pull out the numbers (in SI units); the
MATH ITSELF IS DONE HERE, in Python, so every predicted number is traceable and reproducible
and never invented by a model. Each solver returns:

    {"outputs": {name: (value, unit), ...},
     "equation": "...",                 # the governing law, written out
     "assumptions": [...],              # what must hold for the number to match reality
     "confidence": "validated-physics", # tier used by the report
     "needs": [...]}                    # only set when required inputs are missing

The confidence tier is "validated-physics (idealised)": the equation is established and the
prediction matches reality closely WHEN the assumptions hold (e.g. no air resistance). The
report states those assumptions plainly so the creator knows the gap to the real world.
"""
from __future__ import annotations

import math

G = 9.80665          # standard gravity, m/s^2
R_GAS = 8.314462618  # ideal gas constant, J/(mol*K)


class Missing(Exception):
    """Raised when a solver lacks a required input; carries the list of missing keys."""
    def __init__(self, needs: list[str]):
        super().__init__("missing: " + ", ".join(needs))
        self.needs = needs


def _need(p: dict, *keys: str) -> list:
    out, miss = [], []
    for k in keys:
        if p.get(k) is None:
            miss.append(k)
        else:
            out.append(float(p[k]))
    if miss:
        raise Missing(miss)
    return out


# ---- solvers -------------------------------------------------------------------------------
# Signature: solver(params: dict) -> result dict. Params are plain SI floats.

def projectile(p: dict) -> dict:
    """Projectile launched at v0, angle deg, from height h0 (default 0), gravity g."""
    v0, ang = _need(p, "v0", "angle_deg")
    g = float(p.get("g", G))
    h0 = float(p.get("h0", 0.0))
    th = math.radians(ang)
    vx, vy = v0 * math.cos(th), v0 * math.sin(th)
    # time to land: solve h0 + vy t - g t^2/2 = 0 for the positive root
    disc = vy * vy + 2 * g * h0
    t_flight = (vy + math.sqrt(disc)) / g
    rng = vx * t_flight
    h_max = h0 + vy * vy / (2 * g)
    v_impact = math.sqrt(vx * vx + (vy - g * t_flight) ** 2) if False else math.sqrt(vx * vx + disc)
    return {
        "outputs": {"range": (rng, "m"), "max_height": (h_max, "m"),
                    "flight_time": (t_flight, "s"), "impact_speed": (v_impact, "m/s")},
        "equation": "x = v0 cosθ · t ;  y = h0 + v0 sinθ · t − ½ g t²",
        "assumptions": ["no air resistance (vacuum)", "constant gravity g",
                        "point mass, flat ground", "no wind or spin (Magnus) effects"],
        "confidence": "validated-physics",
    }


def free_fall(p: dict) -> dict:
    """Object dropped from height h (no initial velocity)."""
    h = _need(p, "h")[0]
    g = float(p.get("g", G))
    t = math.sqrt(2 * h / g)
    v = g * t
    return {
        "outputs": {"fall_time": (t, "s"), "impact_speed": (v, "m/s")},
        "equation": "h = ½ g t² ;  v = g t",
        "assumptions": ["no air resistance", "constant g", "starts from rest"],
        "confidence": "validated-physics",
    }


def kinematics_1d(p: dict) -> dict:
    """Constant-acceleration motion. Give u (initial v), a, and one of t or s."""
    u, a = _need(p, "u", "a")
    out: dict = {}
    if p.get("t") is not None:
        t = float(p["t"])
        v = u + a * t
        s = u * t + 0.5 * a * t * t
        out = {"final_velocity": (v, "m/s"), "displacement": (s, "m")}
    elif p.get("s") is not None:
        s = float(p["s"])
        v2 = u * u + 2 * a * s
        if v2 < 0:
            raise Missing(["consistent inputs (v² negative — motion never reaches s)"])
        v = math.sqrt(v2)
        t = (v - u) / a if a != 0 else (s / u if u else float("nan"))
        out = {"final_velocity": (v, "m/s"), "time": (t, "s")}
    else:
        raise Missing(["t or s"])
    return {"outputs": out, "equation": "v = u + a t ;  s = u t + ½ a t² ;  v² = u² + 2 a s",
            "assumptions": ["constant acceleration", "straight-line motion"],
            "confidence": "validated-physics"}


def ideal_gas(p: dict) -> dict:
    """PV = nRT. Give any three of P (Pa), V (m³), n (mol), T (K); solves the fourth."""
    have = {k: float(p[k]) for k in ("P", "V", "n", "T") if p.get(k) is not None}
    if len(have) != 3:
        raise Missing([f"exactly three of P,V,n,T (got {sorted(have)})"])
    if "P" not in have:
        val, name, unit = have["n"] * R_GAS * have["T"] / have["V"], "P", "Pa"
    elif "V" not in have:
        val, name, unit = have["n"] * R_GAS * have["T"] / have["P"], "V", "m^3"
    elif "n" not in have:
        val, name, unit = have["P"] * have["V"] / (R_GAS * have["T"]), "n", "mol"
    else:
        val, name, unit = have["P"] * have["V"] / (R_GAS * have["n"]), "T", "K"
    return {"outputs": {name: (val, unit)}, "equation": "P V = n R T   (R = 8.314 J/mol·K)",
            "assumptions": ["ideal gas (low pressure, high temperature, no intermolecular forces)",
                            "gas does not condense or react"],
            "confidence": "validated-physics"}


def ohms_law(p: dict) -> dict:
    """Give any two of V (volts), I (amps), R (ohms); solves the third and the power."""
    have = {k: float(p[k]) for k in ("V", "I", "R") if p.get(k) is not None}
    if len(have) < 2:
        raise Missing(["two of V, I, R"])
    V, I, Rr = have.get("V"), have.get("I"), have.get("R")
    if V is None:
        V = I * Rr
    elif I is None:
        I = V / Rr
    elif Rr is None:
        Rr = V / I
    return {"outputs": {"V": (V, "V"), "I": (I, "A"), "R": (Rr, "ohm"), "power": (V * I, "W")},
            "equation": "V = I R ;  P = V I = I² R",
            "assumptions": ["ohmic (linear) resistor", "resistance constant with temperature",
                            "steady-state DC"],
            "confidence": "validated-physics"}


def specific_heat(p: dict) -> dict:
    """Heat to change a mass's temperature: q = m c ΔT.  Give m (kg), c (J/kg·K), delta_T (K)."""
    m, c, dT = _need(p, "m", "c", "delta_T")
    q = m * c * dT
    return {"outputs": {"heat_energy": (q, "J"), "heat_energy_kJ": (q / 1000, "kJ")},
            "equation": "q = m c ΔT",
            "assumptions": ["no phase change over this range", "constant specific heat c",
                            "no heat lost to surroundings"],
            "confidence": "validated-physics"}


def resistive_heating(p: dict) -> dict:
    """Energy a resistor dissipates and the temperature rise it causes.
    Give power P (W) OR (V and R); plus time t (s). Optional m (kg) and c (J/kg·K) for ΔT."""
    if p.get("P") is not None:
        P = float(p["P"])
    else:
        V, Rr = _need(p, "V", "R")
        P = V * V / Rr
    t = _need(p, "t")[0]
    e = P * t
    out = {"power": (P, "W"), "energy": (e, "J"), "energy_kJ": (e / 1000, "kJ")}
    if p.get("m") is not None and p.get("c") is not None:
        dT = e / (float(p["m"]) * float(p["c"]))
        out["temperature_rise"] = (dT, "K")
    return {"outputs": out, "equation": "P = V²/R ;  E = P t ;  ΔT = E / (m c)",
            "assumptions": ["all electrical energy becomes heat", "no heat lost to surroundings",
                            "constant resistance and specific heat"],
            "confidence": "validated-physics"}


def pendulum(p: dict) -> dict:
    """Period of a simple pendulum of length L (m)."""
    L = _need(p, "L")[0]
    g = float(p.get("g", G))
    T = 2 * math.pi * math.sqrt(L / g)
    return {"outputs": {"period": (T, "s"), "frequency": (1 / T, "Hz")},
            "equation": "T = 2π √(L/g)",
            "assumptions": ["small swing angle (< ~15°)", "massless rigid rod", "no friction or drag"],
            "confidence": "validated-physics"}


def terminal_velocity(p: dict) -> dict:
    """Steady fall speed in a fluid. m (kg), drag coeff Cd, area A (m²), fluid density rho (kg/m³)."""
    m, Cd, A, rho = _need(p, "m", "Cd", "A", "rho")
    g = float(p.get("g", G))
    vt = math.sqrt(2 * m * g / (rho * A * Cd))
    return {"outputs": {"terminal_velocity": (vt, "m/s")},
            "equation": "v_t = √( 2 m g / (ρ A C_d) )",
            "assumptions": ["constant drag coefficient", "object reached steady state",
                            "incompressible fluid of constant density"],
            "confidence": "validated-physics"}


def hookes_law(p: dict) -> dict:
    """Spring force/extension F = k x, and SHM period if a mass is given.
    Give k (N/m) and one of x (m) or F (N); optional m (kg)."""
    k = _need(p, "k")[0]
    out: dict = {}
    if p.get("x") is not None:
        x = float(p["x"]); out["force"] = (k * x, "N"); out["energy_stored"] = (0.5 * k * x * x, "J")
    elif p.get("F") is not None:
        F = float(p["F"]); x = F / k; out["extension"] = (x, "m"); out["energy_stored"] = (0.5 * F * x, "J")
    else:
        raise Missing(["x or F"])
    if p.get("m") is not None:
        out["shm_period"] = (2 * math.pi * math.sqrt(float(p["m"]) / k), "s")
    return {"outputs": out, "equation": "F = k x ;  E = ½ k x² ;  T = 2π √(m/k)",
            "assumptions": ["spring within its elastic limit (Hooke's law holds)", "massless spring"],
            "confidence": "validated-physics"}


SOLVERS = {
    "projectile": projectile,
    "free_fall": free_fall,
    "kinematics_1d": kinematics_1d,
    "ideal_gas": ideal_gas,
    "ohms_law": ohms_law,
    "specific_heat": specific_heat,
    "resistive_heating": resistive_heating,
    "pendulum": pendulum,
    "terminal_velocity": terminal_velocity,
    "hookes_law": hookes_law,
}

# A short, machine-readable menu the parser model is shown, so it can only pick a real solver
# and knows which numbers to extract (all SI units).
MENU = {
    "projectile": "v0 (m/s), angle_deg, optional h0 (m), g; for the air-drag check also m (kg), radius (m), Cd",
    "free_fall": "h (m), optional g",
    "kinematics_1d": "u (m/s), a (m/s^2), and one of t (s) or s (m)",
    "ideal_gas": "any three of P (Pa), V (m^3), n (mol), T (K); optional gas (formula, e.g. CO2) for the real-gas check",
    "ohms_law": "any two of V (volts), I (amps), R (ohms)",
    "specific_heat": "m (kg), c (J/kg/K), delta_T (K)",
    "resistive_heating": "P (W) or (V and R), plus t (s); optional m (kg), c (J/kg/K) for temp rise",
    "pendulum": "L (m), optional g, optional amplitude_deg (release angle)",
    "terminal_velocity": "m (kg), Cd, A (m^2), rho (kg/m^3), optional g",
    "hookes_law": "k (N/m), and one of x (m) or F (N); optional m (kg)",
}


def solve(name: str, params: dict) -> dict:
    fn = SOLVERS.get(name)
    if fn is None:
        return {"error": f"no solver named {name!r}", "available": sorted(SOLVERS)}
    try:
        return fn(params)
    except Missing as m:
        return {"needs": m.needs, "equation": "", "outputs": {},
                "assumptions": [], "confidence": "incomplete-input"}
