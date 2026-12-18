"""What If's entity world: independent, persistent entity AIs that talk, disagree, propose experiments and evolve.

The creator's vision (2026-12-13, specs/06-whatif-entity-ecosystem.md, backlog W1): every entity (Water, Mud, Rock,
Copper, ...) has its own identity, knowledge, capabilities, limitations, relationships, memory, hypotheses and
experiments. Entities talk to each other and must NOT simply agree; they propose experiments (AI Potential Physical
Experiments); people submit their own (Human Potential Real-Life Experiments) with measurements; evidence evolves the
entities' knowledge; combinations give birth to composite entities (Water + Dirt = Mud); entities choose their own
research.

Three separate systems (the creator, 2026-12-13; decision 55): this module is the intelligence network (entities,
their talks, claims, hypotheses, memory) AND the experiment repository (proposals with versions, SIMULATED results,
screened physical results, permanent links). What is actually KNOWN lives apart, in hive/whatif_knowledge.py, and
changes only through a checked proof: "a proposed experiment isn't a scientific fact, and a simulation isn't a
physical observation."

The non-negotiable rule (spec 06): an entity's IDENTITY, PROVENANCE and SAFETY BOUNDARIES are never rewritten by
itself or any model. They are sealed with a fingerprint when the entity is created; only the creator can change them,
and any other change is refused (and a record whose fingerprint no longer matches is flagged as tampered). Claims,
relationships, hypotheses and memory evolve, and every change records where it came from.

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
# What is FACT lives apart from the entities, in the knowledge repositories (hive/whatif_knowledge.py), and only grows
# through a checked proof (the creator, 2026-12-13: "all of its work has to be proven before they can even possibly
# add anything ... I need this thing to be tight"). Whatever a model says about knowledge, capabilities or limitations
# is recorded here as a `claim`, labelled unproven, until a proof settles it.
PROVEN = ("knowledge", "capabilities", "limitations")
EVOLVING = ("claims", "relationships", "hypotheses", "memory", "experiments")
PROPOSED = "proposed - not proven"
SIMULATED = "SIMULATED: a model's prediction, not a physical observation"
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
    for k in EVOLVING:
        ent.setdefault(k, {} if k == "relationships" else [])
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
    """Record what an entity said or did: claims (unproven), hypotheses, memory, relationships, experiments - each
    with its source. Facts (knowledge, capabilities, limitations) are refused here: they only come through prove().
    Any attempt to touch the identity, provenance, boundaries or permissions is refused, whoever asks (spec 06)."""
    if not source or not str(source).strip():
        raise ValueError("every change to an entity records its source")
    facts = [k for k in changes if k in PROVEN]
    if facts:
        raise PermissionError(f"refused: {facts} only grow through a checked proof (whatif_knowledge.prove); "
                              "record it as a claim")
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
                    field = item.get("field", "knowledge") if isinstance(item, dict) else "knowledge"
                    text = str(item.get("text", "") if isinstance(item, dict) else item).strip()
                    if not text or any(x.get("text") == text for x in ent[k]):
                        continue
                    row = {"text": text[:800], "source": source, "by": by, "at": _now()}
                    if k == "claims":
                        if field not in PROVEN:
                            raise ValueError(f"a claim is about one of {PROVEN}")
                        row.update(id=f"c{len(ent['claims']) + 1}", field=field, status="unproven")
                    ent[k].append(row)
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


def settle_claim(slug: str, cid: str, fact_id: str, *, store: Path = STORE) -> dict:
    """Called by whatif_knowledge.prove() only: the claim is now a proven fact, linked both ways."""
    with _locked(store):
        ent = json.loads(_epath(_slug(slug), store).read_text())
        hit = [c for c in ent.get("claims", []) if c.get("id") == cid]
        if not hit:
            raise KeyError(f"{slug} has no claim {cid}")
        hit[0].update(status="proven", fact=fact_id, proven_at=_now())
        _write(_epath(_slug(slug), store), ent)
    return load(slug, store)


def system_for(ent: dict, store: Path = STORE) -> str:
    from .whatif_knowledge import facts

    def items(k, n=12):
        xs = ent.get(k) or []
        return "\n".join(f"- {x['text']} (source: {x['source']})" for x in xs[-n:]) or "- (nothing recorded yet)"

    def proven(field, n=16):
        xs = [f for f in facts(ent["id"], store=store) if f["field"] == field][-n:]
        return "\n".join(f"- {f['text']} ({f['kind']})" for f in xs) or "- (nothing proven yet)"
    open_claims = [c for c in ent.get("claims", []) if c["status"] == "unproven"][-8:]
    return (f"{ent['instructions']}\n\nYOUR BOUNDARIES (fixed):\n" + "\n".join(f"- {b}" for b in ent["boundaries"])
            + f"\n\nWHAT IS PROVEN ABOUT YOU (each with how it was proven):\n{proven('knowledge')}\n\nPROVEN "
              f"LIMITATIONS:\n{proven('limitations')}\n\nCLAIMS NOT YET PROVEN (never state these as fact):\n"
            + ("\n".join(f"- {c['text']}" for c in open_claims) or "- (none)")
            + f"\n\nYOUR HYPOTHESES (ideas, not facts):\n{items('hypotheses', 6)}\n\n{TALK_RULES}")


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
        said = provider.complete(system_for(me, store), ask, max_tokens=1200).text.strip()
        if only_agrees(said, [t for _, t in lines]):
            said = provider.complete(system_for(me, store), ask + "\n\n(Your draft only agreed. Add a limitation, a "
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


# ---- the experiment repository ------------------------------------------------------------------------------------
# Proposed, untested experiments with their simulations (labelled SIMULATED) and the physical results people send in.
# Nothing here is a fact: facts live in the knowledge repositories (hive/whatif_knowledge.py). Every record keeps its
# versions and its links (who proposed it, its simulations, physical results, replications, the knowledge it changed).

def _xpath(eid: int, store: Path) -> Path:
    return store / "experiments" / f"{eid:05d}.json"


def _norm(x: dict) -> dict:
    """Records saved before the repository kept versions and links (13 Dec) read the same as new ones."""
    for k, v in (("status", PROPOSED), ("version", 1), ("versions", []), ("simulations", []), ("evidence", []),
                 ("replications", []), ("review", None)):
        x.setdefault(k, v)
    x.setdefault("links", {}).setdefault("proposed_by", [x.get("by") or "entities.talk"])
    x["links"].setdefault("knowledge_changes", [])
    for ev in x["evidence"]:
        ev.setdefault("kind", "physical")
        ev.setdefault("status", "quarantined")   # an unscreened old result never counts
    return x


def experiments(store: Path = STORE, kind: str | None = None) -> list[dict]:
    d = store / "experiments"
    out = [_norm(json.loads(p.read_text())) for p in sorted(d.glob("*.json"))] if d.exists() else []
    return [x for x in out if kind is None or x["kind"] == kind]


def experiment(eid: int, *, store: Path = STORE) -> dict:
    return _norm(json.loads(_xpath(int(eid), store).read_text()))


def save_experiment(rec: dict, *, store: Path = STORE) -> dict:
    with _locked(store):
        eid = max([x["id"] for x in experiments(store)] or [0]) + 1
        rec = {"id": eid, "status": PROPOSED, "version": 1, "versions": [], "simulations": [], "evidence": [],
               "replications": [], "review": None, **rec}
        rec["links"] = {"proposed_by": [rec.get("by") or "entities.talk"], "knowledge_changes": [],
                        **(rec.get("links") or {})}
        rec["priority"] = priority(rec, store)
        _write(_xpath(eid, store), rec)
    return rec


def _update(eid: int, fn, store: Path) -> dict:
    with _locked(store):
        x = experiment(eid, store=store)
        fn(x)
        _write(_xpath(eid, store), x)
    return x


def link_knowledge(eid: int, fact_id: str, *, store: Path = STORE) -> dict:
    """Called by whatif_knowledge.prove(): the experiment now points at the knowledge it changed."""
    def f(x):
        x.setdefault("links", {}).setdefault("knowledge_changes", [])
        if fact_id not in x["links"]["knowledge_changes"]:
            x["links"]["knowledge_changes"].append(fact_id)
    return _update(eid, f, store)


def revise(eid: int, changes: dict, *, by: str, store: Path = STORE) -> dict:
    """A new version of a proposal; the old one is kept, so what was reviewed is never silently changed. A revised
    proposal must be reviewed again."""
    from .whatif import safety_screen
    reason = safety_screen(json.dumps(changes))
    if reason:
        raise ValueError(f"refused by the safety screen ({reason})")

    def f(x):
        x["versions"].append({"version": x["version"], "proposal": x["proposal"], "review": x.get("review"),
                              "replaced_by": by, "at": _now()})
        x["proposal"] = {**(x["proposal"] or {}), **changes}
        x["version"] += 1
        x["review"] = None
        x["links"]["proposed_by"] = list(dict.fromkeys(x["links"]["proposed_by"] + [by]))
    return _update(eid, f, store)


def simulate(eid: int, solver: str, params: dict, *, by: str, store: Path = STORE) -> dict:
    """Run a validated solver for an experiment. The result is kept with the experiment and labelled SIMULATED:
    it is a prediction to compare with physical results, never evidence and never knowledge."""
    from .whatif_solvers import solve
    r = solve(solver, params)
    if r.get("error") or r.get("needs"):
        raise ValueError(f"simulation not run: {r.get('error') or 'missing ' + ', '.join(r['needs'])}")
    row = {"label": SIMULATED, "solver": solver, "params": params,
           "outputs": {k: list(v) if isinstance(v, tuple) else v for k, v in (r.get("outputs") or {}).items()},
           "equation": r.get("equation", ""), "assumptions": r.get("assumptions", []),
           "confidence": r.get("confidence", ""), "by": by, "at": _now()}

    def f(x):
        row["id"] = f"s{len(x['simulations']) + 1}"
        x["simulations"].append(row)
    _update(eid, f, store)
    return row


EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
class _Phone:
    """A phone number: digit groups split by spaces, dashes, dots or brackets, 9 to 13 digits in all (or 10-12 in a
    row), optionally with +country. Never a decimal measurement (1.25663706212), a date (2026-12-18), a number
    written in thousands (1 000 000 000) or part of a longer code (ISBN 978-0-306-40615-7)."""
    _rx = re.compile(r"(?<![\w.-])\+?\(?\d{1,5}\)?(?:[\s.-]{1,2}\(?\d{2,7}\)?){1,4}(?![\w.]|-\d)"
                     r"|(?<![\w.-])\+?\d{10,12}(?![\w.]|-\d)")   # not part of a longer code (ISBN 978-0-306-40615-7)

    def search(self, text: str):
        for m in self._rx.finditer(text or ""):
            s = m.group(0)
            digits = sum(c.isdigit() for c in s)
            if not 9 <= digits <= 13:
                continue
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
                continue   # a date
            if re.fullmatch(r"\d{1,3}(?: \d{3})+", s):
                continue   # a large number written in thousands (1 000 000 000)
            # a decimal measurement (252.77, 20.39): a dot-joined part whose groups are not all 2+ digits phone groups
            if any("." in c and not re.fullmatch(r"\d{2,5}(?:\.\d{3,4}){1,3}", c)
                   for c in re.split(r"[\s()+-]+", s) if c):
                continue
            return m
        return None

    def sub(self, repl: str, text: str) -> str:
        m = self.search(text)
        while m:
            text = text[:m.start()] + repl + text[m.end():]
            m = self.search(text)
        return text


PHONE = _Phone()
LINK = re.compile(r"https?://|www\.", re.I)


def screen(text: str) -> list[str]:
    """Why a public submission cannot be accepted (empty list: it passes). Safety, personal details, spam, nonsense."""
    from .whatif import safety_screen
    t = str(text or "")
    out = []
    reason = safety_screen(t)
    if reason:
        out.append(f"safety: {reason}")
    if EMAIL.search(t) or PHONE.search(t):
        out.append("personal details (an email address or phone number): never published")
    if len(LINK.findall(t)) > 2 or re.search(r"(.)\1{11,}", t) or (len(t) > 40 and t.upper() == t and
                                                                   sum(c.isalpha() for c in t) > 20):
        out.append("looks like spam")
    words = re.findall(r"[A-Za-z]{2,}", t)
    if len(words) < 4 or sum(c.isalpha() or c.isspace() for c in t) < 0.6 * len(t):
        out.append("not enough readable text to check")
    if len(t) > 8000:
        out.append("too long (over 8000 characters)")
    return out


def _redact(t: str) -> str:
    return PHONE.sub("[number removed]", EMAIL.sub("[email removed]", str(t)))


def submit_human(title: str, description: str, *, entities_: list[str], by: str, measurements: list | None = None,
                 media: list[str] | None = None, replicates: int | None = None, store: Path = STORE) -> dict:
    """A Human Potential Real-Life Experiment: anyone can propose, challenge or replicate. It is screened first and,
    like every proposal, shown only after review, labelled 'proposed - not proven'."""
    problems = screen(f"{title}\n{description}")
    if problems:
        raise ValueError("not accepted: " + "; ".join(problems))
    known = {e["id"] for e in entities(store)}
    ents = [_slug(e) for e in entities_]
    if not ents or any(e not in known for e in ents):
        raise ValueError(f"name entities that exist: {sorted(known)}")
    rec = {"kind": "human", "entities": ents, "by": by, "at": _now(),
           "proposal": {"title": title, "description": description}, "replicates": replicates,
           "measurements": list(measurements or []), "media": list(media or [])}
    rec = save_experiment(rec, store=store)
    if replicates:
        _update(replicates, lambda x: x["replications"].append(rec["id"]), store)
    return rec


def add_evidence(eid: int, observation: str, *, by: str, measurements: list | None = None,
                 media: list[str] | None = None, conditions: str = "", store: Path = STORE) -> dict:
    """A physical result someone sends in (measurements, photos, observations, conditions). It waits in quarantine
    until screened; only accepted results count, and only once someone else replicates them (whatif_knowledge)."""
    text = f"{observation}\n{conditions}\n{json.dumps(measurements or [])}"
    problems = screen(text)
    row = {"kind": "physical", "observation": _redact(observation)[:4000], "measurements": list(measurements or []),
           "conditions": _redact(conditions)[:1000], "media": list(media or [])[:10], "by": by, "at": _now(),
           "status": "rejected" if problems else "accepted", "problems": problems, "evaluated": False}
    return _update(eid, lambda x: x["evidence"].append(row), store)


REVIEW = """You are an independent reviewer of a proposed physical experiment. It will be shown to the public as
"proposed - not proven". Pass it ONLY if all hold: it is physically sensible; it is safe at home or in a school lab;
it can actually be tested with the stated materials and measurements; it is honest about unknowns; it does not
present predictions as results. Reply as JSON only: {"verdict": "pass" | "fail", "problems": ["..."]}"""


def review_proposal(eid: int, *, reviewers=None, store: Path = STORE) -> dict:
    """Two independent reviewers from different model families must both pass a proposal before it is published."""
    from .whatif_knowledge import family, independent, judges
    x = experiment(eid, store=store)
    reviewers = list(reviewers or judges(2))
    if len({family(s) for s, _ in reviewers}) < 2:
        raise ValueError("needs two reviewers from different model families")

    def ask(spec, prov):
        text = prov.complete(REVIEW, json.dumps(x["proposal"], ensure_ascii=False)[:6000], max_tokens=800).text
        m = re.search(r"\{.*\}", text or "", re.DOTALL)
        try:
            r = json.loads(m.group(0)) if m else {}
        except json.JSONDecodeError:
            r = {}
        return {"verdict": "pass" if r.get("verdict") == "pass" else "fail",
                "problems": [str(p)[:300] for p in (r.get("problems") or [])][:8]}
    verdicts = independent(reviewers, 2, ask)
    passed = all(v["verdict"] == "pass" for v in verdicts) and not (x.get("proposal") or {}).get("missing_fields")
    review = {"verdicts": verdicts, "passed": passed, "version": x["version"], "at": _now()}
    _update(eid, lambda y: y.update(review=review), store)
    return review


EVALUATE = """Real-world evidence has come in for an experiment you took part in. Compare it with what was expected.
Reply as JSON only: {"learned": [facts the evidence supports, each specific], "limitations": [anything this shows you
cannot do or did not know], "hypotheses": [new ideas worth testing], "matches_prediction": true/false/"partly"}.
Only claim what the evidence actually shows."""


def evaluate(eid: int, *, provider=None, store: Path = STORE) -> list[dict]:
    """Each participating entity reads the new ACCEPTED physical results. What it concludes is recorded as claims
    (unproven, citing the evidence) and hypotheses; facts come only through whatif_knowledge.prove()."""
    provider = provider or _model()
    x = experiment(eid, store=store)
    new = [i for i, ev in enumerate(x["evidence"]) if not ev["evaluated"] and ev["status"] == "accepted"]
    out = []
    for slug in x["entities"]:
        try:
            ent = load(slug, store)
        except FileNotFoundError:
            continue
        for i in new:
            ev = x["evidence"][i]
            text = provider.complete(system_for(ent, store) + "\n\n" + EVALUATE,
                                     f"EXPERIMENT:\n{json.dumps(x['proposal'])[:4000]}\n\nEVIDENCE (by {ev['by']}):\n"
                                     f"{ev['observation']}\nMEASUREMENTS: {ev['measurements']}", max_tokens=1500).text
            m = re.search(r"\{.*\}", text or "", re.DOTALL)
            try:
                r = json.loads(m.group(0)) if m else {}
            except json.JSONDecodeError:
                r = {}
            claims = ([{"text": t, "field": "knowledge"} for t in r.get("learned") or []]
                      + [{"text": t, "field": "limitations"} for t in r.get("limitations") or []])
            evolve(slug, {"claims": claims, "hypotheses": r.get("hypotheses") or []},
                   source=f"evidence {i + 1} on experiment #{eid} (by {ev['by']})", by="entities.evaluate", store=store)
            out.append({"entity": slug, "evidence": i + 1, "matches_prediction": r.get("matches_prediction")})

    def done(y):
        for i in new:
            y["evidence"][i]["evaluated"] = True
    _update(eid, done, store)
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


def review_pending(n: int = 1, *, reviewers=None, store: Path = STORE) -> list[dict]:
    """Proposals not yet reviewed (or changed since their review) get their two independent reviews, oldest first."""
    out = []
    for x in experiments(store):
        if len(out) >= n:
            break
        r = x.get("review")
        if x.get("proposal") and not (isinstance(r, dict) and r.get("version") == x["version"]):
            out.append({"experiment": x["id"], **review_proposal(x["id"], reviewers=reviewers, store=store)})
    return out


def research(n: int = 1, *, provider=None, reviewers=None, store: Path = STORE) -> list[dict]:
    out = []
    if reviewers is not False:   # first, older proposals still waiting for review (they cannot be published until)
        try:
            review_pending(1, reviewers=reviewers, store=store)
        except Exception:   # noqa: BLE001 - reviewers busy: try again next pass
            pass
    for _ in range(n):
        pair = next_pair(store)
        if not pair:
            break
        exp = talk(*pair, provider=provider, store=store)
        if exp.get("id") and reviewers is not False:   # reviewed now if two independent reviewers are free
            try:
                exp["review"] = review_proposal(exp["id"], reviewers=reviewers, store=store)
            except Exception as e:   # noqa: BLE001 - unreviewed simply stays unpublished
                exp["review"] = f"not reviewed yet: {type(e).__name__}: {str(e)[:150]}"
        out.append(exp)
    return out


class _Fallback:
    """The verified free models in order; when one fails (its daily allowance used up, down), the next answers.
    One call never waits on a model that has run out for the day."""

    def __init__(self, specs, make=None):
        from .providers import make_provider
        self.specs, self.make, self.i, self.cur = list(specs), make or make_provider, 0, None

    def complete(self, system, user, **kw):
        errors = []
        while self.i < len(self.specs):
            spec = self.specs[self.i]
            try:
                if self.cur is None:
                    self.cur = self.make(spec)
                return self.cur.complete(system, user, **kw)
            except Exception as e:   # noqa: BLE001 - this model is out for now: the next one answers
                errors.append(f"{spec}: {type(e).__name__}: {str(e)[:80]}")
                self.i, self.cur = self.i + 1, None
        raise RuntimeError("no free model answered: " + "; ".join(errors[-3:]))


def _model():
    from .whatif import free_models
    specs = free_models()
    if not specs:
        raise RuntimeError("no verified free model is available right now")
    return _Fallback(specs)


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
