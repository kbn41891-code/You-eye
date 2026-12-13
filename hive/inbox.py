"""The creator's inbox: hive work waiting for a decision, and the creator's decisions and notes coming back.

Asked for by the creator (2026-12-11): approve / deny / send back from the phone, the creator's tap being
final, with a warning when Claude and Manus have not checked the work yet; one always-ready bar on the
phone for talking to the hive, with decisions arriving as pop-ups.

How it moves (no server, no new account, nothing readable in transit):
- Out (hive -> phone): `snapshot()` lists what waits for a decision. It is sealed with the pairing
  secret (AES-256-GCM, hive/relay.py) and written as `inbox.json` into the creator's PRIVATE app Space,
  so the phone app opens it instantly. When something new is waiting, a short plain notice goes to the
  phone's notification topic (text: only "N decisions waiting"; no work content leaves sealed form).
- In (phone -> hive): the app sends sealed `decide` and `note` requests over the encrypted relay. The
  scheduled runner (and any Claude session) picks them up at its next run: ntfy keeps them 12 hours and
  the runner runs every 4. Decisions are applied as the creator's own (`by="creator"`) and recorded in
  the ledger as human decisions.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import time
from pathlib import Path

SNAPSHOT_FILE = "inbox.json"
APP_URL = "https://huggingface.co/spaces/Kory9366/youeye-hive"
MAX_WORK_CHARS = 6000


def _review_state(tid: int, reviews=None) -> dict:
    from . import final_review
    rs = [r for r in final_review.all_reviews(reviews or final_review.STORE) if r["subject"] == f"work:{tid}"]
    if not rs:
        return {"checked": False, "state": "not reviewed", "text": "Claude and Manus have not checked this yet"}
    r = rs[-1]
    if r["state"] == "settled":
        return {"checked": True, "state": "settled", "outcome": r.get("outcome"),
                "text": f"Claude and Manus agreed: {r.get('outcome')}"}
    return {"checked": False, "state": r["state"],
            "text": {"debating": "Claude and Manus are still debating this",
                     "escalated": "Claude and Manus disagree: your call",
                     "manus_unavailable": "Manus could not check this; Claude only"}.get(r["state"], r["state"])}


def pending(store=None, reviews=None) -> list[dict]:
    from . import work
    out = []
    for t in work.tasks(store or work.STORE):
        if t["state"] != "awaiting_approval":
            continue
        rnd = t.get("round", 1)
        out.append({"id": t["id"], "title": t["title"], "division": t["division"], "round": rnd,
                    "author": t.get("final_by") or t.get("author"),
                    "work": str(t.get("final") or "")[:MAX_WORK_CHARS],
                    "reviews": [{"by": r["reviewer"], "verdict": r["verdict"], "notes": str(r["notes"])[:400]}
                                for r in t.get("reviews", []) if r.get("round", 1) == rnd],
                    "final_review": _review_state(t["id"], reviews)})
    return out


# The widget's four coloured pop-ups (the creator's design, 2026-12-11). Counts only travel in plain text;
# the summaries stay sealed in the snapshot and are shown only inside the app.
ALERT_HOURS = 48
ALERT_MAX = 9


def alerts(items: list[dict], ledger=None, now: float | None = None) -> dict:
    """red: decisions waiting for you; yellow: problems; green: finished and approved; blue: hive updates."""
    out = {"red": [{"title": f"#{p['id']} {p['title']}", "summary": (p.get("final_review") or {}).get("text", "")}
                   for p in items][:ALERT_MAX],
           "yellow": [], "green": [], "blue": []}
    if ledger is None:
        return out
    import datetime as dt
    cutoff = (now or time.time()) - ALERT_HOURS * 3600

    def recent(kinds):
        es = [e for k in kinds for e in ledger.entries(k)]
        es = [e for e in es if dt.datetime.fromisoformat(e.ts.replace("Z", "+00:00")).timestamp() >= cutoff]
        return [{"title": e.title[:140], "summary": e.body[:400], "at": e.ts, "by": e.actor}
                for e in sorted(es, key=lambda e: e.id, reverse=True)[:ALERT_MAX]]
    out["yellow"] = recent(["failure"])
    out["green"] = recent(["approval", "code_change"])
    out["blue"] = recent(["decision"])
    # True totals (the lists above hold at most ALERT_MAX items; the widget shows "9+" from these totals).
    out["counts"] = {"red": len(items), **{c: len(recent_all(ledger, k, cutoff)) for c, k in
                                          (("yellow", ["failure"]), ("green", ["approval", "code_change"]),
                                           ("blue", ["decision"]))}}
    return out


def recent_all(ledger, kinds, cutoff) -> list:
    import datetime as dt
    return [e for k in kinds for e in ledger.entries(k)
            if dt.datetime.fromisoformat(e.ts.replace("Z", "+00:00")).timestamp() >= cutoff]


def refresh() -> dict | None:
    """Send the phone the current counts right away (called whenever work changes them). Never raises."""
    try:
        from memory.ledger import default_ledger
        led = default_ledger()
        try:
            return sync(led)
        finally:
            led.close()
    except Exception as e:   # noqa: BLE001 - the phone update must never break the work that triggered it
        return {"error": f"{type(e).__name__}: {str(e)[:160]}"}


LOW = 0.5   # a resource with less than half left counts toward the orange pop-up


def low_resources(rows=None, resting=None) -> dict:
    """orange: what the hive is running low on, most lacking first, plus the safe storage total."""
    from . import resources
    rows = rows if rows is not None else resources.load()
    short = resources.shortages(rows, resting=resting)
    items = [{"title": s["title"], "summary": s["summary"], "left": s["left"]} for s in short]
    return {"orange": [i for i in items if i["left"] < LOW], "all": items, "storage": resources.storage_total(rows)}


def activity(store=None, limit: int = 12) -> dict:
    """What the hive is working on, in the order it will do it (shown in the app as "Hive at work")."""
    from . import work
    ts = work.tasks(store or work.STORE)
    queued = sorted([t for t in ts if t["state"] in ("open", "waiting_for_quota", "waiting_for_kaggle")],
                    key=lambda t: (-t.get("priority", 5), t["id"]))
    finished = sorted([t for t in ts if t["state"] in ("awaiting_approval", "approved", "denied")],
                      key=lambda t: t["id"], reverse=True)
    row = lambda t: {"id": t["id"], "title": t["title"], "priority": t.get("priority", 5), "state": t["state"],
                     "division": t["division"], "from": (t.get("source") or "creator/claude").split(":")[0]}
    return {"queued": [row(t) for t in queued[:limit]], "queued_total": len(queued),
            "finished": [row(t) for t in finished[:6]], "total": len(ts)}


def notice_text(snap: dict) -> str:
    """The plain notice: counts only, never content. Starts with the decisions count (older widgets read it)."""
    n = len(snap["pending"])
    text = f"{n} decision{'s' if n != 1 else ''} waiting for you" if n else "No decisions waiting"
    a = snap.get("alerts")
    if a:
        n = a.get("counts") or {c: len(a[c]) for c in ("yellow", "green", "blue")}
        y, g, b = n["yellow"], n["green"], n["blue"]
        text += f" · {y} problem{'s' if y != 1 else ''} · {g} done · {b} update{'s' if b != 1 else ''}"
    low = snap.get("resources")
    if low is not None:
        text += f" · {len(low['orange'])} running low"
    if snap.get("app_version"):   # the widget compares this with its own version: a newer one shows the update bubble
        text += f" · app {snap['app_version']}"
    return text


def app_version() -> str | None:
    """The newest phone app version (written into the private Space by the app's build). None if unknown."""
    try:
        from huggingface_hub import hf_hub_download

        from .relay import SPACE
        v = json.loads(Path(hf_hub_download(SPACE, "app-version.json", repo_type="space", force_download=True)).read_text())["version"]
        return v if re.fullmatch(r"1\.\d{1,6}", v) else None
    except Exception:   # noqa: BLE001 - no file yet or offline: just no update bubble
        return None


def snapshot(store=None, ledger=None, reviews=None) -> dict:
    snap = {"type": "inbox", "ts": time.time(), "pending": pending(store, reviews)}
    snap["alerts"] = alerts(snap["pending"], ledger)
    try:   # findings for the creator (hive/notices.py): open actions stay yellow until resolved; updates blue 48 h
        from . import notices
        extra = notices.for_app()
        a = snap["alerts"]
        for colour in ("yellow", "blue"):
            a[colour] = (extra[colour] + a[colour])[:ALERT_MAX]
            if "counts" in a:
                a["counts"][colour] += len(extra[colour])
    except Exception:   # noqa: BLE001 - a broken notices file must not stop the inbox
        pass
    snap["activity"] = activity(store)
    try:   # the hive's own audit of itself (hive/health.py), shown in the app under "Hive health"
        from . import health
        snap["health"] = health.load()
    except Exception:   # noqa: BLE001
        snap["health"] = None
    try:   # every council member and whether the creator has it switched on (the app's council panel)
        from . import switches
        snap["council"] = switches.roster(ledger)
    except Exception:   # noqa: BLE001
        snap["council"] = []
    try:   # invite programs the hive has confirmed (both people get a bonus), shown in the app's invites sheet
        from . import referrals
        snap["referrals"] = referrals.confirmed()
    except Exception:   # noqa: BLE001
        snap["referrals"] = []
    try:
        snap["resources"] = low_resources()
    except Exception as e:  # noqa: BLE001 - a missing registry must not stop the inbox
        snap["resources"] = {"orange": [], "all": [], "storage": None, "error": str(e)[:200]}
    if ledger is not None:
        try:   # the phone's chat turns the hive has archived (the app clears them from its outbox) and the monthly
            from . import archive   # memory files it can search (hive/archive.py)
            snap["archive"] = archive.status(ledger)
        except Exception:   # noqa: BLE001
            snap["archive"] = None
        recent = sorted(ledger.entries("approval") + ledger.entries("rejection"), key=lambda e: e.id)[-8:]
        snap["recent_decisions"] = [{"title": e.title, "by": e.actor, "at": e.ts} for e in reversed(recent)]
        notes = [e for e in sorted(ledger.entries("note"), key=lambda e: e.id) if e.actor == "creator"][-8:]
        snap["your_notes"] = [{"text": e.body[:300], "at": e.ts, "entry": e.id} for e in reversed(notes)]
    return snap


# ---- requests from the phone -------------------------------------------------------------------
# Job keys on the phone (creator, 2026-12-11). division None: recorded for the hive, not yet automatic.
JOBS = {
    "game": ("reasoning", "Make a game", "Design this game and write its complete, working code as one HTML file that "
             "runs on a phone (touch controls), then say how to play it. No outside downloads."),
    "app": ("reasoning", "Make an app", "Plan this app and write its complete, working code as one HTML file that runs "
            "on a phone, then say how to use it. No outside downloads, no accounts, nothing paid."),
    "picture": (None, "Picture request", ""),
}
def handle(req: dict, ledger, store=None, reviews=None) -> dict:
    from . import final_review, work
    store = store or work.STORE
    if req["type"] == "switch":   # the creator's council panel (hive/switches.py)
        from . import switches
        return switches.set_on(req["name"], bool(req["on"]), by="creator", ledger=ledger)
    if req["type"] == "note":
        job = req.get("job") if req.get("job") in JOBS else None
        e = ledger.add("note", f"{JOBS[job][1]} (creator, phone)" if job else "Message from the creator (phone)",
                       body=str(req["text"]), division="app", actor="creator", actor_type="human",
                       data={"via": "phone", "request": req["id"], **({"job": job} if job else {})})
        out = {"ok": True, "entry": e.id}
        if job and JOBS[job][0]:   # a job the work queue can do: it becomes a task, first in line after urgent work
            division, title, brief = JOBS[job]
            t = work.add(f"{title}: {str(req['text'])[:80]}", brief + "\n\nThe creator asked for:\n" + str(req["text"]),
                         division, by="creator", ledger=ledger, store=store)
            t["priority"] = 8
            work.save(t, store)
            out["task"] = t["id"]
        return out
    tid, decision, note = req["task"], req["decision"], str(req["note"]).strip()
    if decision == "send_back":
        work.send_back(tid, note, by="creator", ledger=ledger, store=store)
        return {"ok": True, "task": tid, "state": "open"}
    t = work.decide(tid, decision == "approve", "creator", note, ledger=ledger, store=store,
                    reviews_store=reviews or final_review.STORE)
    return {"ok": True, "task": tid, "state": t["state"]}


def process(secret: str, ledger) -> int:
    """Apply every decision and note waiting on the relay (up to ntfy's 12-hour cache)."""
    from .relay import Worker
    return Worker(secret, ledger=ledger).run_once(since="12h")


# ---- out to the phone ----------------------------------------------------------------------------
def publish(secret: str, snap: dict, *, api=None, state=None, notify=True) -> dict:
    """Write the sealed snapshot into the private Space (only when it changed) and notify about new items."""
    from .relay import SPACE, derive, seal
    from .relay import publish as ntfy_publish
    keys = derive(secret)
    body = {k: v for k, v in snap.items() if k != "ts"}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()
    st = _state(state)
    out = {"changed": digest != st.get("digest"), "notified": False}
    if out["changed"]:
        if api is None:
            import os

            from huggingface_hub import HfApi
            os.environ.setdefault("HF_TOKEN", "proxy-injected")
            api = HfApi()
        if not api.space_info(SPACE).private:
            raise RuntimeError(f"{SPACE} is not private: refusing to publish the inbox there")
        api.upload_file(path_or_fileobj=io.BytesIO(seal(keys, snap).encode()), path_in_repo=SNAPSHOT_FILE,
                        repo_id=SPACE, repo_type="space", commit_message="hive inbox update")
        st["digest"] = digest
    ids = sorted(p["id"] for p in snap["pending"])
    new = [i for i in ids if i not in st.get("notified_ids", [])]
    text = notice_text(snap)
    prev = st.get("notice")
    # States saved before the colour counts existed only know the decisions count.
    changed = text != prev if prev is not None else len(ids) != len(st.get("notified_ids", []))
    if prev is None and not changed:
        st["notice"] = text
    # ntfy keeps a notice only 12 hours, and the widget reads counts from it: repeat the current counts quietly
    # every 6 hours, so the widget stays right even when nothing changed.
    stale = time.time() - st.get("notice_at", 0) > 6 * 3600
    if notify and (new or changed or stale):
        # Every change of the counts goes out (the widget shows them); only new decisions make the phone buzz.
        st["notice"], st["notice_at"] = text, time.time()
        ntfy_publish(keys["notify"], text, {"Title": "Hive", "Click": APP_URL, "Tags": "bee",
                                            "Priority": "4" if new else "1"})
        out["notified"] = True
    st["notified_ids"] = ids
    _save_state(st, state)
    return out


def _state_path(state=None):
    from pathlib import Path
    # In git (committed by the runner), so a fresh runner remembers what it already published and notified.
    return Path(state) if state else Path(__file__).resolve().parent.parent / "registry" / "runner" / "inbox_state.json"


def _state(state=None) -> dict:
    try:
        return json.loads(_state_path(state).read_text())
    except (OSError, ValueError):
        return {}


def _save_state(st: dict, state=None) -> None:
    p = _state_path(state)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(st))


def sync(ledger) -> dict:
    """One full exchange: apply what the phone sent, then publish the current inbox."""
    from .relay import pairing_secret
    secret = pairing_secret()
    applied = process(secret, ledger)
    snap = snapshot(ledger=ledger)
    snap["app_version"] = app_version()
    return {"applied": applied, **publish(secret, snap)}


if __name__ == "__main__":
    from memory.ledger import default_ledger
    led = default_ledger()
    try:
        print(json.dumps(sync(led), indent=1))
    finally:
        led.close()
