"""What If's entity world: independent, persistent entity AIs that talk, disagree, propose experiments and evolve.

The creator's vision (2026-12-13, specs/06-whatif-entity-ecosystem.md, backlog W1): every entity (Water, Mud, Rock,
Copper, ...) has its own identity, knowledge, capabilities, limitations, relationships, memory, hypotheses and
experiments. Entities talk to each other and must NOT simply agree; they propose experiments (AI Potential Physical
Experiments); people submit their own (Human Potential Real-Life Experiments) with measurements; evidence evolves the
entities' knowledge; combinations give birth to composite entities (Water + Dirt = Mud); entities choose their own
research.

The non-negotiable rule (spec 06): an entity's IDENTITY, PROVENANCE and SAFETY BOUNDARIES are never rewritten by
itself or any model. They are sealed with a fingerprint when the entity is created; only the creator can change them,
and any other change is refused (and a record whose fingerprint no longer matches is flagged as tampered). Knowledge,
capabilities, limitations, relationships, hypotheses and memory evolve, and every change records where it came from.

Writer: the runner (one entity conversation every pass, hive/runner.py). Claude sessions change the code, not these
files (CLAUDE.md rule 6: two writers to one file lost a runner pass on 2026-12-12).

Each entity is independent in identity and memory but shares free models for its thinking (spec 06 section 5): no
heavyweight model per entity. Numbers come from the validated solvers where one applies (hive/whatif_solvers.py);
everything passes the What-If safety screen (hive/whatif.py).

  python -m hive.entities list
  python -m hive.entities show water
  python -m hive.entities talk water mud            # a conversation and a proposed experiment
  python -m hive.entities research [--n 1]          # entities pick their own next investigation
  python -m hive.entities experiments
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "registry" / "whatif"
SEALED = ("name", "represents", "instructions", "boundaries", "provenance")   # identity: only the creator changes these
EVOLVING = ("knowledge", "capabilities", "limitations", "relationships", "hypotheses", "memory", "experiments")
BOUNDARIES = ("Never give instructions for weapons, explosives, or harm to people, animals or the environment.",
              "Say what is known, what is estimated and what is unknown; never present a guess as a result.",
              "Never change your own identity or give yourself new permissions.")
EXPERIMENT_FIELDS = ("title", "entities", "interaction", "reasoning", "expected_outcome", "alternative_outcomes",
                     "materials", "conditions_and_measurements", "cost_and_difficulty", "applications",
                     "unknowns_and_risks")

SEEDS = {   # what each first entity represents; their knowledge starts empty and grows with recorded sources
    "water": ("Water", "water (H2O): its molecular structure, physical properties, chemical behaviour, phase changes "
                       "and known interactions"),
    "mud": ("Mud", "mud: a mixture of water, mineral particles and organic matter; its composition, consistency, "
                   "moisture content, flow and cohesion"),
    "rock": ("Rock", "rock: solid mineral aggregates; their composition, hardness, strength, porosity and how they "
                     "form and weather"),
    "copper": ("Copper", "copper (Cu): a metal; its conductivity, malleability, corrosion and reactions"),
    "iron": ("Iron", "iron (Fe): a metal; its strength, magnetism, rusting, alloys and reactions"),
    "oxygen": ("Oxygen", "oxygen (O2): a reactive gas; oxidation, combustion support, respiration and solubility"),
    "hydrogen": ("Hydrogen", "hydrogen (H2): the lightest element; its flammability, diffusion, bonding and reactions"),
    "electricity": ("Electricity", "electricity: charge, current, voltage, resistance, and its effects on matter"),
    "magnetism": ("Magnetism", "magnetism: magnetic fields, magnetic materials, induction and forces between moving "
                               "charges"),
    "heat": ("Heat", "heat: thermal energy; temperature, conduction, convection, radiation and phase change"),
    "plants": ("Plants", "plants: photosynthesis, growth, water and nutrient uptake, and responses to their "
                         "surroundings"),
    "cells": ("Cells", "cells: the basic units of life; membranes, metabolism, division and signalling"),
    "organisms": ("Organisms", "living organisms: how they live, grow, reproduce, adapt and evolve"),
}


# ---- storage ------------------------------------------------------------------------------------------------------

def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _slug(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not s:
        raise ValueError("an entity needs a name")
    return s


@contextlib.contextmanager
def _locked(store: Path):
    store.mkdir(parents=True, exist_ok=True)
    with open(store / ".lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    tmp.replace(path)


def fingerprint(ent: dict) -> str:
    """The seal on an entity's identity: a hash of exactly the sealed fields."""
    return hashlib.sha256(json.dumps({k: ent.get(k) for k in SEALED}, sort_keys=True).encode()).hexdigest()


def _epath(slug: str, store: Path) -> Path:
    return store / "entities" / f"{slug}.json"


def load(slug: str, store: Path = STORE) -> dict:
    ent = json.loads(_epath(_slug(slug), store).read_text())
    ent["tampered"] = ent.get("seal") != fingerprint(ent)   # never trusted silently
    return ent


def entities(store: Path = STORE) -> list[dict]:
    d = store / "entities"
    return [load(p.stem, store) for p in sorted(d.glob("*.json"))] if d.exists() else []


def create(name: str, represents: str, *, by: str, parents: list[str] | None = None, how: str = "",
           store: Path = STORE) -> dict:
    """A new entity. Its identity is sealed now; it starts knowing nothing it has not been shown with a source."""
    slug = _slug(name)
    with _locked(store):
        if _epath(slug, store).exists():
            raise ValueError(f"entity {slug!r} already exists")
        ent = {"id": slug, "name": name, "represents": represents,
               "instructions": (f"I represent {represents}. I contribute what I know and what I can do, I say plainly "
                                "what I do not know, and I investigate what becomes possible through interactions "
                                "with other entities. I never simply agree: I add knowledge, name limits, and "
                                "challenge assumptions, including my own."),
               "boundaries": list(BOUNDARIES),
               "provenance": {"created": _now(), "by": by, "parents": list(parents or []), "how": how},
               **{k: [] for k in EVOLVING if k != "relationships"}, "relationships": {}}
        ent["seal"] = fingerprint(ent)
        _write(_epath(slug, store), ent)
    return load(slug, store)


def seed(store: Path = STORE) -> list[str]:
    """The first entities of the world (spec 06), created once."""
    made = []
    for slug, (name, rep) in SEEDS.items():
        if not _epath(slug, store).exists():
            create(name, rep, by="seed (spec 06)", store=store)
            made.append(slug)
    return made


def evolve(slug: str, changes: dict, *, source: str, by: str, store: Path = STORE) -> dict:
    """Add to what an entity knows. Only the evolving parts may change, each item with its source. Any attempt to
    touch the identity, provenance, boundaries or permissions is refused, whoever asks (spec 06's rule)."""
    if not source or not str(source).strip():
        raise ValueError("every change to an entity records its source")
    bad = [k for k in changes if k not in EVOLVING]
    if bad:
        raise PermissionError(f"refused: {bad} are not things an entity's knowledge can change "
                              f"(identity, provenance and boundaries are sealed; only the creator can change them)")
    with _locked(store):
        ent = load(slug, store)
        if ent["tampered"]:
            raise PermissionError(f"entity {slug!r} failed its identity check: nothing is added until the creator "
                                  "has looked at it")
        for k, v in changes.items():
            if k == "relationships":
                for other, note in dict(v).items():
                    ent["relationships"].setdefault(other, []).append({"note": str(note)[:600], "source": source,
                                                                       "by": by, "at": _now()})
            else:
                for item in (v if isinstance(v, list) else [v]):
                    text = str(item).strip()
                    if text and not any(x.get("text") == text for x in ent[k]):
                        ent[k].append({"text": text[:800], "source": source, "by": by, "at": _now()})
        ent.pop("tampered", None)
        _write(_epath(slug, store), ent)
    return load(slug, store)


def change_identity(slug: str, changes: dict, *, by: str, reason: str, store: Path = STORE) -> dict:
    """The ONLY way an entity's identity changes: by the creator, with a reason, and recorded."""
    if by != "creator":
        raise PermissionError("only the creator can change an entity's identity, provenance or boundaries")
    if not reason.strip() or not set(changes) <= set(SEALED) - {"provenance"}:
        raise ValueError(f"give a reason, and change only {[k for k in SEALED if k != 'provenance']}")
    with _locked(store):
        ent = json.loads(_epath(_slug(slug), store).read_text())
        ent.update(changes)
        ent["provenance"].setdefault("identity_changes", []).append({"by": "creator", "at": _now(), "reason": reason,
                                                                    "fields": sorted(changes)})
        ent["seal"] = fingerprint(ent)
        _write(_epath(slug, store), ent)
    return load(slug, store)


# ---- talking ------------------------------------------------------------------------------------------------------
TALK_RULES = """You are speaking with another entity in the What If world. Speak as yourself (first person), in at most
120 words. Every turn must ADD something: a property or capability of yours that matters here, a limitation, a
challenge to what the other said (or to your own earlier claim), or a concrete combination to investigate. Never just
agree. Mark anything uncertain as uncertain. Never give instructions for anything dangerous."""

AGREEING = re.compile(r"^\W*(yes|yeah|agreed|i agree|exactly|absolutely|that'?s right|good point|great idea|indeed|"
                      r"you'?re right|sounds good)\b", re.IGNORECASE)


def system_for(ent: dict) -> str:
    def items(k, n=12):
        xs = ent.get(k) or []
        return "\n".join(f"- {x['text']} (source: {x['source']})" for x in xs[-n:]) or "- (nothing recorded yet)"
    return (f"{ent['instructions']}\n\nYOUR BOUNDARIES (fixed):\n" + "\n".join(f"- {b}" for b in ent["boundaries"])
            + f"\n\nWHAT YOU HAVE LEARNED (with sources):\n{items('knowledge')}\n\nYOUR KNOWN LIMITATIONS:\n"
              f"{items('limitations')}\n\nYOUR HYPOTHESES:\n{items('hypotheses', 6)}\n\n{TALK_RULES}")


def _content(s: str) -> set:
    return {w for w in re.findall(r"[a-z]{4,}", s.lower())}


def only_agrees(turn: str, before: list[str]) -> bool:
    """A turn that opens by agreeing and adds almost nothing new is not a contribution."""
    seen = set().union(*(_content(t) for t in before)) if before else set()
    new = _content(turn) - seen
    return (bool(AGREEING.match(turn)) and len(new) < 6) or len(new) < 3


def talk(a: str, b: str, *, provider=None, turns: int = 6, store: Path = STORE) -> dict:
    """Two entities talk, alternating, each from its own identity and memory; a turn that only agrees is sent back
    once to add something. Then they write a joint proposal (an AI Potential Physical Experiment)."""
    from .whatif import safety_screen
    ea, eb = load(a, store), load(b, store)
    for e in (ea, eb):
        if e["tampered"]:
            raise PermissionError(f"entity {e['id']!r} failed its identity check")
    provider = provider or _model()
    lines: list[tuple[str, str]] = []
    for i in range(turns):
        me, other = (ea, eb) if i % 2 == 0 else (eb, ea)
        convo = "\n".join(f"{n}: {t}" for n, t in lines) or "(you speak first)"
        ask = (f"You are talking with {other['name']} ({other['represents']}).\n\nTHE CONVERSATION SO FAR:\n{convo}\n\n"
               f"Your turn, {me['name']}:")
        said = provider.complete(system_for(me), ask, max_tokens=1200).text.strip()
        if only_agrees(said, [t for _, t in lines]):
            said = provider.complete(system_for(me), ask + "\n\n(Your draft only agreed. Add a limitation, a "
                                     "challenge, or a new property instead.)", max_tokens=1200).text.strip()
        lines.append((me["name"], said))
    transcript = "\n".join(f"{n}: {t}" for n, t in lines)
    proposal = propose(ea, eb, transcript, provider=provider)
    reason = safety_screen(transcript + json.dumps(proposal))
    rec = {"kind": "ai", "entities": [ea["id"], eb["id"]], "transcript": lines, "proposal": None if reason else proposal,
           "refused": reason, "at": _now()}
    exp = save_experiment(rec, store=store) if not reason else rec
    if not reason:
        for e, o in ((ea, eb), (eb, ea)):
            evolve(e["id"], {"memory": f"talked with {o['name']}: experiment #{exp['id']} proposed",
                             "relationships": {o["id"]: proposal.get("interaction", "")},
                             "experiments": f"#{exp['id']}: {proposal.get('title', '')}"},
                   source=f"conversation, experiment #{exp['id']}", by="entities.talk", store=store)
    return exp


PROPOSAL = """From the conversation, write ONE experiment the two entities believe has the greatest potential, as JSON
with exactly these keys: title, entities (list of names), interaction, reasoning, expected_outcome,
alternative_outcomes (list), materials (list), conditions_and_measurements (list), cost_and_difficulty, applications
(list), unknowns_and_risks (list). It must be safe to try at home or in a school lab. Say what is uncertain.
Reply with the JSON only."""


def propose(ea: dict, eb: dict, transcript: str, *, provider=None) -> dict:
    provider = provider or _model()
    text = provider.complete(PROPOSAL, f"ENTITIES: {ea['name']} and {eb['name']}\n\nCONVERSATION:\n{transcript}",
                             max_tokens=2500).text
    m = re.search(r"\{.*\}", text or "", re.DOTALL)
    try:
        p = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        p = {}
    missing = [k for k in EXPERIMENT_FIELDS if not p.get(k)]
    p["missing_fields"] = missing   # said, never hidden: an incomplete proposal is shown as incomplete
    return p


# ---- the experiment exchange --------------------------------------------------------------------------------------

def _xpath(eid: int, store: Path) -> Path:
    return store / "experiments" / f"{eid:05d}.json"


def experiments(store: Path = STORE, kind: str | None = None) -> list[dict]:
    d = store / "experiments"
    out = [json.loads(p.read_text()) for p in sorted(d.glob("*.json"))] if d.exists() else []
    return [x for x in out if kind is None or x["kind"] == kind]


def save_experiment(rec: dict, *, store: Path = STORE) -> dict:
    with _locked(store):
        eid = max([x["id"] for x in experiments(store)] or [0]) + 1
        rec = {"id": eid, "evidence": [], "replications": [], **rec}
        rec["priority"] = priority(rec, store)
        _write(_xpath(eid, store), rec)
    return rec


def submit_human(title: str, description: str, *, entities_: list[str], by: str, measurements: list | None = None,
                 media: list[str] | None = None, replicates: int | None = None, store: Path = STORE) -> dict:
    """A Human Potential Real-Life Experiment: anyone can propose, challenge, replicate, and attach observations."""
    from .whatif import safety_screen
    reason = safety_screen(f"{title}\n{description}")
    if reason:
        raise ValueError(f"refused by the safety screen ({reason})")
    rec = {"kind": "human", "entities": [_slug(e) for e in entities_], "by": by, "at": _now(),
           "proposal": {"title": title, "description": description}, "replicates": replicates,
           "measurements": list(measurements or []), "media": list(media or [])}
    rec = save_experiment(rec, store=store)
    if replicates:
        with _locked(store):
            orig = json.loads(_xpath(replicates, store).read_text())
            orig["replications"].append(rec["id"])
            _write(_xpath(replicates, store), orig)
    return rec


def add_evidence(eid: int, observation: str, *, by: str, measurements: list | None = None,
                 media: list[str] | None = None, store: Path = STORE) -> dict:
    with _locked(store):
        x = json.loads(_xpath(eid, store).read_text())
        x["evidence"].append({"observation": observation, "measurements": list(measurements or []),
                              "media": list(media or []), "by": by, "at": _now(), "evaluated": False})
        _write(_xpath(eid, store), x)
    return x


EVALUATE = """Real-world evidence has come in for an experiment you took part in. Compare it with what was expected.
Reply as JSON only: {"learned": [facts the evidence supports, each specific], "limitations": [anything this shows you
cannot do or did not know], "hypotheses": [new ideas worth testing], "matches_prediction": true/false/"partly"}.
Only claim what the evidence actually shows."""


def evaluate(eid: int, *, provider=None, store: Path = STORE) -> list[dict]:
    """Each participating entity reads the new evidence and its knowledge evolves, each fact citing the evidence.
    Its identity never changes here (evolve() refuses that)."""
    provider = provider or _model()
    x = json.loads(_xpath(eid, store).read_text())
    new = [i for i, ev in enumerate(x["evidence"]) if not ev["evaluated"]]
    out = []
    for slug in x["entities"]:
        try:
            ent = load(slug, store)
        except FileNotFoundError:
            continue
        for i in new:
            ev = x["evidence"][i]
            text = provider.complete(system_for(ent) + "\n\n" + EVALUATE,
                                     f"EXPERIMENT:\n{json.dumps(x['proposal'])[:4000]}\n\nEVIDENCE (by {ev['by']}):\n"
                                     f"{ev['observation']}\nMEASUREMENTS: {ev['measurements']}", max_tokens=1500).text
            m = re.search(r"\{.*\}", text or "", re.DOTALL)
            try:
                r = json.loads(m.group(0)) if m else {}
            except json.JSONDecodeError:
                r = {}
            evolve(slug, {"knowledge": r.get("learned") or [], "limitations": r.get("limitations") or [],
                          "hypotheses": r.get("hypotheses") or []},
                   source=f"evidence {i + 1} on experiment #{eid} (by {ev['by']})", by="entities.evaluate", store=store)
            out.append({"entity": slug, "evidence": i + 1, "matches_prediction": r.get("matches_prediction")})
    with _locked(store):
        x = json.loads(_xpath(eid, store).read_text())
        for i in new:
            x["evidence"][i]["evaluated"] = True
        _write(_xpath(eid, store), x)
    return out


def combine(a: str, b: str, name: str, *, how: str, by: str, store: Path = STORE) -> dict:
    """A composite entity born from two others (Water + Dirt = Mud), with its parents recorded and its own sealed
    identity. It inherits nothing unproven: it starts with its parents' names as relationships only."""
    ea, eb = load(a, store), load(b, store)
    ent = create(name, f"{name.lower()}, formed from {ea['name'].lower()} and {eb['name'].lower()} ({how})", by=by,
                 parents=[ea["id"], eb["id"]], how=how, store=store)
    return evolve(ent["id"], {"relationships": {ea["id"]: f"parent ({how})", eb["id"]: f"parent ({how})"}},
                  source=f"created from {ea['id']} + {eb['id']}", by=by, store=store)


# ---- priorities and the entities' own research ---------------------------------------------------------------------

def priority(rec: dict, store: Path = STORE) -> dict:
    """How promising a proposal is, from things that can be checked (novelty, testability, cost, completeness), each
    part shown, so the ranking is never a black box. Plausibility comes from the evidence once people test it."""
    p = rec.get("proposal") or {}
    pair = sorted(rec.get("entities") or [])
    before = [x for x in experiments(store) if sorted(x.get("entities") or []) == pair and x.get("id") != rec.get("id")]
    novelty = 1.0 if not before else round(1 / (1 + len(before)), 2)
    testable = round(min(1.0, (len(p.get("conditions_and_measurements") or []) + len(p.get("materials") or [])) / 6), 2)
    cost = str(p.get("cost_and_difficulty", "")).lower()
    cheap = 1.0 if re.search(r"\b(low|cheap|easy|simple|household|home)\b", cost) else 0.5 if cost else 0.3
    complete = round(1 - len(p.get("missing_fields") or []) / len(EXPERIMENT_FIELDS), 2) if rec["kind"] == "ai" else 1.0
    return {"score": round((novelty + testable + cheap + complete) / 4, 3), "novelty": novelty, "testability": testable,
            "low_cost": cheap, "complete": complete}


def next_pair(store: Path = STORE) -> tuple[str, str] | None:
    """The entities choose their own next investigation: the pairing never explored yet that the entity with the
    fewest conversations would start (no human question needed)."""
    ents = [e for e in entities(store) if not e["tampered"]]
    done = {tuple(sorted(x["entities"])) for x in experiments(store) if len(x.get("entities") or []) == 2}
    ents.sort(key=lambda e: (len(e["memory"]), e["id"]))
    for e in ents:
        for o in ents:
            if o["id"] != e["id"] and tuple(sorted((e["id"], o["id"]))) not in done:
                return e["id"], o["id"]
    return None


def research(n: int = 1, *, provider=None, store: Path = STORE) -> list[dict]:
    out = []
    for _ in range(n):
        pair = next_pair(store)
        if not pair:
            break
        out.append(talk(*pair, provider=provider, store=store))
    return out


def _model():
    from .whatif import _free_model
    p = _free_model()
    if p is None:
        raise RuntimeError("no verified free model is available right now")
    return p


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m hive.entities")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("list")
    s = sub.add_parser("show"); s.add_argument("id")
    t = sub.add_parser("talk"); t.add_argument("a"); t.add_argument("b"); t.add_argument("--turns", type=int, default=6)
    t.add_argument("--model", help="a free model spec, e.g. gemini:gemini-3.5-flash-lite (default: a fast verified one)")
    r = sub.add_parser("research"); r.add_argument("--n", type=int, default=1)
    sub.add_parser("experiments")
    sub.add_parser("seed")
    a = ap.parse_args(argv)
    if a.cmd == "seed":
        print(json.dumps(seed()))
    elif a.cmd == "show":
        print(json.dumps(load(a.id), indent=1, ensure_ascii=False))
    elif a.cmd == "talk":
        from .providers import make_provider
        x = talk(a.a, a.b, turns=a.turns, provider=make_provider(a.model) if a.model else None)
        print(json.dumps(x, indent=1, ensure_ascii=False))
    elif a.cmd == "research":
        for x in research(a.n):
            print(f"#{x.get('id')}: {x['entities']} -> {(x.get('proposal') or {}).get('title') or x.get('refused')}")
    elif a.cmd == "experiments":
        for x in experiments():
            print(f"#{x['id']} [{x['kind']}] {x['entities']} {(x.get('proposal') or {}).get('title', '')} "
                  f"(priority {x['priority']['score']})")
    else:
        for e in entities():
            print(f"{e['id']}: {e['represents'][:70]}  knowledge {len(e['knowledge'])}, experiments "
                  f"{len(e['experiments'])}{'  TAMPERED' if e['tampered'] else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
