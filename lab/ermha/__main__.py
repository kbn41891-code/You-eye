"""ERMHA first pass: every simplified study in one run, written to docs/lab/research/ermha/results/first-pass.json.

    python -m lab.ermha            # run everything (about a minute) and print the tables
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

from . import model as M

OUT = Path(__file__).resolve().parents[2] / "docs" / "lab" / "research" / "ermha" / "results" / "first-pass.json"

M_TOTAL = 0.03      # 30 g of moving magnet in every configuration (equivalent input: directive Section 9)
Q = 50.0            # mechanical quality factor in air, vented tube (QER-X reference loss)
ZMAX = 5e-3         # travel each way
DIRECTIVE_FREQS = (0.1, 0.5, 1, 2, 5, 7.83, 10, 14, 20, 30, 50)

SOURCES = {
    "S1 one tone: 50 Hz, 1 m/s^2": {"tones": [(50.0, 1.0)]},
    "S2 three tones: 14 Hz 0.3, 30 Hz 0.5, 50 Hz 1.0 m/s^2": {"tones": [(14.0, 0.3), (30.0, 0.5), (50.0, 1.0)]},
    "S3 flat random 1-60 Hz, 1 m/s^2 rms": {"band": (1.0, 60.0), "rms": 1.0},
}
CONFIGS = {   # name -> (frequencies, note); "best" means the single best frequency for the source
    "A single oscillator, one coil": ("best", "all 30 g in one oscillator tuned to the source's best frequency"),
    "B2 two different frequencies (20, 50 Hz)": ((20, 50), "directive Section 2: arrangements of 2"),
    "C three different frequencies (7.83, 20, 50 Hz)": ((7.83, 20, 50), "directive targets"),
    "C* three tuned to the source's tones (14, 30, 50 Hz)": ((14, 30, 50), "the array's best case when the tones are known"),
    "D five different frequencies (5, 10, 20, 30, 50 Hz)": ((5, 10, 20, 30, 50), "directive targets"),
    "E ten different frequencies (0.5-50 Hz)": ((0.5, 1, 2, 5, 7.83, 10, 14, 20, 30, 50), "directive targets except 0.1 Hz"),
    "G eleven directive targets (0.1-50 Hz)": (DIRECTIVE_FREQS, "every target in directive Section 5"),
    "E20 twenty different frequencies (2.5-50 Hz)": (tuple(np.arange(2.5, 50.1, 2.5)), "directive Section 2: arrangements of 20"),
    "F five identical at the best frequency": ("best5", "same total mass split five ways"),
}


def best_frequency(src: dict) -> float:
    if "tones" in src:   # the tone giving most power per kilogram, travel included
        return max(src["tones"], key=lambda t: M.tone_power(1.0, t[1], t[0], Q, ZMAX))[0]
    return 30.0          # flat spectrum: every tuning inside the band gives the same (E-H3)


def run_config(freqs, src: dict, k_couple: float = 0.0) -> dict:
    n = len(freqs)
    arr = M.Array.make([M_TOTAL / n] * n, freqs, Q, k_couple=k_couple)
    if "tones" in src:
        comps = src["tones"]
        arr = M.best_loads(arr, lambda a: a.tones(comps)["P_elec"], ZMAX, lambda a: a.tones(comps)["amplitude_peak"])
        r = arr.tones(comps)
        r["ceiling"] = arr.ceiling(comps)
        r["travel_ok"] = max(r["amplitude_peak"]) <= ZMAX * 1.01
    else:                # random: matched loads (c_e = c_m) for every configuration, so they compare like for like
        lo, hi = (2 * math.pi * f for f in src["band"])
        S0 = src["rms"] ** 2 / (2 * (hi - lo))
        r = arr.random(lambda w: S0, lo, hi, n=3000)
        r["ceiling"] = math.pi * M_TOTAL * S0          # all the power a white input can give 30 g
        r["travel_ok"] = 3 * max(r["z_rms"]) <= ZMAX
    r["freqs"] = list(freqs)
    return r


def experiments() -> dict:
    out = {}
    for sname, src in SOURCES.items():
        fb = best_frequency(src)
        rows = {}
        for cname, (freqs, note) in CONFIGS.items():
            fr = (fb,) if freqs == "best" else (fb,) * 5 if freqs == "best5" else freqs
            r = run_config(fr, src)
            rows[cname] = {"P_elec_uW": r["P_elec"] * 1e6, "P_in_uW": r["P_in"] * 1e6, "ceiling_uW": r["ceiling"] * 1e6,
                           "balance_residual_W": r["residual"], "travel_ok": r["travel_ok"], "freqs": r["freqs"], "note": note}
        a = rows["A single oscillator, one coil"]["P_elec_uW"]
        for v in rows.values():
            v["vs_A"] = v["P_elec_uW"] / a if a else None
        out[sname] = {"best_frequency_Hz": fb, "configs": rows}
    return out


def unknown_tone(A: float = 1.0, lo: float = 5.0, hi: float = 50.0, step: float = 0.02) -> dict:
    """E-H4: one tone somewhere in lo-hi Hz (uniformly likely), not known when the device is built. Fixed devices keep
    their tuning; each oscillator's load is the matched one, raised where needed so a tone at its own resonance stays
    within the travel. H/J retunes its magnetic spring (threaded gap adjustment) to each site's tone."""
    sites = np.arange(lo, hi + step / 2, step)
    tuned = np.array([M.tone_power(M_TOTAL, A, f, Q, ZMAX) for f in sites])

    def fixed(freqs, r=1.0):
        n = len(freqs)
        m = np.full(n, M_TOTAL / n)
        w = 2 * np.pi * np.asarray(freqs, float)
        cm = m * w / Q
        ce = np.maximum(r * cm, m * A / (w * ZMAX) - cm)          # keep the resonant amplitude within the travel
        arr = M.Array(m, np.asarray(freqs, float), np.full(n, Q), ce, 0.0, np.zeros(n))
        p = np.array([arr.tone(f, A)["P_elec"] for f in sites])
        return {"freqs": [float(x) for x in freqs], "avg_uW": float(p.mean() * 1e6),
                "share_of_sites_over_10pct_of_tuned": float((p >= 0.1 * tuned).mean()),
                "worst_site_uW": float(p.min() * 1e6)}

    scan = {float(f): fixed((f,)) for f in np.arange(lo, hi + 0.01, 1.0)}
    f_best = max(scan, key=lambda f: scan[f]["avg_uW"])
    res = {"A fixed single, best fixed tuning": scan[f_best]}
    for name, fr in [("C three spread (10, 25, 40 Hz)", (10, 25, 40)), ("D five spread (8, 16, 24, 32, 40 Hz)", (8, 16, 24, 32, 40)),
                     ("E ten spread (5-50 Hz every 5 Hz)", tuple(range(5, 51, 5))), ("G eleven directive targets", DIRECTIVE_FREQS),
                     ("E' ten clustered where tones give most (8-17 Hz)", tuple(range(8, 18)))]:
        res[name] = fixed(fr)
    # Over-damping widens each oscillator's band: the area under its power curve is pi m A^2 c_e / (4 (c_m + c_e)),
    # so heavy electrical damping can at most double the average over an unknown frequency (E-H4 refinement).
    for r in (4.0, 8.0):
        res[f"A single at 27 Hz, c_e = {r:g} x c_m"] = fixed((27.0,), r)
        res[f"D five spread, c_e = {r:g} x c_m"] = fixed((8, 16, 24, 32, 40), r)
    res["H/J single, spring retuned at each site"] = {"freqs": "each site", "avg_uW": float(tuned.mean() * 1e6),
                                                      "share_of_sites_over_10pct_of_tuned": 1.0,
                                                      "worst_site_uW": float(tuned.min() * 1e6)}
    base = res["A fixed single, best fixed tuning"]["avg_uW"]
    for v in res.values():
        v["vs_A"] = v["avg_uW"] / base
    res["single_fixed_scan_avg_uW"] = {f"{f:g} Hz": v["avg_uW"] for f, v in scan.items()}
    return res


def coupling_study() -> dict:
    """Directive Section 8: neighbouring moving magnets in one tube act as coupling springs. Sweep the coupling."""
    out = {}
    for name, freqs in [("D five different (5-50 Hz), S1", (5, 10, 20, 30, 50)), ("F five identical at 50 Hz, S1", (50,) * 5)]:
        out[name] = {}
        for kc in (0.0, 1.5, 15.0, 150.0):
            r = run_config(freqs, SOURCES["S1 one tone: 50 Hz, 1 m/s^2"], k_couple=kc)
            out[name][f"k_couple {kc:g} N/m"] = {"P_elec_uW": r["P_elec"] * 1e6, "ceiling_uW": r["ceiling"] * 1e6,
                                                  "balance_residual_W": r["residual"]}
    s = M.Spring()
    out["neighbour coupling of 2.95 g magnets (point dipole), N/m"] = {
        f"pitch {p * 1e3:g} mm": 4 * M.point_dipole_force(s.moment, s.moment, p) / p for p in (0.03, 0.05, 0.08)}
    return out


def coil_study() -> dict:
    s = M.Spring()
    out = {"gauge_independence": [M.wire_check(s.moment, 6.5e-3, 12e-3, 8e-3, 6e-3, d) for d in (0.1e-3, 0.2e-3, 0.4e-3)]}
    best = max(((off, L, M.coil_coupling(s.moment, 6.5e-3, 12e-3, L, off)["ce_max"])
                for off in np.arange(2e-3, 14e-3, 1e-3) for L in (4e-3, 6e-3, 8e-3, 10e-3, 14e-3)), key=lambda t: t[2])
    one = M.wire_check(s.moment, 6.5e-3, 12e-3, best[1], best[0], 0.1e-3)
    out["best_single_coil"] = {"offset_mm": best[0] * 1e3, "length_mm": best[1] * 1e3, "ce_max": best[2], "wire_0.1mm": one}
    out["two_opposed_coils_ce_max"] = 2 * best[2]
    rows = []
    for f in (5, 10, 20, 50, 100):
        cm = s.mass * 2 * math.pi * f / Q
        p1 = M.load_power(s.mass, f, 1.0, Q, one["Bl_V_per_mps"], one["R_ohm"], ZMAX)
        p2 = M.load_power(s.mass, f, 1.0, Q, 2 * one["Bl_V_per_mps"], 2 * one["R_ohm"], ZMAX)
        rows.append({"f_Hz": f, "c_m": cm, "coil_ce_over_cm": best[2] / cm, "one_coil_uW": p1["P_load_W"] * 1e6,
                     "two_coils_uW": p2["P_load_W"] * 1e6, "ceiling_uW": p1["ceiling_W"] * 1e6})
    out["load_power_2.95g_magnet_A1"] = rows
    out["over_damping"] = {f"c_e = {r:g} x c_m": 4 * r / (1 + r) ** 2 for r in (0.25, 0.5, 1, 2, 4, 8)}
    return out


def vacuum_study() -> dict:
    s = M.Spring()
    f, A = 50.0, 1.0
    cm = s.mass * 2 * math.pi * f / Q
    amp = Q * A / (2 * (2 * math.pi * f) ** 2)
    out = {"operating_point": {"f_Hz": f, "A": A, "amplitude_mm": amp * 1e3, "c_m_total_Q50": cm}}
    for p_name, p in (("atmosphere 1013 mbar", 101325.0), ("partial 100 mbar", 1e4), ("partial 10 mbar", 1e3),
                      ("rough 1 mbar", 100.0), ("high 1e-3 mbar", 0.1)):
        d = M.air_damping(s.radius, s.length, f, amp, gap=0.1e-3, p=p)
        out[p_name] = {"vented_c": d["vented_c"], "vented_share_of_c_m": d["vented_c"] / cm,
                       "sealed_gap_0.1mm_c": d["sealed_squeeze_c"], "sealed_vs_c_m": d["sealed_squeeze_c"] / cm,
                       "sealed_air_spring_k": d["sealed_air_spring_k"], "Kn": d["Kn"]}
    share = out["atmosphere 1013 mbar"]["vented_share_of_c_m"]
    out["vacuum_gain_vented"] = {"power_ratio_vacuum_vs_air": 1 / (1 - share), "note": "if the rest of the loss stays"}
    return out


def end_assembly_study() -> dict:
    """Experiment H: the directive's two-magnet end assembly (like poles facing, screw-set separation) against simply
    moving the end magnet (the inner gap)."""
    s = M.Spring()
    out = {"pair_separation_scan": [M.end_assembly(s, g, sep) for g in (0.015, 0.02, 0.03)
                                    for sep in (0.006, 0.008, 0.01, 0.015, 0.02, 0.03, 0.06, 0.2)]}
    out["inner_gap_scan"] = [M.end_assembly(s, g, 0.2) for g in (0.012, 0.015, 0.02, 0.025, 0.03, 0.04, 0.06, 0.08)]
    out["opposing_field_T"] = {f"face gap {z * 1e3:g} mm": M.disc_axial_field(z, s.radius, s.length) for z in (0, 1e-3, 3e-3)}
    return out


def earnshaw_study() -> dict:
    s = M.Spring()
    rows = []
    for g in (0.02, 0.03, 0.04):
        k = s.stiffness(g)
        for c in (5e-5, 2e-4):
            for mu in (0.05, 0.2):
                e = M.earnshaw_friction(k, c, mu, s.mass, 1.0)
                rows.append({"gap_mm": g * 1e3, "f_Hz": s.frequency(g), "clearance_mm": c * 1e3, "mu": mu, **e})
    return {"rows": rows}


def main(argv=None) -> int:
    s = M.Spring()
    res = {
        "settings": {"total_moving_mass_kg": M_TOTAL, "Q": Q, "travel_m": ZMAX, "reference_magnet": {
            "diameter_mm": 10, "length_mm": 5, "grade": "N52 (Br 1.43 T)", "mass_g": s.mass * 1e3, "moment_Am2": s.moment}},
        "sources": M.sources(),
        "frequency_targets_A0.1_10g": M.frequency_targets(),
        "frequency_targets_A1_10g": M.frequency_targets(A=1.0),
        "magnetic_spring": s.tuning_curve([0.012, 0.015, 0.02, 0.025, 0.03, 0.04, 0.05, 0.06, 0.08]),
        "gravity_sag_mm": {f"{f:g} Hz": 9.81 / (2 * math.pi * f) ** 2 * 1e3 for f in (1, 3, 10, 30, 50)},
        "experiments": experiments(),
        "unknown_tone_5_50Hz": unknown_tone(),
        "interference": coupling_study(),
        "coils": coil_study(),
        "vacuum": vacuum_study(),
        "earnshaw_friction": earnshaw_study(),
        "end_assembly": end_assembly_study(),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, default=float))
    for sname, d in res["experiments"].items():
        print(f"\n{sname} (best frequency {d['best_frequency_Hz']} Hz)")
        for c, v in d["configs"].items():
            print(f"  {c:55s} {v['P_elec_uW']:9.2f} uW  x{v['vs_A']:.3f}  ceiling {v['ceiling_uW']:8.1f}  "
                  f"travel {'ok' if v['travel_ok'] else 'OVER'}  residual {v['balance_residual_W']:.1e}")
    print("\nUnknown tone 5-50 Hz:")
    for c, v in res["unknown_tone_5_50Hz"].items():
        if "avg_uW" in v:
            print(f"  {c:50s} {v['avg_uW']:9.2f} uW  x{v['vs_A']:.2f}  sites>10%: {v['share_of_sites_over_10pct_of_tuned']:.2f}"
                  f"  worst {v['worst_site_uW']:.3g} uW")
    print("\nwritten:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
