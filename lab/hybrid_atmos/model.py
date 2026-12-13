"""Hybrid atmospheric collector + resonant transmitter/receiver: first-pass models (numpy only).

Parts, in the creator's order (REQUEST.md): an atmospheric electrostatic collector, an Earth-ground electrode, a high-Q
resonant circuit, a high-voltage storage stage, a tuned receiver, and a measurement that separates harvested
atmospheric energy from energy the transmitter supplied. Everything is a calculation; nothing here was measured.

Labels: [verified] checked this session against the named source; [unverified] a textbook value from memory, to be
checked; [derived] follows from the verified values by the formula shown.
"""
from __future__ import annotations

import math

import numpy as np

EPS0 = 8.8541878128e-12
E_CHARGE = 1.602176634e-19
EARTH_AREA = 5.1e14                     # m^2

FAIR_WEATHER = {
    "E_V_per_m": 120.0,     # [verified] Wikipedia "Global atmospheric electrical circuit": "typical potential gradient
                            # in fair weather is 120 V/m" at sea level
    "J_A_per_m2": 2e-12,    # [verified] same article: "approximately 2pA per square metre"
    "V_ionosphere": 250e3,  # [unverified] the usual literature value, about 250 kV; not confirmed this session
    "ion_pairs_per_m3_s": 1e7,   # [unverified] about 10 ion pairs per cm^3 per second near the ground (cosmic rays,
                                 # radon); varies several-fold with place and season
}


def air_conductivity(E: float = FAIR_WEATHER["E_V_per_m"], J: float = FAIR_WEATHER["J_A_per_m2"]) -> float:
    """[derived] Ohm's law for the air: sigma = J / E (about 1.7e-14 S/m near the ground in fair weather)."""
    return J / E


def global_budget() -> dict:
    fw = FAIR_WEATHER
    I = fw["J_A_per_m2"] * EARTH_AREA
    P = I * fw["V_ionosphere"]
    return {"current_A": I, "ionosphere_V": fw["V_ionosphere"], "power_W": P,
            "per_m2_of_ground_W": P / EARTH_AREA,
            "note": "all the power the fair-weather circuit dissipates; any field of collectors, averaged over the "
                    "ground it covers, cannot take more than this per square metre"}


def sphere_capacitance(a: float) -> float:
    return 4 * math.pi * EPS0 * a


def wire_capacitance(length: float, radius: float, height: float) -> float:
    """A horizontal wire above ground (its image makes the 2h)."""
    return 2 * math.pi * EPS0 * length / math.log(2 * height / radius)


def collector(C: float, h: float, E: float = FAIR_WEATHER["E_V_per_m"], sigma: float | None = None,
              q_ion: float = FAIR_WEATHER["ion_pairs_per_m3_s"]) -> dict:
    """An elevated conductor of self-capacitance C at height h, connected to ground through a load.

    Open circuit it floats at the air's potential, V_oc = E h. In a weakly conducting medium a conductor's
    resistance to the medium and its capacitance obey R C = eps0 / sigma (the same geometry factor appears in both),
    so the air behaves as a source V_oc with internal resistance R_int = eps0 / (sigma C). Into a matched load:
    P_max = V_oc^2 / (4 R_int) = (E h)^2 sigma C / (4 eps0).
    The air near the collector must keep making ions to sustain the current: the drained volume needed is
    I / (e q). With little wind the current falls until that volume can supply it."""
    sigma = air_conductivity() if sigma is None else sigma
    V = E * h
    R = EPS0 / (sigma * C)
    I_match = V / (2 * R)
    return {"V_oc": V, "R_int_ohm": R, "tau_s": EPS0 / sigma, "I_short_A": V / R, "P_max_W": V * V / (4 * R),
            "I_matched_A": I_match, "ion_supply_volume_m3": I_match / (E_CHARGE * q_ion),
            "intercepted_J_bound_W": None}


def collector_table(heights=(2, 10, 30, 100), sphere_radii=(0.1, 0.5, 1.0), wire=(100.0, 1e-3)) -> list[dict]:
    rows = []
    sigma = air_conductivity()
    for h in heights:
        for a in sphere_radii:
            c = collector(sphere_capacitance(a), h)
            c.update(kind=f"sphere radius {a:g} m", h_m=h,
                     intercepted_J_bound_W=FAIR_WEATHER["J_A_per_m2"] * math.pi * a * a * FAIR_WEATHER["E_V_per_m"] * h,
                     P_per_m2_cross_section_W=c["P_max_W"] / (math.pi * a * a), surface_field_V_per_m=c["V_oc"] / a)
            rows.append(c)
        L, r = wire
        if 2 * h > r:
            c = collector(wire_capacitance(L, r, h), h)
            c.update(kind=f"wire {L:g} m long, {r * 2e3:g} mm thick", h_m=h,
                     intercepted_J_bound_W=FAIR_WEATHER["J_A_per_m2"] * L * 2 * r * FAIR_WEATHER["E_V_per_m"] * h,
                     P_per_m2_cross_section_W=None,
                     surface_field_V_per_m=c["V_oc"] / (r * math.log(2 * h / r)))
            rows.append(c)
    for row in rows:
        row["sigma_S_per_m"] = sigma
    return rows


# ---------------------------------------------------------------- linear circuit solver (modified nodal analysis)

class Circuit:
    """Nodes are numbered from 1; node 0 is the reference (the far, 'true' ground). Elements:
    R(a, b, ohms), C(a, b, farads), L(name, a, b, henries) with K(name1, name2, k) mutual coupling,
    V(name, a, b, volts: complex amplitude at the AC frequency, or DC value), I(a, b, amps: from a into b)."""

    def __init__(self):
        self.R, self.C, self.L, self.K, self.V, self.I = [], [], [], [], [], []
        self.n = 0

    def _node(self, *ns):
        self.n = max(self.n, *ns)

    def r(self, a, b, val): self._node(a, b); self.R.append((a, b, float(val))); return self
    def c(self, a, b, val): self._node(a, b); self.C.append((a, b, float(val))); return self
    def l(self, name, a, b, val): self._node(a, b); self.L.append((name, a, b, float(val))); return self
    def k(self, n1, n2, kk): self.K.append((n1, n2, float(kk))); return self
    def v(self, name, a, b, val): self._node(a, b); self.V.append((name, a, b, complex(val))); return self
    def i(self, a, b, val): self._node(a, b); self.I.append((a, b, complex(val))); return self

    def solve(self, w: float, sources: str = "both") -> dict:
        """w > 0: AC phasors (amplitudes); w == 0: DC (capacitors open, inductors shorts).
        sources: 'both', 'V' (current sources off) or 'I' (voltage sources set to zero)."""
        n, nl, nv = self.n, len(self.L), len(self.V)
        N = n + nl + nv
        A = np.zeros((N, N), complex)
        z = np.zeros(N, complex)

        def stamp_g(a, b, g):
            for (p, s) in ((a, 1), (b, -1)):
                for (q, t) in ((a, 1), (b, -1)):
                    if p and q:
                        A[p - 1, q - 1] += s * t * g
        for a, b, val in self.R:
            stamp_g(a, b, 1 / val)
        if w > 0:
            for a, b, val in self.C:
                stamp_g(a, b, 1j * w * val)
        else:
            for a, b, val in self.C:     # a tiny leak keeps floating DC nodes solvable; it carries no real current
                stamp_g(a, b, 1e-30)
        names = {nm: j for j, (nm, *_rest) in enumerate(self.L)}
        for j, (nm, a, b, val) in enumerate(self.L):
            row = n + j
            if a: A[a - 1, row] += 1; A[row, a - 1] += 1
            if b: A[b - 1, row] -= 1; A[row, b - 1] -= 1
            A[row, row] -= 1j * w * val
        for n1, n2, kk in self.K:
            j1, j2 = names[n1], names[n2]
            M = kk * math.sqrt(self.L[j1][3] * self.L[j2][3])
            A[n + j1, n + j2] -= 1j * w * M
            A[n + j2, n + j1] -= 1j * w * M
        for j, (nm, a, b, val) in enumerate(self.V):
            row = n + nl + j
            if a: A[a - 1, row] += 1; A[row, a - 1] += 1
            if b: A[b - 1, row] -= 1; A[row, b - 1] -= 1
            z[row] = val if sources in ("both", "V") else 0
        if sources in ("both", "I"):
            for a, b, val in self.I:
                if a: z[a - 1] -= val
                if b: z[b - 1] += val
        x = np.linalg.solve(A, z)
        volt = np.concatenate([[0], x[:n]])
        out = {"V": volt, "IL": {nm: x[n + j] for j, (nm, *_r) in enumerate(self.L)},
               "IV": {nm: x[n + nl + j] for j, (nm, *_r) in enumerate(self.V)}}
        half = 0.5 if w > 0 else 1.0     # mean power of a phasor amplitude is half; DC is itself
        out["P_R"] = [half * abs(volt[a] - volt[b]) ** 2 / val for a, b, val in self.R]
        out["P_V"] = {nm: -half * float(np.real((volt[a] - volt[b]) * np.conj(out["IV"][nm])))
                      for (nm, a, b, _v) in self.V}          # power delivered BY each voltage source
        out["P_I"] = [half * float(np.real((volt[b] - volt[a]) * np.conj(val))) if sources in ("both", "I") else 0.0
                      for a, b, val in self.I]               # power delivered by each current source
        out["residual"] = sum(out["P_V"].values()) + sum(out["P_I"]) - sum(out["P_R"])
        if w > 0:   # peak stored energy, for the record (it goes back and forth; never counted as output)
            out["W_C_peak"] = [0.5 * val * abs(volt[a] - volt[b]) ** 2 for a, b, val in self.C]
            out["W_L_peak"] = {nm: 0.5 * val * abs(out["IL"][nm]) ** 2 for (nm, a, b, val) in self.L}
        return out


# ---------------------------------------------------------------- the hybrid system

BENCH = {   # a small, low-voltage bench version for simulation only (see README: no construction without approval)
    "Vg": 1.0, "Rs": 2.0,                        # generator amplitude (V) and source resistance (powers scale as Vg^2)
    "L1": 20e-6, "R1": 0.2,                      # primary coil
    "L2": 20e-3, "R2": 40.0, "Ctop": 30e-12,     # secondary coil (wire + skin loss) and top-terminal capacitance
    "k12": 0.15,                                 # primary-secondary coupling
    "Rg": 30.0,                                  # each ground electrode's resistance to the far earth
    "Re": 5.0,                                   # earth path between the two ground electrodes
    "Cb": 100e-9,                                # DC-blocking capacitor at the base of each secondary
    "Rdc": None,                                 # DC load for the atmospheric current (None: matched to R_int)
    "L3": 20e-3, "R3": 40.0, "Ctop_rx": 30e-12,  # receiver secondary
    "L4": 20e-6, "R4": 0.2, "k34": 0.15,         # receiver pickup coil
    "RL": None,                                  # AC load (None: chosen for maximum received power)
    "terminal_radius": 0.1, "height": 2.0, "distance": 10.0,
}


def mutual_capacitance(a: float, h: float, d: float) -> float:
    """Two small spheres (radius a) at height h, distance d apart, above a conducting ground: the charge on one and
    its image below the ground set the other's potential, so C_m = 4 pi eps0 a^2 (1/d - 1/sqrt(d^2 + 4 h^2)).
    For d >> h it falls as 2 h^2 / d^3 (a vertical dipole field), not as 1/d."""
    return 4 * math.pi * EPS0 * a * a * (1 / d - 1 / math.sqrt(d * d + 4 * h * h))


def resonance(L: float, C: float) -> float:
    return 1 / (2 * math.pi * math.sqrt(L * C))


def build(p: dict, *, transmitter: bool = True, collector_on: bool = True, RL: float | None = None) -> tuple:
    """Nodes: 1 generator+, 2 primary top, 3 TX terminal, 4 TX coil base, 5 TX ground electrode,
    6 RX terminal, 7 RX coil base, 8 RX ground electrode, 9 RX pickup output.
    The atmosphere is a current source into each terminal from node 0 (the air far away), with the collector's
    internal resistance in parallel, both from `collector()`. The air is always there: `collector_on` connects or
    opens the DC (atmospheric) loads, which is what a real test can switch. Terminal-to-terminal coupling is the mutual
    capacitance of two spheres above a conducting ground; each terminal's own capacitance goes to its local ground."""
    a, h, d = p["terminal_radius"], p["height"], p["distance"]
    C1 = 1 / ((2 * math.pi * resonance(p["L2"], p["Ctop"])) ** 2 * p["L1"])     # primary tuned to the secondary
    w0 = 2 * math.pi * resonance(p["L2"], p["Ctop"])
    col = collector(sphere_capacitance(a), h)
    Rdc = p["Rdc"] or col["R_int_ohm"]
    Cm = mutual_capacitance(a, h, d)
    ck = Circuit()
    ck.v("gen", 1, 5, p["Vg"] if transmitter else 0.0)
    ck.r(1, 2, p["Rs"] + p["R1"]).c(2, 10, C1).l("L1", 10, 5, p["L1"])
    ck.l("L2", 3, 11, p["L2"]).r(11, 4, p["R2"])
    ck.c(3, 5, p["Ctop"])
    Rdc_on = Rdc if collector_on else 1e30
    ck.c(4, 5, p["Cb"]).r(4, 5, Rdc_on)                   # base: DC load, bypassed for AC by Cb
    ck.k("L1", "L2", p["k12"])
    ck.r(5, 0, p["Rg"])                                   # ground electrode
    # receiver
    ck.c(6, 8, p["Ctop_rx"])
    ck.l("L3", 6, 12, p["L3"]).r(12, 7, p["R3"])
    ck.c(7, 8, p["Cb"]).r(7, 8, Rdc_on)
    ck.l("L4", 9, 13, p["L4"]).r(13, 8, p["R4"])
    ck.k("L3", "L4", p["k34"])
    ck.r(8, 0, p["Rg"]).r(5, 8, p["Re"])
    ck.c(3, 6, Cm)
    rl = RL or p["RL"] or 50.0
    ck.r(9, 8, rl)
    for node in (3, 6):
        ck.i(0, node, col["I_short_A"]).r(node, 0, col["R_int_ohm"])
    return ck, {"w0": w0, "f0_Hz": w0 / (2 * math.pi), "C1": C1, "Cm": Cm, "Rdc": Rdc, "RL": rl, "collector": col}


def run_state(p: dict, transmitter: bool, collector_on: bool, RL: float | None = None) -> dict:
    """One measurement state. Returns the mean powers: generator input, AC load, the DC (atmospheric) loads, losses,
    and the energy balance of the AC and DC solutions (independent in a linear circuit)."""
    ck, info = build(p, transmitter=transmitter, collector_on=collector_on, RL=RL)
    ac = ck.solve(info["w0"], sources="V")
    dc = ck.solve(0.0, sources="I")
    # resistor order in build(): 0 Rs+R1, 1 R2, 2 Rdc_tx, 3 Rg_tx, 4 R3, 5 Rdc_rx, 6 R4, 7 Rg_rx, 8 Re, 9 RL, then
    # the two collector internal resistances (the air)
    idx = {"tx_dc_load": 2, "rx_dc_load": 5, "ac_load": 9}
    P = {k: ac["P_R"][i] + dc["P_R"][i] for k, i in idx.items()}
    gen = ac["P_V"]["gen"]
    atm = sum(dc["P_I"])
    return {"transmitter": transmitter, "collector": collector_on, "f0_Hz": info["f0_Hz"], "Cm_F": info["Cm"],
            "RL_ohm": info["RL"], "P_generator_W": gen, "P_air_source_incl_internal_W": atm, **{f"P_{k}_W": v for k, v in P.items()},
            "P_losses_W": sum(ac["P_R"]) + sum(dc["P_R"]) - sum(P.values()),
            "balance_residual_W": ac["residual"] + dc["residual"],
            "tx_terminal_V_peak": float(abs(ac["V"][3] - ac["V"][5])),
            "rx_terminal_V_peak": float(abs(ac["V"][6] - ac["V"][8])),
            "tx_terminal_dc_V": float(np.real(dc["V"][3])),
            "W_stored_peak_J": float(sum(ac["W_C_peak"]) if transmitter else 0.0)}


def best_RL(p: dict, lo: float = 1e-2, hi: float = 1e6, n: int = 80) -> float:
    rs = np.geomspace(lo, hi, n)
    vals = [run_state(p, True, False, RL=r)["P_ac_load_W"] for r in rs]
    i = int(np.argmax(vals))
    return float(rs[i])


def four_states(p: dict, RL: float | None = None) -> dict:
    """HA-H4: (a) transmitter off, collector on; (b) both on; (c) transmitter on, collector off; (d) both off."""
    RL = RL or best_RL(p)
    s = {"a": run_state(p, False, True, RL), "b": run_state(p, True, True, RL),
         "c": run_state(p, True, False, RL), "d": run_state(p, False, False, RL)}
    out_b = s["b"]["P_ac_load_W"] + s["b"]["P_tx_dc_load_W"] + s["b"]["P_rx_dc_load_W"]
    out_a = s["a"]["P_ac_load_W"] + s["a"]["P_tx_dc_load_W"] + s["a"]["P_rx_dc_load_W"]
    out_c = s["c"]["P_ac_load_W"] + s["c"]["P_tx_dc_load_W"] + s["c"]["P_rx_dc_load_W"]
    s["superposition_gap_W"] = out_b - (out_a + out_c)
    s["rx_share_from_atmosphere"] = (s["b"]["P_rx_dc_load_W"]) / max(s["b"]["P_rx_dc_load_W"] + s["b"]["P_ac_load_W"], 1e-300)
    return s


def distance_scan(p: dict, distances=(1, 3, 10, 30, 100)) -> list[dict]:
    rows = []
    for d in distances:
        q = dict(p, distance=float(d))
        RL = best_RL(q)
        r = run_state(q, True, True, RL)
        rows.append({"distance_m": d, "Cm_pF": r["Cm_F"] * 1e12, "RL_ohm": RL, "P_generator_W": r["P_generator_W"],
                     "P_received_ac_W": r["P_ac_load_W"], "link_efficiency": r["P_ac_load_W"] / r["P_generator_W"],
                     "P_rx_atmospheric_W": r["P_rx_dc_load_W"], "tx_terminal_V_peak": r["tx_terminal_V_peak"]})
    return rows


def ring_up(p: dict, cycles: int = 1500, steps: int = 120) -> dict:
    """HA-H2 in the time domain: the transmitter alone (primary driven from rest, secondary with its top capacitance),
    integrated with RK4. Checks that energy in = energy lost + energy stored at every moment, and shows how the stored
    energy (and the terminal voltage) builds up over about Q cycles."""
    L1, L2, R1, R2 = p["L1"], p["L2"], p["Rs"] + p["R1"], p["R2"] + p["Rg"]
    C2 = p["Ctop"]
    w = 2 * math.pi * resonance(L2, C2)
    C1 = 1 / (w * w * L1)
    M = p["k12"] * math.sqrt(L1 * L2)
    det = L1 * L2 - M * M
    Vg = p["Vg"]

    def f(t, y):
        q1, i1, q2, i2 = y
        a = Vg * math.sin(w * t) - R1 * i1 - q1 / C1
        b = -R2 * i2 - q2 / C2
        return (i1, (L2 * a - M * b) / det, i2, (L1 * b - M * a) / det)

    dt = 2 * math.pi / w / steps
    y, t = (0.0, 0.0, 0.0, 0.0), 0.0
    E_in = E_loss = 0.0
    trace = []

    def stored(y):
        q1, i1, q2, i2 = y
        return 0.5 * L1 * i1 * i1 + 0.5 * L2 * i2 * i2 + M * i1 * i2 + q1 * q1 / (2 * C1) + q2 * q2 / (2 * C2)

    worst = 0.0
    for c in range(cycles):
        vmax = 0.0
        for _ in range(steps):
            k1 = f(t, y)
            k2 = f(t + dt / 2, tuple(y[j] + dt / 2 * k1[j] for j in range(4)))
            k3 = f(t + dt / 2, tuple(y[j] + dt / 2 * k2[j] for j in range(4)))
            k4 = f(t + dt, tuple(y[j] + dt * k3[j] for j in range(4)))
            yn = tuple(y[j] + dt / 6 * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j]) for j in range(4))
            # trapezoid rule for the work and the losses over the step
            p0 = Vg * math.sin(w * t) * y[1]
            p1 = Vg * math.sin(w * (t + dt)) * yn[1]
            l0 = R1 * y[1] ** 2 + R2 * y[3] ** 2
            l1 = R1 * yn[1] ** 2 + R2 * yn[3] ** 2
            E_in += 0.5 * dt * (p0 + p1)
            E_loss += 0.5 * dt * (l0 + l1)
            y, t = yn, t + dt
            vmax = max(vmax, abs(y[2]) / C2)
        W = stored(y)
        worst = max(worst, abs(E_in - E_loss - W) / max(E_in, 1e-30))
        if c in (0, 9, 49, 99, 199, 499, 999) or c == cycles - 1:
            trace.append({"cycle": c + 1, "E_in_J": E_in, "E_lost_J": E_loss, "W_stored_J": W,
                          "terminal_V_peak": vmax})
    return {"f_Hz": w / (2 * math.pi), "Q_secondary": w * L2 / R2, "trace": trace, "worst_relative_residual": worst}


# ---------------------------------------------------------------- high-voltage storage (HA-H5)

def storage(col: dict, C: float, tau_leak_s: float, V_dump: float | None = None, R_surface: float | None = None) -> dict:
    """The collector (V_oc, R_int) charges a capacitor C that leaks with its own time constant tau_leak = R_leak C,
    plus any surface leakage R_surface of the insulators in parallel. Charged repeatedly from V_dump/2 ... no: charged
    to V_dump and emptied into the load, the best V_dump for power is half the steady-state voltage. Returns the
    power delivered per cycle against the collector's matched power."""
    R_leak = tau_leak_s / C
    if R_surface:
        R_leak = 1 / (1 / R_leak + 1 / R_surface)
    Voc, Ri = col["V_oc"], col["R_int_ohm"]
    Rth = 1 / (1 / Ri + 1 / R_leak)
    Vth = Voc * R_leak / (Ri + R_leak)
    V_dump = V_dump or Vth / 2
    if V_dump >= Vth:
        return {"R_leak_ohm": R_leak, "V_steady": Vth, "reaches_dump": False, "P_delivered_W": 0.0,
                "share_of_matched": 0.0}
    t_charge = Rth * C * math.log(Vth / (Vth - V_dump))   # from 0 to V_dump (dump empties it completely)
    E = 0.5 * C * V_dump ** 2
    P = E / t_charge
    return {"R_leak_ohm": R_leak, "V_steady": Vth, "V_dump": V_dump, "t_charge_s": t_charge, "reaches_dump": True,
            "P_delivered_W": P, "share_of_matched": P / col["P_max_W"]}


def storage_table(col: dict) -> list[dict]:
    rows = []
    for name, C, tau, Rs in [("polypropylene film, 10 nF", 10e-9, 1e5, None),
                             ("polypropylene film, 10 nF, humid insulator 1e11 ohm", 10e-9, 1e5, 1e11),
                             ("ceramic HV, 1 nF", 1e-9, 1e3, None),
                             ("film 10 nF, clean dry PTFE standoffs 1e14 ohm", 10e-9, 1e5, 1e14),
                             ("ideal (no leakage)", 10e-9, 1e30, None)]:
        r = storage(col, C, tau, R_surface=Rs)
        r.update(kind=name, C_F=C, tau_leak_s=tau)
        rows.append(r)
    return rows


# ---------------------------------------------------------------- far field: what Tesla's receiver would get

def radiation_link(f: float, h_tx: float, h_rx: float, d: float, R_loss_tx: float, R_loss_rx: float) -> dict:
    """Short monopoles over a perfectly conducting ground (the best case: real ground adds loss). Radiation
    resistance 160 pi^2 (h/lambda)^2; gain 3 over ground (directivity 1.5, doubled by the image); Friis between
    matched antennas. Valid in the far field, d >> lambda / (2 pi)."""
    lam = 3e8 / f
    Rr = lambda h: 160 * math.pi ** 2 * (h / lam) ** 2
    eta_t = Rr(h_tx) / (Rr(h_tx) + R_loss_tx)
    eta_r = Rr(h_rx) / (Rr(h_rx) + R_loss_rx)
    friis = 3 * 3 * (lam / (4 * math.pi * d)) ** 2
    return {"wavelength_m": lam, "Rr_tx_ohm": Rr(h_tx), "eta_tx": eta_t, "eta_rx": eta_r, "friis": friis,
            "link_efficiency": eta_t * eta_r * friis, "far_field": d > lam / (2 * math.pi)}
