"""Layer 0: the 17 Standard Model particles and their antiparticles, built from saved source data.

Inputs (saved unchanged by the fetchers, so the build is reproducible offline):
  data/layer0/raw/pdg.json       Particle Data Group 2026 (summary values + every measurement)
  data/layer0/raw/codata.json    NIST CODATA recommended values
  data/layer0/raw/wikidata.json  Wikidata statements with their references

Independence roots (directive D3):
  - A PDG average carries the roots of the measurements it averages.
  - A measurement's root is its experiment (detector code); several papers from one detector
    count once. Generic technique codes (counters, lattice QCD, astrophysics...) count per paper.
  - Combinations of other experiments (LHC, LEP, TEVA, HERA, COMB) and theory values (THEO)
    are shown but do not count: they would double-count roots already present.
  - A review that quotes CODATA has root CODATA. CODATA's tau mass is taken from PDG, so it
    carries PDG's tau roots.
  - Wikidata statements carry the root of what they cite (CODATA or PDG). Unreferenced
    statements are shown but do not count (their origin is unknown).
"""
from __future__ import annotations

import json
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

ACTOR = "layer0-builder"

# PDG entries that are direct measurements of a core property: (property, unit).
MEASURED_AS = {"t-Quark Electric Charge": ("electric_charge", "e")}


def _signed(value_text: str, p: dict) -> str:
    """PDG lists one measurement for a particle and its antiparticle; a charge takes the particle's own sign."""
    if (p.get("charge") or 0) < 0 and not value_text.startswith("-"):
        return "-" + value_text
    return value_text


SLUG = {
    "u": ("up-quark", "up quark"), "d": ("down-quark", "down quark"), "c": ("charm-quark", "charm quark"),
    "s": ("strange-quark", "strange quark"), "t": ("top-quark", "top quark"), "b": ("bottom-quark", "bottom quark"),
    "ubar": ("up-antiquark", "up antiquark"), "dbar": ("down-antiquark", "down antiquark"),
    "cbar": ("charm-antiquark", "charm antiquark"), "sbar": ("strange-antiquark", "strange antiquark"),
    "tbar": ("top-antiquark", "top antiquark"), "bbar": ("bottom-antiquark", "bottom antiquark"),
    "e-": ("electron", "electron"), "e+": ("positron", "positron"), "mu-": ("muon", "muon"),
    "mu+": ("antimuon", "antimuon"), "tau-": ("tau", "tau"), "tau+": ("antitau", "antitau"),
    "nu_e": ("electron-neutrino", "electron neutrino"), "nu_mu": ("muon-neutrino", "muon neutrino"),
    "nu_tau": ("tau-neutrino", "tau neutrino"), "nubar_e": ("electron-antineutrino", "electron antineutrino"),
    "nubar_mu": ("muon-antineutrino", "muon antineutrino"), "nubar_tau": ("tau-antineutrino", "tau antineutrino"),
    "gamma": ("photon", "photon"), "g": ("gluon", "gluon"), "W+": ("w-plus-boson", "W+ boson"),
    "W-": ("w-minus-boson", "W- boson"), "Z0": ("z-boson", "Z boson"), "H0": ("higgs-boson", "Higgs boson"),
}
COMBINATION_CODES = {"LHC", "LEP", "TEVA", "HERA", "COMB"}
NOT_MEASUREMENT_CODES = {"THEO"}
GENERIC_CODES = {"", "CNTR", "ASTR", "LATT", "HPGE", "RVUE", "DAMA"}
# The experiments behind PDG's combination codes. A combination never counts by itself; when PDG's
# average uses one, the average carries the experiments it combines as its roots.
COMBO_MEMBERS = {"LEP": ["ALEPH", "DELPHI", "L3", "OPAL"], "TEVA": ["CDF", "D0"], "HERA": ["H1", "ZEUS"]}

DETECTOR_NAMES = {"ATLS": "ATLAS", "LHCB": "LHCb", "DLPH": "DELPHI", "ALEP": "ALEPH", "BABR": "BaBar",
                  "BELL": "Belle", "BEL2": "Belle II", "BES3": "BESIII", "BORX": "Borexino"}

# Exact conversions to canonical units (mass, width: MeV; lifetime: s). 1 kg = c^2/e eV with
# c and e exact in the SI since 2019 (CODATA / BIPM SI brochure, 9th edition).
_C, _E = Decimal(299792458), Decimal("1.602176634E-19")
TO_MEV = {"MeV": Decimal(1), "GeV": Decimal(1000), "keV": Decimal("0.001"), "eV": Decimal("1E-6"),
          "TeV": Decimal(1000000), "kg": _C * _C / _E / Decimal(1000000)}
TO_S = {"s": Decimal(1)}
CANON = {"mass": ("MeV", TO_MEV), "width": ("MeV", TO_MEV), "mean_lifetime": ("s", TO_S)}


def eid(pdg_name: str) -> str:
    return f"bt:particle/{SLUG[pdg_name][0]}"


def convert(prop: str, value, unc_minus, unc_plus, unit: str | None):
    """Return (value_text, unc_minus, unc_plus, unit, extra_condition). Units that cannot be
    converted exactly keep their own unit and are compared only with the same unit."""
    canon, table = CANON.get(prop, (None, {}))
    unit = (unit or "").replace("/c^2", "").replace("/c2", "").strip()
    if unit in table:
        f = table[unit]
        v = (Decimal(str(value)) * f).normalize()
        um = float(Decimal(str(unc_minus)) * f) if unc_minus not in (None, 0, 0.0) else None
        up = float(Decimal(str(unc_plus)) * f) if unc_plus not in (None, 0, 0.0) else None
        return format(v, "f") if abs(v.adjusted()) < 12 else str(v), um, up, canon, ""
    um = unc_minus if unc_minus not in (None, 0, 0.0) else None
    up = unc_plus if unc_plus not in (None, 0, 0.0) else None
    extra = f"unit {unit}" if (unit and canon) else ""  # only a canonical quantity in a foreign unit needs it
    return repr(value), um, up, unit, extra


def limit_text(value: float, display: str | None) -> str:
    """A limit in PDG's significant digits, from the numeric value (the display text may omit
    the power of ten, which PDG prints separately)."""
    import re
    mant = re.sub(r"[Ee].*$", "", (display or "").lstrip("<> ").replace(" ", ""))
    digits = len(re.sub(r"^[0.]+", "", mant.replace(".", ""))) or 2
    return f"{value:.{max(digits, 1) - 1}E}".replace("E+", "E")


def exact_text(x: float, denominators=(1, 2, 3)) -> str | None:
    f = Fraction(x).limit_denominator(6)
    if f.denominator in denominators and abs(float(f) - x) < 1e-9:
        return str(f)
    return None


def measurement_root(m: dict) -> tuple[list[str], bool, str]:
    """(roots, counts, note) for one PDG measurement."""
    code, ref, comment = m["technique"] or "", m["reference"], (m["comment"] or "")
    v = m["values"][0]
    used = bool(v.get("used_in_average") or v.get("used_in_fit"))
    if code in COMBINATION_CODES or "combin" in comment.lower():
        return [f"combination:{code or ref['document_id']}"], False, "combination of other experiments (not counted)"
    if code in NOT_MEASUREMENT_CODES:
        return [f"theory:{ref['document_id']}"], False, "theory value (not a measurement; not counted)"
    if code == "RVUE" and "CODATA" in comment:
        return ["CODATA"], used, comment
    if code in GENERIC_CODES:
        return [f"paper:{ref['document_id']}"], used, ""
    return [f"experiment:{DETECTOR_NAMES.get(code, code)}"], used, ""


def build(store, raw: Path) -> dict:
    pdg = json.loads((raw / "pdg.json").read_text())
    codata = json.loads((raw / "codata.json").read_text())
    wd_path = raw / "wikidata.json"
    wd = json.loads(wd_path.read_text()) if wd_path.exists() else None
    parts = pdg["particles"]
    report = {"entities": 0, "observations": 0, "relations": 0, "unknowns": 0, "findings": []}

    store.add_source("pdg-2026", f"Particle Data Group, {pdg['edition'].splitlines()[0]}", "compilation",
                     "PDG", citation=pdg["edition"], url="https://pdg.lbl.gov", license=pdg["license"])
    store.add_source("codata", codata["source"], "review", "CODATA", citation=codata["header"].strip()[:300],
                     url=codata["url"], license="public domain (NIST)")
    if wd:
        store.add_source("wikidata", "Wikidata", "database", "Wikidata", url=wd["url"], license="CC0",
                         notes="each statement carries the root of the reference it cites")

    # ---- entities ------------------------------------------------------------
    by_mcid = {p["mcid"]: n for n, p in parts.items()}
    for n, p in parts.items():
        spin = exact_text(float(Fraction(p["quantum_J"]))) if p["quantum_J"] else None
        anti = p["mcid"] < 0
        if p["is_quark"]:
            cat = "antiquark" if anti else "quark"
        elif p["is_lepton"]:
            cat = "antilepton" if anti else "lepton"
        elif spin == "0":
            cat = "scalar boson"
        else:
            cat = "gauge boson"
        slug, name = SLUG[n]
        store.add_entity(eid(n), "type", cat, name, 0, ACTOR, symbol=n,
                         description=f"Standard Model particle (PDG name {n!r}, PDG id {p['pdgid']}, "
                                     f"Monte Carlo number {p['mcid']}).")
        report["entities"] += 1

    # ---- PDG observations ----------------------------------------------------
    pdg_roots: dict[tuple[str, str], list[str]] = {}
    pdg_limits: set[tuple[str, str]] = set()
    for n, p in parts.items():
        e = eid(n)
        q = exact_text(p["charge"])
        store.observe(e, "electric_charge", q or repr(p["charge"]), "pdg-2026", ACTOR, unit="e",
                      locator=f"{p['pdgid']} charge")
        if p["quantum_J"]:
            store.observe(e, "spin", str(Fraction(p["quantum_J"])), "pdg-2026", ACTOR, unit="hbar",
                          locator=f"{p['pdgid']} J")
        report["observations"] += 2
        # Further quantum numbers PDG states for the particle (team review, 2026-12-20: missing on every card).
        for key, prop in (("quantum_I", "isospin"), ("quantum_P", "intrinsic_parity"),
                          ("quantum_C", "charge_conjugation_parity"), ("quantum_G", "g_parity")):
            raw_q = p.get(key)
            if raw_q in (None, ""):
                continue
            qv = {"+": "1", "-": "-1"}.get(raw_q, raw_q)
            try:
                Fraction(qv)
            except ValueError:
                note = f"PDG gives {n} {prop} as '{raw_q}' (not a single number); kept in the raw snapshot only"
                if note not in report["findings"]:
                    report["findings"].append(note)
                continue
            store.observe(e, prop, qv, "pdg-2026", ACTOR, unit="", locator=f"{p['pdgid']} {key}")
            report["observations"] += 1
        for kind in ("masses", "widths", "lifetimes", "other_properties", "branching_fractions"):
            fixed = {"masses": "mass", "widths": "width", "lifetimes": "mean_lifetime"}.get(kind)
            canon_units = [CANON.get(fixed, (x["units"], {}))[0] if x["units"] in CANON.get(fixed, (None, {}))[1]
                           else x["units"] for x in p.get(kind, [])]
            for x in p.get(kind, []):
                prop = fixed or (("decay: " if kind == "branching_fractions" else "") + x["description"].strip())
                # A direct measurement of a core property, listed by PDG under its own name, counts toward that
                # property (found by the team review of 2026-12-20: the top-quark charge measured by ATLAS).
                alias = MEASURED_AS.get(prop)
                if alias:
                    prop = alias[0]
                # A definition label is needed only where one quantity has several definitions in the
                # same unit (quark mass schemes; the top quark's direct, cross-section and pole masses).
                my_unit = canon_units[p[kind].index(x)]
                cond_base = x["description"] if fixed and (p["is_quark"] or canon_units.count(my_unit) > 1) else ""
                shared = " (entry shared by particle and antiparticle)" if p.get("antiparticle") != n else ""
                # Each experiment's most recent result counts; its earlier results are kept but do not
                # count (they are superseded by the same root). Combinations and theory never count.
                cands = []
                for m in x["measurements"]:
                    v = m["values"][0]
                    if v.get("is_limit") or v.get("value") is None:
                        continue  # individual limits are summarised by PDG's best limit below
                    r, counts, note = measurement_root(m)
                    cands.append((m, v, r, counts, note))
                latest: dict[tuple, int] = {}
                for m, v, r, counts, note in cands:
                    if counts or not r[0].startswith(("combination:", "theory:")):
                        latest[tuple(r)] = max(latest.get(tuple(r), 0), m["reference"]["year"] or 0)
                summary_is_limit = bool(x["summary_values"]) and (
                    x["summary_values"][0]["is_upper_limit"] or x["summary_values"][0]["is_lower_limit"])
                roots = []
                for m, v, r, counts, note in cands:
                    individual = not r[0].startswith(("combination:", "theory:"))
                    is_latest = individual and (m["reference"]["year"] or 0) == latest.get(tuple(r))
                    if individual and not is_latest:
                        note = "superseded by a later result from the same root (kept, not counted)"
                    vt, um, up, unit, xc = convert(prop, v["value"], v["error_negative"], v["error_positive"],
                                                   v.get("unit_text") or x["units"])
                    if alias:
                        vt, unit = _signed(vt, p), alias[1]
                    store.observe(e, prop, vt, "pdg-2026", ACTOR, unit=unit, unc_minus=um, unc_plus=up,
                                  conditions=" · ".join(c for c in (cond_base, xc) if c), roots=r,
                                  counts=bool(individual and is_latest and not summary_is_limit),
                                  compiler_excluded=not v.get("used_in_average"),
                                  locator=f"{x['pdgid']} measurement {m['technique']} {m['reference']['document_id']}"
                                          f" doi:{m['reference']['doi']}"
                                          + ("" if v.get("used_in_average") else " (not in PDG's average)")
                                          + (f" — {note}" if note else "")
                                          # PDG's own reason, for results it leaves out (team review, 2026-12-20)
                                          + (f" — PDG note: {' '.join(m['footnotes'])[:400]}"
                                             if not v.get("used_in_average") and m.get("footnotes") else ""))
                    report["observations"] += 1
                    if individual and v.get("used_in_average"):
                        roots.extend(r)
                    elif v.get("used_in_average") and m["technique"] in COMBO_MEMBERS:
                        roots.extend(f"experiment:{x}" for x in COMBO_MEMBERS[m["technique"]])
                for sv in x["summary_values"][:1]:
                    if sv["value"] is None:
                        continue
                    vk = "upper_limit" if sv["is_upper_limit"] else "lower_limit" if sv["is_lower_limit"] else "value"
                    vt, um, up, unit, xc = convert(prop, sv["value"], sv["error_negative"], sv["error_positive"],
                                                   sv["units"])
                    if alias:
                        vt, unit = _signed(vt, p), alias[1]
                    if vk != "value" and not xc and unit == (sv["units"] or ""):
                        vt = limit_text(sv["value"], sv["display_value_text"])
                    cond = " · ".join(c for c in (cond_base, xc) if c)
                    summary_roots = sorted(set(roots)) or ["PDG"]
                    pdg_roots[(n, prop)] = summary_roots
                    if vk != "value":
                        pdg_limits.add((n, prop))
                        if xc:  # unit kept as given
                            vt = limit_text(sv["value"], sv["display_value_text"])
                    store.observe(e, prop, vt, "pdg-2026", ACTOR, unit=unit, unc_minus=um, unc_plus=up,
                                  value_kind=vk, conditions=cond, roots=summary_roots,
                                  locator=f"{x['pdgid']} {sv['value_type']} {sv['display_value_text']}{shared}")
                    report["observations"] += 1

    # ---- CODATA --------------------------------------------------------------
    cq = codata["quantities"]
    for n, qname in (("e-", "electron mass energy equivalent in MeV"), ("mu-", "muon mass energy equivalent in MeV"),
                     ("tau-", "tau mass energy equivalent in MeV")):
        if qname not in cq:
            report["findings"].append(f"CODATA quantity missing: {qname}")
            continue
        row = cq[qname]
        unc = float(row["uncertainty"]) if row["uncertainty"] and row["uncertainty"] != "(exact)" else None
        roots = pdg_roots.get(("tau-", "mass"), ["PDG"]) if n == "tau-" else ["CODATA"]
        note = " (CODATA adopts the PDG tau mass, so it carries PDG's roots)" if n == "tau-" else ""
        for target in (n, parts[n]["antiparticle"] if parts[n]["antiparticle"] != n else {"mu-": "mu+", "tau-": "tau+"}.get(n)):
            if target:
                store.observe(eid(target), "mass", row["value"].replace("...", ""), "codata", ACTOR, unit="MeV",
                              unc_minus=unc, unc_plus=unc, roots=roots, locator=f"{qname}{note}")
                report["observations"] += 1

    # ---- Wikidata ------------------------------------------------------------
    if wd:
        report["observations"] += _wikidata(store, wd, parts, pdg_roots, pdg_limits, report)

    # ---- relationships -------------------------------------------------------
    for n, p in parts.items():
        partner = by_mcid.get(-p["mcid"])
        if partner and p["mcid"] < 0:
            store.relate(eid(n), "antiparticle_of", eid(partner), "pdg-2026", ACTOR,
                         locator="Monte Carlo numbering: antiparticle number is the negative of the particle's")
            report["relations"] += 1
        if p.get("antiparticle") and partner and p["antiparticle"] != partner and p["antiparticle"] == n:
            report["findings"].append(
                f"PDG API lists {n!r} as its own antiparticle, but PDG's numbering pairs it with {partner!r}; "
                "the numbering was used.")

    # ---- unknowns ------------------------------------------------------------
    for n, p in parts.items():
        e = eid(n)
        if not p["masses"]:
            store.add_unknown(e, "mass: PDG 2026 gives no mass value for this particle in its listing",
                              ACTOR, would_resolve="a measured value from independent experiments", source_id="pdg-2026")
            report["unknowns"] += 1
        for kind, prop in (("masses", "mass"), ("lifetimes", "mean lifetime")):
            for x in p.get(kind, []):
                sv = x["summary_values"][0] if x["summary_values"] else None
                if sv and (sv["is_upper_limit"] or sv["is_lower_limit"]):
                    side = "an upper" if sv["is_upper_limit"] else "a lower"
                    store.add_unknown(e, f"{prop}: only {side} limit is known ({sv['display_value_text']} {sv['units']}, PDG 2026)",
                                      ACTOR, would_resolve="a nonzero measurement, or a tighter limit", source_id="pdg-2026")
                    report["unknowns"] += 1
        store.add_unknown(e, "internal structure: is there any deeper structure inside this particle? "
                             "(None has been observed; it is treated as fundamental.)", ACTOR,
                          would_resolve="evidence of compositeness, such as form factors or excited states")
        report["unknowns"] += 1
    # Quark additive quantum numbers from PDG's Quark Model review (team review, 2026-12-20).
    qm_path = raw / "pdg-quark-model-2026.json"
    if qm_path.exists():
        qm = json.loads(qm_path.read_text())
        store.add_source("pdg-2026-quark-model", qm["source"], "review", "PDG", citation=qm["source"],
                         url=qm["url"], license=qm["license"], notes=qm["how"])
        for qn, nums in qm["quarks"].items():
            for name, sign in ((qn, 1), (qn + "bar", -1)):
                if name not in SLUG:
                    continue
                for prop, val in nums.items():
                    v = Fraction(val) * sign
                    store.observe(eid(name), prop, str(v), "pdg-2026-quark-model", ACTOR, unit="",
                                  locator="Quark Model review, Table 15.1" if prop != "baryon_number"
                                  else "Quark Model review, section 15.2")
                    report["observations"] += 1
    # Weak isospin of the fermions from PDG's Electroweak Model review (team review, 2026-12-20).
    ew_path = raw / "pdg-electroweak-2026.json"
    if ew_path.exists():
        ew = json.loads(ew_path.read_text())
        store.add_source("pdg-2026-electroweak", ew["source"], "review", "PDG", citation=ew["source"],
                         url=ew["url"], license=ew["license"], notes=ew["how"])
        for chirality, table in ew["weak_isospin_t3"].items():
            for name, val in table.items():
                store.observe(eid(name), "weak_isospin_t3", val, "pdg-2026-electroweak", ACTOR, unit="",
                              conditions=chirality, locator="Electroweak Model review, section 10.1")
                report["observations"] += 1
    # every excluded result that disagrees becomes an explicit open question (spec VIII-8, XVII-21)
    from .status import fact_status
    from .cards import _round
    for e_row in store.entities(layer=0):
        for f in fact_status(store.observations(e_row["id"])):
            for c in f.excluded_conflicts:
                store.add_unknown(e_row["id"],
                                  f"{f.property}: {c['locator'].split(' doi:')[0]} reported {c['value']} {f.unit}, which disagrees "
                                  f"with {_round(f.value, f.sigma)} {f.unit}; PDG leaves it out of its average. Why, and who is right?",
                                  ACTOR, would_resolve="the compiler's stated reason, a re-analysis, or new independent measurements",
                                  source_id="pdg-2026")
                report["unknowns"] += 1
    store.log(ACTOR, "build_layer0", None, {k: v for k, v in report.items() if k != "findings"})
    for f in report["findings"]:
        store.log(ACTOR, "finding", None, {"text": f})
    store.commit()
    return report


def _wikidata(store, wd, parts, pdg_roots, pdg_limits, report) -> int:
    """Map Wikidata statements onto Layer 0 entities with the roots of what they cite."""
    count = 0
    label_items = {lbl: [e["item"] for e in es] for lbl, es in wd["items_by_label"].items()}
    for n in parts:
        items = []
        for lbl in wd["labels"].get(n, []):
            items += label_items.get(lbl, [])
        items = list(dict.fromkeys(items))
        if not items:
            report["findings"].append(f"Wikidata: no item found for {n!r}")
            continue
        for s in wd["statements"]:
            if s["item"] not in items or s["rank"] == "deprecated":
                continue
            prop = s["property"]
            amount = float(s["amount"])
            if n in ("W+", "W-") and prop == "electric_charge" and (amount > 0) != (n == "W+"):
                continue  # the 'W boson' item lists both charges
            unit_label = s.get("unit_label") or ""
            if prop == "mass":
                unit = {"kilogram": "kg", "megaelectronvolt": "MeV", "gigaelectronvolt": "GeV",
                        "electronvolt": "eV", "kiloelectronvolt": "keV", "teraelectronvolt": "TeV"}.get(
                    unit_label.split(" per ")[0], unit_label)
                if unit not in TO_MEV:
                    continue  # e.g. dalton: no exact conversion; kept in the raw snapshot
                half = None
                if s["lower"] is not None and s["upper"] is not None:
                    half = (float(s["upper"]) - float(s["lower"])) / 2
                vt, um, up, u, xc = convert("mass", s["amount"].lstrip("+"), half, half, unit)
                if p_is_quark(parts[n]):
                    xc = "unspecified mass definition (Wikidata)"  # never compared with PDG's scheme-specific masses
            elif prop == "electric_charge":
                vt, um, up, u, xc = (exact_text(amount) or s["amount"].lstrip("+")), None, None, "e", ""
            elif prop == "spin":
                vt, um, up, u, xc = (exact_text(amount) or s["amount"].lstrip("+")), None, None, "hbar", ""
            else:
                continue
            cited = [r.get("stated_in_label") or r.get("url") or "" for r in s["references"]]
            roots, counts = None, False
            why = ""
            for c in cited:
                if "CODATA" in c or "physics.nist.gov/cgi-bin/cuu" in c:
                    roots, counts = ["CODATA"], False
                    why = "copy of CODATA, which is read directly (the copied edition may be older)"
                elif "Particle Data Group" in c or "Review of Particle Physics" in c or "pdg.lbl.gov" in c or "pdglive.lbl.gov" in c:
                    roots, counts = pdg_roots.get((n, prop), ["PDG"]), False
                    why = "copy of PDG, which is read directly (the copied edition may be older)"
                else:
                    exps = detectors_named(c)
                    if len(exps) > 1:
                        roots, counts = [f"combination:{'+'.join(exps)}"], False
                    elif exps:
                        roots, counts = [f"experiment:{exps[0]}"], True
            if roots is None:
                roots = ["Wikidata (unreferenced)" if not any(cited) else f"cited: {cited[0]}"]
                counts = bool(any(cited))
                why = "" if counts else "no reference: origin unknown"
            if counts and (n, prop) in pdg_limits:
                counts, why = False, "PDG gives only a limit for this quantity; a point value is not counted"
            store.observe(eid(n), prop, vt, "wikidata", ACTOR, unit=u, unc_minus=um, unc_plus=up, conditions=xc,
                          roots=roots, counts=counts,
                          locator=f"{s['item']} {s['statement_id']}" + (f" citing {', '.join(c for c in cited if c)}" if any(cited) else " (no reference)")
                          + (f" — {why}" if why else ""))
            count += 1
    return count


DETECTOR_WORDS = ["ATLAS", "CMS", "LHCb", "CDF", "D0", "DØ", "ALEPH", "DELPHI", "L3", "OPAL", "Belle II",
                  "Belle", "BaBar", "BESIII", "KEDR", "KATRIN", "Borexino"]


def detectors_named(text: str) -> list[str]:
    """Experiments a cited title names (so a paper by an experiment shares that experiment's root)."""
    import re
    found = []
    for w in DETECTOR_WORDS:
        if re.search(rf"(?<![A-Za-z0-9]){re.escape(w)}(?![A-Za-z0-9])", text):
            name = "D0" if w == "DØ" else w
            if not (name == "Belle" and "Belle II" in found) and name not in found:
                found.append(name)
    return found


def p_is_quark(p) -> bool:
    return bool(p["is_quark"])
