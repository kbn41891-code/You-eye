"""QER-X materials study (creator's question, 12 Dec 2026): would mercury, ferrofluid, nitinol or mixtures of them
change the Stage 2 results?

What a material can change, and nothing else (from the ceiling, limits.py: power <= (M A)^2 / (8 c)):
  1. mass in the same space (density),
  2. mechanical loss c (a lossy liquid lowers the ceiling, a low-friction bearing raises it),
  3. how the energy is collected (a magnetic or conductive liquid can itself be the transducer),
  4. how cheaply the device can be retuned (the adaptive route; limited by the break-even control power).

The fair comparison here is at a FIXED DEVICE SIZE (the outer volume of the 10 g steel reference mass), because
"add mercury" makes the device heavier, not bigger. Two mechanical-loss rules, because the answer depends on them:
  "same-Q":     loss grows with the moving mass (every device has quality factor Q = 50);
  "fixed-loss": the structure's loss stays that of the 10 g reference (a heavier mass on the same spring mount).

A liquid filling a cavity in the mass is modelled the standard way (equivalent mechanical model of sloshing): a
share of the liquid moves rigidly with the mass, the rest is a second mass on a spring (its sloshing frequency)
with damping on the relative motion (viscous loss) and, for a magnetic or conductive liquid, a transducer on that
relative motion. The sloshing frequency, damping and share depend on the cavity's shape, baffles and fill, so the
optimiser chooses them inside wide ranges (design freedom), and the results report what it chose.

Three variants of the liquid's freedom (the first run, "free", showed why they are needed):
  "free":      sloshing loss down to zeta 0.002 and sloshing frequency up to 100 Hz (pure design freedom).
               The optimiser then turns the liquid into a second, low-loss resonator INSIDE the mass and beats the
               rigid ceiling: the "less loss" lever, not a property of the liquid (a solid mass on a low-loss
               spring would do the same).
  "fair-loss": the liquid loses at least as much as the structure (zeta >= 0.01, the reference Q = 50), as
               Stage 2's two-resonator designs did. This is the comparison hypothesis G-H6 was written for.
  "realistic": fair-loss, and the sloshing frequency limited to what a liquid in a ~5-10 mm cavity has: about
               10-25 Hz for its first mode (gravity plus surface tension), so 2-25 Hz here.

The true ceiling with a sloshing liquid counts the liquid's own loss as a second channel:
  (M A)^2 / (8 c0) + (m_slosh A)^2 / (8 c_slosh)
(the same Cauchy-Schwarz argument as limits.py, applied to the mass and to the relative motion). Every evaluated
design is checked against it; the "rigid ceiling" (all mass moving together) is reported for comparison only.

Property values are standard handbook figures (rounded), not measurements made here.
"""
from __future__ import annotations

import math

import numpy as np

from . import limits, optimize, sim
from .studies import PHYS, SCENARIOS, SEED, SETTLE, STEPS, W0, WINDOW

REF_MASS = 0.010                                   # kg, the Stage 2 reference (solid steel)
STEEL = 7850.0
VOLUME = REF_MASS / STEEL                          # m^3: the fixed outer volume of the moving mass (1.27 cm^3)
REF_LOSS = 2 * PHYS["zeta"] * REF_MASS * W0        # N*s/m: the reference structure's mechanical loss
LIQUID_TRAVEL = 2.5 * PHYS["zmax"]                 # m: largest sloshing excursion counted (5 mm in a ~1 cm cavity)

# density kg/m^3, dynamic viscosity Pa*s, electrical conductivity S/m, magnetic behaviour, can it be a transducer,
# hazard. Handbook values (rounded); ferrofluid properties vary by product.
MATERIALS = {
    "steel":      {"rho": 7850, "kind": "solid", "magnetic": "ferromagnetic", "hazard": "none"},
    "tungsten":   {"rho": 19300, "kind": "solid", "magnetic": "no", "hazard": "none (dust: avoid inhaling)"},
    "nitinol":    {"rho": 6450, "kind": "solid", "magnetic": "no (paramagnetic)", "hazard": "nickel allergy",
                   "note": "stiffness changes ~2x between its cold and warm phases: a tuning element"},
    "water":      {"rho": 1000, "kind": "liquid", "mu": 1.0e-3, "sigma": 5e-6, "magnetic": "no",
                   "transducer": False, "hazard": "none"},
    "ferrofluid": {"rho": 1200, "kind": "liquid", "mu": 6e-3, "sigma": 0.0, "magnetic": "superparamagnetic",
                   "transducer": True, "hazard": "low (oil-based, iron oxide nanoparticles)"},
    "galinstan":  {"rho": 6440, "kind": "liquid", "mu": 2.4e-3, "sigma": 3.46e6, "magnetic": "no",
                   "transducer": True, "hazard": "low (gallium alloy; corrodes aluminium)"},
    "mercury":    {"rho": 13530, "kind": "liquid", "mu": 1.53e-3, "sigma": 1.04e6, "magnetic": "no",
                   "transducer": True, "hazard": "HIGH: toxic vapour; restricted under the Minamata Convention"},
}
FLUIDS = ["water", "ferrofluid", "galinstan", "mercury"]
SOLIDS = ["steel", "tungsten"]
LAWS = ("same-Q", "fixed-loss")

PARAM_NAMES = ["cavity_fraction", "sloshing_share", "f_mass_Hz", "log10_ce_over_cm", "f_slosh_Hz",
               "log10_zeta_slosh", "log10_cer_over_cr"]


def _loss(M, law):
    return 2 * PHYS["zeta"] * M * W0 if law == "same-Q" else np.full_like(M, REF_LOSS)


def solid_mass(name: str) -> float:
    return MATERIALS[name]["rho"] * VOLUME


VARIANTS = {"free": (0.002, 100.0), "fair-loss": (PHYS["zeta"], 100.0), "realistic": (PHYS["zeta"], 25.0)}


def bounds(fluid: str, fs, variant: str = "free") -> list:
    lo, hi = (0.8 * PHYS["f0"], 1.2 * PHYS["f0"]) if len(fs) == 1 else (0.9 * min(fs), 1.1 * max(fs))
    trans = MATERIALS[fluid]["transducer"]
    zmin, fmax = VARIANTS[variant]
    return [(0.05, 0.7), (0.02, 1.0), (lo, hi), (-1.5, 2.5), (2.0, fmax), (math.log10(zmin), math.log10(0.5)),
            (-1.0, 2.0) if trans else (-9.0, -9.0)]


def build_filled(fluid: str, X, fs, law) -> sim.Design:
    """Rows = designs, each repeated for every frequency. Resonator 0: steel shell + rigidly moving liquid on the
    main spring, with mechanical loss and the main harvester. Resonator 1: the sloshing liquid, held only by its
    sloshing 'spring' to resonator 0, with loss and (magnetic/conductive liquids) a harvester on the relative
    motion."""
    X = np.atleast_2d(np.asarray(X, float))
    P, nf = X.shape[0], len(fs)
    phi, s, fp, lce, fsl, lz, lcer = X.T
    if not MATERIALS[fluid]["transducer"]:
        lcer = np.full(P, -np.inf)
    rho = MATERIALS[fluid]["rho"]
    m_liq = phi * VOLUME * rho
    m1 = s * m_liq
    m0 = (1 - phi) * VOLUME * STEEL + (1 - s) * m_liq
    M = m0 + m1
    w_p, w_s = 2 * math.pi * fp, 2 * math.pi * fsl
    c0 = _loss(M, law)
    cr = 2 * 10.0 ** lz * m1 * w_s
    rep = lambda a: np.repeat(np.asarray(a, float), nf, axis=0)
    z = np.zeros(P)
    return sim.Design(m=rep(np.stack([m0, m1], 1)), k=rep(np.stack([M * w_p ** 2, z], 1)), k3=rep(np.zeros((P, 2))),
                      cm=rep(np.stack([c0, z], 1)), ce=rep(np.stack([c0 * 10.0 ** lce, z], 1)), kc=rep(m1 * w_s ** 2),
                      kappa=rep(z), beta=rep(z), A=np.full(P * nf, PHYS["A"]),
                      omega=np.tile(2 * math.pi * np.asarray(fs, float), P), cr=rep(cr), cer=rep(cr * 10.0 ** lcer))


def rigid_ceiling(d: sim.Design) -> np.ndarray:
    """The ceiling if every kilogram moved rigidly on the main spring: (M A)^2 / (8 c0)."""
    return limits.ceiling(d.m.sum(1, keepdims=True), d.cm[:, :1], d.A)


def full_ceiling(d: sim.Design) -> np.ndarray:
    """The ceiling with the liquid's own loss counted: (M A)^2/(8 c0) + (m1 A)^2/(8 c_slosh). Infinite if the
    liquid had no loss at all (never the case here: zeta >= 0.002)."""
    M = d.m.sum(1, keepdims=True)
    with np.errstate(divide="ignore"):
        return limits.ceiling(M, d.cm[:, :1], d.A) + limits.ceiling(d.m[:, 1:], d.cr[:, None], d.A)


def evaluate_filled(fluid, X, fs, law, steps=STEPS):
    d = build_filled(fluid, X, fs, law)
    r = sim.steady_resolved(d, SEED, SETTLE, WINDOW, steps, xcap=50 * PHYS["zmax"])
    nf = len(fs)
    P = d.b // nf
    harv = r["harvested"].reshape(P, nf)
    # travel: the mass within the 2 mm limit; the liquid within 5 mm (it sloshes inside a ~1 cm cavity)
    ok = (~r["diverged"] & np.isfinite(r["harvested"]) & (r["xmax"][:, 0] <= PHYS["zmax"])
          & (r["xmax"][:, 1] <= LIQUID_TRAVEL) & (r["residual"] < 1e-4)).reshape(P, nf).all(1)
    ceil = rigid_ceiling(d).reshape(P, nf)
    full = full_ceiling(d).reshape(P, nf)
    score = np.where(ok, harv.mean(1), -1.0)
    # checked: every run whose energy books close (travel limits do not matter for conservation)
    counted = (~r["diverged"] & (r["residual"] < 1e-4)).reshape(P, nf) & np.isfinite(harv)
    return score, {"harvested": harv, "rigid_ceiling": ceil, "full_ceiling": full, "ok": ok,
                   "above_rigid_ceiling": int(((harv > ceil * (1 + 1e-6)) & ok[:, None]).sum()),
                   "above_full_ceiling": int((counted & (harv > full * (1 + 1e-6))).sum()),
                   "evaluated": int(counted.sum()),
                   "input": r["input"].reshape(P, nf), "loss": r["mech_loss"].reshape(P, nf),
                   "mass_kg": d.m.sum(1).reshape(P, nf)[:, 0]}


def solid_best(name: str, fs, law) -> dict:
    """A solid mass of this material filling the whole volume, optimised (frequency and harvesting) by the same
    single-resonator search as Stage 2's single_opt. Linear, so the search is cheap and exact enough."""
    M = solid_mass(name)
    c0 = float(_loss(np.array([M]), law)[0])

    def f(X):
        X = np.atleast_2d(X)
        P, nf = X.shape[0], len(fs)
        rep = lambda a: np.repeat(np.asarray(a, float)[:, None], nf, axis=0)
        w = 2 * math.pi * X[:, 0]
        d = sim.Design(m=rep(np.full(P, M)), k=rep(M * w ** 2), k3=rep(np.zeros(P)), cm=rep(np.full(P, c0)),
                       ce=rep(c0 * 10.0 ** X[:, 1]), kc=np.zeros(P * nf), kappa=np.zeros(P * nf),
                       beta=np.zeros(P * nf), A=np.full(P * nf, PHYS["A"]),
                       omega=np.tile(2 * math.pi * np.asarray(fs, float), P))
        r = sim.steady_resolved(d, SEED, SETTLE, WINDOW, STEPS)
        ok = (r["xmax"].max(1) <= PHYS["zmax"]).reshape(P, nf).all(1)
        return np.where(ok, r["harvested"].reshape(P, nf).mean(1), -1.0)

    lo, hi = (0.8 * PHYS["f0"], 1.2 * PHYS["f0"]) if len(fs) == 1 else (0.9 * min(fs), 1.1 * max(fs))
    x, s, _ = optimize.differential_evolution(f, [(lo, hi), (-1.5, 2.5)], pop=16, gens=25, seed=11)
    return {"material": name, "mass_g": M * 1e3, "score_w": float(s), "params": x.tolist(),
            "ceiling_w": float((M * PHYS["A"]) ** 2 / (8 * c0))}


def study(job) -> dict:
    """job = (fluid, scenario, law, budget[, variant]): DE and random search on equal budgets, best design
    re-checked; every evaluated design is checked against the full ceiling."""
    import time
    fluid, scen, law, budget, *rest = job
    variant = rest[0] if rest else "free"
    fs, _ = SCENARIOS[scen]
    t0 = time.time()
    b = bounds(fluid, fs, variant)
    tally = {"evaluated": 0, "above_full_ceiling": 0}

    def fobj(X):
        score, det = evaluate_filled(fluid, X, fs, law)
        tally["evaluated"] += det["evaluated"]
        tally["above_full_ceiling"] += det["above_full_ceiling"]
        return score
    pop = 16
    x_de, s_de, hist = optimize.differential_evolution(fobj, b, pop=pop, gens=budget, seed=11)
    x_rs, s_rs = optimize.random_search(fobj, b, batch=pop, batches=budget + 1, seed=12)
    best, score = (x_de, s_de) if s_de >= s_rs else (x_rs, s_rs)
    _, det = evaluate_filled(fluid, best[None, :], fs, law)
    return {"fluid": fluid, "scenario": scen, "law": law, "variant": variant, "score_w": float(score),
            "de_w": float(s_de), "random_search_w": float(s_rs), "params": best.tolist(), "param_names": PARAM_NAMES,
            "bounds": [list(map(float, x)) for x in b],
            "at_bound": [PARAM_NAMES[i] for i, (v, (lo, hi)) in enumerate(zip(best, b))
                         if hi > lo and min(v - lo, hi - v) < 0.01 * (hi - lo)],
            "mass_g": float(det["mass_kg"][0] * 1e3), "rigid_ceiling_w": float(det["rigid_ceiling"][0].mean()),
            "full_ceiling_w": float(det["full_ceiling"][0].mean()), "ceiling_check": tally,
            "above_rigid_ceiling_in_best": det["above_rigid_ceiling"], "per_frequency_w": det["harvested"][0].tolist(),
            "harvested_share_of_input": float(det["harvested"][0].sum() / det["input"][0].sum()),
            "de_history_w": hist, "seconds": round(time.time() - t0, 1)}


def heating_power_w(d_wire_m: float, length_m: float, delta_t: float, h: float) -> float:
    """Power to hold a thin nitinol wire delta_t above the air around it (convection only; conduction into its
    clamps adds more): h * surface * delta_t. h for thin wires in still air is roughly 10-100 W/(m^2 K)."""
    return h * math.pi * d_wire_m * length_m * delta_t


def run_all(out_dir, budget: int = 25, processes: int = 4, variant: str = "free") -> dict:
    import json
    import time
    from multiprocessing import Pool
    t0 = time.time()
    scen = ["fixed-mass", "drift25-mass"]
    jobs = [(fl, s, law, budget, variant) for s in scen for law in LAWS for fl in FLUIDS]
    with Pool(processes) as pool:
        filled = pool.map(study, jobs, chunksize=1)
    solids = [dict(solid_best(n, SCENARIOS[s][0], law), scenario=s, law=law) for s in scen for law in LAWS
              for n in SOLIDS]
    data = {"variant": variant, "liquid_limits": dict(zip(("zeta_min", "f_slosh_max_hz"), VARIANTS[variant])),
            "volume_cm3": VOLUME * 1e6, "materials": MATERIALS, "laws": LAWS, "solids": solids, "filled": filled,
            "nitinol_heating_w": {f"h={h}": heating_power_w(0.25e-3, 0.05, 30.0, h) for h in (10, 25, 50, 100)},
            "wall_seconds": round(time.time() - t0, 1)}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"materials-{variant}.json").write_text(json.dumps(data, indent=1))
    return data


# ---- nested (series) resonator check (finding 7) ---------------------------------------------------------------
def build_nested(X, law: str) -> sim.Design:
    """A solid 10 g steel device built as a mass on a spring inside a frame on a spring, steady 50 Hz.
    X columns: inner share of the mass, outer frequency, inner frequency, log10 ce0/c0, log10 cer/cr.
    law "viscous": each stage loses like a Q = 50 resonator at its own frequency (the model the liquid study used).
    law "loss-factor": each spring loses a fixed fraction (2 zeta = 0.02) of its stored energy per radian at the
    drive frequency, so a stiffer spring loses more (the usual model of a spring material's internal loss)."""
    X = np.atleast_2d(np.asarray(X, float))
    P = X.shape[0]
    s, fp, fsl, lce, lcer = X.T
    M, w = REF_MASS, W0
    m1 = s * M
    wp, ws = 2 * math.pi * fp, 2 * math.pi * fsl
    k0, kc = M * wp ** 2, m1 * ws ** 2
    if law == "viscous":
        c0, cr = np.full(P, REF_LOSS), 2 * PHYS["zeta"] * m1 * ws
    else:
        c0, cr = 2 * PHYS["zeta"] * k0 / w, 2 * PHYS["zeta"] * kc / w
    z = np.zeros(P)
    return sim.Design(m=np.stack([M - m1, m1], 1), k=np.stack([k0, z], 1), k3=np.zeros((P, 2)),
                      cm=np.stack([c0, z], 1), ce=np.stack([c0 * 10.0 ** lce, z], 1), kc=kc, kappa=z, beta=z,
                      A=np.full(P, PHYS["A"]), omega=np.full(P, w), cr=cr, cer=cr * 10.0 ** lcer)


def evaluate_nested(X, law: str):
    d = build_nested(X, law)
    r = sim.steady_resolved(d, SEED, SETTLE, WINDOW, STEPS, xcap=50 * PHYS["zmax"])
    ok = (~r["diverged"] & np.isfinite(r["harvested"]) & (r["xmax"].max(1) <= PHYS["zmax"]) & (r["residual"] < 1e-4))
    return np.where(ok, r["harvested"], -1.0), full_ceiling(d), r


def nested_check(out_dir=None, gens: int = 30) -> dict:
    """Does a nested steel resonator beat one tuned resonator of the same 10 g at a steady 50 Hz? Under each loss law,
    differential evolution over the five design numbers; every evaluated design checked against the full ceiling."""
    import json
    single = limits.single_tuned(REF_MASS, PHYS["A"], PHYS["zeta"], W0)
    b = [(0.02, 0.98), (35.0, 75.0), (20.0, 150.0), (-1.5, 2.5), (-1.0, 2.0)]
    out = {"single_tuned_w": single, "bounds": b}
    for law in ("viscous", "loss-factor"):
        tally = {"evaluated": 0, "above_full_ceiling": 0}

        def f(X):
            s, full, r = evaluate_nested(X, law)
            counted = ~r["diverged"] & (r["residual"] < 1e-4) & np.isfinite(r["harvested"])
            tally["evaluated"] += int(counted.sum())
            tally["above_full_ceiling"] += int((counted & (r["harvested"] > full * (1 + 1e-6))).sum())
            return s
        x, s, _ = optimize.differential_evolution(f, b, pop=20, gens=gens, seed=3)
        _, full, r = evaluate_nested(x[None, :], law)
        out[law] = {"best_w": float(s), "vs_single": float(s / single), "full_ceiling_w": float(full[0]),
                    "params": dict(zip(["inner_share", "f_outer_hz", "f_inner_hz", "log10_ce0_over_c0",
                                        "log10_cer_over_cr"], map(float, x))),
                    "xmax_mm": (r["xmax"][0] * 1e3).tolist(), "ceiling_check": tally}
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "nested-check.json").write_text(json.dumps(out, indent=1))
    return out
