"""Discovery alerts (creator's request 2026-12-12): its own notification, with its own symbol 🔭, whenever the
autonomous hive finds something potentially revolutionary or at least very interesting.

Two tiers:
    interesting   🔭      worth the creator's attention; phone priority high
    major         🔭‼️    potentially revolutionary; phone priority urgent

A candidate is never announced as a discovery of fact. Every alert says what kind of evidence stands behind it
(a preprint's own claim, a lab simulation, a measurement against a model) and that it is UNVERIFIED until checked.
The gate (`assess`) demotes or drops candidates that fail its rules. It is deliberately conservative, because an
alert that cries wolf teaches the creator to ignore the symbol:
  - "major" needs independent agreement: at least two different screening models rate it highly, a skeptic pass
    found no disqualifying mundane explanation, and nothing marks it retracted. AI agreement alone is still not
    proof: the alert says so.
  - The same finding (fingerprint) is never announced twice.
  - At most MAX_PER_DAY alerts a day; the rest wait in the record (the most significant go first).

Delivery: its own ntfy topic, derived from the paired notification topic (<notify topic>-disc), so it never
disturbs the widget's counts, which are read from the newest message on the main topic. The Android app polls this
topic and shows it on its own "Discoveries" channel with its own telescope icon. The ntfy message carries a short
public-safe headline only; the full record is in registry/discoveries/<id>.json and docs/discoveries/.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "registry" / "discoveries"
DOCS = ROOT / "docs" / "lab" / "discoveries"   # docs/lab is what the runner commits
SYMBOL = "🔭"
TIERS = {"interesting": {"symbol": SYMBOL, "priority": "4", "tags": "telescope"},
         "major": {"symbol": SYMBOL + "‼️", "priority": "5", "tags": "telescope,bangbang"}}
MAX_PER_DAY = 3
REPO = "https://github.com/kbn41891-code/You-eye/blob"


def fingerprint(kind: str, key: str) -> str:
    return hashlib.sha256(f"{kind}|{key.strip().lower()}".encode()).hexdigest()[:16]


def assess(c: dict) -> str | None:
    """The tier a candidate earns under the rules above, or None (not alert-worthy)."""
    if c.get("retracted"):
        return None
    scores = [s for s in c.get("screen_scores", []) if isinstance(s, (int, float))]
    if c["kind"] == "literature":
        if len(scores) < 1 or min(scores) < 7:
            return None
        independent = len({m.split(":")[0] for m in c.get("screeners", [])}) >= 2
        if independent and len(scores) >= 2 and min(scores) >= 9 and not c.get("skeptic_disqualifies", True):
            return "major"
        return None if c.get("skeptic_disqualifies") and min(scores) < 8 else "interesting"
    if c["kind"] == "lab_anomaly":
        # a measurement contradicting an established model whose assumptions all hold, with converged numerics
        z = abs(c.get("z", 0))
        if not c.get("model_valid") or not c.get("measurement_source") or z < 3:
            return None
        return "major" if z >= 5 and c.get("replications", 1) >= 2 else "interesting"
    if c["kind"] == "model_boundary":
        return "interesting" if c.get("all_models_claim_validity") and c.get("exceeds_uncertainty") else None
    return None


def _today_count(store: Path) -> int:
    day = time.strftime("%Y-%m-%d", time.gmtime())
    return sum(1 for p in store.glob("*.json") if json.loads(p.read_text()).get("alerted_day") == day)


def record(c: dict, *, store: Path | None = None, docs: Path | None = None) -> dict | None:
    """Assess and save a candidate. Returns the saved record (with 'tier'), or None if dropped or a duplicate."""
    store, docs = store or STORE, docs or DOCS
    tier = assess(c)
    if tier is None:
        return None
    fp = fingerprint(c["kind"], c.get("key") or c["title"])
    path = store / f"{fp}.json"
    if path.exists():
        return None
    rec = {"id": fp, "tier": tier, "status": "UNVERIFIED", "found": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           **c, "alerted": False}
    store.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=1, ensure_ascii=False))
    _write_doc(rec, docs)
    return rec


def _write_doc(rec: dict, docs: Path) -> None:
    docs.mkdir(parents=True, exist_ok=True)
    sym = TIERS[rec["tier"]]["symbol"]
    L = [f"# {sym} {rec['title']}", "", f"- Tier: **{rec['tier']}** · Status: **{rec['status']}** · Found {rec['found']}",
         f"- Kind: {rec['kind']} · Evidence: {rec.get('evidence', '')}", ""]
    if rec.get("summary"):
        L += [rec["summary"], ""]
    if rec.get("why"):
        L += ["## Why it may matter", "", rec["why"], ""]
    if rec.get("skeptic"):
        L += ["## Skeptic's view (most likely mundane explanation)", "", rec["skeptic"], ""]
    if rec.get("screens"):
        L += ["## Screening (AI opinions, not evidence)", ""]
        L += [f"- {s['model']}: {s.get('score')}/10 - {s.get('reason', '')}" for s in rec["screens"]]
        L.append("")
    if rec.get("sources"):
        L += ["## Sources", ""] + [f"- {s}" for s in rec["sources"]] + [""]
    L += ["## How to verify", ""] + [f"1. {v}" for v in rec.get("verify", [
        "Read the primary source in full, not only the abstract.",
        "Look for an independent replication or a published rebuttal.",
        "Check whether the claim violates a conservation law or depends on an unstated assumption."])]
    (docs / f"{rec['found'][:10]}-{rec['id']}.md").write_text("\n".join(L) + "\n")
    index = sorted(docs.glob("20*.md"), reverse=True)
    (docs / "README.md").write_text("# Discoveries\n\nCandidates the autonomous hive flagged. All are UNVERIFIED "
                                    "until a person or an experiment confirms them.\n\n" + "\n".join(
        f"- [{p.stem}]({p.name}): {p.read_text().splitlines()[0][2:]}" for p in index) + "\n")


def headline(rec: dict) -> str:
    """Public-safe ntfy text: a public paper's title is fine; the creator's own lab work stays generic."""
    t = rec["title"] if rec["kind"] == "literature" else "a lab result needs your attention"
    t = re.sub(r"\s+", " ", t)[:140]
    return f"{TIERS[rec['tier']]['symbol']} {'Potentially major' if rec['tier'] == 'major' else 'Interesting'}: {t}"


def topic(notify_topic: str) -> str:
    return notify_topic + "-disc"


def alert(rec: dict, notify_topic: str | None, *, publish=None, store: Path | None = None) -> bool:
    """Send one alert on the discovery topic. Respects the daily cap. Returns True if sent."""
    store = store or STORE
    if not notify_topic or rec.get("alerted") or _today_count(store) >= MAX_PER_DAY:
        return False
    if publish is None:
        from .relay import publish
    t = TIERS[rec["tier"]]
    publish(topic(notify_topic), headline(rec) + " — UNVERIFIED, tap for the evidence",
            {"Title": f"{t['symbol']} Hive discovery", "Tags": t["tags"], "Priority": t["priority"],
             "Click": f"{REPO}/{os.environ.get('WORK_BRANCH', 'ccr-8f4846f1-u3sjcf')}/docs/lab/discoveries/"
                      f"{rec['found'][:10]}-{rec['id']}.md"})
    rec["alerted"] = True
    rec["alerted_day"] = time.strftime("%Y-%m-%d", time.gmtime())
    (store / f"{rec['id']}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False))
    return True


def pending(store: Path | None = None) -> list[dict]:
    """Recorded but not yet alerted (over the daily cap), most significant first."""
    store = store or STORE
    recs = [json.loads(p.read_text()) for p in store.glob("*.json")] if store.exists() else []
    recs = [r for r in recs if not r.get("alerted")]
    return sorted(recs, key=lambda r: (r["tier"] != "major", -min(r.get("screen_scores") or [0])))


def flush(notify_topic: str | None, *, publish=None, store: Path | None = None) -> int:
    n = 0
    for rec in pending(store):
        if alert(rec, notify_topic, publish=publish, store=store):
            n += 1
    return n
