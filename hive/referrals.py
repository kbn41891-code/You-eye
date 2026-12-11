"""Invite programs where BOTH people get a bonus (creator, 2026-12-11): the hive keeps looking for more.

A program is listed as confirmed only when the service's OWN terms page, fetched by code, contains a sentence
saying both people get the bonus. A model's word alone never confirms anything. Confirmed programs are
re-checked monthly and dropped if the sentence disappears. The creator signs up and adds their own invite link
in the app (Share my invites); the hive never creates accounts.

  python -m hive.referrals            find new candidates (daily at most), then check them
  python -m hive.referrals check      re-check everything now
  python -m hive.referrals list
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

from . import research

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "registry" / "referrals" / "programs.json"
DISCOVER_EVERY_S = 86400   # creator: always be trying to fill more
RECHECK_EVERY_S = 30 * 86400
QUERIES = ["referral program you and your friend both get free credits",
           "refer a friend you both get a free month official terms",
           "invite friends and you both get free storage",
           "referral program both get account credit when friend signs up",
           "invite a friend both get bonus credits free sign up terms",
           "app referral program both referrer and referee get reward terms",
           "AI tool referral both get free credits official terms",
           "give get referral program free account bonus for both"]
BOTH = re.compile(r"(?i)\b(both|each of you|you and your (friend|referral|invitee)s?|you and they|"
                  r"referrer and (the )?referee|the referrer and the referred|you and the (person|friend|user) you invite"
                  r"|referee and (the )?referrer)\b")
REWARD = re.compile(r"(?i)\b(credits?|bonus|reward|free (month|week|trial|days?)|points|\$\d+|€\d+|£\d+|cash|gift)\b")
# The bonus must come from a free sign-up or download, never from the friend paying (creator, 2026-12-11).
NEEDS_PAYMENT = re.compile(r"(?i)\b(payments?|pays?|paid|purchases?|subscri(be|bes|ption|ptions)|upgrades?|spends?|"
                           r"first order|buys?|deposits?|billing|invoice)\b")
FREE_SIGNUP = re.compile(r"(?i)(no credit card|free plan|sign up for free|free to (sign up|join|download|start)|"
                         r"free account|download (it )?for free|create a free)")


def _now() -> float:
    return time.time()


def load(path: Path = STORE) -> dict:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {"programs": [], "discovered": 0}


def save(d: dict, path: Path = STORE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d, indent=1, sort_keys=True))


def _host(url: str) -> str:
    return (urllib.parse.urlparse(url).hostname or "").lower().removeprefix("www.")


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[‘’“”]", "'", s)).strip().lower()


def owns(name: str, site: str) -> bool:
    """The website must carry the service's own name (pixverse.ai for PixVerse), so a blog or a reseller writing
    about a program never counts as its official page (2026-12-11: a third-party blog was nearly confirmed)."""
    label = re.sub(r"[^a-z0-9]", "", site.lower().removeprefix("www.").split(".")[0])
    words = [w for w in re.findall(r"[a-z0-9]+", name.lower()) if len(w) >= 3]
    whole = re.sub(r"[^a-z0-9]", "", name.lower())
    return bool(label) and (whole == label or label in whole and len(label) >= 4 or whole in label and len(whole) >= 4
                            or any(w in label for w in words if len(w) >= 4))


def official(terms_url: str, site: str, name: str = "") -> bool:
    """The terms page must be on the service's own site (or a subdomain of it), and that site must be the service's."""
    h, s = _host(terms_url), site.lower().removeprefix("www.")
    on_site = urllib.parse.urlparse(terms_url).scheme == "https" and bool(s) and (h == s or h.endswith("." + s))
    return on_site and (not name or owns(name, s))


def fetch_text(url: str) -> str:
    """The page as plain text, fetched by code (no keys: hosts where the proxy adds the creator's keys are refused)."""
    if not research.allowed_host(_host(url)):
        raise PermissionError("keyed or private host: checked by hand instead")
    return research._text(research._get(url).decode("utf-8", "replace"))


def verify(p: dict, fetch=fetch_text, now: float | None = None) -> dict:
    """Confirm a program from its own terms page. Returns the program with status, evidence and the time checked."""
    p = dict(p)
    p["checked"] = now or _now()
    if p.get("manual"):   # confirmed by hand from official pages (hosts the code may not fetch); re-checked by hand
        return p
    if not official(p.get("terms_url", ""), p.get("site", ""), p.get("name", "")):
        p.update(status="rejected" if p.get("status") != "confirmed" else "dropped",
                 why="terms page is not on the service's own website")
        return p
    quote = p.get("quote", "")
    if len(quote) < 30 or not BOTH.search(quote) or not REWARD.search(quote):
        p.update(status="rejected", why="the quoted sentence does not say both people get a bonus")
        return p
    if NEEDS_PAYMENT.search(quote):
        p.update(status="rejected" if p.get("status") != "confirmed" else "dropped",
                 why="the bonus needs the friend to pay or subscribe: not a free sign-up bonus")
        return p
    try:
        page = fetch(p["terms_url"])
    except Exception as e:   # noqa: BLE001 - unreachable now: try again next time, never confirm
        p.update(status=p.get("status") if p.get("status") == "confirmed" else "candidate",
                 why=f"could not open the terms page: {type(e).__name__}")
        return p
    if _norm(quote) not in _norm(page):
        p.update(status="rejected" if p.get("status") != "confirmed" else "dropped",
                 why="the sentence is not on the official terms page" + (" any more" if p.get("status") == "confirmed" else ""))
        return p
    m = FREE_SIGNUP.search(page)
    p.update(status="confirmed", why="sentence found on the official terms page",
             free_signup=m.group(0) if m else p.get("free_signup") or "not stated on the terms page")
    return p


EXTRACT = """From these web search results, list referral or invite programs where BOTH the person inviting and the
person who joins get a bonus (credits, free time, money off, reward). Only programs that are free to join.
For each, give the service's official terms or referral page URL (on the service's own website) and ONE sentence
copied word for word from that page that says both people get the bonus. Never invent a sentence or a URL:
if you are not sure of the exact wording, leave the program out.
Reply with JSON only: [{"name": "...", "site": "example.com", "terms_url": "https://example.com/referral-terms",
"quote": "...", "bonus": "short description"}]
Programs already known (skip them): %s

Search results:
%s"""


def _ask(prompt: str) -> str:
    from .providers import make_provider
    for spec in ("groq:openai/gpt-oss-120b", "gemini", "openrouter"):
        try:
            return make_provider(spec).complete("You extract facts carefully and never invent them.", prompt,
                                                max_tokens=4000, role="research").text
        except Exception:   # noqa: BLE001 - next free mind
            continue
    return "[]"


def _json_list(reply: str) -> list:
    """The JSON list in a model reply (a single object counts as a list of one); [] if there is none."""
    reply = re.sub(r"```(json)?", "", reply or "")
    for a, b in (("[", "]"), ("{", "}")):
        i, j = reply.find(a), reply.rfind(b)
        if 0 <= i < j:
            try:
                v = json.loads(reply[i:j + 1])
                return v if isinstance(v, list) else [v]
            except ValueError:
                continue
    return []


def discover(d: dict | None = None, *, ask=_ask, search=research.web_search, fetch=fetch_text, ledger=None,
             force: bool = False, now: float | None = None) -> dict:
    """Look for new programs (at most weekly unless forced), confirm what can be confirmed, re-check old ones."""
    d = d if d is not None else load()
    now = now or _now()
    known = {p["site"] for p in d["programs"]}
    added = []
    if force or now - d.get("discovered", 0) >= DISCOVER_EVERY_S:
        q = QUERIES[d.get("round", 0) % len(QUERIES)]   # a different search each round
        d["round"] = d.get("round", 0) + 1
        hits = search(q, 8)
        block = "\n".join(f"- {h.get('title')} | {h.get('url')} | {h.get('snippet')}" for h in hits)
        found = _json_list(ask(EXTRACT % (", ".join(sorted(known)) or "none", block)))
        for c in found if isinstance(found, list) else []:
            if not isinstance(c, dict) or not c.get("site") or c["site"].lower() in known:
                continue
            c = {k: str(c.get(k, ""))[:400] for k in ("name", "site", "terms_url", "quote", "bonus")}
            c["site"] = c["site"].lower().removeprefix("www.")
            c.update(status="candidate", found=now, found_by="hive search: " + q)
            d["programs"].append(c); known.add(c["site"]); added.append(c["name"])
        d["discovered"] = now
    newly = []
    for i, p in enumerate(d["programs"]):
        due = p.get("status") == "candidate" or (p.get("status") == "confirmed" and now - p.get("checked", 0) >= RECHECK_EVERY_S)
        if due:
            before = p.get("status")
            d["programs"][i] = verify(p, fetch, now)
            if d["programs"][i]["status"] == "confirmed" and before != "confirmed":
                newly.append(d["programs"][i])
    if ledger is not None:
        for p in newly:   # shows as a hive update (blue) on the phone
            ledger.add("decision", f"New invite program confirmed: {p['name']} ({p.get('bonus') or 'both get a bonus'})",
                       body=f"Official terms: {p['terms_url']}\nSentence found there: {p['quote']}\n"
                            "Sign up, then add your own invite link in the app: Menu > Share my invites.",
                       division="research", actor="hive.referrals", actor_type="system")
    return {"added": added, "confirmed_now": [p["name"] for p in newly], "programs": d["programs"]}


def confirmed(d: dict | None = None) -> list[dict]:
    d = d if d is not None else load()
    return [{k: p.get(k) for k in ("name", "site", "bonus", "signup_url", "terms_url", "free_signup")}
            for p in d["programs"] if p.get("status") == "confirmed"]


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    d = load()
    if argv[:1] == ["list"]:
        print(json.dumps(d["programs"], indent=1)); return 0
    from memory.ledger import default_ledger
    led = default_ledger()
    try:
        out = discover(d, ledger=led, force=argv[:1] in (["find"], ["check"]))
    finally:
        led.close()
    save(d)
    print(json.dumps({k: out[k] for k in ("added", "confirmed_now")} |
                     {"confirmed": [p["name"] for p in d["programs"] if p.get("status") == "confirmed"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
