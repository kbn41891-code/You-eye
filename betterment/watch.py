"""Literature watch: every entity learns from each new paper that names it.

Specification: IV (each entity has "a dedicated responsibility for understanding itself"), X (the
network expands from scientific publications; claims keep their classification), addendum 1.2 §2 (an
entity "may monitor information ... relevant to the entity it represents", flag contradictions and
possible new properties, and keep them as clearly marked provisional notes: never "silently promote"
them into established knowledge). The creator's description: each entity's "job is to know everything
... through keyword searches anytime its name comes up" in scientific study.

How it works:
  1. watch: search INSPIRE-HEP (the particle-physics literature database) for papers with the entity's
     name in the title, and save every paper found (title, abstract, identifiers) as a snapshot under
     data/watch/inspire/. Only metadata and abstracts are kept, and nothing runs between watches.
  2. read: a shared team model reads the new abstracts *as that entity* (its card's instructions) and
     notes what each paper says about it: values of its properties, limits, new relationships. Every
     note must quote the abstract; the quote is checked word for word. Notes are saved under
     data/watch/readings/.
  3. build: mentions and notes are loaded into the store as *leads* (never observations). A lead is a
     research task: it counts toward no status until its value is taken from the paper into a source
     snapshot and checked like any other observation.

    python3 -m betterment watch [--since 2026-01-01]
    python3 -m betterment read [--member gpt-oss-20b] [--requests 20]
"""
from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

INSPIRE = "https://inspirehep.net/api/literature"
UA = {"User-Agent": "betterment-watch/0.1"}

# Watch groups: who listens for which names. A particle and its antiparticle share a watch when papers
# rarely name the antiparticle on its own (CPT: they have the same mass and lifetime); both receive the
# notes. The positron is named often, so it keeps its own watch.
GROUPS = {
    "up-quark": (["up-quark", "up-antiquark"], ["up quark", "up antiquark"]),
    "down-quark": (["down-quark", "down-antiquark"], ["down quark", "down antiquark"]),
    "strange-quark": (["strange-quark", "strange-antiquark"], ["strange quark", "strange antiquark"]),
    "charm-quark": (["charm-quark", "charm-antiquark"], ["charm quark", "charm antiquark"]),
    "bottom-quark": (["bottom-quark", "bottom-antiquark"], ["bottom quark", "beauty quark", "bottom antiquark"]),
    "top-quark": (["top-quark", "top-antiquark"], ["top quark", "top antiquark"]),
    "electron": (["electron"], ["electron"]),
    "positron": (["positron"], ["positron"]),
    "muon": (["muon", "antimuon"], ["muon", "antimuon"]),
    "tau": (["tau", "antitau"], ["tau lepton", "tau leptons", "tau decay", "tau decays"]),
    "electron-neutrino": (["electron-neutrino", "electron-antineutrino"], ["electron neutrino", "electron antineutrino"]),
    "muon-neutrino": (["muon-neutrino", "muon-antineutrino"], ["muon neutrino", "muon antineutrino"]),
    "tau-neutrino": (["tau-neutrino", "tau-antineutrino"], ["tau neutrino", "tau antineutrino"]),
    "photon": (["photon"], ["photon"]),
    "gluon": (["gluon"], ["gluon"]),
    "w-boson": (["w-plus-boson", "w-minus-boson"], ["W boson"]),
    "z-boson": (["z-boson"], ["Z boson"]),
    "higgs-boson": (["higgs-boson"], ["Higgs boson"]),
}

# Papers about an entity's own properties are read first.
PRIORITY = re.compile(r"\b(mass|masses|lifetime|width|magnetic|moment|g-2|dipole|charge|spin|decay|decays|branching|"
                      r"coupling|couplings|polari[sz]ation|measurement|measurements|precision|search|limit)\b", re.I)


def _get(url, tries=4):
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return json.load(r)
        except Exception:
            if a == tries - 1:
                raise
            time.sleep(10 * (a + 1))


def _record(hit):
    m = hit["metadata"]
    title = (m.get("titles") or [{}])[0].get("title", "")
    return {"title": title,
            "abstract": (m.get("abstracts") or [{}])[0].get("value", ""),
            "date": m.get("earliest_date"),
            "doi": (m.get("dois") or [{}])[0].get("value"),
            "arxiv": (m.get("arxiv_eprints") or [{}])[0].get("value"),
            "collaborations": [c.get("value") for c in m.get("collaborations", [])],
            "document_type": m.get("document_type", []),
            "priority": bool(PRIORITY.search(title))}


def watch(watch_dir: Path, since: str = "2026-01-01", groups=None, log=print) -> dict:
    """Search INSPIRE for every group's names; merge new papers into its snapshot. Returns new-paper counts."""
    out = watch_dir / "inspire"
    out.mkdir(parents=True, exist_ok=True)
    counts = {}
    for g in groups or GROUPS:
        _, terms = GROUPS[g]
        f = out / f"{g}.json"
        snap = json.loads(f.read_text()) if f.exists() else {"group": g, "terms": terms, "papers": {}}
        start = snap.get("checked_through", since)
        q = "(" + " or ".join(f't "{t}"' for t in terms) + f") and de >= {start}"
        new, page = 0, 1
        while True:
            url = INSPIRE + "?" + urllib.parse.urlencode({
                "q": q, "size": 250, "page": page, "sort": "mostrecent",
                "fields": "control_number,titles,abstracts,dois,arxiv_eprints,collaborations,earliest_date,document_type"})
            d = _get(url)
            hits = d["hits"]["hits"]
            for h in hits:
                rid = str(h["metadata"]["control_number"])
                if rid not in snap["papers"]:
                    snap["papers"][rid] = {**_record(h), "first_seen": time.strftime("%Y-%m-%d", time.gmtime())}
                    new += 1
            if len(hits) < 250 or page * 250 >= 9750:
                break
            page += 1
            time.sleep(1)
        # The next watch starts a few days back, because INSPIRE adds papers some days after their date.
        back = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 7 * 86400))
        snap.update({"query_terms": terms, "since": snap.get("since", since), "checked_through": max(back, since),
                     "last_watch": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        f.write_text(json.dumps(snap, indent=1, sort_keys=True, ensure_ascii=False))
        counts[g] = new
        log(f"{g}: {new} new papers ({len(snap['papers'])} on record)")
        time.sleep(1)
    return counts


READ_PROMPT = """You are the intelligence of the {name} in Betterment. Your only job is to know everything about yourself.
Below are abstracts of papers that name you. For each paper, note ONLY what its abstract says about YOU.
Use only the abstract text, never your own memory. If a paper says nothing about you, give it empty lists.

For each paper report:
- "relevance": one short line on what the paper says about you.
- "claims": values or limits of YOUR properties stated in the abstract. Each: "property", "value" (exactly as printed),
  "uncertainty" (as printed, or ""), "unit", "kind" (one of: measurement, limit, calculation, simulation, prediction,
  review), "quote" (the exact words from the abstract that contain the number, copied character for character).
- "relations": relationships between you and other entities stated in the abstract (bound states, decays, production,
  interactions). Each: "relation", "other", "quote" (exact words from the abstract).

What you currently know about yourself (for comparison; flag a claim with "differs": true if it disagrees):
{facts}

Reply with JSON only: {{"papers": [{{"id": "...", "relevance": "...", "claims": [...], "relations": [...]}}]}}

PAPERS:
{papers}
"""


def _norm(t):
    """Compare text as a reader sees it: LaTeX markup ($, \\pm, \\mathrm{..}, braces) removed, spacing and case ignored."""
    t = (t or "").replace("\\pm", "±").replace("\u2212", "-").replace("\\times", "×").replace("\\,", " ").replace("~", " ")
    t = re.sub(r"\\(mathrm|text|textit|textbf|rm|mathit|boldsymbol)\b", "", t)
    t = re.sub(r"[${}\\]", "", t)
    return re.sub(r"\s+", " ", t).strip().lower()


def verbatim(quote: str, abstract: str, value: str | None = None) -> bool:
    """A note counts as read from the paper only if its quote is in the abstract word for word
    (ignoring spacing and case), and its value, if any, appears in the quote."""
    q = _norm(quote)
    if not q or q not in _norm(abstract):
        return False
    return value is None or _norm(value) in q


def _facts_summary(store, entity_ids):
    from .status import fact_status
    from .cards import _fmt
    lines = []
    for eid in entity_ids:
        for f in fact_status(store.observations(eid)):
            if f.property.startswith("decay: "):
                continue
            v = _fmt(f.value, f.unit, f.sigma) if f.value else "only a limit known"
            lines.append(f"- {eid.split('/')[1]} {f.property}{' (' + f.conditions + ')' if f.conditions else ''}: {v} [{f.status}]")
    return "\n".join(lines[:60])


def read(store, watch_dir: Path, member: str = "gpt-oss-20b", requests: int = 20, batch: int = 6,
         groups=None, log=print) -> int:
    """Have a shared team model read unread abstracts as each entity. Returns papers read.

    Groups take turns, one request each, so every entity keeps learning; within a group, papers whose
    title names a property (mass, lifetime, decay ...) are read first, newest first."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "team"))
    from members import ask, MEMBERS
    rdir = watch_dir / "readings"
    rdir.mkdir(parents=True, exist_ok=True)
    tpm = MEMBERS[member].get("tokens_per_minute")
    state = {}
    for g in groups or GROUPS:
        sf = watch_dir / "inspire" / f"{g}.json"
        if not sf.exists():
            continue
        papers = json.loads(sf.read_text())["papers"]
        rf = rdir / f"{g}.json"
        readings = json.loads(rf.read_text()) if rf.exists() else {}
        todo = sorted((r for r in papers if r not in readings and papers[r]["abstract"]),
                      key=lambda r: (papers[r]["priority"], papers[r]["date"] or ""), reverse=True)
        if todo:
            ents, _ = GROUPS[g]
            state[g] = {"papers": papers, "readings": readings, "todo": todo, "file": rf,
                        "name": " and ".join(store.entity(f"bt:particle/{e}")["name"] for e in ents),
                        "facts": _facts_summary(store, [f"bt:particle/{e}" for e in ents])}
    done = used = 0
    while state and used < requests:
        for g in list(state):
            if used >= requests:
                break
            st = state[g]
            chunk, st["todo"] = st["todo"][:batch], st["todo"][batch:]
            papers, readings = st["papers"], st["readings"]
            text = "\n\n".join(f"[id {r}] {clean(papers[r]['title'])}\n{papers[r]['abstract'][:2500]}" for r in chunk)
            ans = ask(member, READ_PROMPT.format(name=st["name"], facts=st["facts"], papers=text),
                      max_tokens=max(2500, MEMBERS[member].get("review_max_tokens", 0)), retries=2)
            used += 1
            if not ans["text"]:
                log(f"{g}: reading failed ({ans['error']}); stopping")
                return done
            m = re.search(r"\{.*\}", ans["text"], re.S)
            try:
                got = {str(p.get("id", "")).strip(): p for p in json.loads(m.group(0))["papers"]} if m else {}
            except (ValueError, KeyError, TypeError, AttributeError):
                got = {}
            for r in chunk:
                p = got.get(r)
                if not isinstance(p, dict):
                    continue  # not answered: stays unread, read again next time
                readings[r] = {"reader": member, "read_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                               "relevance": p.get("relevance", ""), "claims": p.get("claims", []) or [],
                               "relations": p.get("relations", []) or []}
                done += 1
            st["file"].write_text(json.dumps(readings, indent=1, sort_keys=True, ensure_ascii=False))
            log(f"{g}: {len(readings)} of {len(papers)} papers read")
            if not st["todo"]:
                del state[g]
            if tpm:
                time.sleep(40)
    return done


def clean(title: str) -> str:
    """Titles from INSPIRE can carry MathML tags; keep only their text."""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", title or "")).strip()


def load(store, watch_dir: Path) -> dict:
    """Load saved mentions and reading notes into the store as leads (never observations)."""
    n_m = n_l = 0
    for sf in sorted((watch_dir / "inspire").glob("*.json")) if (watch_dir / "inspire").exists() else []:
        snap = json.loads(sf.read_text())
        g = snap["group"]
        ents, _ = GROUPS[g]
        rf = watch_dir / "readings" / f"{g}.json"
        readings = json.loads(rf.read_text()) if rf.exists() else {}
        for e in ents:
            eid = f"bt:particle/{e}"
            if store.entity(eid) is None:
                continue
            for rid, p in snap["papers"].items():
                p = {**p, "title": clean(p["title"])}
                store.add_mention(eid, "inspire", rid, p, readings.get(rid))
                n_m += 1
                ab = p["title"] + " " + p["abstract"]
                for kind, key in (("claim", "claims"), ("relation", "relations")):
                    for c in (readings.get(rid) or {}).get(key, []):
                        # The word-for-word check is redone at every build, so a better check applies to old notes.
                        c = {**c, "verbatim": verbatim(c.get("quote", ""), ab, (c.get("value") or None) if kind == "claim" else None)}
                        store.add_lead(eid, "inspire", rid, kind, c, readings[rid]["reader"])
                        n_l += 1
            store.log("watch", "literature_loaded", eid, {
                "group": g, "terms": snap.get("query_terms"), "papers": len(snap["papers"]),
                "read": sum(1 for r in snap["papers"] if r in readings), "last_watch": snap.get("last_watch")})
    return {"mentions": n_m, "leads": n_l}
