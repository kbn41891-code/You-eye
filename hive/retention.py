"""Observer retention: every observer keeps what it watches and grows measurably — and nothing is overstated.

The creator (2026-12-13): "everything about being in the observer seat is a lesson that they must be retaining and
growing from. I don't want six months later to have the same observer in the same seat not having grown at all."

An observer holds a non-voting seat. It reads every debate/task it is in and gives input only at the deadlock
(hive/council.py). This module KEEPS that experience and turns it into growth you can check:

  watch(member, episode, ...)   append one thing the observer was part of: what happened (the debate itself, not a
                                summary line), its input, whether that input reopened the debate or landed in the
                                final draft. Empty text means "not given", so a later call never erases a lesson.
                                O(1): one locked append, never a replay of the history.
  settle(episode, value, ...)   when the outcome is known, score how valuable the observer's input was. A silent
                                observer is never scored; a shared debate needs a score per observer (one scalar
                                cannot tell the real insight from "I agree"). Scores are append-only events, so the
                                full judgement history (who, when, why) is kept.
  memory_block(member)          the observer's strongest proven lessons plus its recent misses with outcomes, fed
                                into its context every time it takes part. For a frozen API model this is the ONLY
                                honest growth; for a model whose open weights the hive holds, its CONFIRMED episodes
                                also become training material.
  growth(member)                a time-aware, judgement-ordered verdict: improving / flat / declining (permutation-
                                tested, so noise reads flat), plus needs_attention for a ghost (speaks but is never
                                judged), a never-contributing observer, a stuck one, one with no new judgement for
                                STALE_AFTER_DAYS, or an unreadable record. roster() puts all of those FIRST.
  pending_episodes()            the worklist of spoken-but-unjudged input, so the backlog can be acted on.

Honesty rules enforced in code (Manus reviewed this module twice, 2026-12-13; each finding is pinned by a test):
- Growth only from SCORED episodes; unscored watching is kept but never counted as learning.
- "Useful" means a score of at least USEFUL (0.6) — a coin-flip 0.5 is not useful and cannot promote.
- Scores must be real numbers in [0,1]; bools, strings, NaN, None and out-of-range values are rejected.
- Trainability is default-deny: only the hive's own apprentice or open weights the hive holds locally are
  trainable; any closed provider name, or anything unknown, is not — whatever the caller claims.
- Training material needs a CONFIRMED landing (the observer's content found in the final draft), not a claim.
- Trends follow the order of JUDGEMENT, not the order of watching, so re-scoring old episodes cannot fake growth.
- One corrupt byte or line loses only itself; an unreadable record is reported as unreadable, never as "empty".

Writers: any session or the runner (not one of the runner's own files); the ledger keeps a note of each episode.
"""
from __future__ import annotations

import argparse
import calendar
import hashlib
import json
import math
import os
import random
import re
import time
from pathlib import Path

try:
    import fcntl  # POSIX advisory lock; absent on some platforms (then append is best-effort)
except Exception:  # pragma: no cover
    fcntl = None

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "registry" / "retention"

USEFUL = 0.6               # a contribution scoring at least this genuinely added value
PROMOTE_MIN = 0.7          # a contribution must score at least this to put the observer up for a seat vote
PROMOTE_WINDOW_DAYS = 30   # ... and be judged within this many days (promotion is not a permanent entitlement)
TRAIN_VALUE = 0.7          # confirmed episodes at/above this become training material (trainable models only)
MEMORY_TOP = 12            # strongest proven lessons shown in the context block
MEMORY_MISSES = 5          # recent misses shown in the context block
MEMORY_MAX_CHARS = 4000
MIN_TREND = 10             # judged episodes needed before any trend is called (fewer cannot pass the test below)
TREND_DELTA = 0.15         # smallest earlier->later shift that can count as a trend
PERM_ITERS = 1000          # permutation iterations to tell a real trend from noise
TREND_P = 0.025            # ... how unlikely the shift must be by chance; with the thirds rule, measured on 1,000
                           # random series per length: 0.6-2.2% false alarms (Manus review #3 found 8% before)
STALE_AFTER_DAYS = 30      # no new judgement for this long -> stale
GHOST_MIN_SPOKEN = 5       # spoke at least this often ...
GHOST_RATIO = 0.2          # ... but under this share of it was ever judged -> needs scoring
SILENT_FLAG_WATCHES = 20   # watched this many times without ever contributing -> flagged
MAX_WATCHED, MAX_INPUT, MAX_OUTCOME = 20000, 8000, 2000
MIN_CONTENT_TOKENS = 3     # an input needs this many content words before "did it land?" can be judged
LANDED_OVERLAP = 0.6       # share of the input's content words that must appear in the final draft

# Closed providers: their weights cannot be changed and their terms forbid training other models on their output.
_CLOSED = {"gemini", "claude", "anthropic", "manus", "grok"}
_STOP = set("""the and for that this with are was were but not you your our its his her they them their have has had
from into should would could will can just also then than there here what which who whom when where why how all any
each very more most some such only own same too about over under again once think agree agreed seat seats point
yes yeah okay one two may might must shall upon onto off out been being does did doing done because while""".split())


# ---- small helpers ---------------------------------------------------------------------------------------------

def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _epoch(ts) -> float | None:
    if not isinstance(ts, str) or not ts:
        return None
    try:
        return float(calendar.timegm(time.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")))   # UTC, whatever the host's zone
    except (ValueError, TypeError):
        return None


def _store(store: Path | None) -> Path:
    return store if store is not None else STORE


def _slug(member: str) -> str:
    s = re.sub(r"[^A-Za-z0-9._-]", "_", member.strip())[:120]
    return f"{s or 'member'}-{hashlib.sha1(member.encode('utf-8')).hexdigest()[:8]}"


def _file(member: str, store: Path | None = None) -> Path:
    return _store(store) / f"{_slug(member)}.jsonl"


def _truncate(s: str, n: int) -> str:
    return s if len(s) <= n else s[:n] + f" …[truncated {len(s) - n} chars]"


def _is_score(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and 0.0 <= v <= 1.0


def _check_score(value) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"score must be a number in [0,1], got {value!r}")
    v = float(value)
    if not math.isfinite(v) or not (0.0 <= v <= 1.0):
        raise ValueError(f"score must be a finite number in [0,1], got {value!r}")
    return v


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def _stem(w: str) -> str:
    for suf in ("ing", "ed", "es", "s", "e"):
        if len(w) > 4 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def _content_tokens(s: str) -> set[str]:
    return {_stem(w) for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if len(w) >= 3 and w not in _STOP}


# A rejection word anywhere in the passage turns the idea down; a plain negator only when it governs one of the
# input's own content words (within the next few words): "do not increase the batch size" vs "so stale reads cannot
# happen".
_REJECT = set("""reject rejected rejects rejecting dismiss dismissed decline declined disagree disagreed wrong mistaken
unnecessary ignore ignored overrule overruled""".split())
_NEGATOR = set("""not no never don't dont doesn't didn't won't wouldn't shouldn't can't cannot isn't aren't wasn't
avoid avoided instead rather against without""".split())
_NEG_REACH = 4
_NUM = re.compile(r"\d+(?:\.\d+)?")


# Turning an idea down without a rejection word ("but that is not what we chose", "we went another way").
_REJECT_PHRASES = ("not what we", "another way", "another route", "another approach", "different approach",
                   "different route", "not adopt", "n't adopt", "decided against", "ruled out", "set aside", "passed on",
                   "chose not", "not chosen", "not taken", "not follow", "n't follow", "not go with", "n't go with",
                   "not going with", "not pursue", "n't pursue", "not worth", "turned down", "not needed",
                   "not necessary", "not the way", "went with something else", "not something we")
# A sentence that reports a suggestion ("one observer suggested ...") and carries a negator is turning it down.
_ATTRIBUTION = set("""suggested suggests suggestion proposed proposes proposal recommended recommends recommendation
raised floated considered observer observers someone""".split())
# A following sentence that points back at the idea ("We did not adopt it.") is judged with it.
_REFERS_BACK = {"it", "that", "this", "idea", "suggestion", "proposal", "advice", "recommendation"}
# The observer's own moment markers, added when one note spans several observer moments; never content.
_MOMENT_MARK = re.compile(r"\[observer moment \d+\]", re.I)


def _words(s: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", (s or "").lower())


def _negated(words: list[str], mine: set[str]) -> set[str]:
    """The input's content words that a negator or rejection word governs (within the next few words)."""
    out = set()
    for i, w in enumerate(words):
        if w in _NEGATOR or w in _REJECT:
            out |= {_stem(x) for x in words[i + 1:i + 1 + _NEG_REACH]} & mine
    return out


def _turned_down(sentence: str, text_l: str) -> bool:
    """Does this sentence turn something down, in a way the input itself does not?"""
    words = _words(sentence)
    low = " ".join(words)
    if any(w in _REJECT and w not in text_l.split() for w in words):
        return True
    if any(p in low and p not in text_l for p in _REJECT_PHRASES):
        return True
    own = text_l.split()
    if _ATTRIBUTION & set(own) and any(w in _NEGATOR for w in own):
        return False   # the input itself reports and negates a suggestion; judged by the words it negates
    return bool(_ATTRIBUTION & set(words)) and any(w in _NEGATOR for w in words)


def _landed(draft: str, text: str) -> bool | None:
    """Did the observer's content reach the final draft AS SOMETHING THE DRAFT ADOPTS? None when the input is too
    short to tell. Judged sentence by sentence (a two-sentence window): most of the input's content words must be
    there, every number in the input must be there unchanged, the words the input negates must be negated in the
    draft and no others ("never cache" is not "cache"), and no sentence carrying the idea may turn it down — with a
    rejection word, a phrase like "not what we chose", or a report of the suggestion with a negator. A draft that
    mentions the idea only to turn it down has not used it. A short input whose number the draft changed is False."""
    text = _MOMENT_MARK.sub(" ", text or "")
    mine = _content_tokens(text)
    nums = set(_NUM.findall(text))
    if len(mine) < MIN_CONTENT_TOKENS:
        if nums and not nums <= set(_NUM.findall(draft or "")):
            return False   # too short to judge a landing, but the number it gave is not the one used
        return None
    text_words = _words(text)
    text_l = " ".join(text_words)
    in_neg = _negated(text_words, mine)
    sents = [x for x in re.split(r"(?<=[.!?;:])\s+|\n+", draft or "") if x.strip()]
    for i in range(len(sents)):
        pair = [s for s in sents[i:i + 2] if mine & _content_tokens(s)]   # only sentences that carry the idea
        window = " ".join(pair)
        present = mine & _content_tokens(window)
        if not pair or len(present) / len(mine) < LANDED_OVERLAP:
            continue
        if nums - set(_NUM.findall(window)):
            continue
        if _negated(_words(window), mine) & present != in_neg & present:
            continue
        after = sents[i + 1] if i + 1 < len(sents) else ""
        refers_back = bool(_REFERS_BACK & set(_words(after))) and after not in pair   # "We did not adopt it."
        if any(_turned_down(s, text_l) for s in pair + ([after] if refers_back else [])):
            continue
        return True
    return False


# ---- storage: an append-only, locked, crash-tolerant event log per observer -----------------------------------

def _read_events_path(p: Path) -> tuple[list[dict], str | None]:
    """All readable events, in order, each with its position `_seq`. Never raises: a torn line or a bad byte
    loses only itself; a file that cannot be read at all is reported as an error, not as an empty history."""
    try:
        raw = p.read_bytes()
    except FileNotFoundError:
        return [], None
    except OSError as e:
        return [], f"{type(e).__name__}: {e}"
    out: list[dict] = []
    for seq, line in enumerate(raw.split(b"\n")):
        text = line.decode("utf-8", errors="replace").strip().lstrip("\ufeff")   # a BOM must not eat an event
        if not text:
            continue
        try:
            ev = json.loads(text)
        except ValueError:
            ev = None
        if isinstance(ev, dict):
            ev["_seq"] = seq
            out.append(ev)
        else:   # torn or foreign line: kept as a count, so a damaged record is visible (Manus review #3)
            out.append({"ev": "_unreadable", "_seq": seq})
    return out, None


def _write_locked(f, data: bytes) -> None:
    """The one place bytes hit the file (tests replace it to prove the lock matters)."""
    f.write(data)


def _append(member: str, ev: dict, store: Path | None = None) -> None:
    p = _file(member, store)
    new_dir = not p.parent.exists()
    p.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(ev, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    with open(p, "ab+") as f:
        if fcntl is not None:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        try:
            f.seek(0, os.SEEK_END)
            if f.tell() > 0:   # a crash can leave a last line with no newline: start fresh so it loses only itself
                f.seek(-1, os.SEEK_END)
                if f.read(1) != b"\n":
                    data = b"\n" + data
            f.seek(0, os.SEEK_END)
            _write_locked(f, data)
            f.flush()
            os.fsync(f.fileno())
        finally:
            if fcntl is not None:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    if new_dir:
        try:
            fd = os.open(p.parent, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        except OSError:
            pass


# ---- trainability: default deny ---------------------------------------------------------------------------------

def _resolve_trainable(member: str) -> bool:
    """Only the hive's own apprentice, or open weights the hive holds locally, can be trained. A closed provider is
    never trainable, and anything the hive cannot confirm is treated as not trainable — whatever a caller claims."""
    tokens = set(re.split(r"[^a-z0-9]+", member.strip().lower()))
    if tokens & _CLOSED:
        return False
    try:
        from . import apprentice
        if member == apprentice.NAME:
            return True
    except Exception:
        pass
    try:
        from . import seats
        p = seats.model_path(member)
        if p is not None and str(p).endswith(".gguf"):
            return True
    except Exception:
        pass
    return False


# ---- replay ----------------------------------------------------------------------------------------------------

def _blank(i: str, at) -> dict:
    return {"id": i, "at": at if isinstance(at, str) else None, "kind": None, "division": None, "watched": "",
            "input": "", "reopened": False, "used": False, "used_verified": None, "error": None, "scores": []}


def _load_path(p: Path, member: str | None = None) -> dict:
    events, err = _read_events_path(p)
    name = member
    eps: dict[str, dict] = {}
    order: list[str] = []
    skipped = orphan = 0
    for ev in events:
        if ev.get("ev") == "_unreadable":
            skipped += 1
            continue
        m = ev.get("member")
        if isinstance(m, str) and m.strip() and name is None:
            name = m
        i = ev.get("id")
        if not isinstance(i, str) or not i:
            skipped += 1
            continue
        kind = ev.get("ev")
        if kind == "watch":
            e = eps.get(i)
            if e is None:
                e = eps[i] = _blank(i, ev.get("at"))
                order.append(i)
            for fld in ("kind", "division"):
                if isinstance(ev.get(fld), str):
                    e[fld] = ev[fld]
            for fld in ("watched", "error"):
                if isinstance(ev.get(fld), str) and ev[fld].strip():     # empty text = not given, never an erase
                    e[fld] = ev[fld]
            new_in = ev.get("input")
            if isinstance(new_in, str) and new_in.strip() and new_in.strip() not in e["input"]:
                # a later, different input is ADDED: no lesson is ever replaced (Manus review #3, #9)
                e["input"] = f"{e['input']}\n[later] {new_in}" if e["input"].strip() else new_in
            if isinstance(ev.get("reopened"), bool):
                e["reopened"] = ev["reopened"]
            if isinstance(ev.get("used"), bool):
                e["used"] = ev["used"]
                if ev["used"] is False and "used_verified" not in ev:
                    e["used_verified"] = None                              # an explicit correction revokes it
            if isinstance(ev.get("used_verified"), bool):
                e["used_verified"] = ev["used_verified"]
        elif kind == "score":
            e = eps.get(i)
            if e is None:                                                  # judged before it was ever watched
                orphan += 1
                continue
            if _is_score(ev.get("value")):
                e["scores"].append({"value": float(ev["value"]), "outcome": ev.get("outcome") if isinstance(
                    ev.get("outcome"), str) else "", "at": ev.get("at"), "by": ev.get("by") if isinstance(
                    ev.get("by"), str) else "", "seq": ev["_seq"]})
        else:
            skipped += 1
    episodes = []
    for i in order:
        e = eps[i]
        cur = e["scores"][-1] if e["scores"] else None
        e["value"] = cur["value"] if cur else None
        e["outcome"] = cur["outcome"] if cur else None
        e["scored_at"] = cur["at"] if cur else None
        e["scored_by"] = cur["by"] if cur else None
        e["score_seq"] = cur["seq"] if cur else None
        episodes.append(e)
    name = name or p.stem
    return {"member": name, "trainable": _resolve_trainable(name), "episodes": episodes,
            "read_error": err, "skipped_lines": skipped, "orphan_scores": orphan, "file": str(p)}


def load(member: str, *, store: Path | None = None) -> dict:
    """An observer's state, rebuilt from its append-only log."""
    return _load_path(_file(member, store), member)


def _paths(store: Path | None) -> list[Path]:
    st = _store(store)
    return sorted(st.glob("*.jsonl")) if st.exists() else []


def _all_members(store: Path | None = None) -> list[str]:
    names = []
    for p in _paths(store):
        st = _load_path(p)
        if not st["read_error"]:
            names.append(st["member"])
    return sorted(set(names))


# ---- writing ---------------------------------------------------------------------------------------------------

def watch(member: str, episode: str, *, kind: str | None = None, division: str | None = None,
          watched: str | None = None, input_text: str | None = None, reopened: bool | None = None,
          used: bool | None = None, draft: str | None = None, error: str | None = None,
          trainable: bool | None = None, ledger=None, store: Path | None = None) -> dict:
    """Append one episode the observer was part of. Only non-empty fields are written, so nothing is erased.

    `trainable` is accepted for compatibility and recorded as a claim only; it never makes a model trainable.
    """
    if not isinstance(member, str) or not member.strip():
        raise ValueError("member must be a non-empty string")
    if not isinstance(episode, str) or not episode.strip():
        raise ValueError("episode id must be a non-empty string")
    ev: dict = {"ev": "watch", "member": member, "id": episode, "at": _now()}
    if isinstance(kind, str):
        ev["kind"] = kind
    if isinstance(division, str):
        ev["division"] = division
    if isinstance(watched, str) and watched.strip():
        ev["watched"] = _truncate(watched, MAX_WATCHED)
    if isinstance(input_text, str) and input_text.strip():
        ev["input"] = _truncate(input_text, MAX_INPUT)
    if isinstance(reopened, bool):
        ev["reopened"] = reopened
    if isinstance(used, bool):
        ev["used"] = used
    if isinstance(error, str) and error.strip():
        ev["error"] = _truncate(error, 1000)
    if isinstance(trainable, bool):
        ev["trainable_claim"] = trainable
    if isinstance(draft, str) and draft.strip() and isinstance(input_text, str) and input_text.strip():
        verdict = _landed(draft, input_text)
        if verdict is not None:
            ev["used_verified"] = verdict
    _append(member, ev, store)
    if ledger is not None and "input" in ev:      # one note per real contribution; never a replay to decide
        try:
            ledger.add("note", f"Observer {member} contributed on episode {episode}",
                       body=(f"input: {ev['input']}\n\nwatched: {ev.get('watched', '')}")[:1500],
                       division="training", actor=member, actor_type="ai",   # ledger divisions are the hive's
                       data={"retention": True, "episode": episode, "used": ev.get("used"),   # departments; the
                             "observer_division": ev.get("division"),                          # observer's own is kept here
                             "used_verified": ev.get("used_verified")})
        except Exception as e:
            _log(f"ledger note failed for {member}/{episode}: {e}")
    return ev


def settle(episode: str, value, *, outcome: str = "", member: str | None = None, by: str = "hive",
           details: bool = False, ledger=None, store: Path | None = None) -> list[dict]:
    """Score an observer's input now that the outcome is known.

    One observer: settle(ep, 0.8, member="obs"). A shared debate: settle(ep, {"obs-a": 0.9, "obs-b": 0.2}) — one
    scalar for everyone cannot tell the real insight from "I agree", so it is refused. Silent observers are never
    scored. Returns the scores written; with details=True, every member's status (scored, silent, not_found,
    duplicate, unreadable).
    """
    if not isinstance(episode, str) or not episode.strip():
        raise ValueError("episode id must be a non-empty string")
    if not isinstance(by, str) or not by.strip():
        raise ValueError("by must say who judged it (a non-empty string)")
    if member is not None:
        if not isinstance(member, str) or not member.strip():
            raise ValueError("member must be a non-empty string (or None for a per-member score map)")
        targets = {member: _check_score(value)}
    else:
        if not isinstance(value, dict) or not value:
            raise ValueError("a shared settle needs a score per observer: {member: score, ...}")
        targets = {}
        for m, v in value.items():
            if not isinstance(m, str) or not m.strip():
                raise ValueError(f"bad member name in score map: {m!r}")
            targets[m] = _check_score(v)
    outcome = _truncate(outcome if isinstance(outcome, str) else "", MAX_OUTCOME)
    report, hits = [], []
    for m, v in targets.items():
        st = load(m, store=store)
        if st["read_error"]:
            report.append({"member": m, "episode": episode, "status": "unreadable", "error": st["read_error"]})
            continue
        ep = next((e for e in st["episodes"] if e["id"] == episode), None)
        if ep is None:
            report.append({"member": m, "episode": episode, "status": "not_found"})
            continue
        if not ep["input"].strip():
            report.append({"member": m, "episode": episode, "status": "silent"})
            continue
        last = ep["scores"][-1] if ep["scores"] else None
        if last and last["value"] == v and last["outcome"] == outcome and last["by"] == by:
            report.append({"member": m, "episode": episode, "status": "duplicate", "value": v})
            continue
        _append(m, {"ev": "score", "member": m, "id": episode, "at": _now(), "value": v,
                    "outcome": outcome, "by": by}, store)
        row = {"member": m, "episode": episode, "value": v, "status": "scored"}
        hits.append(row)
        report.append(row)
        if ledger is not None:
            try:
                ledger.add("note", f"Observer {m}'s input on {episode} scored {v:.2f} by {by}", body=outcome[:800],
                           division="training", actor=m, actor_type="ai", data={"retention": True, "episode": episode, "value": v,
                                                              "by": by})
            except Exception as e:
                _log(f"ledger note failed for score {m}/{episode}: {e}")
    return report if details else hits


# ---- reading ---------------------------------------------------------------------------------------------------

def _judged(st: dict) -> list[dict]:
    """Scored episodes in the order they were JUDGED (latest score), not the order they were watched."""
    s = [e for e in st["episodes"] if _is_score(e.get("value")) and e["input"].strip()]
    return sorted(s, key=lambda e: e["score_seq"] if e["score_seq"] is not None else -1)


def _trend(values: list[float]) -> tuple[str, float | None]:
    n = len(values)
    if n < MIN_TREND:
        return ("not enough judged input yet to call a trend", None)
    half = n // 2
    earlier, later = values[:half], values[half:]
    delta = sum(later) / len(later) - sum(earlier) / len(earlier)
    if abs(delta) < TREND_DELTA:
        return ("flat", round(delta, 3))
    rnd = random.Random(hash(tuple(round(v, 4) for v in values)) & 0xFFFFFFFF)
    big = 0
    for _ in range(PERM_ITERS):
        s = values[:]
        rnd.shuffle(s)
        if abs(sum(s[half:]) / len(later) - sum(s[:half]) / len(earlier)) >= abs(delta):
            big += 1
    if (big + 1) / (PERM_ITERS + 1) > TREND_P:      # not distinguishable from the same scores in a random order
        return ("flat", round(delta, 3))
    t = n // 3                                      # and it must hold through the middle, not jump once
    a, m, b = sum(values[:t]) / t, sum(values[t:n - t]) / (n - 2 * t), sum(values[n - t:]) / t
    if not ((a <= m <= b) if delta > 0 else (a >= m >= b)):
        return ("flat", round(delta, 3))
    return ("improving" if delta > 0 else "declining", round(delta, 3))


def _growth(st: dict, now: float | None = None) -> dict:
    damaged = int(st.get("skipped_lines") or 0) + int(st.get("orphan_scores") or 0)
    base = {"member": st["member"], "trainable": bool(st["trainable"]), "file": st.get("file"), "unreadable": None,
            "damaged_lines": damaged}
    if st["read_error"]:
        return {**base, "watched": None, "spoken": None, "scored": None, "useful": None, "value_avg": None,
                "recent_value": None, "judged_ratio": None, "days_since_last_score": None, "delta": None,
                "pending": None, "trend": f"record unreadable: {st['read_error']}", "needs_scoring": False,
                "never_contributed": False, "stale": False, "needs_attention": True, "unreadable": st["read_error"]}
    now = now if now is not None else time.time()
    eps = st["episodes"]
    spoken = [e for e in eps if e["input"].strip()]
    judged = _judged(st)
    n, ns, watched = len(judged), len(spoken), len(eps)
    vals = [e["value"] for e in judged]
    useful = sum(1 for v in vals if v >= USEFUL)
    value_avg = round(sum(vals) / n, 3) if n else None
    recent = vals[-max(1, MIN_TREND // 2):] if vals else []
    recent_value = round(sum(recent) / len(recent), 3) if recent else None
    last = max((t for t in (_epoch(e["scored_at"]) for e in judged) if t is not None), default=None)
    days_since = round((now - last) / 86400, 1) if last is not None else None
    judged_ratio = round(n / ns, 3) if ns else None
    trend, delta = _trend(vals)
    needs_scoring = ns >= GHOST_MIN_SPOKEN and (n / ns) < GHOST_RATIO
    never_contributed = watched >= SILENT_FLAG_WATCHES and ns == 0
    stale_flat = n >= MIN_TREND and trend in ("flat", "declining") and recent_value is not None and recent_value < USEFUL
    stale_age = days_since is not None and days_since > STALE_AFTER_DAYS
    if n == 0:
        trend = (f"spoke {ns} time(s), none judged yet — awaiting scoring" if ns
                 else f"watched {watched}, has not contributed yet" if watched else "has not observed anything yet")
    return {**base, "watched": watched, "spoken": ns, "scored": n, "useful": useful, "value_avg": value_avg,
            "recent_value": recent_value, "judged_ratio": judged_ratio, "days_since_last_score": days_since,
            "delta": delta, "pending": ns - n, "trend": trend, "needs_scoring": bool(needs_scoring),
            "never_contributed": bool(never_contributed), "stale": bool(stale_flat or stale_age),
            "needs_attention": bool(needs_scoring or never_contributed or stale_flat or stale_age or damaged),
            **({"trend": f"{trend}; {damaged} damaged line(s) in its record"} if damaged else {})}


def growth(member: str, *, store: Path | None = None, now: float | None = None) -> dict:
    """A measurable, time-aware read on whether the observer is getting better. No fabricated trend."""
    return _growth(load(member, store=store), now)


def memory_block(member: str, *, store: Path | None = None) -> str:
    """The observer's strongest proven lessons and recent misses, for its context. '' if nothing judged yet."""
    st = load(member, store=store)
    if st["read_error"]:   # never shown as "nothing learned": the observer and the hive must see the record is broken
        return (f"WHAT YOU HAVE LEARNED AS AN OBSERVER: your record could not be read ({st['read_error'][:160]}); "
                "the hive has been told. Only speak at a deadlock, with a concrete, checkable point.")
    judged = _judged(st)
    if not judged:
        return ""
    useful = [e for e in judged if e["value"] >= USEFUL]
    missed = [e for e in judged if e["value"] < USEFUL]
    distilled: dict[str, dict] = {}
    for e in sorted(useful, key=lambda e: e["value"]):
        key = _norm(e["input"])
        if key:
            distilled[key] = e          # the highest-scored version of each distinct lesson wins
    strongest = sorted(distilled.values(), key=lambda e: -e["value"])[:MEMORY_TOP]
    lines = [f"WHAT YOU HAVE LEARNED AS AN OBSERVER: {len(judged)} judged contribution(s), {len(useful)} useful "
             f"({len(distilled)} distinct); the {len(strongest)} strongest are below."]
    if strongest:
        lines.append("Contributions of yours that proved genuinely useful (keep doing this):")
        for e in strongest:
            when = (e["watched"] or "").replace("\n", " ").strip()[:100]
            lines.append(f"  - [{e['division'] or 'general'}, scored {e['value']:.2f}]"
                         + (f" situation: {when}" if when else "") + f" -> you said: {e['input'][:200]}")
    if missed:
        lines.append("Input of yours that did NOT add value (do not repeat this kind):")
        for e in missed[-MEMORY_MISSES:]:
            why = f" (outcome: {e['outcome'][:120]})" if e["outcome"] else ""
            lines.append(f"  - {e['input'][:160]}{why}")
    closing = "Only speak at a deadlock, with a concrete, checkable point the seats have not already made."
    out, room = [], MEMORY_MAX_CHARS - len(closing) - 80
    for i, line in enumerate(lines):   # whole lines only; the cut is said, and the closing rule always stays
        if len(line) + 1 > room:
            out.append(f"  …[{len(lines) - i} more line(s) not shown to keep this under {MEMORY_MAX_CHARS} characters]")
            break
        out.append(line)
        room -= len(line) + 1
    return "\n".join(out + [closing])


def ready_to_promote(member: str, *, store: Path | None = None, now: float | None = None) -> bool:
    """True when a recent, strong contribution was credited AND confirmed in the final draft: up for a seat vote."""
    st = load(member, store=store)
    now = now if now is not None else time.time()
    for e in st["episodes"]:
        if not _is_score(e.get("value")) or e["value"] < PROMOTE_MIN or not e["input"].strip():
            continue
        if not (e["used"] is True and e["used_verified"] is True):
            continue   # credited AND found in the draft as adopted: a note too short to check ("I agree with
            #            seat 2") or one the draft turned down is not a landing
        t = _epoch(e["scored_at"])
        if t is not None and (now - t) / 86400 <= PROMOTE_WINDOW_DAYS:
            return True
    return False


def lessons_for_training(member: str, *, store: Path | None = None) -> list[dict]:
    """Confirmed, valuable episodes as training material — only for a model the hive can actually train."""
    st = load(member, store=store)
    if not st["trainable"]:
        return []
    return [{"division": e["division"], "watched": e["watched"], "input": e["input"], "outcome": e["outcome"],
             "value": e["value"]}
            for e in _judged(st) if e["value"] >= TRAIN_VALUE and e["used"] is True and e["used_verified"] is True]


def pending_episodes(*, store: Path | None = None) -> list[dict]:
    """Spoken-but-unjudged input across every observer: the settlement worklist."""
    out = []
    for p in _paths(store):
        st = _load_path(p)
        for e in st["episodes"]:
            if e["input"].strip() and not _is_score(e.get("value")):
                out.append({"member": st["member"], "episode": e["id"], "at": e["at"], "input": e["input"][:300]})
    return sorted(out, key=lambda r: r["at"] or "")


def roster(*, store: Path | None = None, now: float | None = None) -> list[dict]:
    """Every observer with its growth; those needing attention (and unreadable records) first, so none can hide."""
    out = [_growth(_load_path(p), now) for p in _paths(store)]
    out.sort(key=lambda g: (not g["needs_attention"], not g["stale"],
                            g["value_avg"] if g["value_avg"] is not None else -1.0))
    return out


def _log(msg: str) -> None:
    import sys
    sys.stderr.write(f"[retention] {msg}\n")


def _main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Observer retention and growth.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("roster", help="every observer's growth (attention-needed first)")
    sub.add_parser("pending", help="spoken-but-unjudged input (the settlement worklist)")
    g = sub.add_parser("growth"); g.add_argument("member")
    m = sub.add_parser("memory"); m.add_argument("member")
    a = ap.parse_args(argv)
    if a.cmd == "roster":
        for r in roster():
            tag = " NEEDS-ATTENTION" if r["needs_attention"] else ""
            print(f"{r['trend']:50} avg={r['value_avg']} judged={r['scored']}/{r['spoken']} "
                  f"watched={r['watched']}  {r['member']}{tag}")
    elif a.cmd == "pending":
        for r in pending_episodes():
            print(f"{r['at']}  {r['member']}  {r['episode']}  {r['input'][:80]}")
    elif a.cmd == "growth":
        print(json.dumps(growth(a.member), indent=2))
    elif a.cmd == "memory":
        print(memory_block(a.member) or "(no lessons yet)")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
