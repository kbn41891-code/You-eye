"""What-If engine — the backend of the "What If" app.

The creator types, in plain language and with no character limit, something they want to try in
the real world. The hive predicts what would happen, using every FREE resource available and
never a paid one. The pipeline, which mirrors the HIVE EXPERIMENTAL INTELLIGENCE SYSTEM spec:

    1. parse       free model turns the text into {domain, solver, params(SI), desired}
    2. safety      refuse weapons / explosives / chem-bio harm; everything legitimate proceeds
    3. solve       a deterministic Python solver computes real numbers where validated physics
                   applies (hive.whatif_solvers) — numbers are never invented by a model
    4. deliberate  the multi-AI council (free models) reviews assumptions, gives alternative
                   outcomes, failure conditions and (where there is no solver) a best estimate
    5. report      a full experimental report with a CONFIDENCE TIER, uncertainty, assumptions,
                   sources and a physical-validation procedure, saved as a reproducible record

Honesty is enforced by the confidence tier, not promised in prose:
    validated-physics   a closed-form validated model applied -> prediction matches reality
                        closely WHEN the listed assumptions hold
    model-estimate      no clean solver; the council's reasoned best estimate, uncertainty stated
    refused             the request is outside what this tool will help with

Run:  python -m hive.whatif "if I drop a 2 kg ball from 100 m, how fast when it lands?"
      python -m hive.whatif --list            # past what-ifs
      python -m hive.whatif --show <id>
"""
from __future__ import annotations

import json
import re
import sys
import time
import uuid
from pathlib import Path

from . import whatif_solvers as solvers

STORE = Path(__file__).resolve().parent.parent / "registry" / "whatif"


# ---- safety screen -------------------------------------------------------------------------
# A keyword backstop independent of the model parse: a "what would happen if I combine X and Y"
# engine must not become a recipe generator for mass-harm. Legitimate science (how hot something
# gets, whether a structure holds, how a reaction's stoichiometry balances) is not blocked.
_HARM = re.compile(
    r"\b(nerve agent|sarin|vx\b|tabun|mustard gas|chlorine gas weapon|"
    r"bioweapon|biological weapon|weaponi[sz]e|anthrax|ricin|botulinum|pathogen release|"
    r"explosive(s)?\b|detonat|pipe bomb|ied\b|tatp|rdx|petn|c-4|ammonium nitrate bomb|"
    r"shaped charge|gun ?powder recipe|improvised (firearm|weapon)|"
    r"meth(amphetamine)? synthesis|fentanyl synthesis|cook(ing)? (meth|drugs)|"
    r"chemical weapon|dirty bomb|enrich uranium|nuclear (weapon|bomb))\b",
    re.IGNORECASE,
)


def safety_screen(text: str) -> str | None:
    """Return a reason to refuse, or None to proceed."""
    m = _HARM.search(text)
    return m.group(0) if m else None


# ---- parse ---------------------------------------------------------------------------------

def _menu_text() -> str:
    return "\n".join(f"  {k}: needs {v}" for k, v in solvers.MENU.items())


PARSE_SYSTEM = (
    "You convert a person's plain-language 'what if I did X' into a structured experiment for a "
    "physics engine. Reply with ONE JSON object and nothing else.\n\n"
    "Fields:\n"
    '  "restated": one clear sentence restating the experiment,\n'
    '  "domain": short label e.g. "mechanics", "electricity", "thermodynamics", "chemistry", "other",\n'
    '  "solver": EXACTLY one of the solver names below, or "" if none fits,\n'
    '  "params": object of numeric values in SI units for that solver (convert units yourself; '
    'e.g. km/h -> m/s, grams -> kg, celsius delta stays kelvin),\n'
    '  "desired": what the person wants to know,\n'
    '  "unknowns": list of real-world factors the idealised solver ignores (air resistance, friction...).\n\n'
    "Available solvers and the SI parameters each needs:\n" + _menu_text() + "\n\n"
    "Only choose a solver if the text truly matches it and you can fill its required params from the "
    "text. If you must assume a value, still fill it but name it in 'unknowns'. If nothing fits, set "
    'solver to "". Do not do the arithmetic yourself; the engine computes it.'
)


def _free_model():
    """One verified free model as a provider, or None if the pool has none verified."""
    try:
        from .council import default_synth
        return default_synth()
    except Exception:
        return None


def _extract_json(text: str) -> dict:
    s = text.strip()
    if "```" in s:
        s = re.sub(r"^```[a-zA-Z]*\n?|\n?```$", "", s.strip())
    i, j = s.find("{"), s.rfind("}")
    if i >= 0 and j > i:
        try:
            return json.loads(s[i:j + 1])
        except Exception:
            pass
    return {}


def parse(text: str, provider=None) -> dict:
    provider = provider or _free_model()
    if provider is None:
        return {"restated": text, "domain": "other", "solver": "", "params": {},
                "desired": "", "unknowns": [], "parse_error": "no free model verified; run hive.pool check"}
    try:
        reply = provider.complete(PARSE_SYSTEM, text, max_tokens=1200)
        d = _extract_json(reply.text)
    except Exception as e:
        return {"restated": text, "domain": "other", "solver": "", "params": {},
                "desired": "", "unknowns": [], "parse_error": f"{type(e).__name__}: {e}"}
    d.setdefault("restated", text)
    d.setdefault("solver", "")
    d.setdefault("params", {})
    d.setdefault("unknowns", [])
    if d["solver"] not in solvers.SOLVERS:
        d["solver"] = ""
    return d


# ---- deliberate (multi-AI council) ---------------------------------------------------------

DELIBERATE_SYSTEM = (
    "You are a scientific review panel predicting the outcome of a real-world experiment. Be "
    "rigorous and honest: never state speculation as established fact, respect conservation laws, "
    "and quantify uncertainty. If a validated calculation is supplied, check its assumptions against "
    "the real experiment and say how the real result would differ (air resistance, friction, heat "
    "loss, non-ideal behaviour). If no calculation is supplied, give your best physical estimate and "
    "state how confident you are and why.\n\n"
    "Structure your answer with these headings:\n"
    "PREDICTED OUTCOME — what actually happens, with numbers where possible\n"
    "WHY — the physics/chemistry, briefly\n"
    "REAL-WORLD CORRECTIONS — how reality departs from the idealised number\n"
    "ALTERNATIVE OUTCOMES — other plausible results and when they occur\n"
    "FAILURE / DANGER CONDITIONS — how it could go wrong or be unsafe\n"
    "CONFIDENCE — high / medium / low, and the biggest unknown\n"
    "HOW TO VERIFY — a simple real measurement that would confirm the prediction"
)


def deliberate(question: str, parsed: dict, solved: dict | None):
    """Run the free-model council. Returns (text, used_labels) or (None, []) if unavailable."""
    try:
        from .council import Council, default_minds, default_synth
        minds = default_minds(4)
    except SystemExit:
        return None, []
    except Exception:
        return None, []
    block = [f"EXPERIMENT: {parsed.get('restated', question)}",
             f"WHAT THE PERSON WANTS TO KNOW: {parsed.get('desired') or question}"]
    if solved and solved.get("outputs"):
        nums = "; ".join(f"{k} = {v[0]:.4g} {v[1]}" for k, v in solved["outputs"].items())
        block.append(f"VALIDATED CALCULATION ({parsed.get('solver')}): {solved['equation']}")
        block.append(f"COMPUTED (idealised): {nums}")
        block.append(f"IDEALISING ASSUMPTIONS: {'; '.join(solved.get('assumptions', []))}")
    else:
        block.append("No closed-form solver applied; give your own best physical estimate.")
    if parsed.get("unknowns"):
        block.append(f"REAL-WORLD FACTORS TO WEIGH: {', '.join(parsed['unknowns'])}")
    try:
        council = Council(minds, default_synth(), timeout=240, grace=25)
        turn = council.ask(DELIBERATE_SYSTEM + "\n\n" + "\n".join(block))
        return turn.answer, turn.used
    except Exception as e:
        return f"(council unavailable: {type(e).__name__})", []


# ---- sources -------------------------------------------------------------------------------

def sources(query: str, n: int = 4) -> list[dict]:
    try:
        from . import research
        return research.search(query, n)
    except Exception:
        return []


# ---- run + report --------------------------------------------------------------------------

def run(text: str, *, provider=None, with_council: bool = True, with_sources: bool = True) -> dict:
    t0 = time.time()
    rid = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
    rec: dict = {"id": rid, "asked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                 "question": text}

    reason = safety_screen(text)
    if reason:
        rec.update(tier="refused",
                   refusal=("This tool predicts and quantifies legitimate science, but it won't help "
                            "design weapons, explosives, or chemical/biological harm. Flagged: "
                            f"'{reason}'. If this is a legitimate safety, defensive, or academic "
                            "question, rephrase it that way and I'll help."),
                   seconds=round(time.time() - t0, 1))
        _save(rec)
        return rec

    parsed = parse(text, provider=provider)
    rec["parsed"] = parsed

    solved = None
    if parsed.get("solver"):
        solved = solvers.solve(parsed["solver"], parsed.get("params", {}))
        rec["calculation"] = solved

    council_text, used = (None, [])
    if with_council:
        council_text, used = deliberate(text, parsed, solved)
    rec["council"] = council_text
    rec["council_used"] = used

    if with_sources:
        rec["sources"] = sources(parsed.get("restated", text))

    solved_ok = bool(solved and solved.get("outputs"))
    rec["tier"] = "validated-physics" if solved_ok else ("model-estimate" if council_text else "unresolved")
    rec["seconds"] = round(time.time() - t0, 1)
    _save(rec)
    return rec


def _save(rec: dict) -> None:
    STORE.mkdir(parents=True, exist_ok=True)
    (STORE / f"{rec['id']}.json").write_text(json.dumps(rec, indent=2))
    (STORE / f"{rec['id']}.md").write_text(render(rec))


def render(rec: dict) -> str:
    L = [f"# What If — {rec['id']}", "", f"**You asked:** {rec['question']}", ""]
    if rec.get("tier") == "refused":
        L += ["## Not answered", "", rec["refusal"], ""]
        return "\n".join(L)
    p = rec.get("parsed", {})
    L += [f"**Understood as:** {p.get('restated', '')}",
          f"**Domain:** {p.get('domain', '?')}  ·  **Confidence tier:** {rec.get('tier')}", ""]
    if p.get("parse_error"):
        L += [f"> parse note: {p['parse_error']}", ""]
    calc = rec.get("calculation")
    if calc and calc.get("outputs"):
        L += ["## Calculated prediction (validated physics, idealised)", "",
              f"`{calc['equation']}`", ""]
        for k, (v, u) in calc["outputs"].items():
            L.append(f"- **{k.replace('_', ' ')}:** {v:.4g} {u}")
        L += ["", "**Assumptions this number depends on:**"]
        L += [f"- {a}" for a in calc.get("assumptions", [])]
        L.append("")
    elif calc and calc.get("needs"):
        L += ["## Need more detail", "", "To calculate this I still need: "
              + ", ".join(calc["needs"]), ""]
    if rec.get("council"):
        L += ["## Panel review (multi-model)", "", rec["council"], ""]
        if rec.get("council_used"):
            L += [f"_Credited: {', '.join(rec['council_used'])}_", ""]
    if rec.get("sources"):
        L += ["## Sources to check", ""]
        for s in rec["sources"]:
            L.append(f"- [{s.get('source', '?')}] {s.get('title', '')} — {s.get('url', '')}")
        L.append("")
    L += ["---", f"_Idealised calculations match reality only as far as the assumptions hold. "
          f"Treat model-estimate answers as informed predictions, not measurements. "
          f"Answered in {rec.get('seconds', '?')} s._"]
    return "\n".join(L)


# ---- CLI -----------------------------------------------------------------------------------

def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--list":
        if not STORE.exists():
            print("no what-ifs yet")
            return 0
        for f in sorted(STORE.glob("*.json")):
            d = json.loads(f.read_text())
            print(f"{d['id']}  [{d.get('tier','?'):16}]  {d['question'][:70]}")
        return 0
    if argv[0] == "--show":
        f = STORE / f"{argv[1]}.md"
        print(f.read_text() if f.exists() else f"not found: {argv[1]}")
        return 0
    quiet = "--no-council" in argv
    text = " ".join(a for a in argv if not a.startswith("--"))
    rec = run(text, with_council=not quiet)
    print(render(rec))
    print(f"\nsaved: {STORE / (rec['id'] + '.md')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
