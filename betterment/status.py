"""Compute the status of every fact from its observations. Never stored, always recomputed.

Directive D3 (specs/00-creator-directives.md):
    3+ independent roots agree -> Verified; 2 -> Partly verified; 1 -> Single source;
    sources disagree -> Disputed (every value kept); only a limit -> Bound only;
    no counting source -> Unknown (Hypothesis is kept for proposals, which never enter as observations).

Independence: an observation carries the *roots* it ultimately comes from (an average over
experiments carries every experiment it averages; a copy carries its original). The count is
the number of distinct roots among the observations that agree, so a copy never adds a root.

Agreement: exact values (integers and fractions with no stated uncertainty) must be equal.
A value the compiling source left out of its own average (e.g. an old or contested result
PDG does not use) still adds its root when it agrees; when it disagrees it does not make the
fact Disputed, but it is kept, shown and recorded as an open question to investigate.

Measured values agree when they differ by at most 3 combined standard uncertainties; when a
source gives no uncertainty, half a unit of its last printed digit is used.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from fractions import Fraction

VERIFIED, PARTLY, SINGLE, DISPUTED, HYPOTHESIS, UNKNOWN = (
    "Verified", "Partly verified", "Single source", "Disputed", "Hypothesis", "Unknown")
AGREE_SIGMA = 3.0

# The specification's own evidence classification (master reference, section X). Every fact carries it
# beside its D3 verification level: D3 says how many independent sources agree, section X says what kind
# of knowledge the claim is. Inferred, Simulated and Predicted are given when a source labels a value as
# derived, computed by a model, or theoretical; no Layer 0 source is labelled that way yet.
SPEC_CLASS = {"Verified": "Established", "Partly verified": "Observed", "Single source": "Observed",
              "Disputed": "Disputed", "Hypothesis": "Hypothesis", "Bound only": "Unknown", "Unknown": "Unknown"}


def parse(text: str) -> tuple[float, Fraction | None]:
    """Return (float value, exact Fraction or None)."""
    t = text.strip()
    if "/" in t:
        f = Fraction(t)
        return float(f), f
    if all(c in "+-0123456789" for c in t):
        return float(int(t)), Fraction(int(t))
    return float(t), None


def digit_uncertainty(text: str) -> float:
    """Half a unit in the last printed digit (for a source that states no uncertainty)."""
    t = text.strip().lower()
    mant, _, exp = t.partition("e")
    exp_v = int(exp) if exp else 0
    decimals = len(mant.split(".")[1]) if "." in mant else 0
    return 0.5 * 10 ** (exp_v - decimals)


def sigma(obs) -> float | None:
    """One-sigma uncertainty of an observation; None means exact."""
    given = [u for u in (obs["unc_minus"], obs["unc_plus"]) if u is not None]
    if given:
        return max(given)
    _, exact = parse(obs["value_text"])
    if exact is not None and "." not in obs["value_text"]:
        return None
    return digit_uncertainty(obs["value_text"])


def agree(a, b) -> bool:
    va, ea = parse(a["value_text"])
    vb, eb = parse(b["value_text"])
    sa, sb = sigma(a), sigma(b)
    if sa is None and sb is None:
        return (ea if ea is not None else va) == (eb if eb is not None else vb)
    comb = math.sqrt((sa or 0.0) ** 2 + (sb or 0.0) ** 2)
    return abs(va - vb) <= AGREE_SIGMA * comb


def roots_of(obs) -> list[str]:
    r = obs["roots"] if "roots" in obs.keys() and obs["roots"] else None
    return json.loads(r) if r else [obs["root"]]


@dataclass
class FactStatus:
    property: str
    conditions: str
    status: str
    value: str | None                # reference value (most precise counting observation)
    unit: str | None
    sigma: float | None
    agreeing_roots: list[str] = field(default_factory=list)
    disagreeing: list[dict] = field(default_factory=list)   # every conflicting value, kept
    limits: list[dict] = field(default_factory=list)
    noncounting_conflicts: list[dict] = field(default_factory=list)
    excluded_conflicts: list[dict] = field(default_factory=list)   # left out by the compiler; under investigation

    @property
    def classification(self) -> str:
        """Section X classification of the specification (Established, Observed, ... Unknown)."""
        return SPEC_CLASS[self.status]


def fact_status(observations) -> list[FactStatus]:
    """Group observations by (property, conditions) and compute each group's status."""
    groups: dict[tuple[str, str], list] = {}
    for o in observations:
        groups.setdefault((o["property"], o["conditions"]), []).append(o)
    out = []
    for (prop, cond), obs in sorted(groups.items()):
        values = [o for o in obs if o["value_kind"] == "value"]
        limits = [{"kind": o["value_kind"], "value": o["value_text"], "unit": o["unit"], "source": o["source_id"]}
                  for o in obs if o["value_kind"] != "value"]
        counting = [o for o in values if o["counts_toward_status"] and o["root"] != "ai"]
        # the reference is chosen among values the compiler did not exclude, when there are any
        trusted = [o for o in counting if not o["compiler_excluded"]] or counting
        if not counting:
            # No counting source has a value. "Hypothesis" is only for a proposal; with nothing at all it is
            # Unknown (spec X), e.g. a value seen only in an unreferenced copy (team review, 2026-12-20).
            noncount = [{"value": o["value_text"], "source": o["source_id"], "locator": o["locator"]} for o in values]
            out.append(FactStatus(prop, cond, "Bound only" if limits else UNKNOWN, None,
                                  obs[0]["unit"], None, [], [], limits, noncount))
            continue

        def precision(o):
            s = sigma(o)
            return -1.0 if s is None else s
        # The value shown is a compiler's evaluation of several independent roots when one exists (e.g. PDG's
        # average), not the single most precise experiment (team review, 2026-12-20: the W width showed ATLAS
        # alone). Otherwise it is the most precise counting value.
        compiled = [o for o in trusted if len(roots_of(o)) > 1]
        ref = min(compiled or trusted, key=precision)
        agreeing, disagreeing, excluded = [], [], []
        for o in counting:
            if agree(o, ref):
                agreeing.append(o)
            elif o["compiler_excluded"]:
                excluded.append(o)
            else:
                disagreeing.append(o)
        roots = sorted({r for o in agreeing for r in roots_of(o)})
        conflicts = [{"value": o["value_text"], "sigma": sigma(o), "source": o["source_id"], "roots": roots_of(o),
                      "locator": o["locator"]} for o in disagreeing]
        noncounting = [{"value": o["value_text"], "source": o["source_id"], "locator": o["locator"]}
                       for o in values if not o["counts_toward_status"] and not agree(o, ref)]
        if disagreeing:
            st = DISPUTED
        else:
            st = VERIFIED if len(roots) >= 3 else PARTLY if len(roots) == 2 else SINGLE
        excl = [{"value": o["value_text"], "sigma": sigma(o), "source": o["source_id"], "roots": roots_of(o),
                 "locator": o["locator"]} for o in excluded]
        out.append(FactStatus(prop, cond, st, ref["value_text"], ref["unit"], sigma(ref), roots, conflicts,
                              limits, noncounting, excl))
    return out
