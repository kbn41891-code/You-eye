"""ERMHA first-pass physics: sources, magnetic springs, oscillator arrays, coils and air damping.

Every model here is a simplified one (directive Section 12: "avoid expensive high-fidelity simulations until simplified
models establish which configurations deserve them"). Each says what it leaves out. Every array result carries its
own energy balance: power in from the vibrating base = mechanical loss + electrical power + air loss, checked to
solver accuracy. Nothing stored in a magnet or a spring is ever counted as harvested.

Units: SI throughout. "A" is a base acceleration amplitude (m/s^2), "Q" a mechanical quality factor, "zmax" the
travel each moving magnet has on either side of rest.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

MU0 = 4e-7 * math.pi
RHO_CU = 1.72e-8          # copper resistivity, ohm m (20 C)
AIR = {"rho": 1.204, "mu": 1.81e-5, "p": 101325.0, "gamma": 1.4, "mfp": 68e-9}   # air at 20 C, 1 atm
NDFEB = {"Br": 1.43, "rho": 7500.0}   # N52-grade sintered NdFeB (handbook values)


# ---- 1. Single oscillator: the ceilings used everywhere ------------------------------------------------------------
def tone_power(m: float, A: float, f: float, Q: float, zmax: float | None = None) -> float:
    """Most power a linear oscillator of mass m (tuned to f, mechanical quality Q) can take from a base tone of
    amplitude A: (m A)^2 / (8 c_m) with c_m = m w / Q, or less if that needs more travel than zmax. With travel Z
    (amplitude, at resonance) the harvest is (1/2) m A w Z - (1/2) c_m w^2 Z^2; the matched amplitude is Q A / (2 w^2)."""
    w = 2 * math.pi * f
    cm = m * w / Q
    z_opt = m * A / (2 * cm * w)
    z = z_opt if zmax is None else min(z_opt, zmax)
    return 0.5 * m * A * w * z - 0.5 * cm * w * w * z * z


def white_noise_power(m: float, S0: float, ce_over_cm: float = 1.0) -> float:
    """Mean harvest of a linear oscillator under white base acceleration of two-sided spectral density S0
    ((m/s^2)^2 per rad/s): pi m S0 * ce / (ce + cm), whatever its tuning or Q. Matched (ce = cm) gives pi m S0 / 2,
    as pre-registered in E-H3; the power in is pi m S0 whatever the damping, so heavier electrical damping takes more
    of it. Proportional to the mass either way."""
    return math.pi * m * S0 * ce_over_cm / (1 + ce_over_cm)


def golden_max(fn, lo: float, hi: float, tol: float = 1e-3) -> float:
    """The x in [lo, hi] that maximises a one-peaked function (golden-section search; no SciPy needed)."""
    g = (math.sqrt(5) - 1) / 2
    a, b = lo, hi
    c, d = b - g * (b - a), a + g * (b - a)
    fc, fd = fn(c), fn(d)
    while b - a > tol:
        if fc > fd:
            b, d, fd = d, c, fc
            c = b - g * (b - a)
            fc = fn(c)
        else:
            a, c, fc = c, d, fd
            d = a + g * (b - a)
            fd = fn(d)
    return (a + b) / 2


# ---- 2. Earth-related and ambient sources (directive Section 4) ----------------------------------------------------
def coil_pickup(B: float, f: float, turns: int = 10_000, diameter: float = 0.1, wire_d: float = 0.2e-3,
                mu_eff: float = 1.0) -> dict:
    """An air-cored (or cored, mu_eff) induction coil in a uniform field B at frequency f, into a matched load."""
    area = math.pi * diameter ** 2 / 4
    emf = turns * area * 2 * math.pi * f * B * mu_eff
    R = RHO_CU * turns * math.pi * diameter / (math.pi * wire_d ** 2 / 4)
    return {"emf_V": emf, "coil_ohm": R, "power_W": emf ** 2 / (8 * R)}


def sources(masses=(0.01, 1.0), Q: float = 50.0, zmax: float = 5e-3) -> list[dict]:
    """What each category of directive Section 4 can give. Labels: [verified] checked against a source on
    13 Dec 2026; [quoted] a widely quoted value not re-checked here; [physics] derived."""
    rows = []
    # A. Schumann resonance: an electromagnetic wave, ~1 pT
    B = 1e-12
    pick = coil_pickup(B, 7.83)
    cored = coil_pickup(B, 7.83, mu_eff=100.0)
    rows.append({"category": "A", "source": "Schumann resonance, fundamental", "f_Hz": 7.83, "amplitude": "~1 pT magnetic",
                 "label": "[verified] Wikipedia 'Schumann resonances' (~1 picotesla)",
                 "how_it_could_couple": "induction coil (electromagnetic, not mechanical)",
                 "best_W": {"air coil 10,000 turns, 10 cm": pick["power_W"], "same with a core, mu_eff 100": cored["power_W"],
                            "torque on a 1 A m^2 magnet (N m)": 1.0 * B,
                            "plane-wave power flux (W/m^2), c B^2 / mu0": 3e8 * B ** 2 / MU0}})
    # B. Earth's free oscillations and tides: acceleration felt by a spring-mass
    for name, f, A, label in [
        ("Earth's background free oscillations ('hum'), 2-7 mHz", 4e-3, 1e-11,
         "[verified] Tanimoto et al., GRL 1998, doi:10.1029/98GL01223: 'slightly less than one ngal' (1e-11 m/s^2)"),
        ("Earth tide M2 (gravity change felt by a spring-mass), 12.42 h", 1 / (12.421 * 3600), 1.15e-6,
         "[verified] Wikipedia 'Earth tide': M2 vertical 385 mm, about 3 uGal per cm -> ~115 uGal"),
    ]:
        rows.append({"category": "B", "source": name, "f_Hz": f, "amplitude": f"{A:g} m/s^2", "label": label,
                     "how_it_could_couple": "inertial spring-mass (a gravimeter-like suspension)",
                     "spring_for_1kg_N_per_m": (2 * math.pi * f) ** 2,
                     "travel_for_Q_limited_power_m": Q * A / (2 * (2 * math.pi * f) ** 2),
                     "best_W": {f"{m * 1000:g} g, Q {Q:g}, travel {zmax * 1000:g} mm": tone_power(m, A, f, Q, zmax)
                                for m in masses}})
    # C. Ambient mechanical vibration (Roundy, Wright & Rabaey 2003, Table 1, as widely quoted)
    for name, A, f in [("Car engine compartment", 12, 200), ("Base of a 3-axis machine tool", 10, 70),
                       ("Clothes dryer", 3.5, 121), ("Car instrument panel", 3, 13), ("Door frame just after closing", 3, 125),
                       ("Windows next to a busy road", 0.7, 100), ("HVAC vents in an office building", 0.2, 60),
                       ("Second-storey floor of a busy office", 0.2, 100)]:
        rows.append({"category": "C", "source": name, "f_Hz": f, "amplitude": f"{A:g} m/s^2",
                     "label": "[quoted] Roundy, Wright & Rabaey, Computer Communications 26 (2003), Table 1; not re-checked here",
                     "how_it_could_couple": "inertial spring-mass",
                     "best_W": {f"{m * 1000:g} g, Q {Q:g}, travel {zmax * 1000:g} mm": tone_power(m, A, f, Q, zmax)
                                for m in masses}})
    return rows


def frequency_targets(A: float = 0.1, m: float = 0.01, Q: float = 50.0, zmax: float = 5e-3,
                      freqs=(0.1, 0.5, 1, 2, 5, 7.83, 10, 14, 20, 30, 50)) -> list[dict]:
    """Directive Section 5: each target frequency at the same base acceleration. Shows where travel, not loss, rules."""
    out = []
    for f in freqs:
        w = 2 * math.pi * f
        z_need = Q * A / (2 * w * w)
        out.append({"f_Hz": f, "Q_limited_W": tone_power(m, A, f, Q), "with_travel_limit_W": tone_power(m, A, f, Q, zmax),
                    "travel_needed_mm": z_need * 1e3, "travel_limited": z_need > zmax,
                    "spring_N_per_m": m * w * w})
    return out


# ---- 3. Magnetic springs (directive Section 3): magnets as many small dipoles, rigid magnetisation ----------------
def cylinder_dipoles(radius: float, length: float, Br: float = NDFEB["Br"], nr: int = 5, nt: int = 12, nz: int = 6):
    """A uniformly magnetised cylinder (axis z) as point dipoles at volume-weighted points. Magnetisation is fixed
    (rigid): nothing gets 'weaker' when another magnet approaches (directive Section 3). Returns (positions, moments)."""
    M = Br / MU0
    pts, mom = [], []
    re = np.linspace(0, radius, nr + 1)
    for i in range(nr):
        r0, r1 = re[i], re[i + 1]
        rc = math.sqrt((r0 ** 2 + r1 ** 2) / 2)
        n_t = 1 if i == 0 else nt
        for t in range(n_t):
            th = 2 * math.pi * (t + 0.5) / n_t
            for k in range(nz):
                z = -length / 2 + length * (k + 0.5) / nz
                dv = math.pi * (r1 ** 2 - r0 ** 2) / n_t * length / nz
                pts.append((rc * math.cos(th), rc * math.sin(th), z))
                mom.append(M * dv)
    return np.array(pts), np.array(mom)


def axial_force(a, b, gap_centres: float, antiparallel: bool = True) -> float:
    """Axial force on magnet b from magnet a, b's centre gap_centres above a's (both along z). Like poles facing
    (antiparallel moments) repel: the result is positive (pushes b up)."""
    pa, ma = a
    pb, mb = b
    pb = pb + np.array([0, 0, gap_centres])
    sb = -1.0 if antiparallel else 1.0
    r = pb[None, :, :] - pa[:, None, :]                      # from each dipole of a to each of b
    d = np.linalg.norm(r, axis=2)
    rz = r[:, :, 2]
    m1, m2 = ma[:, None], sb * mb[None, :]
    # z-component of F on dipole 2 from dipole 1 (both moments along z):
    # F = 3 mu0 / (4 pi d^5) [ (m1.r) m2 + (m2.r) m1 + (m1.m2) r - 5 (m1.r)(m2.r) r / d^2 ]
    fz = 3 * MU0 / (4 * math.pi * d ** 5) * (m1 * rz * m2 + m2 * rz * m1 + m1 * m2 * rz - 5 * m1 * m2 * rz ** 3 / d ** 2)
    return float(fz.sum())


def point_dipole_force(m1: float, m2: float, d: float) -> float:
    """Coaxial point dipoles, like poles facing: 3 mu0 m1 m2 / (2 pi d^4) (repulsive)."""
    return 3 * MU0 * m1 * m2 / (2 * math.pi * d ** 4)


@dataclass
class Spring:
    """A moving disc magnet between two fixed end magnets (like poles facing), each end at distance `gap` (centre to
    centre) from the moving magnet's rest position: the threaded adjustment changes `gap`."""
    radius: float = 5e-3
    length: float = 5e-3
    end_radius: float = 5e-3
    end_length: float = 5e-3
    Br: float = NDFEB["Br"]
    _cache: dict = field(default_factory=dict, repr=False)

    @property
    def mass(self) -> float:
        return NDFEB["rho"] * math.pi * self.radius ** 2 * self.length

    @property
    def moment(self) -> float:
        return self.Br / MU0 * math.pi * self.radius ** 2 * self.length

    def _magnets(self):
        if "m" not in self._cache:
            self._cache["m"] = (cylinder_dipoles(self.radius, self.length, self.Br),
                                cylinder_dipoles(self.end_radius, self.end_length, self.Br))
        return self._cache["m"]

    def force(self, x: float, gap: float) -> float:
        """Net axial force on the moving magnet displaced by x from the middle (positive x towards the upper end)."""
        mov, end = self._magnets()
        return axial_force(end, mov, gap + x) - axial_force(end, mov, gap - x)

    def stiffness(self, gap: float, h: float = 1e-5) -> float:
        return -(self.force(h, gap) - self.force(-h, gap)) / (2 * h)

    def frequency(self, gap: float) -> float:
        return math.sqrt(max(self.stiffness(gap), 0.0) / self.mass) / (2 * math.pi)

    def point_dipole_frequency(self, gap: float) -> float:
        end_m = self.Br / MU0 * math.pi * self.end_radius ** 2 * self.end_length
        k = 2 * 4 * point_dipole_force(self.moment, end_m, gap) / gap
        return math.sqrt(k / self.mass) / (2 * math.pi)

    def tuning_curve(self, gaps) -> list[dict]:
        out = []
        for g in gaps:
            k = self.stiffness(g)
            # hardening: force at 2 mm against the linear prediction
            x = min(2e-3, 0.4 * (g - (self.length + self.end_length) / 2))
            nonlin = -self.force(x, g) / (k * x) - 1 if x > 0 and k > 0 else None
            out.append({"gap_mm": g * 1e3, "f_Hz": self.frequency(g), "point_dipole_f_Hz": self.point_dipole_frequency(g),
                        "k_N_per_m": k, "radial_k_N_per_m": -k / 2, "force_on_each_end_N": axial_force(*self._magnets()[::-1], g),
                        "hardening_at_x": {"x_mm": x * 1e3, "extra_force_fraction": nonlin}})
        return out


# ---- 4. Arrays of linear oscillators with energy accounting (directive Sections 2, 5, 8, 9, 10) --------------------
def end_assembly(spring: "Spring", inner_gap: float, pair_sep: float, x_amp: float = 2e-3) -> dict:
    """Directive Section 3: each end holds TWO magnets with like poles facing; a screw sets their separation.
    The inner magnet repels the moving magnet (antiparallel); the outer one, antiparallel to the inner, is parallel to
    the moving magnet and attracts it. Fields add (superposition of rigid magnetisations: NdFeB's relative
    permeability is about 1.05, so neither magnet 'weakens' the other; irreversible demagnetisation is a separate check).
    inner_gap and pair_sep are centre-to-centre distances (moving-to-inner, inner-to-outer)."""
    mov, end = spring._magnets()
    D = inner_gap + pair_sep

    def force(x):
        inner = axial_force(end, mov, inner_gap + x) - axial_force(end, mov, inner_gap - x)
        outer = axial_force(end, mov, D + x, antiparallel=False) - axial_force(end, mov, D - x, antiparallel=False)
        return inner + outer

    h = 1e-5
    k = -(force(h) - force(-h)) / (2 * h)
    k_lin = k * x_amp
    return {"inner_gap_mm": inner_gap * 1e3, "pair_sep_mm": pair_sep * 1e3, "k_N_per_m": k,
            "f_Hz": math.sqrt(max(k, 0.0) / spring.mass) / (2 * math.pi), "radial_k_N_per_m": -k / 2,
            "screw_load_N": axial_force(end, end, pair_sep),          # the pair repel: what each screw must hold
            "inner_push_on_moving_N": axial_force(end, mov, inner_gap),
            "hardening_at_x": {"x_mm": x_amp * 1e3, "extra_force_fraction": (-force(x_amp) - k_lin) / k_lin}}


def disc_axial_field(z: float, radius: float, length: float, Br: float = NDFEB["Br"]) -> float:
    """B on the axis of a uniformly magnetised disc, z measured outward from one face (z >= 0)."""
    return Br / 2 * ((z + length) / math.hypot(z + length, radius) - z / math.hypot(z, radius))


@dataclass
class Array:
    """N linear oscillators in relative coordinates z_i (to the base): M z'' + C z' + K z = -M 1 a(t).
    C = mechanical (c_m = m w / Q) + electrical (c_e) + air (c_air) on each oscillator; K = own springs plus optional
    nearest-neighbour coupling springs (like-pole magnets in one tube, linearised)."""
    m: np.ndarray
    f: np.ndarray
    Q: np.ndarray
    ce: np.ndarray
    k_couple: float = 0.0
    c_air: np.ndarray | None = None

    @classmethod
    def make(cls, masses, freqs, Q=50.0, ce=None, k_couple=0.0, c_air=None):
        m = np.asarray(masses, float)
        f = np.asarray(freqs, float)
        Qa = np.broadcast_to(np.asarray(Q, float), m.shape).copy()
        cm = m * 2 * np.pi * f / Qa
        ce = cm.copy() if ce is None else np.broadcast_to(np.asarray(ce, float), m.shape).copy()
        ca = np.zeros_like(m) if c_air is None else np.broadcast_to(np.asarray(c_air, float), m.shape).copy()
        return cls(m, f, Qa, ce, k_couple, ca)

    @property
    def cm(self):
        return self.m * 2 * np.pi * self.f / self.Q

    def matrices(self):
        n = len(self.m)
        K = np.diag(self.m * (2 * np.pi * self.f) ** 2)
        for i in range(n - 1):   # coupling spring between neighbours i and i+1
            K[i, i] += self.k_couple
            K[i + 1, i + 1] += self.k_couple
            K[i, i + 1] -= self.k_couple
            K[i + 1, i] -= self.k_couple
        C = np.diag(self.cm + self.ce + self.c_air)
        return np.diag(self.m), C, K

    def response(self, w: float, A: float = 1.0) -> np.ndarray:
        M, C, K = self.matrices()
        return np.linalg.solve(K - w * w * M + 1j * w * C, -self.m * A)

    def tone(self, f: float, A: float) -> dict:
        """Steady-state averages for a base tone A cos(w t): power in, each loss, and the balance residual."""
        w = 2 * np.pi * f
        Z = self.response(w, A)
        V = 1j * w * Z
        p_in = float(0.5 * np.real(np.conj(-self.m * A) @ V))
        p_e = 0.5 * self.ce * np.abs(V) ** 2
        p_m = float(0.5 * (self.cm * np.abs(V) ** 2).sum())
        p_air = float(0.5 * (self.c_air * np.abs(V) ** 2).sum())
        return {"P_in": p_in, "P_elec": float(p_e.sum()), "P_elec_each": p_e.tolist(), "P_mech": p_m, "P_air": p_air,
                "amplitude": np.abs(Z).tolist(), "residual": p_in - float(p_e.sum()) - p_m - p_air}

    def tones(self, comps) -> dict:
        """Several incommensurate tones [(f, A), ...]: averages add (cross terms average to zero)."""
        rs = [self.tone(f, A) for f, A in comps]
        out = {k: sum(r[k] for r in rs) for k in ("P_in", "P_elec", "P_mech", "P_air", "residual")}
        out["amplitude_peak"] = np.sum([r["amplitude"] for r in rs], axis=0).tolist()   # worst case: all in phase
        out["P_elec_each"] = np.sum([r["P_elec_each"] for r in rs], axis=0).tolist()
        return out

    def random(self, S0_of_w, w_lo: float, w_hi: float, n: int = 6000) -> dict:
        """Base acceleration with a two-sided spectral density S0(w) ((m/s^2)^2 per rad/s) between w_lo and w_hi:
        mean powers = 2 * integral over positive w. The grid is refined around every resonance."""
        modes = 2 * np.pi * self.f
        grid = set(np.geomspace(w_lo, w_hi, n).tolist())
        for wn, q in zip(modes, self.Q):
            if w_lo < wn < w_hi:
                bw = wn / q
                grid.update((wn + bw * np.linspace(-20, 20, 801)).tolist())
        ws = np.array(sorted(x for x in grid if w_lo <= x <= w_hi))
        acc = {"P_in": [], "P_elec": [], "P_mech": [], "P_air": [], "z2": []}
        for w in ws:
            r = self.tone(w / (2 * np.pi), 1.0)
            s = S0_of_w(w)
            for k in ("P_in", "P_elec", "P_mech", "P_air"):
                acc[k].append(2 * r[k] * 2 * s)   # tone() halves (amplitude 1 -> mean square 1/2); x2 for +/- w
            acc["z2"].append(np.square(r["amplitude"]) * 2 * s)
        out = {k: float(np.trapezoid(v, ws)) for k, v in acc.items() if k != "z2"}
        out["z_rms"] = np.sqrt(np.trapezoid(np.array(acc["z2"]), ws, axis=0)).tolist()
        out["residual"] = out["P_in"] - out["P_elec"] - out["P_mech"] - out["P_air"]
        return out

    def ceiling(self, comps) -> float:
        """E-H1 / QER-X ceiling for tones: sum over tones and masses of (m A)^2 / (8 c_m)."""
        return float(sum(((self.m * A) ** 2 / (8 * self.cm)).sum() for _, A in comps))


def best_loads(arr: Array, power, zmax: float | None, amp, iters: int = 4) -> Array:
    """Choose each oscillator's electrical damping (its coil load) to maximise total electrical power, keeping every
    amplitude within zmax. Coordinate search on log c_e; enough for these smooth problems."""
    arr = Array(arr.m.copy(), arr.f.copy(), arr.Q.copy(), arr.ce.copy(), arr.k_couple, arr.c_air.copy())

    def score(a):
        p = power(a)
        if zmax is not None:
            over = np.maximum(np.asarray(amp(a)) - zmax, 0) / zmax
            p -= 1e3 * p * float((over ** 2).sum()) + float(over.sum()) * 1e-3
        return p
    for _ in range(iters):
        for i in range(len(arr.m)):
            cm_i = arr.cm[i]

            def pos(lc, i=i):
                arr.ce[i] = cm_i * 10 ** lc
                return score(arr)
            arr.ce[i] = cm_i * 10 ** golden_max(pos, -3, 4)
    return arr


# ---- 5. Coils (directive Section 7) ----------------------------------------------------------------------------------
def coil_coupling(moment: float, r_in: float, r_out: float, length: float, offset: float, fill: float = 0.6,
                  n: int = 60) -> dict:
    """Electromagnetic coupling of a magnet (point dipole, moving along the axis) with a coil whose centre is
    `offset` from the magnet along the axis. For a fixed winding volume, (B l)^2 / R does not depend on the wire
    gauge: with wire cross-section a_w, B l = (fill / a_w) G and R = rho fill / a_w^2 * S, so (B l)^2 / R = fill G^2 / (rho S),
    where G = integral of dPhi/dz over the winding cross-section and S = integral of 2 pi r over it.
    Returns G, S and c_e_max = (B l)^2 / R_coil (the damping the coil gives into a short circuit)."""
    r = np.linspace(r_in, r_out, n + 1)
    r = (r[1:] + r[:-1]) / 2
    z = offset + np.linspace(-length / 2, length / 2, n + 1)
    z = (z[1:] + z[:-1]) / 2
    R_, Z_ = np.meshgrid(r, z)
    dA = (r_out - r_in) / n * length / n
    dphi = -3 * MU0 * moment * R_ ** 2 * Z_ / (2 * (R_ ** 2 + Z_ ** 2) ** 2.5)   # d(flux through one loop)/dz
    G = float(dphi.sum() * dA)
    S = float((2 * np.pi * R_).sum() * dA)
    return {"G": G, "S": S, "ce_max": fill * G * G / (RHO_CU * S)}


def wire_check(moment: float, r_in: float, r_out: float, length: float, offset: float, wire_d: float, fill: float = 0.6):
    """The same coil wound with a given wire: turns, resistance, B l and (B l)^2 / R (gauge independence check)."""
    cc = coil_coupling(moment, r_in, r_out, length, offset, fill)
    aw = math.pi * wire_d ** 2 / 4
    turns = fill * (r_out - r_in) * length / aw
    Bl = fill / aw * cc["G"]
    R = RHO_CU * fill / aw ** 2 * cc["S"]
    return {"wire_mm": wire_d * 1e3, "turns": turns, "R_ohm": R, "Bl_V_per_mps": Bl, "ce_max": Bl * Bl / R}


def load_power(m: float, f: float, A: float, Q: float, Bl: float, R_coil: float, zmax: float | None = None) -> dict:
    """Power delivered to the best resistive load by one coil on one tuned oscillator (the coil's resistance wastes
    part of the electrical power). Compared with the ideal ceiling (m A)^2 / (8 c_m)."""
    w = 2 * math.pi * f
    cm = m * w / Q

    def p_load(lr):
        RL = R_coil * 10 ** lr
        ce = Bl * Bl / (R_coil + RL)
        Z = m * A / (w * (cm + ce))
        if zmax is not None and Z > zmax:
            return -1e-30 * Z
        V = w * Z
        return 0.5 * ce * V * V * RL / (R_coil + RL)
    x = golden_max(p_load, -3, 4)
    return {"P_load_W": p_load(x), "R_load_ohm": R_coil * 10 ** x, "ceiling_W": (m * A) ** 2 / (8 * cm),
            "coil_damping_ratio": Bl * Bl / R_coil / cm}


# ---- 6. Air damping and vacuum (directive Section 6) ------------------------------------------------------------------
def air_damping(radius: float, length: float, f: float, amp: float, gap: float | None = None, p: float = AIR["p"],
                trapped_volume: float = 1e-6) -> dict:
    """Air losses for a disc magnet moving along a tube.
    - Vented tube (open ends): drag of a flat disc, quadratic, as an equivalent linear damper at this amplitude:
      c = (8 / 3 pi) * 1/2 rho Cd A_face w amp, with Cd ~ 1.2 (density, so this drag scales with pressure).
    - Sealed, close-fitting tube: air must squeeze through the annular gap; Poiseuille flow gives
      c = 6 pi mu L R^3 / g^3 (viscosity does not depend on pressure until the gas is so thin that its mean free
      path nears the gap). The trapped air is also a spring: k = gamma p A^2 / V on each side.
    Rarefied gas: the squeeze damping is scaled by 1 / (1 + 9.638 Kn^1.159) (Veijola's fit), Kn = mean free path / gap."""
    w = 2 * math.pi * f
    face = math.pi * radius ** 2
    rho = AIR["rho"] * p / AIR["p"]
    out = {"vented_c": (8 / (3 * math.pi)) * 0.5 * rho * 1.2 * face * w * amp}
    if gap is not None:
        kn = AIR["mfp"] * AIR["p"] / p / gap
        out["Kn"] = kn
        out["sealed_squeeze_c"] = 6 * math.pi * AIR["mu"] * length * radius ** 3 / gap ** 3 / (1 + 9.638 * kn ** 1.159)
        out["sealed_air_spring_k"] = 2 * AIR["gamma"] * p * face ** 2 / trapped_volume
    return out


# ---- 7. Guide friction from sideways instability (Earnshaw) ----------------------------------------------------------
def earnshaw_friction(k_axial: float, clearance: float, mu: float, m: float, A: float) -> dict:
    """A magnet held along its axis by fixed magnets is unstable sideways: for fixed magnetisation the stiffnesses
    sum to zero (Earnshaw), so the radial stiffness is -k_axial / 2 and the magnet ends up pressed against its guide
    tube with a force of about (k_axial / 2) * clearance. Sliding friction F = mu N then takes energy every cycle.
    At resonance, the energy balance per cycle is pi m A Z (in) = 4 F Z (friction) + pi c w Z^2 (damping), so the
    amplitude and the harvest scale by (1 - 4 F / (pi m A)) and its square; at or below zero the magnet does not move."""
    N = k_axial / 2 * clearance
    F = mu * N
    s = 1 - 4 * F / (math.pi * m * A)
    return {"normal_N": N, "friction_N": F, "drive_N": m * A, "power_factor": max(s, 0.0) ** 2, "moves": s > 0}
