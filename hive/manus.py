"""Manus agent API behind a strict spending guard.

The creator's Manus account is linked to a card, so this module may never cause a purchase:

1. Only five read/run endpoints can be called (ALLOWED). No billing, purchase, top-up or account endpoint can be
   reached through this code, whatever a caller asks for.
2. Only the profiles in PROFILES can be requested.
3. Every credit already in the account may be used, down to zero (the creator's choice), but paced: each day's
   allowance is today's refresh credits plus an even share of the rest until the billing period ends, so Manus is
   used regularly and kept for the questions that matter most, not burned in one go.
4. Tripwire: if purchased credits (add-on packs) ever go UP compared with the last check, a purchase or top-up
   happened outside the hive. The module locks itself and records it in the ledger; only the creator can unlock
   (`python -m hive.manus unlock`).
5. Every call, refusal and credit reading goes into the ledger.

What this code cannot do: switch off auto top-up in the creator's Manus billing settings. That switch lives only in
the Manus web app, and the creator must check it is off (see docs/services/manus.md).

The key is never in code or files: the network proxy adds the x-manus-api-key header (placeholder below).
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://api.manus.ai"
ALLOWED = {  # path -> method; nothing else can ever be called
    "/v2/usage.availableCredits": "GET",
    "/v2/usage.list": "GET",
    "/v2/task.create": "POST",
    "/v2/task.detail": "GET",
    "/v2/task.listMessages": "GET",
}
PROFILES = ("lite", "standard", "max")  # any version is fine; the caller picks by how much the question matters
PLACEHOLDER_KEY = "proxy-injected"


class SpendingGuard(Exception):
    """A call was refused to protect the creator's card."""


def allowance(c: dict, now: float | None = None) -> int:
    """Credits the hive may spend today: today's refresh credits, plus an even share of everything else until the
    billing period ends (30 days if no period is reported)."""
    now = now or time.time()
    end = int(c.get("current_period_end") or 0)
    days_left = max(1.0, (end - now) / 86400) if end > now else 30.0
    rest = max(0, _n(c, "total_credits") - _n(c, "refresh_credits"))
    return _n(c, "refresh_credits") + int(rest / days_left)


TEXT_LIMIT = 15000   # Manus caps message text at about 5,000 tokens (docs: task.create); file parts do not count


def message_content(prompt: str, files: list[tuple[str, str, bytes]] | None = None):
    """Short prompts go as plain text. Longer ones are never cut: the complete material goes as an attached file
    (inline file_data, up to 20 MB; docs: open.manus.ai/docs/v2/task.create, ContentPart "File") with a short
    text part that says so, and repeats the start so the task is clear even before the file is opened."""
    import base64
    if files:  # extra attachments (name, mime type, bytes), e.g. a snapshot zip for an independent audit
        parts = message_content(prompt)
        parts = [{"type": "text", "text": parts}] if isinstance(parts, str) else parts
        return parts + [{"type": "file", "file_data": f"data:{mime};base64,{base64.b64encode(b).decode()}",
                         "filename": name, "mime_type": mime} for name, mime, b in files]
    if len(prompt) <= TEXT_LIMIT:
        return prompt
    data = base64.b64encode(prompt.encode()).decode()
    intro = (f"The COMPLETE task and material are in the attached file material.md ({len(prompt):,} characters). "
             "Nothing in it is cut: read ALL of it before answering, and answer in text in this reply.\n\n"
             "It begins:\n" + prompt[:4000] + "\n[... continues in material.md ...]")
    return [{"type": "text", "text": intro},
            {"type": "file", "file_data": f"data:text/markdown;base64,{data}", "filename": "material.md",
             "mime_type": "text/markdown"}]


def free_credits(c: dict) -> int:
    """Credits that cost nothing: refresh (daily/weekly), sign-up grants and live events."""
    return _n(c, "refresh_credits") + _n(c, "free_credits") + _n(c, "event_credits")


def _n(c: dict, k: str) -> int:
    """Manus omits fields that are zero."""
    return int(c.get(k) or 0)


class Manus:
    def __init__(self, state: str | Path | None = None, ledger=None, transport=None):
        # The council calls members from worker threads; one lock keeps the state consistent across them.
        self.db = sqlite3.connect(state or ROOT / ".memory" / "manus.sqlite", check_same_thread=False)
        self._lock = threading.RLock()
        self.db.execute("CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS spend (day TEXT, task_id TEXT, credits INTEGER)")
        self.ledger, self._transport = ledger, transport or self._http

    # ---- plumbing -------------------------------------------------------------------------
    def _get(self, k, default=None):
        r = self.db.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
        return json.loads(r[0]) if r else default

    def _set(self, k, v):
        self.db.execute("INSERT OR REPLACE INTO kv VALUES (?,?)", (k, json.dumps(v))); self.db.commit()

    def _log(self, title, **data):
        if self.ledger is not None:
            self.ledger.add("resource_use" if data.get("ok") else "evidence", f"Manus: {title}"[:200], division="training",
                            actor="hive.manus", actor_type="system", data=data)

    @staticmethod
    def _http(method, url, body):
        req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, method=method,
                                     headers={"x-manus-api-key": os.environ.get("MANUS_API_KEY") or PLACEHOLDER_KEY, "Content-Type": "application/json",
                                              "User-Agent": "youeye-hive/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            return {"ok": False, "error": {"code": str(e.code), "message": e.read()[:300].decode(errors="replace")}}

    def call(self, path: str, body: dict | None = None, query: str = "") -> dict:
        method = ALLOWED.get(path)
        if method is None:
            self._log("refused endpoint", path=path)
            raise SpendingGuard(f"endpoint not allowed: {path}")
        if self._get("locked"):
            raise SpendingGuard("locked: " + self._get("locked"))
        r = self._transport(method, BASE + path + (f"?{query}" if query else ""), body)
        if not r.get("ok", False):
            raise RuntimeError(f"Manus {path}: {r.get('error')}")
        return r

    # ---- guard ----------------------------------------------------------------------------
    def credits(self) -> dict:
        c = self.call("/v2/usage.availableCredits")
        last = self._get("last_credits")
        if last is not None and _n(c, "addon_credits") > _n(last, "addon_credits"):
            why = (f"purchased credits went up ({last.get('addon_credits')} -> {c.get('addon_credits')}): a purchase or "
                   "top-up happened. Check Manus billing; auto top-up must be off.")
            self._set("locked", why)
            self._log("LOCKED: purchase detected", detail=why)
            raise SpendingGuard(why)
        self._set("last_credits", {k: _n(c, k) for k in ("addon_credits", "periodic_credits", "total_credits",
                                                          "refresh_credits", "free_credits", "event_credits")})
        return c

    def _record_spend(self, task_id, used: int) -> None:
        """One row per task, holding the HIGHEST amount ever read for it (a task read while running, or before the
        bill settles, is corrected upward later), on the day of that reading. Never under-counts (Manus review #3);
        a task read many times counts once (13 Dec: 99 credits had read as 373)."""
        day = time.strftime("%Y-%m-%d", time.gmtime())
        with self._lock:
            if not task_id:   # no id: never merged with anything else
                self.db.execute("INSERT INTO spend VALUES (?,?,?)", (day, task_id, used))
            else:
                row = self.db.execute("SELECT MAX(credits) FROM spend WHERE task_id=?", (task_id,)).fetchone()
                if row[0] is None:
                    self.db.execute("INSERT INTO spend VALUES (?,?,?)", (day, task_id, used))
                elif used > row[0]:
                    self.db.execute("DELETE FROM spend WHERE task_id=?", (task_id,))
                    self.db.execute("INSERT INTO spend VALUES (?,?,?)", (day, task_id, used))
            self.db.commit()

    def spent_today(self) -> int:
        day = time.strftime("%Y-%m-%d", time.gmtime())
        # once per task: collect() can be called again after a task ends, and older rows hold repeats of one task
        return self.db.execute("SELECT COALESCE(SUM(c),0) FROM (SELECT MAX(credits) AS c FROM spend WHERE day=? "
                               "GROUP BY COALESCE(task_id, 'row-' || rowid))", (day,)).fetchone()[0]

    def check(self) -> dict:
        """Why a new task may not start (raises), or the credit reading that allows it."""
        c = self.credits()
        total, today, allow = _n(c, "total_credits"), self.spent_today(), allowance(c)
        if total <= 0:
            raise SpendingGuard("no credits left in the account (the hive never buys more)")
        if today >= allow:
            raise SpendingGuard(f"today's share is used: {today}/{allow} credits (pacing keeps credits for every day)")
        return c

    def available(self) -> bool:
        try:
            self.check()
            return True
        except Exception:
            return False

    # ---- work -----------------------------------------------------------------------------
    def run(self, prompt: str, profile: str = "standard", wait_s: float = 1800, poll_s: float = 15,
            files: list[tuple[str, str, bytes]] | None = None) -> dict:
        with self._lock:  # one Manus task at a time: the daily share is checked against what is really spent
            return self._run(prompt, profile, wait_s, poll_s, files)

    def _run(self, prompt, profile, wait_s, poll_s, files=None) -> dict:
        if profile not in PROFILES:
            raise SpendingGuard(f"profile not allowed: {profile}")
        try:
            before = self.check()
        except SpendingGuard as e:
            self._log("refused task", reason=str(e))
            raise
        t = self.call("/v2/task.create", {"message": {"content": message_content(prompt, files)}, "agent_profile": profile,
                                          "share_visibility": "private", "hide_in_task_list": False})
        tid, end, task = t["task_id"], time.time() + wait_s, {}
        while time.time() < end:
            time.sleep(poll_s)
            task = self.call("/v2/task.detail", query=f"task_id={tid}")["task"]
            if task.get("status") in ("stopped", "error", "deleted", "waiting"):
                break
        msgs = self.call("/v2/task.listMessages", query=f"task_id={tid}")
        after = self.credits()  # also runs the purchase tripwire
        # The task's own figure can lag; the drop in free credits is counted too, whichever is larger.
        used = max(int(task.get("credit_usage") or 0), free_credits(before) - free_credits(after))
        self._record_spend(tid, used)
        answer = next((m["assistant_message"]["content"] for m in msgs.get("messages", [])
                       if m.get("type") == "assistant_message"), "")
        out = {"task_id": tid, "answer": answer, "status": task.get("status"), "credits_used": used, "messages": msgs,
               "free_before": free_credits(before), "free_after": free_credits(after)}
        self._log(f"task {tid} {task.get('status')}, {used} credits", ok=True, task_id=tid, credits=used,
                  free_before=out["free_before"], free_after=out["free_after"])
        return out


    # ---- non-blocking use (the scheduled runner may not wait 30 minutes): start now, collect on a later pass ----
    def start(self, prompt: str, profile: str = "standard", files=None) -> dict:
        """Create a task under the same guard as run() and return at once. Pair with collect()."""
        if profile not in PROFILES:
            raise SpendingGuard(f"profile not allowed: {profile}")
        with self._lock:
            try:
                before = self.check()
            except SpendingGuard as e:
                self._log("refused task", reason=str(e))
                raise
            t = self.call("/v2/task.create", {"message": {"content": message_content(prompt, files)},
                                              "agent_profile": profile, "share_visibility": "private",
                                              "hide_in_task_list": False})
            self._log(f"task {t['task_id']} started", ok=True, task_id=t["task_id"], profile=profile)
            return {"task_id": t["task_id"], "free_before": free_credits(before), "started": time.time()}

    def collect(self, task_id: str) -> dict | None:
        """None while the task is still running; otherwise its answer, with its credits recorded like run()."""
        task = self.call("/v2/task.detail", query=f"task_id={task_id}")["task"]
        if task.get("status") not in ("stopped", "error", "deleted", "waiting"):
            return None
        msgs = self.call("/v2/task.listMessages", query=f"task_id={task_id}")
        self.credits()   # also runs the purchase tripwire
        used = int(task.get("credit_usage") or 0)
        with self._lock:
            self._record_spend(task_id, used)
        answer = next((m["assistant_message"]["content"] for m in msgs.get("messages", [])
                       if m.get("type") == "assistant_message"), "")
        quota = any(m.get("type") == "error_message" and (m.get("error_message") or {}).get("error_type") == "quota_limit"
                    for m in msgs.get("messages", []))
        self._log(f"task {task_id} {task.get('status')}, {used} credits" + (" (ran out of credits)" if quota else ""),
                  ok=not quota, task_id=task_id, credits=used)
        return {"task_id": task_id, "status": task.get("status"), "answer": answer, "credits_used": used,
                "messages": msgs, "quota_limit": quota}

def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hive.manus")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("credits"); sub.add_parser("unlock")
    r = sub.add_parser("run"); r.add_argument("prompt"); r.add_argument("--profile", default="standard", choices=PROFILES)
    args = ap.parse_args(argv)
    from memory.ledger import default_ledger
    m = Manus(ledger=default_ledger())
    if args.cmd == "credits":
        c = m.credits()
        print(json.dumps({**{k: v for k, v in c.items() if k not in ("ok", "request_id")}, "free_now": free_credits(c),
                          "hive_spent_today": m.spent_today(), "allowed_today": allowance(c)}, indent=1))
    elif args.cmd == "unlock":  # creator only, after checking Manus billing
        m._log("unlocked by creator", detail=str(m._get("locked")))
        m._set("locked", None); m._set("last_credits", None)
        print("unlocked")
    else:
        print(json.dumps(m.run(args.prompt, args.profile), indent=1)[:6000])


if __name__ == "__main__":
    main()


class ManusProvider:
    """Manus as a council member (senior seat). Each answer is one guarded Manus task."""
    name = "manus"

    def __init__(self, profile: str = "max", ledger=None):
        self.model, self.profile, self.m, self.use_ledger = f"manus/{profile}", profile, Manus(), bool(ledger)

    def complete(self, system: str, user: str, *, max_tokens: int = 700, role: str = ""):
        from .providers import ProviderError, Reply
        prompt = (f"{system}\n\n{user}\n\nAnswer in text only, in this reply. Do not build websites, apps or files, "
                  "and do not ask follow-up questions.")
        # The council calls from a worker thread: open the ledger here, in that thread (SQLite connections are
        # tied to the thread that made them; the relay's own ledger connection cannot be shared).
        from memory.ledger import default_ledger
        own = self.m.ledger = default_ledger() if self.use_ledger else None
        try:
            r = self.m.run(prompt, self.profile)
        except Exception as e:
            raise ProviderError(f"manus: {e}") from e
        finally:
            if own is not None:
                own.close()
            self.m.ledger = None
        if not r.get("answer"):
            raise ProviderError(f"manus: no answer (task {r.get('task_id')} {r.get('status')})")
        return Reply(r["answer"], 0, r.get("credits_used", 0), self.model)
