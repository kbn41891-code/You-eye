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
import time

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


def snapshot(store=None, ledger=None, reviews=None) -> dict:
    snap = {"type": "inbox", "ts": time.time(), "pending": pending(store, reviews)}
    if ledger is not None:
        recent = sorted(ledger.entries("approval") + ledger.entries("rejection"), key=lambda e: e.id)[-8:]
        snap["recent_decisions"] = [{"title": e.title, "by": e.actor, "at": e.ts} for e in reversed(recent)]
        notes = [e for e in sorted(ledger.entries("note"), key=lambda e: e.id) if e.actor == "creator"][-8:]
        snap["your_notes"] = [{"text": e.body[:300], "at": e.ts, "entry": e.id} for e in reversed(notes)]
    return snap


# ---- requests from the phone -------------------------------------------------------------------
def handle(req: dict, ledger, store=None, reviews=None) -> dict:
    from . import final_review, work
    store = store or work.STORE
    if req["type"] == "note":
        e = ledger.add("note", "Message from the creator (phone)", body=str(req["text"]), division="app",
                       actor="creator", actor_type="human", data={"via": "phone", "request": req["id"]})
        return {"ok": True, "entry": e.id}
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
    n = len(ids)
    if notify and (new or n != len(st.get("notified_ids", []))):
        # Every change of the count goes out (the widget shows it); only new work makes the phone buzz.
        text = f"{n} decision{'s' if n != 1 else ''} waiting for you" if n else "No decisions waiting"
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
    return {"applied": applied, **publish(secret, snapshot(ledger=ledger))}


if __name__ == "__main__":
    from memory.ledger import default_ledger
    led = default_ledger()
    try:
        print(json.dumps(sync(led), indent=1))
    finally:
        led.close()
