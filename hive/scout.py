"""Scout: autonomous scientific research on the open internet (creator's request 2026-12-12: "greatly increase the
ability to do independent research on the internet autonomously ... for the betterment of mankind and technology").

Each runner pass (`step`, time-boxed, never blocks the runner):
  1. Pick the next topics in rotation (registry/scout/topics.json; the creator can edit the list).
  2. Fetch the newest papers on each topic from arXiv (free, keyless), skipping any already seen.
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

SCREEN_SYSTEM = """You screen new scientific preprints for a research team. Judge ONLY from the abstract given.
Reply with JSON only:
{"score": 0-10, "claim": "the paper's central specific claim, one sentence",
 "why": "what it would change if true, one or two sentences", "red_flags": ["..."]}
Scale: 0-3 routine or incremental; 4-6 solid progress; 7-8 a notable advance a specialist would want to know about;
9-10 potentially field-changing IF it holds up (e.g. a new record by a wide margin, a long-standing open problem
solved, a new mechanism). Most papers are 2-5. Overclaiming language, no data, tiny samples, or results that
would break conservation laws are red flags that should LOWER the score."""

SKEPTIC_SYSTEM = """You are a rigorous skeptic. A preprint claims a significant result. Give the most likely mundane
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


def topics() -> dict:
    """The research agenda (hive/scout_topics.py): seeds, the creator's topics and topics the scout grew itself."""
    return agenda.load(TOPICS_FILE, DEFAULT_TOPICS)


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
                    "authors": [a.findtext("a:name", "", ns) for a in e.findall("a:author", ns)][:6]})
    return out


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


def screen(paper: dict, models: list, want: int = 2) -> list[dict]:
    """Independent opinions from `want` different providers. A model that fails is removed from `models` for the
    rest of the pass (mutates the list) and the next reserve takes its place."""
    text = f"TITLE: {paper['title']}\nPUBLISHED: {paper['published']}\nABSTRACT: {paper['abstract'][:3000]}"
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
    return out


def step(deadline_s: float = 240, *, models=None, notify_topic: str | None = None, get=None, publish=None,
         store: Path | None = None, docs: Path | None = None) -> dict:
    t0 = time.time()
    t = topics()
    seen = set(_load(SEEN_FILE, []))
    models = list(models) if models is not None else screeners()
    rep = {"topics": [], "new_papers": 0, "screened": 0, "candidates": 0, "alerts": 0,
           "screeners": [f"{m.name}:{m.model}" for m in models]}
    if not models:
        rep["outcome"] = "no free model available for screening"
        return rep
    for slot in agenda.choose(t, TOPICS_PER_PASS):
        if time.time() - t0 > deadline_s:
            break
        topic = slot["name"]
        rep["topics"].append(topic)
        try:
            papers = [p for p in arxiv_new(topic, get=get) if p["id"] not in seen]
        except Exception as e:  # noqa: BLE001
            rep.setdefault("errors", []).append(f"arXiv {topic}: {type(e).__name__}")
            agenda.record_visit(slot, [], 0, fetched=False)
            continue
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
            seen.add(p["id"])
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
                        "evidence": "the authors' own claim in a new preprint (not peer reviewed); AI screening only",
                        "summary": next((s["claim"] for s in sc if s.get("claim")), ""),
                        "why": next((s["reason"] for s in sc if s.get("reason")), ""),
                        "screens": sc, "screen_scores": scores, "screeners": [s["model"] for s in sc if "score" in s],
                        "skeptic": f"{sk.get('explanation', '')} Prior work: {sk.get('prior_work', '')}".strip(),
                        "skeptic_disqualifies": bool(sk.get("disqualifies", True)),
                        "retracted": bool(lit.get("retracted")), "topic": topic,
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
                                          arxiv=lambda q, n: arxiv_new(q, n, get=get), ask_json=_ask_json)
    _save(SEEN_FILE, sorted(seen)[-5000:])
    agenda.save(TOPICS_FILE, t)
    agenda.render(t, (docs or discovery.DOCS).parent / "scout-topics.md")
    rep.setdefault("outcome", "ok")
    return rep


if __name__ == "__main__":
    import sys
    print(json.dumps(step(float(sys.argv[1]) if len(sys.argv) > 1 else 240), indent=1))
