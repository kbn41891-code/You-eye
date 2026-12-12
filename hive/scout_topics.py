"""The scout's self-growing research agenda (creator's request 2026-12-12: "have the scout research topics grow on
their own too").

Topics live in registry/scout/topics.json. Each has an origin:
    seed      the starting list
    creator   added by the creator: put a plain text line into "topics" and the scout adopts it permanently
    grown     proposed by the scout itself
and a status, active or resting.

How the list grows (`grow`, at most once every GROW_INTERVAL_H hours):
  - A free model sees the current topics with how productive each has been, plus the most promising papers the
    scout read in the last 14 days, and proposes new topics: directions next to what looks promising, and important
    areas the list does not cover yet.
  - Each proposal must pass, automatically: a short searchable phrase; not a near-duplicate of any topic (active
    or resting); the hive's harm screen (hive/whatif.safety_screen); and real research activity on arXiv or
    Europe PMC (at least MIN_RECENT papers, the newest within RECENT_DAYS days). Rejections are logged with the reason.
  - At most GROW_PER_DAY are added a day, and never beyond MAX_ACTIVE active topics.

How it is pruned (`rest`): a GROWN topic that was visited at least 4 times, had at least 15 papers screened and
never produced one scoring 5/10 or more goes to rest. Resting topics are not deleted; after REVIVE_DAYS they get
another chance. Seed and creator topics never rest on their own.

How topics are chosen each pass (`choose`): never-visited topics first; otherwise the longest-unvisited, weighted
by yield (topics whose papers scored higher come round sooner).

Every change goes to registry/scout/topic_log.jsonl; docs/lab/scout-topics.md is the readable table.
"""
from __future__ import annotations

import calendar
import json
import re
import time
from pathlib import Path

MAX_ACTIVE = 60
GROW_PER_DAY = 3
GROW_INTERVAL_H = 20
RECENT_DAYS = 180
MIN_RECENT = 3
REVIVE_DAYS = 60
REST_RULE = {"visits": 4, "screened": 15, "best_below": 5}

NOTE = ("The scout's research agenda. To add a topic yourself, put a plain text line (a string) anywhere in "
        "\"topics\": the scout adopts it permanently (origin: creator). The scout adds topics on its own (origin: "
        "grown) and rests grown topics that yield nothing. Readable table: docs/lab/scout-topics.md")

GROW_SYSTEM = """You set the research agenda of an autonomous scout that reads new scientific preprints to find
advances that could benefit humanity and technology: energy, health and medicine, climate, materials, computing,
food, water, transport, space, safety. You see the scout's current topics (with how productive each has been)
and the most promising papers it found recently. Propose NEW topics worth watching: emerging directions next to
the promising papers, and important areas the list does not cover yet. Each topic is a short search phrase of
2 to 5 words that works as a literature search (arXiv for physics, astronomy, computing and materials; Europe PMC
for medicine, biology and health; chemistry, engineering, physics and astronomy journals) and returns focused results (e.g. "sodium-ion battery cathode", not
"batteries" or "a new way to store energy"). Never weapons or other harm. Do not repeat existing topics.
Reply with JSON only: {"topics": [{"name": "...", "why": "one sentence"}]}, at most {n} topics."""


def normalise(name: str) -> str:
    """Plain ASCII hyphens and single spaces (models often write U+2011 and friends)."""
    name = re.sub(r"[\u2010-\u2015\u2212]", "-", name)
    return re.sub(r"\s+", " ", name).strip()


def _now_iso(now: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now))


def _entry(name: str, origin: str, now: float, why: str = "", proposer: str = "") -> dict:
    return {"name": name.strip(), "origin": origin, "status": "active", "added": _now_iso(now), "why": why,
            "proposer": proposer, "stats": {"visits": 0, "screened": 0, "scores": [], "best": None,
                                            "candidates": 0, "last_visit": 0.0}}


def load(path: Path, seeds: list[str], now: float | None = None) -> dict:
    """Read topics.json, migrating the first format (a list of strings) and adopting any plain string the
    creator typed in as a permanent creator topic."""
    now = time.time() if now is None else now
    try:
        t = json.loads(path.read_text())
    except (OSError, ValueError):
        t = None
    if not t or not t.get("topics"):
        t = {"topics": list(seeds)}
    seeds_lower = {s.lower() for s in seeds}
    first_format = t.get("version") != 2
    out = []
    for item in t["topics"]:
        if isinstance(item, str):
            if not item.strip() or any(e["name"].lower() == item.strip().lower() for e in out):
                continue
            origin = "seed" if first_format and item.lower() in seeds_lower else "creator"
            out.append(_entry(item, origin, now))
        elif isinstance(item, dict) and item.get("name"):
            out.append(item)
    return {"version": 2, "note": NOTE, "last_growth": t.get("last_growth", 0.0),
            "seed_version": t.get("seed_version", 1), "topics": out}


def add_seed_batch(t: dict, version: int, names: list[str], log: Path, now: float | None = None,
                   origin: str = "seed", why: str | None = None) -> list[str]:
    """Add a batch of new seed topics once (tracked by seed_version), skipping any close to an existing topic.
    origin "creator" marks the creator's own topics (a research project they asked for): permanent, never rested."""
    now = time.time() if now is None else now
    if t.get("seed_version", 1) >= version:
        return []
    added = []
    for n in names:
        if not any(similar(n, e["name"]) for e in t["topics"]):
            t["topics"].append(_entry(n, origin, now, why=why or f"seed batch {version}"))
            added.append(n)
    t["seed_version"] = version
    if added:
        _log(log, {"ts": _now_iso(now), "action": "seeded", "topics": added, "reason": f"seed batch {version}"})
    return added


def save(path: Path, t: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(t, indent=1, ensure_ascii=False))


def active(t: dict) -> list[dict]:
    return [e for e in t["topics"] if e.get("status") == "active"]


def _yield(e: dict) -> float:
    top = sorted(e["stats"]["scores"], reverse=True)[:3]
    return sum(top) / len(top) / 10 if top else 0.5


def choose(t: dict, k: int, now: float | None = None) -> list[dict]:
    now = time.time() if now is None else now

    def priority(e):
        last = e["stats"]["last_visit"]
        return float("inf") if not last else (now - last) / 3600 * (0.5 + _yield(e))

    act = active(t)
    order = sorted(range(len(act)), key=lambda i: (-priority(act[i]), i))
    return [act[i] for i in order[:k]]


def record_visit(e: dict, scores: list[float], candidates: int, now: float | None = None, *, fetched: bool = True):
    s = e["stats"]
    s["last_visit"] = time.time() if now is None else now
    if not fetched:
        return
    s["visits"] += 1
    s["screened"] += len(scores)
    s["scores"] = (s["scores"] + [round(x, 1) for x in scores])[-30:]
    if scores:
        s["best"] = max(scores) if s["best"] is None else max(s["best"], max(scores))
    s["candidates"] += candidates


def _log(log: Path, rec: dict) -> None:
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def rest(t: dict, log: Path, now: float | None = None) -> list[str]:
    """Rest unproductive grown topics; give long-resting ones another chance."""
    now = time.time() if now is None else now
    changed = []
    for e in t["topics"]:
        s = e["stats"]
        if (e["origin"] == "grown" and e["status"] == "active" and s["visits"] >= REST_RULE["visits"]
                and s["screened"] >= REST_RULE["screened"] and (s["best"] or 0) < REST_RULE["best_below"]):
            e["status"], e["rested"] = "resting", _now_iso(now)
            reason = (f"{s['visits']} visits, {s['screened']} papers, best score {s['best']}/10: "
                      f"nothing reached {REST_RULE['best_below']}/10")
            e["rest_reason"] = reason
            _log(log, {"ts": _now_iso(now), "action": "rested", "topic": e["name"], "reason": reason})
            changed.append(e["name"])
        elif e["status"] == "resting" and e.get("rested"):
            rested = calendar.timegm(time.strptime(e["rested"], "%Y-%m-%dT%H:%M:%SZ"))
            if now - rested > REVIVE_DAYS * 86400 and len(active(t)) < MAX_ACTIVE:
                e["status"] = "active"
                e["stats"].update(visits=0, screened=0, scores=[], best=None)
                _log(log, {"ts": _now_iso(now), "action": "revived", "topic": e["name"],
                           "reason": f"resting more than {REVIVE_DAYS} days: fields change"})
                changed.append(e["name"])
    return changed


def _tokens(s: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", s.lower())
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words}


def similar(a: str, b: str) -> bool:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return False
    if ta <= tb or tb <= ta:
        return True
    return len(ta & tb) / len(ta | tb) >= 0.6


def validate(name: str, t: dict, arxiv, now: float | None = None) -> str | None:
    """None if the proposal may join; otherwise the reason it may not."""
    now = time.time() if now is None else now
    name = normalise(name)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 \-+/'.,]{2,59}", name) or not 2 <= len(name.split()) <= 6:
        return "not a short search phrase (2-6 words, plain characters)"
    try:
        from .whatif import safety_screen
        flagged = safety_screen(name)
    except Exception:  # noqa: BLE001 - without the screen nothing new joins
        return "harm screen unavailable"
    if flagged:
        return f"harm screen: {flagged}"
    for e in t["topics"]:
        if similar(name, e["name"]):
            return f"too close to an existing topic ({e['name']})"
    try:
        papers = arxiv(name, 5)
    except Exception as ex:  # noqa: BLE001
        return f"arXiv check failed ({type(ex).__name__})"
    if len(papers) < MIN_RECENT:
        return f"too little recent research in the scout's sources ({len(papers)} papers)"
    newest = max(calendar.timegm(time.strptime(p["published"][:10], "%Y-%m-%d")) for p in papers if p.get("published"))
    if now - newest > RECENT_DAYS * 86400:
        return f"no new paper in the scout's sources in {RECENT_DAYS} days"
    return None


def recent_highlights(log: Path, now: float, days: int = 14, k: int = 8) -> list[dict]:
    if not log.exists():
        return []
    out = []
    for line in log.read_text().splitlines():
        try:
            e = json.loads(line)
            ts = calendar.timegm(time.strptime(e["ts"], "%Y-%m-%dT%H:%M:%SZ"))
        except (ValueError, KeyError):
            continue
        scores = [s["score"] for s in e.get("screens", []) if "score" in s]
        if scores and now - ts < days * 86400:
            out.append({"title": e["title"], "topic": e["topic"], "score": min(scores),
                        "claim": next((s.get("claim") for s in e["screens"] if s.get("claim")), "")})
    return sorted(out, key=lambda x: -x["score"])[:k]


def grow(t: dict, model, *, screened_log: Path, log: Path, arxiv, ask_json, now: float | None = None) -> list[str]:
    """Propose, check and add new topics; returns the names added."""
    now = time.time() if now is None else now
    if now - t.get("last_growth", 0.0) < GROW_INTERVAL_H * 3600 or len(active(t)) >= MAX_ACTIVE or model is None:
        return []
    t["last_growth"] = now   # also on failure: one attempt per interval
    room = min(GROW_PER_DAY, MAX_ACTIVE - len(active(t)))
    lines = [f"- {e['name']} ({e['origin']}, {e['status']}; visits {e['stats']['visits']}, best "
             f"{e['stats']['best'] if e['stats']['best'] is not None else '-'}/10)" for e in t["topics"]]
    hi = recent_highlights(screened_log, now)
    user = ("CURRENT TOPICS:\n" + "\n".join(lines) + "\n\nMOST PROMISING RECENT PAPERS:\n"
            + ("\n".join(f"- [{h['score']}/10, topic: {h['topic']}] {h['title']}: {h['claim']}" for h in hi)
               or "(none yet)"))
    proposer = f"{model.name}:{model.model}"
    try:
        d = ask_json(model, GROW_SYSTEM.replace("{n}", str(room + 2)), user)
    except Exception as ex:  # noqa: BLE001
        _log(log, {"ts": _now_iso(now), "action": "grow_failed", "proposer": proposer, "reason": type(ex).__name__})
        return []
    added = []
    for p in (d.get("topics") or [])[: room + 4]:
        name, why = normalise(str(p.get("name", ""))), str(p.get("why", ""))[:300]
        if len(added) >= room:
            break
        reason = validate(name, t, arxiv, now)
        if reason:
            _log(log, {"ts": _now_iso(now), "action": "rejected", "topic": name, "proposer": proposer,
                       "reason": reason})
            continue
        t["topics"].append(_entry(name, "grown", now, why, proposer))
        _log(log, {"ts": _now_iso(now), "action": "added", "topic": name, "proposer": proposer, "why": why})
        added.append(name)
    return added


def render(t: dict, path: Path) -> None:
    rows = sorted(t["topics"], key=lambda e: (e["status"] != "active", -(e["stats"]["best"] or -1), e["name"]))
    L = ["# Scout research topics", "", "The scout's agenda, growing on its own (hive/scout_topics.py). Add your own "
         "by putting a plain line of text into `registry/scout/topics.json` → `topics`.", "",
         f"Active: {len(active(t))} · Resting: {sum(e['status'] == 'resting' for e in t['topics'])}", "",
         "| Topic | Origin | Status | Visits | Papers | Best | Candidates | Added | Why |",
         "|---|---|---|---|---|---|---|---|---|"]
    for e in rows:
        s = e["stats"]
        L.append(f"| {e['name']} | {e['origin']} | {e['status']} | {s['visits']} | {s['screened']} | "
                 f"{s['best'] if s['best'] is not None else '-'} | {s['candidates']} | {e['added'][:10]} | "
                 f"{(e.get('why') or e.get('rest_reason') or '').replace('|', '/')} |")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(L) + "\n")
