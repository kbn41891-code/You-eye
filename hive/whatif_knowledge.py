"""What If's independent knowledge repositories: the science itself, kept apart from the entities and the experiments.

The creator's architecture (2026-12-13, backlog W3), three separate systems:
  1. the intelligence network - the entities, human and AI teams, their talks (hive/entities.py);
  2. the experiment repository - proposed, untested experiments, their simulations and the physical results people
     send in (hive/entities.py, registry/whatif/experiments/);
  3. the knowledge repositories - THIS module: what is actually known, changed ONLY through a checked proof.
"A proposed experiment isn't a scientific fact, and a simulation isn't a physical observation."

And W2: "all of its work has to be proven before they can even possibly add anything ... I need this thing to be
tight." So a fact enters a repository in only four ways, each recorded with its proof and its links:
  reference   a sourced handbook or CODATA value already in the code (lab/constants.py), read, never typed in by a model;
  computed    a number a validated solver (hive/whatif_solvers.py) reproduces within 1% - labelled as a model result;
  replicated  physical results from at least TWO different people, each judged to support the claim by two
              reviewers from different model families, with nothing contradicting it;
  creator     the creator's own approval.
Facts are never deleted: a retired fact stays, marked superseded, with who retired it and why. Every fact keeps a
permanent link to the claim it settles, the experiment, its simulations, the physical results and replications,
and the people and AI teams responsible.

Writer: the runner (via entities.research/evaluate) and the creator's commands. Claude sessions change the code only
(CLAUDE.md rule 6).
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "registry" / "whatif"
KINDS = ("reference", "computed", "replicated", "creator")
PROVABLE = ("computed", "replicated", "creator")      # "reference" facts come only from lab/constants.py
FIELDS = ("knowledge", "capabilities", "limitations")
REL_TOL = 0.01
MIN_SUBMITTERS = 2   # a physical result counts only once someone else has reproduced it
COMPUTED_LABEL = "computed from a validated model (an idealised calculation, not a measurement)"
# What the sourced tables in lab/constants.py hold for each entity (nothing guessed: only exact matches)
REFERENCE_MATERIALS = {"water": "water", "copper": "copper"}
REFERENCE_GASES = {"water": "H2O", "oxygen": "O2"}


class NotProven(Exception):
    """The proof did not check out; nothing was added."""


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _kpath(subject: str, store: Path) -> Path:
    return store / "knowledge" / f"{subject}.json"


def _read(subject: str, store: Path) -> dict:
    p = _kpath(subject, store)
    return json.loads(p.read_text()) if p.exists() else {"subject": subject, "facts": []}


def reference_facts(subject: str) -> list[dict]:
    """Handbook and CODATA values the repository already holds with their sources (lab/constants.py), then every
    property and reaction PubChem publishes for the substance, word for word with its source (hive/whatif_reference.py).
    """
    from lab import constants as C
    out = []
    mat = REFERENCE_MATERIALS.get(subject)
    for prop, v in (C.MATERIALS.get(mat) or {}).items() if mat else []:
        out.append({"id": f"ref:{mat}:{prop}", "subject": subject, "field": "knowledge", "kind": "reference",
                    "text": f"{prop.replace('_', ' ')}: {v.value:g} {v.unit} (standard uncertainty {v.unc:g})",
                    "proof": {"source": v.source, "value": v.value, "unc": v.unc, "unit": v.unit},
                    "links": {"by": ["lab/constants.py"]}, "status": "current"})
    gas = REFERENCE_GASES.get(subject)
    if gas and gas in C.VAN_DER_WAALS:
        a, b = C.VAN_DER_WAALS[gas]
        out.append({"id": f"ref:vdw:{gas}", "subject": subject, "field": "knowledge", "kind": "reference",
                    "text": f"van der Waals constants for {gas}: a = {a:g} Pa m^6/mol^2, b = {b:g} m^3/mol",
                    "proof": {"source": "CRC Handbook, converted to SI (lab/constants.py)", "a": a, "b": b},
                    "links": {"by": ["lab/constants.py"]}, "status": "current"})
    from .whatif_reference import facts as published
    return out + published(subject)


def facts(subject: str, *, store: Path = STORE, include_retired: bool = False) -> list[dict]:
    """Everything proven about a subject: sourced reference values first, then proven facts."""
    stored = [f for f in _read(subject, store)["facts"] if include_retired or f["status"] == "current"]
    return reference_facts(subject) + stored


FAMILY_ALIASES = {"gemini": "google", "gemma": "google", "gpt": "openai", "llama": "meta", "muse": "meta",
                  "~recursive": "recursive"}


def family(spec: str) -> str:
    """The maker behind a provider spec, so two reviewers are truly independent: groq:openai/gpt-oss-120b and
    openrouter:openai/gpt-oss-20b are both 'openai'; gemini:gemini-3.5-flash and gemini:gemma-4-31b-it both 'google'."""
    model = spec.split(":", 1)[-1].lstrip("~")
    name = model.split("/", 1)[0] if "/" in model else re.split(r"[-_.:\d]", model, maxsplit=1)[0]
    name = name.lower() or spec.split(":", 1)[0]
    return FAMILY_ALIASES.get(name, name)


def _best_first() -> list[str]:
    """Reviewers must have EARNED it: only models over the bar in the blind seat exam (hive/seat_exam.py), strongest
    first. No ranking yet means no reviewers: nothing is reviewed on a guess about who is good."""
    from .seat_exam import MIN_SCORE, STORE as EXAM
    try:
        ranked = json.loads((EXAM / "latest.json").read_text())["ranking"]
    except (OSError, ValueError, KeyError):
        return []
    return [r["spec"] for r in ranked if r["overall"] >= MIN_SCORE]


def judges(n: int = 2, *, make=None) -> list[tuple[str, object]]:
    """Every exam-proven model that can be set up, strongest first. Callers take answers from n DIFFERENT families
    (independent()); a reviewer that is out of quota is skipped, never replaced by a weaker unproven one."""
    from .providers import make_provider
    make = make or make_provider
    out = []
    for spec in _best_first():
        try:
            out.append((spec, make(spec)))
        except Exception:   # noqa: BLE001 - an unreachable model is simply not a judge today
            continue
    if len({family(s) for s, _ in out}) < n:
        raise NotProven(f"fewer than {n} exam-proven reviewers from different model families are reachable")
    return out


def independent(reviewers, n: int, ask) -> list[dict]:
    """Ask reviewers in order until n from DIFFERENT families have answered; ask(spec, provider) -> dict."""
    got, fams, errors = [], set(), []
    for spec, prov in reviewers:
        if len(got) == n:
            break
        if family(spec) in fams:
            continue
        try:
            got.append({"reviewer": spec, "family": family(spec), **ask(spec, prov)})
            fams.add(family(spec))
        except Exception as e:   # noqa: BLE001
            errors.append(f"{spec}: {type(e).__name__}")
    if len(got) < n:
        raise NotProven(f"only {len(got)} independent reviewer(s) answered (needs {n} from different model families;"
                        f" unavailable: {', '.join(errors) or 'none'})")
    return got


JUDGE = """You check whether physical evidence supports a claim. Be strict: "supports" only if the evidence, as
reported, directly shows the claim; "contradicts" if it shows the opposite; otherwise "unclear".
Reply as JSON only: {"verdict": "supports" | "contradicts" | "unclear", "why": "one sentence"}"""


def _verdict(provider, claim: str, ev: dict) -> dict:
    text = provider.complete(JUDGE, f"CLAIM: {claim}\n\nEVIDENCE: {ev.get('observation', '')}\n"
                                    f"MEASUREMENTS: {ev.get('measurements')}\nCONDITIONS: {ev.get('conditions')}",
                             max_tokens=400).text
    m = re.search(r"\{.*\}", text or "", re.DOTALL)
    try:
        r = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        r = {}
    v = r.get("verdict")
    return {"verdict": v if v in ("supports", "contradicts", "unclear") else "unclear", "why": str(r.get("why", ""))[:300]}


def _check_computed(check: dict) -> dict:
    from .whatif_solvers import SOLVERS, solve
    name, params, output = check.get("solver"), check.get("params") or {}, check.get("output")
    if name not in SOLVERS:
        raise NotProven(f"no validated solver named {name!r}")
    try:
        claimed = float(check["value"])
    except (KeyError, TypeError, ValueError):
        raise NotProven("a computed proof needs the claimed number as 'value'") from None
    r = solve(name, params)
    got = (r.get("outputs") or {}).get(output)
    unit = ""
    if isinstance(got, (tuple, list)) and got:   # solvers give (value, unit)
        got, unit = got[0], (got[1] if len(got) > 1 else "")
    if isinstance(got, bool) or not isinstance(got, (int, float)):
        raise NotProven(f"the solver gave no number for {output!r} ({r.get('needs') or r.get('error') or 'no output'})")
    err = abs(got - claimed) / abs(got) if got else abs(claimed)
    if err > REL_TOL:
        raise NotProven(f"claimed {claimed:g} but {name} computes {got:g} ({err:.1%} off; the limit is {REL_TOL:.0%})")
    return {"label": COMPUTED_LABEL, "solver": name, "params": params, "output": output, "claimed": claimed,
            "computed": got, "unit": unit, "equation": r.get("equation", ""), "confidence": r.get("confidence", "")}


def _check_replicated(text: str, check: dict, reviewers, store: Path) -> tuple[dict, dict]:
    from . import entities
    eid = check.get("experiment")
    try:
        x = entities.experiment(int(eid), store=store)
    except (TypeError, ValueError, FileNotFoundError):
        raise NotProven(f"no experiment #{eid}") from None
    evs = [(i, ev) for i, ev in enumerate(x.get("evidence") or [])
           if ev.get("kind", "physical") == "physical" and ev.get("status") == "accepted"]
    if len({ev["by"] for _, ev in evs}) < MIN_SUBMITTERS:
        raise NotProven(f"needs physical results from at least {MIN_SUBMITTERS} different people; "
                        f"#{eid} has accepted results from {len({ev['by'] for _, ev in evs})}")
    reviewers = list(reviewers or judges(2))
    if len({family(s) for s, _ in reviewers}) < 2:
        raise NotProven("needs two reviewers from different model families")
    verdicts, backing = [], set()
    for i, ev in evs:
        vs = independent(reviewers, 2, lambda s, p, ev=ev: _verdict(p, text, ev))
        verdicts.append({"evidence": i + 1, "by": ev["by"], "verdicts": vs})
        if any(v["verdict"] == "contradicts" for v in vs):
            raise NotProven(f"result {i + 1} on #{eid} (by {ev['by']}) contradicts it: {vs}")
        if all(v["verdict"] == "supports" for v in vs):
            backing.add(ev["by"])
    if len(backing) < MIN_SUBMITTERS:
        raise NotProven(f"both reviewers agree it is supported by results from {len(backing)} person(s); "
                        f"{MIN_SUBMITTERS} are needed")
    links = {"experiment": x["id"], "simulations": [s["id"] for s in x.get("simulations") or []],
             "evidence": [v["evidence"] for v in verdicts], "replications": list(x.get("replications") or []),
             "by": sorted(backing) + sorted({v["reviewer"] for r in verdicts for v in r["verdicts"]})}
    return {"experiment": x["id"], "submitters": sorted(backing), "reviews": verdicts}, links


def prove(subject: str, text: str, *, kind: str, by: str, field: str = "knowledge", check: dict | None = None,
          claim: dict | None = None, reviewers=None, store: Path = STORE) -> dict:
    """Add a fact to a subject's knowledge repository - only if its proof checks out (raises NotProven otherwise).

    claim: {"entity": slug, "id": "c3"} - the entity's unproven claim this settles (it is then marked proven, linked).
    """
    from . import entities
    text = str(text or "").strip()
    if not text:
        raise NotProven("an empty fact")
    if field not in FIELDS:
        raise NotProven(f"a fact is one of {FIELDS}")
    if kind not in PROVABLE:
        raise NotProven(f"a proof is one of {PROVABLE} (reference values come only from lab/constants.py)")
    check = dict(check or {})
    links = {"by": [by]}
    if kind == "computed":
        proof = _check_computed(check)
    elif kind == "replicated":
        proof, more = _check_replicated(text, check, reviewers, store)
        links.update(more)
        links["by"] = [by] + more["by"]
    else:   # creator
        if by != "creator":
            raise NotProven("only the creator can approve a fact by hand")
        proof = {"approved_by": "creator", "note": str(check.get("note", ""))[:800]}
    if claim:
        links["claim"] = {"entity": claim["entity"], "id": claim["id"]}
    with entities._locked(store):
        rec = _read(subject, store)
        if any(f["text"] == text and f["status"] == "current" for f in rec["facts"]):
            raise NotProven("already a proven fact")
        fact = {"id": f"{subject}-f{len(rec['facts']) + 1}", "subject": subject, "field": field, "text": text[:800],
                "kind": kind, "proof": proof, "links": links, "at": _now(), "status": "current"}
        rec["facts"].append(fact)
        entities._write(_kpath(subject, store), rec)
    if claim:
        entities.settle_claim(claim["entity"], claim["id"], fact["id"], store=store)
    if links.get("experiment"):
        entities.link_knowledge(links["experiment"], fact["id"], store=store)
    return fact


def retire(subject: str, fact_id: str, *, by: str, reason: str, replaced_by: str | None = None,
           store: Path = STORE) -> dict:
    """A fact shown wrong is never deleted: it is marked superseded, with who, why and what replaced it."""
    from . import entities
    if by != "creator" and not replaced_by:
        raise NotProven("only the creator retires a fact without a proven replacement")
    with entities._locked(store):
        rec = _read(subject, store)
        hit = [f for f in rec["facts"] if f["id"] == fact_id]
        if not hit:
            raise KeyError(fact_id)
        hit[0].update(status="superseded", retired={"by": by, "reason": reason[:500], "at": _now(),
                                                    "replaced_by": replaced_by})
        entities._write(_kpath(subject, store), rec)
    return hit[0]
