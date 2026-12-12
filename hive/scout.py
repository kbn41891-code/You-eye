"""Scout: autonomous scientific research on the open internet (creator's request 2026-12-12: "greatly increase the
ability to do independent research on the internet autonomously ... for the betterment of mankind and technology").

Each runner pass (`step`, time-boxed, never blocks the runner):
  1. Pick the next topics in rotation (registry/scout/topics.json; the creator can edit the list).
  2. Fetch the newest papers on each topic from arXiv (physics, computing, maths, materials), Europe PMC
     (medicine, biology, health: PubMed journals and bioRxiv/medRxiv preprints) and OpenAlex (chemistry and
     engineering journals; ChemRxiv, TechRxiv, engrXiv preprints; physics, astronomy, earth and planetary science
     journals), all free and keyless, skipping any already seen
     and any review, editorial or record without an abstract; at most TOPIC_CAP per topic, sources taking turns.
  3. Screen every new abstract with two DIFFERENT free models, independently (neither sees the other's answer):
     a significance score 0-10, the specific claim, why it would matter, and red flags.
  4. Papers that pass the screen get a skeptic pass (a third call: the most likely mundane explanation, prior
     work, overclaiming) and a literature check (OpenAlex: retraction flag, peer-review status, citations).
  5. The discovery gate (hive/discovery.py) decides the tier; alerts go to the phone with the 🔭 symbol.
Everything (topics, papers, scores, reasons, skeptic notes) is recorded, so the screening itself can be audited
and the scores compared with what the papers turn out to be worth later.

Rules: only public, free, keyless sources; keyed hosts stay off limits for fetched content (hive/research.py);
model scores are opinions and every alert says the claim is the authors' and UNVERIFIED.
"""
from __future__ import annotations

import json
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

from . import discovery
from . import scout_topics as agenda
from .scout_topics import normalise as ag_normalise

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "registry" / "scout"
TOPICS_FILE = DIR / "topics.json"
SEEN_FILE = DIR / "seen.json"
LOG = DIR / "screened.jsonl"
TOPIC_LOG = DIR / "topic_log.jsonl"

DEFAULT_TOPICS = [
    "room-temperature superconductor", "solid-state battery electrolyte", "perovskite solar cell efficiency",
    "nuclear fusion plasma confinement", "carbon capture sorbent", "catalyst for green hydrogen electrolysis",
    "antibiotic discovery machine learning", "protein design de novo", "quantum error correction threshold",
    "metamaterial", "thermoelectric material figure of merit", "desalination membrane",
    "battery recycling", "enzyme plastic degradation", "neuromorphic computing hardware",
    "gene therapy delivery", "nitrogen fixation catalyst ambient", "high-entropy alloy", "topological material",
    "climate model emulator",
]
TOPICS_PER_PASS = 3
PAPERS_PER_TOPIC = 6
SCREEN_PASS = 7   # minimum score from every screener before the skeptic and literature checks

SCREEN_SYSTEM = """You screen new scientific papers (preprints and journal articles, from physics and engineering to
biology and medicine) for a research team. Judge ONLY from the abstract given; the SOURCE line says whether it was
peer reviewed.
Reply with JSON only:
{"score": 0-10, "claim": "the paper's central specific claim, one sentence",
 "why": "what it would change if true, one or two sentences", "red_flags": ["..."]}
Scale: 0-3 routine or incremental; 4-6 solid progress; 7-8 a notable advance a specialist would want to know about;
9-10 potentially field-changing IF it holds up (e.g. a new record by a wide margin, a long-standing open problem
solved, a new mechanism, a treatment that clearly outperforms the standard of care). Most papers are 2-5.
Overclaiming language, no data, tiny samples, or results that would break conservation laws are red flags that
should LOWER the score. In medicine also: results only in cells or animals presented as a human benefit, no control
group, surrogate end points only, very small or unblinded trials. In chemistry, materials and engineering also:
efficiencies or records not independently certified, lab or milligram scale presented as industrial, stability over
hours where years matter, a better figure of merit with the cost, energy input or toxicity left out. In physics and
astronomy also: a signal below 5 sigma (or a "global" significance not given), one instrument or one dataset only,
systematics not modelled, new physics claimed from a tension between datasets, a single unconfirmed candidate."""

SKEPTIC_SYSTEM = """You are a rigorous skeptic. A new paper claims a significant result. Give the most likely mundane
explanation, known prior work it may repeat, and what would have to be checked. Then decide whether the claim is
disqualified as a discovery (clear error, physically impossible, or already well known).
Reply with JSON only: {"explanation": "...", "prior_work": "...", "checks": ["..."], "disqualifies": true|false}"""


def _load(path: Path, default):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def _save(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False))


# Seed batch 2 (2026-12-12): medicine and health, once Europe PMC made them searchable.
MEDICINE_SEEDS = ["cancer immunotherapy", "antimicrobial resistance", "Alzheimer disease treatment",
                  "CRISPR gene editing therapy", "mRNA vaccine", "malaria vaccine", "sepsis early detection",
                  "type 1 diabetes cell therapy"]
# Seed batch 3 (2026-12-12): chemistry and engineering, once their journals and preprints became searchable.
CHEM_ENG_SEEDS = ["sodium-ion battery cathode", "electrochemical ammonia synthesis", "lithium extraction from brine",
                  "low-carbon cement", "sustainable aviation fuel", "wide-bandgap power electronics",
                  "metal additive manufacturing fatigue", "chemical recycling of plastics"]
# Seed batch 4 (2026-12-12): physics and astronomy, once their journals became searchable.
PHYS_ASTRO_SEEDS = ["exoplanet atmosphere biosignature", "gravitational wave astronomy", "dark matter detection",
                    "Hubble tension", "fast radio burst origin", "neutrino mass measurement", "quantum sensing",
                    "space weather forecasting"]

# Seed batch 5 (2026-12-12): the creator's research project "multi-resonant energy recovery"
# (docs/lab/research/resonant-energy-recovery.md). The creator's own topics: permanent, never rested.
RESONANT_PROJECT_SEEDS = ["internal resonance vibration energy harvesting",
                          "synchronized switch harvesting on inductor", "synchronous electric charge extraction",
                          "magnetoelectric energy harvesting", "magnetostrictive energy harvester",
                          "nonlinear energy harvester bandwidth", "adaptive impedance matching energy harvesting"]

# Seed batch 6 (2026-12-12): QER-X Stage 2 directive, Section 15 (literature monitoring). Creator's, permanent.
QERX_STAGE2_SEEDS = ["electromagnetic vibration energy harvester", "parametric resonance energy harvesting",
                     "hybrid piezoelectric electromagnetic energy harvester", "frequency tuning energy harvester",
                     "magnetically coupled resonators energy harvesting"]


def topics() -> dict:
    """The research agenda (hive/scout_topics.py): seeds, the creator's topics and topics the scout grew itself."""
    t = agenda.load(TOPICS_FILE, DEFAULT_TOPICS)
    agenda.add_seed_batch(t, 2, MEDICINE_SEEDS, TOPIC_LOG)
    agenda.add_seed_batch(t, 3, CHEM_ENG_SEEDS, TOPIC_LOG)
    agenda.add_seed_batch(t, 4, PHYS_ASTRO_SEEDS, TOPIC_LOG)
    agenda.add_seed_batch(t, 5, RESONANT_PROJECT_SEEDS, TOPIC_LOG, origin="creator",
                          why="creator's research project: multi-resonant energy recovery")
    agenda.add_seed_batch(t, 6, QERX_STAGE2_SEEDS, TOPIC_LOG, origin="creator",
                          why="creator's QER-X Stage 2 directive: literature monitoring")
    return t


def search_query(topic: str) -> str:
    """arXiv query matching every word of the topic (an exact-phrase search misses most natural phrasings)."""
    words = re.findall(r"[A-Za-z0-9][A-Za-z0-9\-+]*", ag_normalise(topic))
    return " AND ".join(f'all:"{w}"' for w in words) or f'all:"{topic}"'


def arxiv_new(topic: str, n: int = PAPERS_PER_TOPIC, get=None) -> list[dict]:
    from .research import _get
    get = get or _get
    q = urllib.parse.quote(search_query(topic))
    feed = ET.fromstring(get(f"https://export.arxiv.org/api/query?search_query={q}&max_results={n}"
                             "&sortBy=submittedDate&sortOrder=descending"))
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for e in feed.findall("a:entry", ns):
        out.append({"id": e.findtext("a:id", "", ns).rsplit("/", 1)[-1].split("v")[0],
                    "url": e.findtext("a:id", "", ns), "title": " ".join(e.findtext("a:title", "", ns).split()),
                    "abstract": " ".join(e.findtext("a:summary", "", ns).split()),
                    "published": e.findtext("a:published", "", ns)[:10],
                    "authors": [a.findtext("a:name", "", ns) for a in e.findall("a:author", ns)][:6],
                    "source": "arXiv preprint", "peer_reviewed": False, "retracted": False})
    return out


EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
RECENT_DAYS = 120    # only papers this new are screened (older ones were news long ago)
NOT_RESEARCH = re.compile(r"(?i)\b(review|overview|perspective|commentary|editorial|tutorial|protocols?)\b")
SKIP_TYPES = {"review", "review-article", "systematic review", "editorial", "comment", "letter", "news",
              "published erratum", "correction", "retraction of publication", "practice guideline", "guideline",
              "case reports", "consensus development conference"}


def epmc_query(topic: str) -> str:
    """Every word in the title or abstract (Europe PMC otherwise searches full texts: far too broad); PubMed
    records and preprints only (they carry abstracts); no reviews."""
    words = re.findall(r"[A-Za-z0-9][A-Za-z0-9\-+]*", ag_normalise(topic)) or [topic]
    return ("(" + " AND ".join(f'TITLE_ABS:"{w}"' for w in words) + ') AND (SRC:MED OR SRC:PPR) '
            'AND NOT PUB_TYPE:"review"')


def _plain(text: str) -> str:
    """Europe PMC text carries HTML, sometimes entity-escaped (&lt;sub&gt;): decode, drop tags, tidy spaces."""
    import html as _html
    text = _html.unescape(_html.unescape(text))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text)).strip()


def europepmc_new(topic: str, n: int = PAPERS_PER_TOPIC, get=None) -> list[dict]:
    """Newest research papers on a topic from Europe PMC (free, keyless): journal articles indexed from PubMed /
    PubMed Central and preprints (bioRxiv, medRxiv, Research Square ...). Reviews, editorials and letters are
    skipped (they summarise, they do not report new findings), and so are records without an abstract."""
    from .research import _get
    get = get or _get
    today = time.strftime("%Y-%m-%d", time.gmtime())
    start = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 365 * 86400))
    query = f"{epmc_query(topic)} AND FIRST_PDATE:[{start} TO {today}]"   # excludes future-dated book chapters
    url = (f"{EPMC}?query={urllib.parse.quote(query)}&format=json&resultType=core"
           f"&pageSize={min(3 * n, 25)}&sort={urllib.parse.quote('FIRST_PDATE_D desc')}")
    for attempt in (1, 2):   # Europe PMC is occasionally slow: one retry
        try:
            d = json.loads(get(url))
            break
        except Exception:  # noqa: BLE001
            if attempt == 2:
                raise
    out, titles = [], set()
    for r in (d.get("resultList") or {}).get("result", []):
        types = {t.lower() for t in ((r.get("pubTypeList") or {}).get("pubType") or [])}
        abstract = _plain(r.get("abstractText") or "")
        title = _plain(r.get("title") or "")
        key = title.lower()
        if types & SKIP_TYPES or len(abstract) < 200 or not title or key in titles:
            continue
        titles.add(key)
        preprint = r.get("source") == "PPR"
        venue = ((r.get("bookOrReportDetails") or {}).get("publisher") if preprint
                 else ((r.get("journalInfo") or {}).get("journal") or {}).get("title")) or "unknown"
        out.append({"id": f"{r.get('source')}:{r.get('id')}", "title": title, "abstract": abstract,
                    "url": f"https://doi.org/{r['doi']}" if r.get("doi") else
                           f"https://europepmc.org/article/{r.get('source')}/{r.get('id')}",
                    "published": (r.get("firstPublicationDate") or "")[:10],
                    "authors": [a.strip() for a in (r.get("authorString") or "").split(",")][:6],
                    "source": f"{'preprint server' if preprint else 'journal'}: {venue} (via Europe PMC)",
                    "peer_reviewed": not preprint,
                    "retracted": any("retracted" in t for t in types)})
        if len(out) >= n:
            break
    return out


def title_key(title: str) -> str:
    import hashlib
    return "t:" + hashlib.sha1(re.sub(r"[^a-z0-9]", "", title.lower()).encode()).hexdigest()[:12]


OPENALEX = "https://api.openalex.org/works"
# OpenAlex fields (https://api.openalex.org/fields): 15 Chemical Engineering, 16 Chemistry, 21 Energy,
# 22 Engineering, 23 Environmental Science, 25 Materials Science
CHEM_ENG_FIELDS = "fields/15|fields/16|fields/21|fields/22|fields/23|fields/25"
# 31 Physics and Astronomy, 19 Earth and Planetary Sciences
PHYS_ASTRO_FIELDS = "fields/31|fields/19"
# OpenAlex sources: ChemRxiv, TechRxiv (IEEE), Engineering Archive (engrXiv). ChemRxiv's own API refuses automated
# clients (HTTP 403 from the site), so preprints come through OpenAlex.
CHEM_ENG_PREPRINTS = "S4393918830|S7407153859|S4306401210"


def _abstract(inverted: dict | None) -> str:
    """OpenAlex ships abstracts as an inverted index (word -> positions); rebuild the text."""
    if not inverted:
        return ""
    pos = {i: w for w, idx in inverted.items() for i in idx}
    return " ".join(pos[i] for i in sorted(pos))


def _openalex(topic: str, n: int, get, scope: str, preprint: bool) -> list[dict]:
    from .research import _get
    get = get or _get
    today = time.strftime("%Y-%m-%d", time.gmtime())
    start = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 365 * 86400))
    words = " ".join(re.findall(r"[A-Za-z0-9][A-Za-z0-9\-+]*", ag_normalise(topic))) or topic
    f = (f"title_and_abstract.search:{words.replace(',', ' ')},from_publication_date:{start},"
         f"to_publication_date:{today},{scope}")
    url = (f"{OPENALEX}?filter={urllib.parse.quote(f, safe=':,|/')}&sort=publication_date:desc"
           f"&per-page={min(3 * n, 50)}&select=id,doi,display_name,publication_date,primary_location,"
           "abstract_inverted_index,is_retracted,type,authorships")
    d = json.loads(get(url))
    out = []
    for w in d.get("results", []):
        abstract = _plain(_abstract(w.get("abstract_inverted_index")))
        title = _plain(w.get("display_name") or "")
        if len(abstract) < 200 or not title:   # e.g. Elsevier: OpenAlex no longer carries its abstracts
            continue
        src = (w.get("primary_location") or {}).get("source") or {}
        venue = src.get("display_name") or "unknown"
        if src.get("host_organization_name") and not preprint:
            venue += f", {src['host_organization_name']}"
        out.append({"id": "OA:" + w["id"].rsplit("/", 1)[-1], "title": title, "abstract": abstract,
                    "url": w.get("doi") or w["id"], "published": w.get("publication_date") or "",
                    "authors": [((a.get("author") or {}).get("display_name") or "") for a in
                                (w.get("authorships") or [])][:6],
                    "source": f"{'preprint server' if preprint else 'journal'}: {venue} (via OpenAlex)",
                    "peer_reviewed": not preprint, "retracted": bool(w.get("is_retracted"))})
        if len(out) >= n:
            break
    return out


def chem_eng_journals_new(topic: str, n: int = PAPERS_PER_TOPIC, get=None) -> list[dict]:
    """Newest peer-reviewed journal articles in chemistry, chemical engineering, engineering, materials, energy
    and environmental science (ACS, RSC, Wiley, Springer Nature, IOP, IEEE, MDPI ...), via OpenAlex (free,
    keyless). Articles without an abstract in OpenAlex (most of Elsevier) cannot be screened and are skipped."""
    return _openalex(topic, n, get, f"type:article,primary_location.source.type:journal,"
                                    f"primary_topic.field.id:{CHEM_ENG_FIELDS}", preprint=False)


def phys_astro_journals_new(topic: str, n: int = PAPERS_PER_TOPIC, get=None) -> list[dict]:
    """Newest peer-reviewed journal articles in physics, astronomy, earth and planetary science (APS, AAS/IOP,
    A&A, MNRAS, AGU/Wiley, Springer Nature ...), via OpenAlex. Their preprints are on arXiv, read separately."""
    return _openalex(topic, n, get, f"type:article,primary_location.source.type:journal,"
                                    f"primary_topic.field.id:{PHYS_ASTRO_FIELDS}", preprint=False)


def chem_eng_preprints_new(topic: str, n: int = PAPERS_PER_TOPIC, get=None) -> list[dict]:
    """Newest chemistry and engineering preprints (ChemRxiv, TechRxiv, engrXiv), via OpenAlex."""
    return _openalex(topic, n, get, f"primary_location.source.id:{CHEM_ENG_PREPRINTS}", preprint=True)


SOURCES = (("arXiv", arxiv_new), ("Europe PMC", europepmc_new),
           ("chemistry/engineering journals", chem_eng_journals_new),
           ("chemistry/engineering preprints", chem_eng_preprints_new),
           ("physics/astronomy journals", phys_astro_journals_new))
TOPIC_CAP = 10   # new papers screened per topic per pass, shared fairly between sources; the rest wait


def fetch_new(topic: str, n: int = PAPERS_PER_TOPIC, get=None, max_age_days: float | None = None,
              cap: int | None = None, skip=None) -> tuple[list[dict], list[str]]:
    """New papers on a topic from every source: arXiv (physics, astronomy, computing, maths, materials), Europe PMC
    (medicine, biology, health) and, via OpenAlex, chemistry and engineering journals and preprints and physics,
    astronomy, earth and planetary science journals.
    Duplicates across sources are merged by title; reviews, overviews and protocols are dropped by title too;
    with max_age_days, older papers are dropped; `skip(paper)` drops papers already seen. With `cap`, sources
    take turns (round robin), so no single source crowds out the others. Returns (papers, errors)."""
    import calendar
    lists, errors = [], []
    cutoff = time.time() - max_age_days * 86400 if max_age_days else None
    for name, fn in SOURCES:
        try:
            got = fn(topic, n, get=get)
        except Exception as e:  # noqa: BLE001 - one source failing does not stop the others
            errors.append(f"{name} {topic}: {type(e).__name__}")
            continue
        keep = []
        for p in got:
            if not p.get("published") or NOT_RESEARCH.search(p["title"]):
                continue
            if cutoff and calendar.timegm(time.strptime(p["published"][:10], "%Y-%m-%d")) < cutoff:
                continue
            if skip and skip(p):
                continue
            keep.append(p)
        lists.append(keep)
    papers, keys = [], set()
    for i in range(max((len(x) for x in lists), default=0)):   # round robin across sources
        for lst in lists:
            if i < len(lst) and title_key(lst[i]["title"]) not in keys:
                keys.add(title_key(lst[i]["title"]))
                papers.append(lst[i])
    return (papers[:cap] if cap else papers), errors


def literature_check(title: str, get=None) -> dict:
    """OpenAlex: is a work of this title indexed, retracted, published in a venue, cited?"""
    from .research import _get
    get = get or _get
    try:
        d = json.loads(get("https://api.openalex.org/works?per-page=1&select=id,doi,is_retracted,cited_by_count,"
                           "type,primary_location&search=" + urllib.parse.quote(title[:250])))
        w = (d.get("results") or [{}])[0]
        loc = (w.get("primary_location") or {}).get("source") or {}
        return {"indexed": bool(w), "retracted": bool(w.get("is_retracted")), "cited_by": w.get("cited_by_count", 0),
                "venue": loc.get("display_name"), "openalex": w.get("id")}
    except Exception as e:  # noqa: BLE001 - recorded, not hidden
        return {"error": f"{type(e).__name__}"}


def screeners(n: int = 4) -> list:
    """Free models from DIFFERENT providers, best first: the first two that answer screen each paper, the rest are
    reserves. Short timeouts and one retry: a model that hits its daily quota is dropped for the pass instead of
    waiting minutes (free tiers answer 429 for the rest of the day)."""
    from .pool import verified
    from .providers import make_provider
    ids = verified("text")
    prefer = ["groq:openai/gpt-oss-120b", "openrouter:nvidia/nemotron-3-ultra-550b-a55b:free", "gemini:",
              "openrouter:nvidia/nemotron-3.5-super-vl:free"]   # free only: Mistral's API answered 402 (paid)
    chosen = []
    for p in prefer:
        for spec in ids:
            if spec.startswith(p) and spec not in [c[0] for c in chosen]:
                try:
                    prov = make_provider(spec)
                except Exception:  # noqa: BLE001
                    break
                for attr, val in (("retries", 1), ("timeout", 60)):
                    if hasattr(prov, attr):
                        setattr(prov, attr, val)
                chosen.append((spec, prov))
                break
        if len(chosen) >= n:
            break
    return [p for _, p in chosen]


def _ask_json(provider, system: str, user: str) -> dict:
    from .providers import extract_json
    reply = provider.complete(system, user, max_tokens=1800, role="scout")   # room for thinking models
    d = extract_json(reply.text)
    return d if isinstance(d, dict) else {}


QUOTA_FILE = DIR / "quota_out.json"   # models whose free DAILY quota is used up today (UTC): skipped until tomorrow
DAILY_QUOTA = re.compile(r"429.*(per[-_ ]?day|daily)", re.I | re.S)


def quota_out(path: Path | None = None) -> set[str]:
    d = _load(path or QUOTA_FILE, {})
    return set(d.get("models", [])) if d.get("date") == time.strftime("%Y-%m-%d", time.gmtime()) else set()


def mark_quota_out(spec: str, path: Path | None = None) -> None:
    out = quota_out(path) | {spec}
    _save(path or QUOTA_FILE, {"date": time.strftime("%Y-%m-%d", time.gmtime()), "models": sorted(out)})


def screen(paper: dict, models: list, want: int = 2) -> list[dict]:
    """Independent opinions from `want` different providers. A model that fails is removed from `models` for the
    rest of the pass (mutates the list) and the next reserve takes its place."""
    text = (f"TITLE: {paper['title']}\nSOURCE: {paper.get('source', 'unknown')}; peer reviewed: "
            f"{'yes' if paper.get('peer_reviewed') else 'no'}\nPUBLISHED: {paper['published']}\n"
            f"ABSTRACT: {paper['abstract'][:3000]}")
    out, used = [], set()
    for m in list(models):
        if sum("score" in s for s in out) >= want:
            break
        kind = m.name.split("-")[0]
        if kind in used:
            continue
        try:
            d = _ask_json(m, SCREEN_SYSTEM, text)
            score = float(d.get("score"))
            out.append({"model": f"{m.name}:{m.model}", "score": max(0.0, min(10.0, score)),
                        "claim": str(d.get("claim", ""))[:400], "reason": str(d.get("why", ""))[:400],
                        "red_flags": [str(x)[:200] for x in (d.get("red_flags") or [])][:5]})
            used.add(kind)
        except Exception as e:  # noqa: BLE001
            out.append({"model": f"{m.name}:{m.model}", "error": f"{type(e).__name__}: {str(e)[:120]}"})
            models.remove(m)
            if DAILY_QUOTA.search(str(e)):
                mark_quota_out(f"{m.name}:{m.model}")
    return out


def step(deadline_s: float = 240, *, models=None, notify_topic: str | None = None, get=None, publish=None,
         store: Path | None = None, docs: Path | None = None) -> dict:
    t0 = time.time()
    t = topics()
    seen = set(_load(SEEN_FILE, []))
    models = list(models) if models is not None else screeners()
    spent = quota_out()
    models = [m for m in models if f"{m.name}:{m.model}" not in spent]
    rep = {"topics": [], "new_papers": 0, "screened": 0, "candidates": 0, "alerts": 0,
           "screeners": [f"{m.name}:{m.model}" for m in models]}
    if spent:
        rep["skipped_daily_quota_used"] = sorted(spent)
    if not models:
        rep["outcome"] = "no free model available for screening"
        return rep
    for slot in agenda.choose(t, TOPICS_PER_PASS):
        if time.time() - t0 > deadline_s:
            break
        topic = slot["name"]
        rep["topics"].append(topic)
        found, errors = fetch_new(topic, get=get, max_age_days=RECENT_DAYS, cap=TOPIC_CAP,
                                  skip=lambda p: p["id"] in seen or title_key(p["title"]) in seen)
        if errors:
            rep.setdefault("errors", []).extend(errors)
        if not found and len(errors) == len(SOURCES):   # every source failed: not a real visit
            agenda.record_visit(slot, [], 0, fetched=False)
            continue
        papers = found
        rep["new_papers"] += len(papers)
        topic_scores, topic_cands = [], 0
        for p in papers:
            if time.time() - t0 > deadline_s or not models:
                rep["outcome"] = ("stopped at the time limit" if models else "every free screener is out of quota") \
                    + "; the rest wait for the next pass"
                break
            sc = screen(p, models)
            scores = [s["score"] for s in sc if "score" in s]
            if not scores:
                continue   # nobody could screen it: not marked seen, so the next pass tries again
            seen.update({p["id"], title_key(p["title"])})
            rep["screened"] += 1
            topic_scores.append(min(scores))   # conservative: the least impressed screener
            entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "topic": topic, "paper": p["url"],
                     "title": p["title"], "screens": sc}
            if scores and min(scores) >= SCREEN_PASS:
                try:
                    sk = _ask_json(models[-1] if models else None, SKEPTIC_SYSTEM,
                                   f"TITLE: {p['title']}\nABSTRACT: {p['abstract'][:3000]}\n"
                                   f"SCREENERS SAID: {json.dumps([s.get('claim') for s in sc])}")
                except Exception as e:  # noqa: BLE001
                    sk = {"explanation": f"skeptic unavailable ({type(e).__name__})", "disqualifies": True}
                lit = literature_check(p["title"], get=get)
                entry |= {"skeptic": sk, "literature": lit}
                cand = {"kind": "literature", "key": p["id"], "title": p["title"],
                        "evidence": (f"the authors' own claim in a peer-reviewed article ({p['source']}); AI screening only"
                                     if p.get("peer_reviewed") else
                                     f"the authors' own claim in a new preprint ({p['source']}; not peer reviewed); "
                                     "AI screening only"),
                        "summary": next((s["claim"] for s in sc if s.get("claim")), ""),
                        "why": next((s["reason"] for s in sc if s.get("reason")), ""),
                        "screens": sc, "screen_scores": scores, "screeners": [s["model"] for s in sc if "score" in s],
                        "skeptic": f"{sk.get('explanation', '')} Prior work: {sk.get('prior_work', '')}".strip(),
                        "skeptic_disqualifies": bool(sk.get("disqualifies", True)),
                        "retracted": bool(lit.get("retracted") or p.get("retracted")), "topic": topic,
                        "sources": [p["url"]] + ([lit["openalex"]] if lit.get("openalex") else []),
                        "verify": ["Read the full paper, especially methods and error bars."] +
                                  [str(c) for c in (sk.get("checks") or [])][:4] +
                                  ["Search for an independent replication (SCHOLAR) in the coming months."]}
                rec = discovery.record(cand, store=store, docs=docs)
                entry["tier"] = rec["tier"] if rec else None
                if rec:
                    rep["candidates"] += 1
                    topic_cands += 1
            DIR.mkdir(parents=True, exist_ok=True)
            with LOG.open("a") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        agenda.record_visit(slot, topic_scores, topic_cands)
    rep["alerts"] = discovery.flush(notify_topic, publish=publish, store=store)
    # the agenda evolves: unproductive grown topics rest, and (once a day) new topics are proposed and checked
    rep["topics_rested"] = agenda.rest(t, TOPIC_LOG)
    if models and time.time() - t0 < deadline_s:   # otherwise the next pass grows it
        rep["topics_added"] = agenda.grow(t, models[0], screened_log=LOG, log=TOPIC_LOG,
                                          arxiv=lambda q, n: fetch_new(q, n, get=get)[0], ask_json=_ask_json)
    _save(SEEN_FILE, sorted(seen)[-12000:])
    agenda.save(TOPICS_FILE, t)
    agenda.render(t, (docs or discovery.DOCS).parent / "scout-topics.md")
    rep.setdefault("outcome", "ok")
    return rep


if __name__ == "__main__":
    import sys
    print(json.dumps(step(float(sys.argv[1]) if len(sys.argv) > 1 else 240), indent=1))
