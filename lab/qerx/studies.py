"""QER-X Stage 2 comparison: configurations x scenarios, fair by construction (directive Section 10).

Fairness rules, the same for every configuration:
  - total moving mass M, split between resonators as the optimiser chooses;
  - the same base vibration (acceleration amplitude A) at the same frequencies;
  - the same mechanical loss rule (two rules are run, because the answer depends on it):
      "mass": cm_i = 2 zeta m_i w0   (loss proportional to mass, e.g. air and clamping losses scale with size)
      "q":    cm_i = 2 zeta m_i w_i  (every resonator has the same quality factor 1 / (2 zeta))
  - the same travel limit: a design whose any mass moves more than zmax is rejected;
  - every design gets its harvesting damping optimised (no deliberately weak baseline);
  - two optimisers with the same budget; their best designs then face the adversarial checks in verify().

Scenarios: one steady frequency, or a frequency drifting slowly over a band (each frequency held long enough to
settle; the score is the mean over the band). The adaptive configuration is the ideal limit of a single resonator
that retunes itself to every frequency at no energy cost; its advantage over the best passive design is the
largest control power an adaptive system may use and still come out ahead (directive Section 5).
"""
from __future__ import annotations

import json
import math
import time
from pathlib import Path

import numpy as np

from . import limits, optimize, sim, verify

PHYS = {"M": 0.01, "f0": 50.0, "A": 1.0, "zeta": 0.01, "zmax": 2e-3}   # 10 g, 50 Hz, 0.1 g, Q = 50, 2 mm travel
W0 = 2 * math.pi * PHYS["f0"]
ZREF = PHYS["A"] / (4 * PHYS["zeta"] * W0 * W0)          # amplitude of the tuned single resonator (0.25 mm)
KREF = PHYS["M"] * W0 * W0 / 2
SEED = 0.02 * ZREF
SETTLE, WINDOW, STEPS = 120, 40, 48

SCENARIOS = {
    "fixed-mass": ([50.0], "mass"),
    "fixed-q": ([50.0], "q"),
    "drift10-mass": (list(np.linspace(45, 55, 9)), "mass"),
    "drift10-q": (list(np.linspace(45, 55, 9)), "q"),
    "drift25-mass": (list(np.linspace(37.5, 62.5, 11)), "mass"),
}


def _band(fs):
    return (0.8 * PHYS["f0"], 1.2 * PHYS["f0"]) if len(fs) == 1 else (0.9 * min(fs), 1.1 * max(fs))


def _cm(m, w, law):
    return 2 * PHYS["zeta"] * m * (W0 if law == "mass" else w)


def _design(m, w, k3, lce, kc, kappa, beta, fs, law) -> sim.Design:
    """Rows = designs (P); each repeated for every frequency in fs -> B = P * len(fs)."""
    nf = len(fs)
    cm = _cm(m, w, law)
    rep = lambda a: np.repeat(a, nf, axis=0)
    p = m.shape[0]
    return sim.Design(m=rep(m), k=rep(m * w * w), k3=rep(k3), cm=rep(cm), ce=rep(cm * 10.0 ** lce), kc=rep(kc),
                      kappa=rep(kappa), beta=rep(beta), A=np.full(p * nf, PHYS["A"]),
                      omega=np.tile(2 * math.pi * np.asarray(fs, float), p))


def build(config: str, X: np.ndarray, fs, law) -> sim.Design:
    M = PHYS["M"]
    X = np.atleast_2d(X)
    P = X.shape[0]
    z = np.zeros(P)
    if config == "single_conventional":
        m, w, lce = np.full((P, 1), M), np.full((P, 1), W0), np.zeros((P, 1))
        return _design(m, w, np.zeros((P, 1)), lce, z, z, z, fs, law)
    if config == "single_opt":
        m, w = np.full((P, 1), M), 2 * math.pi * X[:, :1]
        return _design(m, w, np.zeros((P, 1)), X[:, 1:2], z, z, z, fs, law)
    s = X[:, 0]
    m = np.stack([s * M, (1 - s) * M], 1)
    w = 2 * math.pi * X[:, 1:3]
    lce = X[:, 3:5]
    if config == "two_independent":
        return _design(m, w, np.zeros((P, 2)), lce, z, z, z, fs, law)
    if config == "two_linear":
        return _design(m, w, np.zeros((P, 2)), lce, KREF * 10 ** X[:, 5], z, z, fs, law)
    if config == "two_nonlinear":
        return _design(m, w, np.zeros((P, 2)), lce, KREF * 10 ** X[:, 5], KREF / ZREF ** 2 * 10 ** X[:, 6], z,
                       fs, law)
    if config == "ir_2to1":
        beta = KREF / ZREF * 10 ** X[:, 5]
        k_high = m[:, 1] * w[:, 1] ** 2
        # bounded potential: U = beta x0^2 x1 + k1 x1^2/2 + k3 x0^4/4 has a minimum only if k3 > 2 beta^2 / k1,
        # so the hardening is built in (no escape to infinity that a solver could mistake for energy)
        k3 = np.stack([2 * beta ** 2 / k_high * (1 + 10 ** X[:, 6]), z], 1)
        return _design(m, w, k3, lce, z, z, beta, fs, law)
    raise ValueError(config)


def bounds(config: str, fs, wide: bool = False) -> list:
    """Search ranges. wide=True is the extended search (Division H finding 3): every range the standard search
    ended on is widened, so a configuration is never judged on a box that cut it short."""
    lo, hi = _band(fs)
    f = (lo, hi)
    ce = (-1.5, 2.5) if wide else (-1.0, 1.5)
    share = (0.02, 0.98) if wide else (0.1, 0.9)
    if config == "single_opt":
        return [f, ce]
    if config == "ir_2to1":
        return [share, (lo / 3, hi / 1.5) if wide else (lo / 2, hi / 2), f, ce, ce,
                (-3.5, 2.0) if wide else (-3.0, 1.5), (-2.0, 2.0) if wide else (-2.0, 1.0)]
    base = [share, f, f, ce, ce]
    kc = (-4.0, 0.5) if wide else (-3.0, 0.0)
    return base + {"two_independent": [], "two_linear": [kc],
                   "two_nonlinear": [kc, (-3.0, 3.0) if wide else (-3.0, 2.0)]}[config]


def evaluate(config, X, fs, law, steps=STEPS, settle=SETTLE, window=WINDOW):
    """Mean harvested power over the band for each design (P,), -1 where a constraint is violated, plus details."""
    d = build(config, X, fs, law)
    r = sim.steady_resolved(d, SEED, settle, window, steps, xcap=50 * PHYS["zmax"])
    nf = len(fs)
    P = d.b // nf
    harv = r["harvested"].reshape(P, nf)
    ok = (~r["diverged"] & np.isfinite(r["harvested"]) & (r["xmax"].max(1) <= PHYS["zmax"])
          & (r["residual"] < 1e-4)).reshape(P, nf).all(1)
    ceil = limits.ceiling(d.m, d.cm, d.A).reshape(P, nf)
    above = (harv > ceil * (1 + 1e-6)) & ok[:, None]
    score = np.where(ok, harv.mean(1), -1.0)
    return score, {"harvested": harv, "ceiling": ceil, "ok": ok, "above_ceiling": int(above.sum()),
                   "converged": r["converged"].reshape(P, nf), "xmax": r["xmax"].max(1).reshape(P, nf),
                   "input": r["input"].reshape(P, nf)}


def adaptive_ideal(fs, law) -> float:
    """Single resonator retuned to every frequency, harvesting damping matched: the ceiling at each frequency."""
    M, A, z = PHYS["M"], PHYS["A"], PHYS["zeta"]
    return float(np.mean([M * A * A / (16 * z * (W0 if law == "mass" else 2 * math.pi * f)) for f in fs]))


def sweep(config, x, fs, law, direction=1, steps=STEPS):
    """Slow drift with memory: frequencies visited in order, each starting from the previous state (follows one
    branch of a nonlinear response, as a real device would)."""
    order = list(fs)[::direction]
    d = build(config, x, [order[0]], law)
    s = sim.start(d, SEED)
    out = []
    for i, f in enumerate(order):
        d.omega = np.array([2 * math.pi * f])
        r = sim.steady(d, SEED, SETTLE if i == 0 else 60, WINDOW, steps, xcap=50 * PHYS["zmax"], s=s)
        out.append(float(r["harvested"][0]) if not r["diverged"][0] else float("nan"))
    return float(np.mean(out)), out


def adversarial(config, x, fs, law, score) -> dict:
    """Directive Section 12 on the best design: halve the step, lengthen the run, an independent solver, and (for
    drifting frequency) both sweep directions."""
    out = {}
    fine, _ = evaluate(config, x[None, :], fs, law, steps=2 * STEPS, settle=2 * SETTLE, window=2 * WINDOW)
    out["step_halved_longer_run"] = float(fine[0])
    out["step_change"] = abs(float(fine[0]) - score) / abs(score) if score > 0 else None
    mid = fs[len(fs) // 2]
    d = build(config, x[None, :], [mid], law)
    T = 2 * math.pi / d.omega[0]
    t0 = time.time()
    v = verify.simulate(verify.from_design(d, 0), SETTLE * T, WINDOW * T, seed=SEED, rtol=1e-8)
    ref, _ = evaluate(config, x[None, :], [mid], law)
    out["independent_solver"] = {"frequency_hz": mid, "dp45": v["harvested"], "rk4": float(ref[0]),
                                 "difference": abs(v["harvested"] - float(ref[0])) / max(abs(float(ref[0])), 1e-300),
                                 "dp45_residual": v["residual"], "seconds": round(time.time() - t0, 1)}
    if len(fs) > 1:
        up, up_list = sweep(config, x[None, :], fs, law, 1)
        down, down_list = sweep(config, x[None, :], fs, law, -1)
        out["sweep_up"], out["sweep_down"] = up, down
        out["sweep_up_per_frequency"], out["sweep_down_per_frequency"] = up_list, down_list[::-1]
    return out


OPTIMISED = ["single_opt", "two_independent", "two_linear", "two_nonlinear", "ir_2to1"]


def study(job) -> dict:
    config, scen, budget, *rest = job
    wide = bool(rest and rest[0])
    fs, law = SCENARIOS[scen]
    t0 = time.time()
    pop = 24 if len(fs) == 1 else 16
    f = lambda X: evaluate(config, X, fs, law)[0]
    b = bounds(config, fs, wide)
    x_de, s_de, hist = optimize.differential_evolution(f, b, pop=pop, gens=budget, seed=11)
    x_rs, s_rs = optimize.random_search(f, b, batch=pop, batches=budget + 1, seed=12)
    best, score = (x_de, s_de) if s_de >= s_rs else (x_rs, s_rs)
    _, det = evaluate(config, best[None, :], fs, law)
    res = {"config": config, "scenario": scen, "law": law, "frequencies_hz": list(map(float, fs)),
           "score_w": score, "de_w": s_de, "random_search_w": s_rs, "de_history_w": hist, "params": best.tolist(),
           "param_names": PARAM_NAMES[config], "per_frequency_w": det["harvested"][0].tolist(),
           "ceiling_w": float(det["ceiling"][0].mean()), "converged_all": bool(det["converged"][0].all()),
           "xmax_mm": float(det["xmax"][0].max() * 1e3), "efficiency": float(det["harvested"][0].sum()
                                                                            / det["input"][0].sum()),
           "evaluations": 2 * pop * (budget + 1), "bounds": [list(map(float, x)) for x in b], "wide": wide,
           "at_bound": [PARAM_NAMES[config][i] for i, (v, (l, h)) in enumerate(zip(best, b))
                        if min(v - l, h - v) <= 1e-3 * (h - l)]}
    if score > 0:
        res["adversarial"] = adversarial(config, best, fs, law, score)
    res["seconds"] = round(time.time() - t0, 1)
    return res


PARAM_NAMES = {
    "single_opt": ["f_Hz", "log10_ce_over_cm"],
    "two_independent": ["mass_share_0", "f0_Hz", "f1_Hz", "log10_ce0_over_cm0", "log10_ce1_over_cm1"],
    "two_linear": ["mass_share_0", "f0_Hz", "f1_Hz", "log10_ce0_over_cm0", "log10_ce1_over_cm1",
                   "log10_kc_over_kref"],
    "two_nonlinear": ["mass_share_0", "f0_Hz", "f1_Hz", "log10_ce0_over_cm0", "log10_ce1_over_cm1",
                      "log10_kc_over_kref", "log10_kappa_scaled"],
    "ir_2to1": ["mass_share_low", "f_low_Hz", "f_high_Hz", "log10_ce_low_over_cm", "log10_ce_high_over_cm",
                "log10_beta_scaled", "log10_hardening_margin"],
}


def baselines(scen) -> dict:
    fs, law = SCENARIOS[scen]
    conv, det = evaluate("single_conventional", np.zeros((1, 0)), fs, law)
    return {"scenario": scen, "single_conventional_w": float(conv[0]),
            "single_conventional_per_frequency_w": det["harvested"][0].tolist(),
            "adaptive_ideal_w": adaptive_ideal(fs, law),
            "ceiling_if_all_mass_in_one_resonator_w": float(det["ceiling"][0].mean())}


def run_all(out_dir: Path, budget: int = 16, processes: int = 4, configs=None, scenarios=None, wide=False,
            name="stage2-comparison.json") -> dict:
    from multiprocessing import Pool
    configs = configs or OPTIMISED
    scenarios = scenarios or list(SCENARIOS)
    jobs = [(c, s, budget, wide) for s in scenarios for c in configs]
    t0 = time.time()
    with Pool(processes) as pool:
        results = pool.map(study, jobs, chunksize=1)
    data = {"physics": PHYS, "fairness": __doc__.split("Fairness rules")[1].split("Scenarios:")[0].strip(),
            "baselines": [baselines(s) for s in scenarios], "results": results,
            "wall_seconds": round(time.time() - t0, 1)}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / name).write_text(json.dumps(data, indent=1))
    return data


def energy_flow(config, x, fs, law) -> list[dict]:
    """Directive Section 7 for one design: per frequency, where the energy goes (W): gross work from the source,
    returned to the source, net input, mechanical loss (heat), harvested, and the shares of the net input."""
    d = build(config, np.atleast_2d(x), fs, law)
    r = sim.steady_resolved(d, SEED, SETTLE, WINDOW, STEPS, xcap=50 * PHYS["zmax"])
    out = []
    for i, f in enumerate(fs):
        net, ret = float(r["input"][i]), float(r["returned"][i])
        out.append({"frequency_hz": float(f), "gross_from_source_w": net + ret, "returned_to_source_w": ret,
                    "net_input_w": net, "mechanical_loss_w": float(r["mech_loss"][i]),
                    "harvested_w": float(r["harvested"][i]),
                    "harvested_share_of_net": float(r["harvested"][i]) / net if net > 0 else None,
                    "ledger_residual": float(r["residual"][i])})
    return out


def sensitivity(config, x, scen, samples: int = 16, tol: float = 0.01, seed: int = 5) -> dict:
    """Directive Section 10 for one optimised design: band-mean harvested power when the world differs from the
    design assumptions. The design itself (masses, springs, harvesting damping, couplings) is held fixed:
      - base acceleration x0.5 and x2 (power reported divided by the amplitude squared, so a linear design reads
        1.00 and any change is nonlinear behaviour);
      - mechanical loss x0.8 and x1.25 (harvesting damping unchanged);
      - manufacturing tolerance: every spring off by a random tol (normal, independently per resonator), as a
        natural frequency error of about tol / 2, over `samples` builds: mean and worst build.
    Travel-limit violations are reported, not hidden."""
    fs, law = SCENARIOS[scen]
    nf = len(fs)
    X = np.atleast_2d(np.zeros((1, 0)) if config == "single_conventional" else x)
    rng = np.random.default_rng(seed)
    variants = [("nominal", 1.0, 1.0, None), ("accel_x0.5", 0.5, 1.0, None), ("accel_x2", 2.0, 1.0, None),
                ("loss_x0.8", 1.0, 0.8, None), ("loss_x1.25", 1.0, 1.25, None)]
    d0 = build(config, X, fs, law)
    n = d0.n
    variants += [(f"build_{i}", 1.0, 1.0, 1.0 + tol * rng.standard_normal(n)) for i in range(samples)]
    d = build(config, np.repeat(X, len(variants), 0), fs, law)
    for v, (_, a, loss, kf) in enumerate(variants):
        rows = slice(v * nf, (v + 1) * nf)
        d.A[rows] *= a
        d.cm[rows] *= loss
        if kf is not None:
            d.k[rows] *= kf
    r = sim.steady_resolved(d, SEED, SETTLE, WINDOW, STEPS, xcap=50 * PHYS["zmax"])
    out = {}
    for v, (name, a, _, _) in enumerate(variants):
        rows = slice(v * nf, (v + 1) * nf)
        ok = bool((~r["diverged"][rows]).all() and (r["residual"][rows] < 1e-4).all())
        out[name] = {"band_mean_w": float(r["harvested"][rows].mean()) / (a * a) if ok else None,
                     "within_travel": bool((r["xmax"][rows].max(1) <= PHYS["zmax"]).all()), "ok": ok}
    nom = out["nominal"]["band_mean_w"]
    builds = [out[k]["band_mean_w"] for k in out if k.startswith("build_") and out[k]["band_mean_w"] is not None]
    rel = lambda k: (out[k]["band_mean_w"] / nom if out[k]["band_mean_w"] is not None and nom else None)
    return {"config": config, "scenario": scen, "nominal_w": nom,
            "accel_x0.5_per_a2": rel("accel_x0.5"), "accel_x2_per_a2": rel("accel_x2"),
            "loss_x0.8": rel("loss_x0.8"), "loss_x1.25": rel("loss_x1.25"),
            "builds_mean": float(np.mean(builds)) / nom if builds else None,
            "builds_worst": float(np.min(builds)) / nom if builds else None,
            "builds_counted": len(builds), "spring_tolerance": tol, "variants": out}
