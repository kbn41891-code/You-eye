"""Fetch Layer 0 data from the Particle Data Group (PDG) API and save it unchanged.

Source: Particle Data Group, Review of Particle Physics (2026 edition), via the official
``pdg`` Python package (https://pdg.lbl.gov/api). Data released under CC BY 4.0.

The snapshot keeps PDG's summary values *and* every individual measurement with its
experiment code and publication, so experiments can count as independent roots.

Usage: python3 -m betterment.sources.pdg_fetch data/layer0/raw/pdg.json
"""
from __future__ import annotations

import json
import sys
import warnings

# The 17 Standard Model particles and their antiparticles, by PDG name.
LAYER0_PDG_NAMES = [
    "u", "d", "c", "s", "t", "b",
    "e-", "mu-", "tau-", "nu_e", "nu_mu", "nu_tau",
    "gamma", "g", "W+", "Z0", "H0",
    "ubar", "dbar", "cbar", "sbar", "tbar", "bbar",
    "e+", "mu+", "tau+", "nubar_e", "nubar_mu", "nubar_tau",
    "W-",
]


def _attrs(obj, keys) -> dict:
    out = {}
    for k in keys:
        a = getattr(obj, k, None)
        out[k] = a() if callable(a) else a
    return out


def _val(v) -> dict:
    return _attrs(v, (
        "value", "value_text", "error_positive", "error_negative", "unit_text", "is_limit",
        "is_upper_limit", "is_lower_limit", "used_in_average", "used_in_fit", "display_value_text"))


def _prop(prop) -> dict:
    d = {k: getattr(prop, k, None) for k in (
        "pdgid", "description", "data_type", "value", "error_positive", "error_negative", "units",
        "value_text", "display_value_text", "comment", "is_limit", "scale_factor", "confidence_level")}
    d["summary_values"] = []
    for sv in prop.summary_values():
        d["summary_values"].append({k: getattr(sv, k, None) for k in (
            "value", "error_positive", "error_negative", "units", "value_type", "comment", "is_limit",
            "is_upper_limit", "is_lower_limit", "display_value_text", "in_summary_table")})
    d["measurements"] = []
    for m in prop.get_measurements():
        ref = m.reference
        vals = getattr(m, "values", None)
        vals = vals() if callable(vals) else vals
        values = [_val(v) for v in (vals or [])] or [_val(m.get_value())]
        notes = m.footnotes() if callable(m.footnotes) else m.footnotes
        d["measurements"].append({
            "technique": m.technique, "comment": m.comment, "changebar": m.changebar,
            "footnotes": [getattr(f, "text", str(f)) for f in (notes or [])],
            "reference": {"document_id": ref.document_id, "publication": ref.publication_name,
                          "year": ref.publication_year, "doi": ref.doi, "inspire_id": ref.inspire_id,
                          "title": ref.title},
            "values": values})
    return d


def fetch(names=LAYER0_PDG_NAMES) -> dict:
    import pdg
    api = pdg.connect()
    out = {"source": "Particle Data Group, Review of Particle Physics", "edition": str(api.edition),
           "api": "pdg Python package " + getattr(pdg, "__version__", "?"), "license": "CC BY 4.0",
           "particles": {}}
    for name in names:
        matches = [p for p in api.get_particles_by_name(name)]
        if len(matches) != 1:
            raise RuntimeError(f"PDG name {name!r} matched {len(matches)} particles")
        p = matches[0]
        anti = getattr(p, "antiparticle", None)
        rec = {"name": p.name, "pdgid": p.pdgid, "mcid": p.mcid, "charge": p.charge,
               "quantum_J": p.quantum_J, "quantum_P": p.quantum_P, "quantum_C": p.quantum_C,
               "quantum_I": p.quantum_I, "quantum_G": p.quantum_G,
               "is_quark": p.is_quark, "is_lepton": p.is_lepton, "is_boson": p.is_boson,
               "antiparticle": anti.name if anti is not None else None,
               "masses": [], "widths": [], "lifetimes": [], "other_properties": [], "branching_fractions": []}
        seen = set()
        for kind, getter in (("masses", p.masses), ("widths", p.widths), ("lifetimes", p.lifetimes),
                             ("other_properties", p.properties), ("branching_fractions", p.branching_fractions)):
            try:
                for x in getter():
                    if x.pdgid in seen:
                        continue  # properties() repeats the masses, widths and lifetimes
                    seen.add(x.pdgid)
                    rec[kind].append(_prop(x))
            except Exception as e:  # recorded, not hidden
                rec[kind + "_error"] = repr(e)
        out["particles"][name] = rec
    return out


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    data = fetch()
    with open(sys.argv[1], "w") as f:
        json.dump(data, f, indent=1, sort_keys=True, default=str)
    print(f"saved {len(data['particles'])} particles from PDG {data['edition']}")
