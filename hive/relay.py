"""Secure phone <-> cloud hive relay (no open ports, no new account, no new key for the creator).

The cloud machine accepts no incoming connections, so phone and hive meet at a relay both can reach:
ntfy.sh, a free public message service (no account). The relay only ever carries ciphertext:

- Pairing secret: 32 random bytes, kept in the creator's PRIVATE Hugging Face Space (`config.js`, never
  in git). The phone app loads it from there; the worker reads it from there with the creator's token.
- Topics are derived from the secret (unguessable). Every message is AES-256-GCM encrypted and
  authenticated with a key derived from the secret: nobody without the secret can read or forge one.
- Freshness: requests older than 15 minutes or with an id already seen are refused (no replays).
- Permission boundary: the worker accepts only these request types, with size and rate limits, and
  never runs commands or touches files:
    ask     {question, mode: tank|hive|quick, context?}  -> the hive answers (cloud minds + observers)
    status  {}                                           -> members, leaderboard, last backup
    switch  {name, on}                                   -> switch a council member on or off (hive/switches.py)
    log     {turns: [...]} or {part: {turn, i, n, enc, data}} -> chat turns into the permanent memory (hive/archive.py)
- Audit: every request and reply is recorded in the ledger.

  python -m hive.relay serve [--once] [--interval 15]
  python -m hive.relay send "question" [--mode hive]   # the phone side, for tests
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELAY = "https://ntfy.sh"
SPACE = "Kory9366/youeye-hive"
MAX_AGE_S = 15 * 60
MAX_QUESTION = 4000
MAX_CONTEXT = 8000
MAX_PER_HOUR = 20
TYPES = ("ask", "status", "note", "decide", "whatif", "health", "liveness", "switch", "log")
WHATIF_DEPTHS = ("quick", "deep")
QUEUED_TYPES = ("decide", "note", "switch", "log")   # handled at the runner's next run, so they may wait hours
MAX_OFF = 200   # names in the off-list an ask may carry
MAX_QUEUED_AGE_S = 26 * 3600
MODES = {"quick": 0, "hive": 3, "tank": 5}  # debate round cap per mode (the debate stops earlier once no new ground is made)


# ---- crypto (same construction as the phone app's WebCrypto code) ------------------------------
def derive(secret_hex: str) -> dict:
    s = bytes.fromhex(secret_hex)
    h = lambda label: hmac.new(s, label.encode(), hashlib.sha256)
    return {"key": h("youeye-relay-key").digest(), "req": "yeh-" + h("req").hexdigest()[:32],
            "resp": "yeh-" + h("resp").hexdigest()[:32], "notify": "yeh-" + h("notify").hexdigest()[:32]}


def seal(keys: dict, payload: dict) -> str:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    iv = os.urandom(12)
    ct = AESGCM(keys["key"]).encrypt(iv, json.dumps(payload).encode(), b"youeye-v1")
    return json.dumps({"v": 1, "iv": base64.b64encode(iv).decode(), "ct": base64.b64encode(ct).decode()})


def unseal(keys: dict, message: str) -> dict | None:
    """The payload, or None if the message was not made with the secret (or was altered)."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    try:
        env = json.loads(message)
        return json.loads(AESGCM(keys["key"]).decrypt(base64.b64decode(env["iv"]), base64.b64decode(env["ct"]), b"youeye-v1"))
    except Exception:
        return None


# ---- transport ---------------------------------------------------------------------------------
def _http(method: str, url: str, data: bytes | None = None, headers: dict | None = None) -> bytes:
    # The free relay rate-limits per IP, and this cloud machine shares its IP: back off and retry.
    for attempt in range(6):
        req = urllib.request.Request(url, data=data, method=method, headers={"User-Agent": "youeye-hive/1.0", **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == 5:
                raise
            time.sleep(min(60, float(e.headers.get("Retry-After") or 5 * 2 ** attempt)))
    raise RuntimeError("unreachable")


def header_value(v) -> str:
    """HTTP headers carry only Latin-1; a title with an emoji (the scout's 🔭) crashed every scout step from 13 to 17
    Dec 2026 and no discovery alert was sent. ntfy reads RFC 2047 encoded headers, so encode those few."""
    v = str(v)
    try:
        v.encode("latin-1")
        return v
    except UnicodeEncodeError:
        import base64
        return "=?UTF-8?B?" + base64.b64encode(v.encode()).decode() + "?="


def publish(topic: str, body: str, headers: dict | None = None):
    _http("POST", f"{RELAY}/{topic}", body.encode(),
          {"Content-Type": "text/plain", **{k: header_value(v) for k, v in (headers or {}).items()}})


def poll(topic: str, since: str = "15m") -> list[dict]:
    """Messages on a topic; bodies over ntfy's 4 KB limit arrive as attachments and are fetched."""
    raw = _http("GET", f"{RELAY}/{topic}/json?poll=1&since={since}").decode()
    out = []
    for line in raw.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("event") != "message":
            continue
        body = ev.get("message", "")
        if ev.get("attachment"):
            try:
                body = _http("GET", ev["attachment"]["url"]).decode()
            except Exception:
                continue
        out.append({"id": ev["id"], "time": ev["time"], "body": body})
    return out


def pairing_secret(create: bool = False) -> str:
    """Read the pairing secret from the private Space's config.js (creating it there if asked)."""
    os.environ.setdefault("HF_TOKEN", "proxy-injected")
    from huggingface_hub import HfApi
    api = HfApi()
    if not api.space_info(SPACE).private:
        raise SystemExit(f"{SPACE} is not private: refusing to use it for the pairing secret")
    path = api.hf_hub_download(SPACE, "config.js", repo_type="space", force_download=True)
    js = Path(path).read_text()
    m = re.search(r'HIVE_RELAY\s*=\s*\{\s*secret:\s*"([0-9a-f]{64})"', js)
    if m:
        return m.group(1)
    if not create:
        raise SystemExit("no pairing secret in the Space yet: run `python -m hive.relay pair`")
    secret = secrets.token_hex(32)
    js = js.rstrip() + f'\nwindow.HIVE_RELAY = {{secret: "{secret}"}};\n'
    import io
    api.upload_file(path_or_fileobj=io.BytesIO(js.encode()), path_in_repo="config.js", repo_id=SPACE, repo_type="space",
                    commit_message="relay pairing secret")
    return secret


# ---- worker -------------------------------------------------------------------------------------
class Worker:
    def __init__(self, secret: str, handler=None, state: Path | None = None, ledger=None):
        self.keys = derive(secret)
        self.handler = handler or default_handler
        self.db = sqlite3.connect(state or ROOT / ".memory" / "relay.sqlite")
        self.db.execute("CREATE TABLE IF NOT EXISTS seen (id TEXT PRIMARY KEY, ts REAL)")
        self.ledger = ledger

    def check(self, req: dict | None) -> str | None:
        """Why a request is refused, or None if it is allowed."""
        if req is None:
            return "not sealed with the pairing secret"
        if req.get("type") not in TYPES:
            return f"type not allowed: {req.get('type')!r}"
        if not isinstance(req.get("id"), str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,64}", req["id"]):
            return "bad id"
        age = MAX_QUEUED_AGE_S if req.get("type") in QUEUED_TYPES else MAX_AGE_S
        if abs(time.time() - float(req.get("ts", 0))) > age:
            return "too old (or clock wrong)"
        if self.db.execute("SELECT 1 FROM seen WHERE id=?", (req["id"],)).fetchone():
            return "replayed id"
        if len(str(req.get("question", ""))) > MAX_QUESTION or len(str(req.get("context", ""))) > MAX_CONTEXT:
            return "too long"
        if req.get("type") == "ask" and (not str(req.get("question", "")).strip() or req.get("mode", "hive") not in MODES):
            return "ask needs a question and a mode of " + "/".join(MODES)
        if req.get("type") == "whatif" and (not str(req.get("question", "")).strip()
                                            or req.get("depth", "deep") not in WHATIF_DEPTHS):
            return "whatif needs a question and a depth of " + "/".join(WHATIF_DEPTHS)
        if req.get("type") == "switch":
            from .switches import valid_name
            if not valid_name(req.get("name")) or not isinstance(req.get("on"), bool):
                return "switch needs a member name and on: true/false"
        if "off" in req:
            from .switches import valid_name
            off = req["off"]
            if not isinstance(off, list) or len(off) > MAX_OFF or not all(valid_name(n) for n in off):
                return "off must be a list of member names"
        if "include" in req:
            from .switches import valid_name
            inc = req["include"]
            if not isinstance(inc, list) or len(inc) > MAX_OFF or not all(valid_name(n) for n in inc):
                return "include must be a list of member names"
        if req.get("type") == "decide":
            if not isinstance(req.get("task"), int) or req.get("decision") not in ("approve", "deny", "send_back"):
                return "decide needs a task number and a decision of approve/deny/send_back"
            if not str(req.get("note", "")).strip() or len(str(req["note"])) > MAX_QUESTION:
                return "decide needs a short note"
        if req.get("type") == "note" and not (0 < len(str(req.get("text", "")).strip()) <= MAX_QUESTION):
            return "note needs text"
        if req.get("type") == "log":   # chat turns for the permanent memory (hive/archive.py): not rate-limited
            from .archive import check_log
            return check_log(req)
        recent = self.db.execute("SELECT COUNT(*) FROM seen WHERE ts > ?", (time.time() - 3600,)).fetchone()[0]
        if recent >= MAX_PER_HOUR:
            return "rate limit: too many requests this hour"
        return None

    def handle(self, message: str) -> dict | None:
        req = unseal(self.keys, message)
        why = self.check(req)
        if why:
            self._audit("relay refused", why, req)
            return None if req is None else {"id": req.get("id"), "error": why}  # never answer forgeries
        # Chat turns sent for the archive do not count towards the hourly limit (their time is stored as 0).
        self.db.execute("INSERT INTO seen VALUES (?,?)", (req["id"], 0 if req["type"] == "log" else time.time()))
        self.db.commit()
        try:
            result = self.handler(req)
        except Exception as e:
            result = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
        reply = {"id": req["id"], "ts": time.time(), **result}
        if not (req["type"] == "log" and not reply.get("error")):   # an archived turn is its own ledger entry
            self._audit("relay request", f"{req['type']}: {str(req.get('question', ''))[:100]}", req, reply)
        return reply

    def _audit(self, title, detail, req, reply=None):
        if self.ledger is not None:
            self.ledger.add("evidence", f"{title}: {detail}"[:200], division="app", actor="hive.relay", actor_type="system",
                            data={"id": (req or {}).get("id"), "type": (req or {}).get("type"),
                                  "ok": bool(reply and not reply.get("error"))})

    def run_once(self, since: str = "15m") -> int:
        n = 0
        for msg in poll(self.keys["req"], since):
            key = "msg:" + msg["id"]  # each relay message is handled once, however often it is polled
            if self.db.execute("SELECT 1 FROM seen WHERE id=?", (key,)).fetchone():
                continue
            self.db.execute("INSERT INTO seen VALUES (?,?)", (key, 0)); self.db.commit()
            reply = self.handle(msg["body"])
            if reply is not None and not reply.pop("quiet", False):   # archived turns are confirmed by the inbox
                publish(self.keys["resp"], seal(self.keys, reply))
                n += 1
        return n


def default_handler(req: dict) -> dict:
    from memory.ledger import default_ledger

    from . import seats, switches
    led = default_ledger()
    try:
        if req["type"] == "log":   # chat turns from the phone, into the permanent memory (hive/archive.py)
            from .archive import handle_log
            return handle_log(req, led)
        if req["type"] in QUEUED_TYPES:
            from . import inbox
            return inbox.handle(req, led)
        if req["type"] == "status":
            from . import whatif
            last = next(iter(led.entries("backup", limit=1)), None)
            return {"members": seats.members(led), "leaderboard": led.leaderboard()[:10],
                    "last_backup": last.ts if last else None, "capability": whatif.capability()}
        if req["type"] == "health":
            from . import whatif
            return {"capability": whatif.capability()}
        if req["type"] == "liveness":
            from . import liveness
            return liveness.report(led, live=bool(req.get("live")))
        if req["type"] == "whatif":
            from . import whatif
            rec = whatif.run(req["question"], depth=req.get("depth", "deep"), off=set(req.get("off") or ()))
            return {"answer": whatif.render(rec), "tier": rec.get("tier"), "whatif_id": rec["id"],
                    "capability": rec.get("capability"), "used": rec.get("council_used", []),
                    "seconds": rec.get("seconds")}
        from .archive import LedgerMemory, web_brief
        from .council import Council, default_minds, default_synth
        q = req["question"] + (f"\n\nCONTEXT FROM THE PHONE:\n{req['context']}" if req.get("context") else "")
        web = None
        if req["mode"] != "quick":   # the internet, looked up first and remembered (hive/archive.py)
            try:
                web = web_brief(req["question"], led)
                q += f"\n\nFROM THE INTERNET (looked up just now; weigh each source, cite what you use):\n{web['text']}"
            except Exception:   # noqa: BLE001 - the answer goes ahead without it
                web = None
        off = set(req.get("off") or ())   # members the creator switched off on the phone (counts at once)
        inc = set(req.get("include") or ())  # benched seats the creator pulled INTO this debate from the picker
        live = [] if req["mode"] == "quick" else [m for m in seats.pick_live_members(led) if m[0] not in off]
        if inc and req["mode"] != "quick":  # add explicitly-picked seats the per-question cap left out
            have = {m[0] for m in live}
            live += [m for m in seats.local_members(led, "seat", live_only=True)
                     if m[0] in inc and m[0] not in have and m[0] not in off]
        minds = default_minds(1 if req["mode"] == "quick" else 4, off=off) + live  # quick stays quick
        obs = [] if req["mode"] == "quick" else [m for m in seats.pick_observers(led) if m[0] not in off]
        # The creator's pipeline (docs/hive/HIVE-DESIGN.md): the seats debate to stagnation, observers speak only at
        # the observer moment, then the council - Claude, who runs it (decision 53) - reviews the draft and every
        # finding. Manus is the auditor: it checks the council's answers in its twice-daily audit, not one by one.
        staged = req["mode"] != "quick"
        gone = off | switches.off_set()
        council = ("claude",) if staged and "claude" not in gone else ()
        if council:   # the second seat: the blind exam's winner, once the creator approved it (hive/seat_exam.py)
            from . import council_cases
            seat = council_cases.current_seat()
            if seat and seat not in gone:
                council = ("claude", "seat")
        t = Council(minds, default_synth(), LedgerMemory(led), None, debate_rounds=MODES[req["mode"]], observers=obs, ledger=led,
                    timeout=900, staged=staged, council=council).ask(q)
        answer = t.answer
        if t.case:
            answer += (f"\n\n(This is the seats' answer. Claude, who runs the council, will review it with every "
                       f"finding at its next session (case #{t.case})"
                       + (", then the council seat checks Claude's review" if "seat" in council else "")
                       + "; the reviewed answer arrives in your notices.)")
        return {"answer": answer, "minds": list(t.minds), "failed": t.failed, "rounds": len(t.rounds), "stop": t.stop,
                "observers": {o: {k: v for k, v in i.items() if k != "reviews"} for o, i in t.observers.items()},
                "used": t.used, "seconds": t.seconds, "stages": t.stages, "case": t.case,
                "sources": [{"title": s["title"], "url": s["url"]} for s in (web or {}).get("sources", [])]}
    finally:
        led.close()


def send(secret: str, payload: dict, wait_s: float = 900) -> dict | None:
    """Phone side (used by tests and the CLI): send a request and wait for its reply."""
    keys = derive(secret)
    payload = {"id": secrets.token_urlsafe(12), "ts": time.time(), **payload}
    publish(keys["req"], seal(keys, payload))
    end = time.time() + wait_s
    while time.time() < end:
        for msg in poll(keys["resp"], "15m"):
            r = unseal(keys, msg["body"])
            if r and r.get("id") == payload["id"]:
                return r
        time.sleep(5)
    return None


KNOWLEDGE_SYNC_S = 3600


def sync_knowledge() -> dict | None:
    """Bring new records into the hive's knowledge base (memory/knowledge.py); failures are logged, never fatal."""
    try:
        from memory import Memory, default_embedder, default_store
        from memory.knowledge import sync
        from memory.ledger import default_ledger
        root = ROOT / ".memory"
        out = sync(Memory(root, default_embedder(), default_store(root)), default_ledger())
        print(time.strftime("%H:%M:%S"), "knowledge synced:", json.dumps(out["sources"]), flush=True)
        return out
    except Exception as e:
        print("knowledge sync error:", type(e).__name__, str(e)[:200], file=sys.stderr, flush=True)
        return None


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hive.relay")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pair")
    s = sub.add_parser("serve"); s.add_argument("--once", action="store_true"); s.add_argument("--interval", type=float, default=15)
    s.add_argument("--hours", type=float, default=12)
    c = sub.add_parser("send"); c.add_argument("question"); c.add_argument("--mode", default="hive")
    a = ap.parse_args(argv)
    if a.cmd == "pair":
        pairing_secret(create=True)
        print("pairing secret is in the private Space's config.js")
        return
    secret = pairing_secret()
    if a.cmd == "send":
        print(json.dumps(send(secret, {"type": "ask", "question": a.question, "mode": a.mode}), indent=1))
        return
    from memory.ledger import default_ledger
    w = Worker(secret, ledger=default_ledger())
    end = time.time() + a.hours * 3600
    next_sync = time.time() + KNOWLEDGE_SYNC_S
    while True:
        try:
            n = w.run_once()
            if n:
                print(time.strftime("%H:%M:%S"), f"answered {n}", flush=True)
        except Exception as e:  # relay hiccup: keep serving
            print("relay error:", type(e).__name__, str(e)[:120], file=sys.stderr, flush=True)
        if time.time() > next_sync:  # keep the knowledge base current: new debates, answers and work
            next_sync = time.time() + KNOWLEDGE_SYNC_S
            sync_knowledge()
        if a.once or time.time() > end:
            break
        time.sleep(a.interval)


if __name__ == "__main__":
    main()
