"""Jobs and neighbour checks. Plain code, re-run from scratch every time (directive D4).

Every rule states the physics it encodes, a citation, and where it applies. A rule without a
citation cannot be registered (team/round-02-foundation-design/comparison.md, decision 4).
Rules read only *computed* values from the store (status.py); they never fix anything:
a failure is reported against every entity involved.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Callable

from .status import DISPUTED, fact_status, parse, sigma, agree

# ---- jobs ------------------------------------------------------------------
# What an entity of each category must have on record. A missing item is a gap, never hidden.
JOBS = {
    # Quarks also carry their additive quantum numbers (PDG Quark Model review, Table 15.1; added after the
    # 2026-12-20 team review). Lepton numbers, weak isospin and colour join the jobs once their sources are in.
    "quark": ["electric_charge", "spin", "mass", "baryon_number", "isospin_z", "strangeness", "charm",
              "bottomness", "topness"],
    "antiquark": ["electric_charge", "spin", "mass", "baryon_number", "isospin_z", "strangeness", "charm",
                  "bottomness", "topness"],
    "lepton": ["electric_charge", "spin", "mass"],
    "antilepton": ["electric_charge", "spin", "mass"],
    "gauge boson": ["electric_charge", "spin", "mass"],
    "scalar boson": ["electric_charge", "spin", "mass"],
}


@dataclass
class Rule:
    id: str
    statement: str
    citation: str
    applies_to: str
    fn: Callable


@dataclass
class Result:
    rule: str
    entities: list[str]
    passed: bool | None          # None = could not be evaluated (missing or disputed input)
    detail: str
    inputs_disputed: list[str] = field(default_factory=list)


RULES: list[Rule] = []


def rule(id: str, statement: str, citation: str, applies_to: str):
    if not citation.strip():
        raise ValueError("a rule needs a citation")

    def deco(fn):
        RULES.append(Rule(id, statement, citation, applies_to, fn))
        return fn
    return deco


def value(store, entity_id: str, prop: str, conditions: str | None = None):
    """Reference value of a property: (FactStatus or None). With conditions=None, the
    unconditioned group if present, else the only group."""
    groups = [f for f in fact_status(store.observations(entity_id, prop)) if f.value is not None]
    if conditions is not None:
        groups = [f for f in groups if f.conditions == conditions]
    elif len(groups) > 1:
        plain = [f for f in groups if f.conditions == ""]
        groups = plain or groups[:1]
    return groups[0] if groups else None


def _frac(fs) -> Fraction:
    v, exact = parse(fs.value)
    return exact if exact is not None else Fraction(v).limit_denominator(6)


# ---- rules -------------------------------------------------------------------
def known_properties(store, entity_id):
    """Properties with a counted value or a recorded bound. A value seen only in an uncounted copy is not
    known (team review, 2026-12-20: neutrino mass looked "on record" from an unreferenced Wikidata value)."""
    from .status import fact_status, UNKNOWN
    return {f.property for f in fact_status(store.observations(entity_id)) if f.status != UNKNOWN}


@rule("gell-mann-nishijima",
      "A quark's charge equals its isospin component plus half the sum of its baryon number and flavours: "
      "Q = Iz + (B + S + C + B' + T)/2.",
      "Particle Data Group, Review of Particle Physics 2026, 'Quark Model' review, equation (15.1) "
      "(generalised Gell-Mann-Nishijima formula; M. Gell-Mann, Nuovo Cim. 4 (1956) 848; T. Nakano and "
      "K. Nishijima, Prog. Theor. Phys. 10 (1953) 581).",
      "every quark and antiquark with these quantum numbers on record")
def gell_mann_nishijima(store):
    out = []
    parts = ("isospin_z", "baryon_number", "strangeness", "charm", "bottomness", "topness")
    for e in store.entities():
        if e["category"] not in ("quark", "antiquark"):
            continue
        q = value(store, e["id"], "electric_charge")
        vals = {p: value(store, e["id"], p) for p in parts}
        if q is None or any(v is None for v in vals.values()):
            missing = [p for p, v in vals.items() if v is None] + ([] if q else ["electric_charge"])
            out.append(Result("gell-mann-nishijima", [e["id"]], None, f"missing {missing}"))
            continue
        f = {p: _frac(v) for p, v in vals.items()}
        rhs = f["isospin_z"] + (f["baryon_number"] + f["strangeness"] + f["charm"] + f["bottomness"]
                                + f["topness"]) / 2
        ok = rhs == _frac(q)
        out.append(Result("gell-mann-nishijima", [e["id"]], ok,
                          f"Iz + (B+S+C+B'+T)/2 = {rhs}, charge {q.value}"))
    return out


@rule("weak-doublet-partners",
      "The two members of a left-handed weak-isospin doublet differ by one unit of charge and have T3 = +1/2 "
      "and -1/2: Q(upper) - Q(lower) = T3(upper) - T3(lower) = 1, since Q = T3 + Y/2 with Y shared by the doublet.",
      "Particle Data Group, Review of Particle Physics 2026, 'Electroweak Model and Constraints on New Physics', "
      "section 10.1 (doublets of each fermion family; Q = T3 + Y/2).",
      "the doublets (u,d), (c,s), (t,b), (nu_e,e), (nu_mu,mu), (nu_tau,tau)")
def weak_doublet_partners(store):
    out = []
    pairs = [("up-quark", "down-quark"), ("charm-quark", "strange-quark"), ("top-quark", "bottom-quark"),
             ("electron-neutrino", "electron"), ("muon-neutrino", "muon"), ("tau-neutrino", "tau")]
    for up, down in pairs:
        a, b = f"bt:particle/{up}", f"bt:particle/{down}"
        ta = value(store, a, "weak_isospin_t3", "left-handed")
        tb = value(store, b, "weak_isospin_t3", "left-handed")
        qa, qb = value(store, a, "electric_charge"), value(store, b, "electric_charge")
        if not (ta and tb and qa and qb):
            out.append(Result("weak-doublet-partners", [a, b], None, "T3 or charge missing"))
            continue
        dt = _frac(ta) - _frac(tb)
        dq = _frac(qa) - _frac(qb)
        out.append(Result("weak-doublet-partners", [a, b], dt == 1 and dq == 1,
                          f"T3 difference {dt}, charge difference {dq}"))
    return out


@rule("job-complete",
      "Every entity has each property its category's job requires (a value, or a recorded bound plus an unknown).",
      "Creator directive D4 (specs/00-creator-directives.md); spec III-3, XVII-12.",
      "every entity whose category has a job")
def job_complete(store):
    out = []
    for e in store.entities():
        need = JOBS.get(e["category"])
        if not need:
            continue
        have = known_properties(store, e["id"])
        missing = [p for p in need if p not in have]
        unknown_qs = " ".join(u["question"] for u in store.unknowns(e["id"]))
        uncovered = [p for p in missing if p.replace("_", " ") not in unknown_qs]
        if not missing:
            out.append(Result("job-complete", [e["id"]], True, "all required properties on record"))
        elif not uncovered:
            out.append(Result("job-complete", [e["id"]], True,
                              f"missing {missing}, each recorded as an explicit unknown"))
        else:
            out.append(Result("job-complete", [e["id"]], False,
                              f"missing {uncovered} with no unknown recorded"))
    return out


@rule("cpt-conjugates",
      "A particle and its antiparticle have opposite electric charge, equal spin and equal mass.",
      "CPT theorem (G. Lüders, Dan. Mat. Fys. Medd. 28 no. 5 (1954); W. Pauli, in Niels Bohr and the "
      "Development of Physics (1955)); Particle Data Group, Review of Particle Physics, 'Tests of "
      "Conservation Laws'.",
      "every antiparticle_of relationship")
def cpt_conjugates(store):
    out = []
    for r in store.relations(predicate="antiparticle_of"):
        a, b = r["subject"], r["object"]
        bad, disputed, notes = [], [], []
        qa, qb = value(store, a, "electric_charge"), value(store, b, "electric_charge")
        if qa and qb:
            if _frac(qa) != -_frac(qb):
                bad.append(f"charges {qa.value} and {qb.value} are not opposite")
        else:
            notes.append("charge missing")
        sa, sb = value(store, a, "spin"), value(store, b, "spin")
        if sa and sb:
            if _frac(sa) != _frac(sb):
                bad.append(f"spins {sa.value} and {sb.value} differ")
        else:
            notes.append("spin missing")
        ma, mb = value(store, a, "mass"), value(store, b, "mass")
        if ma and mb and ma.conditions == mb.conditions:
            oa = {"value_text": ma.value, "unc_minus": ma.sigma, "unc_plus": ma.sigma}
            ob = {"value_text": mb.value, "unc_minus": mb.sigma, "unc_plus": mb.sigma}
            if not agree(oa, ob):
                bad.append(f"masses {ma.value} and {mb.value} {ma.unit} differ")
        else:
            notes.append("mass not comparable (missing or only bounds)")
        for f in (qa, qb, sa, sb, ma, mb):
            if f and f.status == DISPUTED:
                disputed.append(f.property)
        if bad:
            out.append(Result("cpt-conjugates", [a, b], False, "; ".join(bad), disputed))
        elif notes:
            # Something could not be compared, so the check is not a pass (team review, 2026-12-20).
            done = [w for w, ok in (("opposite charge", qa and qb), ("equal spin", sa and sb)) if ok]
            out.append(Result("cpt-conjugates", [a, b], None,
                              (", ".join(done) + " confirmed; " if done else "") + "; ".join(notes), disputed))
        else:
            out.append(Result("cpt-conjugates", [a, b], True,
                              "opposite charge, equal spin" + ("" if "mass" in " ".join(notes) else ", equal mass")
                              + (f" ({'; '.join(notes)})" if notes else ""), disputed))
    return out


@rule("quark-charge-thirds",
      "Quark and antiquark electric charges are +-1/3 or +-2/3 of the elementary charge.",
      "M. Gell-Mann, Phys. Lett. 8, 214 (1964); G. Zweig, CERN-TH-401 (1964); Particle Data Group, "
      "Review of Particle Physics, 'Quark Model' review.",
      "every entity in category quark or antiquark")
def quark_charge_thirds(store):
    out = []
    allowed = {Fraction(1, 3), Fraction(2, 3), Fraction(-1, 3), Fraction(-2, 3)}
    for e in store.entities():
        if e["category"] not in ("quark", "antiquark"):
            continue
        q = value(store, e["id"], "electric_charge")
        if q is None:
            out.append(Result("quark-charge-thirds", [e["id"]], None, "no charge on record"))
        else:
            ok = _frac(q) in allowed
            out.append(Result("quark-charge-thirds", [e["id"]], ok, f"charge {q.value} e"))
    return out


@rule("spin-statistics-category",
      "Quarks and leptons (and their antiparticles) are spin-1/2 fermions; gauge bosons have spin 1; "
      "the Higgs boson has spin 0.",
      "Particle Data Group, Review of Particle Physics, 'Standard Model and Related Topics' and the "
      "particle listings; spin-statistics theorem (W. Pauli, Phys. Rev. 58, 716 (1940)).",
      "every entity in a Layer 0 category")
def spin_category(store):
    expect = {"quark": Fraction(1, 2), "antiquark": Fraction(1, 2), "lepton": Fraction(1, 2),
              "antilepton": Fraction(1, 2), "gauge boson": Fraction(1), "scalar boson": Fraction(0)}
    out = []
    for e in store.entities():
        want = expect.get(e["category"])
        if want is None:
            continue
        s = value(store, e["id"], "spin")
        if s is None:
            out.append(Result("spin-statistics-category", [e["id"]], None, "no spin on record"))
        else:
            out.append(Result("spin-statistics-category", [e["id"]], _frac(s) == want,
                              f"spin {s.value}, category {e['category']} expects {want}"))
    return out


@rule("composite-charge-sum",
      "The electric charge of a composite equals the sum of its valence constituents' charges "
      "(times their counts).",
      "Electric charge is additive and conserved; Particle Data Group, Review of Particle Physics, "
      "'Quark Model' review.",
      "every made_of relationship with conditions 'valence' (Layer 1 and above)")
def composite_charge(store):
    out = []
    subjects = sorted({r["subject"] for r in store.relations(predicate="made_of") if r["conditions"] == "valence"})
    for s in subjects:
        total, missing = Fraction(0), []
        parts = [r for r in store.relations(subject=s, predicate="made_of") if r["conditions"] == "valence"]
        # count each (object, quantity) once even if several sources support it
        seen = {}
        for r in parts:
            seen.setdefault(r["object"], r["quantity"] or 1)
        for obj, n in seen.items():
            q = value(store, obj, "electric_charge")
            if q is None:
                missing.append(obj)
            else:
                total += Fraction(n).limit_denominator(1000) * _frac(q)
        q = value(store, s, "electric_charge")
        ents = [s] + list(seen)
        if missing or q is None:
            out.append(Result("composite-charge-sum", ents, None, f"missing charge for {missing or [s]}"))
        else:
            out.append(Result("composite-charge-sum", ents, _frac(q) == total,
                              f"constituents sum to {total} e; composite has {q.value} e"))
    return out


@rule("made-of-acyclic",
      "Nothing is (directly or indirectly) made of itself.",
      "Spec II and V (recursive decomposition into constituents); team design decision 3.",
      "every made_of relationship")
def made_of_acyclic(store):
    out = []
    for e in store.entities():
        if e["id"] in store.constituents_closure(e["id"]):
            out.append(Result("made-of-acyclic", [e["id"]], False, "entity is made of itself"))
    return out


def run_all(store) -> list[Result]:
    results = []
    for r in RULES:
        results.extend(r.fn(store))
    return results
