"""The council's review of a question: the final draft and every finding, reviewed before the creator gets the answer.

The creator (2026-12-13, docs/hive/HIVE-DESIGN.md step 6-7; decision 53): after the seats' debate and the observer
moments, the final draft and ALL the findings go to the council. Claude runs the council ("I'll let you run the
show"): it reviews the draft and every finding and approves it, or gives the corrected answer. What it cannot settle
goes to the creator. Manus is the AUDITOR, not a council member: its twice-daily audit (hive/claude_audit.py) checks
the council's answers along with all of Claude's work. The code still supports a two-member council (another model
that passes the blind senior test, or Manus if the creator adds it back): then the second member checks the first
member's review, one more round follows a disagreement, and a split goes to the creator; a case never settles
without a member it is waiting for.

Every step is an entry in the permanent ledger, so the runner, the phone's worker and Claude sessions all see the
same cases and never edit the same file. Nothing here writes training data.

  python -m hive.council_cases                       # cases waiting for Claude
  python -m hive.council_cases show <id>
  python -m hive.council_cases review <id> approve|changes|deny --notes "..." --answer-file final.md
  python -m hive.council_cases notify                # settled answers and splits into the app
  python -m hive.council_cases decide <id> "the creator's decision"
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MEMBERS = ("claude", "manus", "seat")   # "seat": the model that won the blind council-seat exam (hive/seat_exam.py)
VERDICTS = ("approve", "changes", "deny")
MAX_MATERIAL = 60000

MANUS_SYSTEM = """You sit on the You-eye hive's council with Claude. The hive's seats debated the creator's question
until no new ground was made, observers added input at their moment, and the seats wrote a final draft. Claude has
reviewed it. Check EVERYTHING independently: is the answer correct, complete and honest (nothing claimed that is not
shown)? Did the seats, the observers or Claude miss something, or get something wrong? Then judge Claude's proposed
final answer: approve it only if you would stand behind it. Be specific; do not just agree.
Reply in text only, in this form:
VERDICT: approve | changes | deny
NOTES: <your findings, point by point, and where you agree or disagree with Claude and the seats>"""


# ---- reading ---------------------------------------------------------------------------------------
def _case_entries(led) -> list:
    return [e for e in led.entries("evidence") if (e.data or {}).get("council_case") is True]


def _steps(led, cid: int) -> list:
    out = [e for k in ("note", "decision", "disagreement") for e in led.entries(k)
           if (e.data or {}).get("council_case_ref") == cid]
    return sorted(out, key=lambda e: e.id)


def state(led, cid: int) -> dict:
    """Everything about one case, replayed from the ledger: its members, every review and where it stands."""
    e = led.get(cid)
    d = (e.data or {}) if e is not None else {}
    if d.get("council_case") is not True:
        raise KeyError(f"#{cid} is not a council case")
    council = [m for m in d.get("council", []) if m in MEMBERS]
    reviews, started, outcome, decision, seat_spec = [], {}, None, None, None
    for s in _steps(led, cid):
        sd = s.data
        if sd.get("step") == "review":
            reviews.append({"who": sd["who"], "round": sd["round"], "verdict": sd["verdict"], "notes": s.body,
                            "answer": sd.get("answer"), "at": s.ts, "entry": s.id})
        elif sd.get("step") == "manus_started":
            started[sd["round"]] = sd["task_id"]
        elif sd.get("step") in ("settled", "escalated"):
            outcome = {"state": sd["step"], "entry": s.id, "answer": sd.get("answer")}
        elif sd.get("step") == "creator":
            decision = {"decision": s.body, "entry": s.id}
        elif sd.get("step") == "seat_model":
            seat_spec = sd.get("spec")
    st = {"id": cid, "question": d.get("question", ""), "question_entry": d.get("question_entry"), "council": council,
          "draft": d.get("draft", ""), "material": e.body, "full_material": d.get("full_material") or e.body,
          "reviews": reviews, "manus_started": started,
          "outcome": outcome, "creator": decision, "seat_spec": seat_spec}
    st["state"], st["round"] = _where(st)
    return st


def _last(st, who, rnd=None):
    rs = [r for r in st["reviews"] if r["who"] == who and (rnd is None or r["round"] == rnd)]
    return rs[-1] if rs else None


def _where(st) -> tuple[str, int]:
    if st["creator"]:
        return "decided_by_creator", 0
    if st["outcome"]:
        return st["outcome"]["state"], 0
    if not st["council"]:
        return "no_council", 0
    second = st["council"][-1]   # Claude reviews first; the second member checks Claude's review and proposed answer
    for rnd in (1, 2):
        for m in st["council"]:
            if not _last(st, m, rnd):
                return f"waiting_for_{m}", rnd
        if len(st["council"]) == 1 or _last(st, second, rnd)["verdict"] == "approve":
            return "ready_to_settle", rnd
    return "ready_to_settle", 2


def cases(led, which: str | None = None) -> list[dict]:
    out = [state(led, e.id) for e in _case_entries(led)]
    return [c for c in out if which is None or c["state"] == which]


# ---- writing ---------------------------------------------------------------------------------------
def open_case(led, question_entry: int, turn, labels: dict, olabels: dict, council) -> int | None:
    """The staged council's draft and EVERY finding, as one case for the council."""
    council = [m for m in council if m in MEMBERS]
    if not council:
        return None
    # What the council must see comes first (the draft, how it was reached, every observer finding, the seats'
    # reviews and vote); the long debate transcript comes last, so any cut falls on the transcript first.
    parts = [f"QUESTION:\n{turn.question}", f"THE SEATS' FINAL DRAFT:\n{turn.answer}",
             "INPUT THE DRAFT CREDITS (USED): " + (", ".join(turn.used) if turn.used else "none"),
             "HOW IT WAS REACHED:\n" + "\n".join(f"- {s['stage']}: " + ", ".join(f"{k} {v}" for k, v in s.items() if k != "stage")
                                                 for s in turn.stages)]
    for o, info in turn.observers.items():
        rv = "\n".join(f"  - {m}: {r}" for m, r in info.get("reviews", {}).items()) or "  (not reviewed)"
        pv = info.get("promotion")
        vote = ""
        if pv:
            vote = (f"\nSEAT VOTE: {pv['for']} for, {pv['against']} against -> {pv['result']}\nTHE SEATS' DISCUSSION:\n"
                    + "\n".join(f"  - {m} ({pv['votes'].get(m, 'no vote')}): {v[:1500]}" for m, v in pv.get("discussion", {}).items()))
        parts.append(f"[{olabels.get(o, o)} = observer {o}] INPUT (used in the draft: {info.get('used')}):\n{info['note']}\n"
                     f"SEATS' REVIEWS:\n{rv}" + vote)
    if turn.failed:
        parts.append("NOT ANSWERING: " + "; ".join(f"{k}: {v}" for k, v in turn.failed.items()))
    for name, first in turn.minds.items():
        parts.append(f"[{labels.get(name, name)} = {name}] FIRST ANSWER:\n{first}")
    for i, rnd in enumerate(turn.rounds, 1):
        for name, said in rnd.items():
            parts.append(f"[{labels.get(name, name)}] DEBATE ROUND {i}:\n{said}")
    body = full = "\n\n".join(parts)
    if len(body) > MAX_MATERIAL:   # never silently: say what was cut; the whole text is kept with this case
        body = (body[:MAX_MATERIAL] + f"\n\n[... the rest of the debate transcript ({len(full) - MAX_MATERIAL} more "
                "characters) is cut here; the whole material is kept in this case's record under 'full_material']")
    e = led.add("evidence", f"Council case: {turn.question[:120]}", body=body, division="think_tank",
                actor="hive.council", actor_type="system", refs=[question_entry],
                data={"council_case": True, "question_entry": question_entry, "question": turn.question[:4000],
                      "draft": turn.answer, "council": council,
                      **({"full_material": full} if body != full else {})})
    return e.id


def review(led, cid: int, who: str, verdict: str, notes: str, answer: str | None = None) -> dict:
    """A council member's review for the round the case is waiting on."""
    if who not in MEMBERS or verdict not in VERDICTS:
        raise ValueError(f"who must be one of {MEMBERS}, verdict one of {VERDICTS}")
    if not notes or not notes.strip():
        raise ValueError("a review needs its findings")
    st = state(led, cid)
    if st["state"] != f"waiting_for_{who}":
        raise ValueError(f"case #{cid} is {st['state']}, not waiting for {who}")
    if who == "claude" and verdict != "approve" and not (answer or "").strip():
        raise ValueError("Claude must propose the answer it stands behind when it does not approve the draft")
    led.add("note", f"Council case #{cid}: {who} round {st['round']}: {verdict}", body=notes.strip(),
            division="think_tank", actor=who, actor_type="ai", refs=[cid],
            data={"council_case_ref": cid, "step": "review", "who": who, "round": st["round"], "verdict": verdict,
                  "answer": (answer or "").strip() or None})
    return settle(led, cid)


def _final_answer(st) -> str:
    for r in reversed(st["reviews"]):   # the latest answer a member proposed; otherwise the seats' draft
        if r.get("answer"):
            return r["answer"]
    return st["draft"]


def findings(st) -> str:
    """Every council finding, nothing left out (the creator: pass on all the findings)."""
    return "\n\n".join(f"{r['who'].capitalize()} (round {r['round']}, {r['verdict']}):\n{r['notes']}" for r in st["reviews"])


def settle(led, cid: int) -> dict:
    """Settle or escalate a case once the council has said all it will say for the round."""
    st = state(led, cid)
    if st["state"] != "ready_to_settle":
        return st
    rnd = st["round"]
    verdicts = {m: (_last(st, m, rnd) or {}).get("verdict") for m in st["council"]}
    # Claude's verdict is on the seats' draft and it proposes the answer it stands behind; the council agrees when
    # Manus approves that answer. A council of one settles on its own review.
    agree = verdicts.get(st["council"][-1]) == "approve" if len(st["council"]) > 1 else True
    final = _final_answer(st)
    step = "settled" if agree else "escalated"
    kind = "decision" if agree else "disagreement"
    title = (f"Council answer (case #{cid}): {st['question'][:100]}" if agree
             else f"Council split (case #{cid}), for the creator: {st['question'][:90]}")
    led.add(kind, title, body=f"ANSWER:\n{final}\n\nTHE COUNCIL'S FINDINGS:\n{findings(st)}"[:20000], division="think_tank",
            actor="hive.council", actor_type="system", refs=[cid],
            data={"council_case_ref": cid, "step": step, "answer": final, "verdicts": verdicts})
    return state(led, cid)


def settle_ready(led) -> list[int]:
    """Recovery: settle every case whose reviews are all in but whose settling never got written (a failed write
    after the last review). Without this such a case would sit unseen forever: nobody is waiting to review it."""
    done = []
    for c in cases(led, "ready_to_settle"):
        if settle(led, c["id"])["state"] != "ready_to_settle":
            done.append(c["id"])
    return done


_DID = {"approve": "approved", "changes": "changed it", "deny": "turned it down"}


def _name(who: str, st=None) -> str:
    if who == "seat":
        spec = (st or {}).get("seat_spec") or current_seat() or "a model"
        return f"The council seat ({spec.split(':', 1)[-1]})"
    return who.capitalize()


def who_said(st) -> str:
    """Who actually reviewed the case and what each said: never a claim of agreement that did not happen."""
    said = [f"{_name(r['who'], st)} {_DID.get(r['verdict'], r['verdict'])}"
            for r in (_last(st, m) for m in st["council"]) if r]
    if not said:
        return "Nobody on the council reviewed it"
    missing = [_name(m, st) for m in st["council"] if not _last(st, m)]
    return ("Reviewed by the council: " + "; ".join(said) + "."
            + (f" Not reviewed by {', '.join(missing)}." if missing else ""))


def decide(led, cid: int, decision: str) -> dict:
    """The creator's decision on an escalated case (relayed by a Claude session from the chat, or the app)."""
    st = state(led, cid)
    if st["state"] != "escalated":
        raise ValueError(f"case #{cid} is {st['state']}, not escalated")
    led.add("decision", f"Creator decided council case #{cid}", body=decision.strip(), division="creator",
            actor="creator", actor_type="human", refs=[cid], data={"council_case_ref": cid, "step": "creator"})
    return state(led, cid)


# ---- the council seat (the exam's winner, once the creator approved it) -----------------------------
SEAT_SYSTEM = MANUS_SYSTEM.replace("You sit on the You-eye hive's council with Claude.",
                                   "You hold the second seat on the You-eye hive's council, with Claude.")


def current_seat(store=None) -> str | None:
    """The model in the council seat: the latest seat-exam winner the CREATOR approved in the app (a work task only
    the creator can decide). None while nobody has been approved: the council is then Claude alone."""
    from . import work
    try:
        won = [t for t in work.tasks(store or work.STORE) if t.get("seat_exam") and t["state"] == "approved"
               and t.get("decided_by") == "creator"]
    except Exception:   # noqa: BLE001 - no work store: no seat
        return None
    return max(won, key=lambda t: t["id"])["seat_exam"]["spec"] if won else None


def seat_step(led, provider=None, *, spec: str | None = None) -> list[dict]:
    """The council seat reviews every case waiting for it, at once (a free model: no waiting, no credits). If it
    cannot be reached the case stays waiting; it is never settled without the seat's review."""
    waiting = cases(led, "waiting_for_seat")
    if not waiting:
        return []
    spec = spec or current_seat()
    if provider is None:
        if not spec:
            return [{"case": c["id"], "status": "waiting (no council seat approved yet)"} for c in waiting]
        from .providers import make_provider
        provider = make_provider(spec)
    out = []
    for c in waiting:
        try:
            text = provider.complete(SEAT_SYSTEM, _member_prompt(c, "seat"), max_tokens=8000).text
            verdict, notes = parse_manus(text)
            if verdict == "unclear":
                out.append({"case": c["id"], "status": "the seat's answer was unclear; asked again next time"})
                continue
            led.add("note", f"Council case #{c['id']}: seat is {spec or 'a model'}", division="think_tank",
                    actor="hive.council", actor_type="system", refs=[c["id"]],
                    data={"council_case_ref": c["id"], "step": "seat_model", "spec": spec})
            review(led, c["id"], "seat", verdict, notes)
            out.append({"case": c["id"], "status": f"seat: {verdict}", "state": state(led, c["id"])["state"]})
        except Exception as e:   # noqa: BLE001 - one case's trouble must not stop the others; it stays waiting
            out.append({"case": c["id"], "status": f"waiting ({type(e).__name__}: {str(e)[:160]})"})
    return out


# ---- Manus ------------------------------------------------------------------------------------------
def _member_prompt(st, who: str) -> str:
    """The case, Claude's reviews and this member's own earlier ones (no system text: the caller adds its own)."""
    claude = [r for r in st["reviews"] if r["who"] == "claude"]
    prior = [r for r in st["reviews"] if r["who"] == who]
    return (f"THE CASE:\n{st['material']}\n\n"
            + "".join(f"CLAUDE'S REVIEW (round {r['round']}, {r['verdict']}):\n{r['notes']}\n\n" for r in claude)
            + "".join(f"YOUR EARLIER REVIEW (round {r['round']}, {r['verdict']}):\n{r['notes']}\n\n" for r in prior)
            + f"THE ANSWER CLAUDE PROPOSES AS FINAL:\n{_final_answer(st)}\n\n"
            + ("This is the FINAL round: Claude has answered your points. Give your final word." if st["round"] == 2 else ""))


def _manus_prompt(st) -> str:
    return f"{MANUS_SYSTEM}\n\n{_member_prompt(st, 'manus')}"


def parse_manus(text: str) -> tuple[str, str]:
    m = re.search(r"VERDICT\W*(approve|changes|deny)", text or "", re.IGNORECASE)
    notes = re.split(r"NOTES\W*:", text or "", maxsplit=1, flags=re.IGNORECASE)
    return (m.group(1).lower() if m else "unclear"), (notes[1] if len(notes) > 1 else text or "").strip()


def manus_step(led, manus=None, *, off: set | None = None) -> list[dict]:
    """Start Manus's check of every case waiting for it, or collect one already started. Never waits, never decides
    without Manus: if it cannot run (its free daily share is used, switched off, no key) the case stays waiting."""
    from . import switches
    off = switches.off_set() | set(off or ())
    out = [{"case": i, "status": "settled (its last review was in but the settling had not been written)"}
           for i in settle_ready(led)]
    waiting = cases(led, "waiting_for_manus")
    if not waiting or "manus/max" in off or "manus" in off:
        return out + [{"case": c["id"], "status": "waiting (Manus switched off)"} for c in waiting]
    if manus is None:
        from .manus import Manus
        manus = Manus(ledger=led)
    for c in waiting:
        tid = c["manus_started"].get(c["round"])
        try:
            if tid:
                r = manus.collect(tid)
                if r is None:
                    out.append({"case": c["id"], "status": "Manus still working", "task": tid})
                    continue
                verdict, notes = parse_manus(r.get("answer", ""))
                if verdict == "unclear" or r.get("quota_limit"):
                    led.add("note", f"Council case #{c['id']}: Manus's check did not finish; it will be asked again",
                            body=(r.get("answer") or "")[:2000], division="think_tank", actor="hive.council",
                            actor_type="system", refs=[c["id"]],
                            data={"council_case_ref": c["id"], "step": "manus_retry", "task_id": tid})
                    led.add("note", f"Council case #{c['id']}: Manus round {c['round']} reset", division="think_tank",
                            actor="hive.council", actor_type="system", refs=[c["id"]],
                            data={"council_case_ref": c["id"], "step": "manus_started", "round": c["round"], "task_id": None})
                    out.append({"case": c["id"], "status": "Manus's answer unclear; asked again next time"})
                    continue
                review(led, c["id"], "manus", verdict, notes)
                out.append({"case": c["id"], "status": f"Manus: {verdict}", "state": state(led, c["id"])["state"]})
            else:
                if not manus.available():
                    out.append({"case": c["id"], "status": "waiting (Manus is not available right now: free share used or no key)"})
                    continue
                t = manus.start(_manus_prompt(c), profile="standard")
                led.add("note", f"Council case #{c['id']}: Manus round {c['round']} started", division="think_tank",
                        actor="hive.council", actor_type="system", refs=[c["id"]],
                        data={"council_case_ref": c["id"], "step": "manus_started", "round": c["round"],
                              "task_id": t["task_id"]})
                out.append({"case": c["id"], "status": "Manus started", "task": t["task_id"]})
        except Exception as e:   # noqa: BLE001 - one case's trouble must not stop the others; it stays waiting
            out.append({"case": c["id"], "status": f"waiting ({type(e).__name__}: {str(e)[:160]})"})
    return out


# ---- the creator's phone ------------------------------------------------------------------------------
def notify(led, *, owner: str = "claude") -> list[str]:
    """Settled answers (blue) and split councils (yellow, for the creator to decide) into the app's notices.
    owner "hive" when the runner calls it (its own file), "claude" from a Claude session (CLAUDE.md rule 6)."""
    from . import notices
    settle_ready(led)   # a case whose settling was never written is settled now, not left unseen
    done, have = [], {n.get("key") for n in notices.all_notices()}
    for c in cases(led):
        if f"council-case-{c['id']}" in have and c["state"] in ("settled", "escalated"):
            continue   # the creator has already been told (one notice per case in the app)
        q = re.sub(r"\s+", " ", c["question"])[:80]
        if c["state"] == "settled":
            n = notices.add("update", f"Council answer: {q}",
                            f"{who_said(c)} (case #{c['id']}) {_final_answer(c)[:420]}",
                            by="hive", key=f"council-case-{c['id']}", owner=owner)
        elif c["state"] == "decided_by_creator":   # the creator's call is in: the yellow card goes away
            key = f"council-case-{c['id']}"
            if owner == "hive":
                h = notices.load_hive()
                for n in h["notices"]:
                    if n.get("key") == key and not n.get("resolved"):
                        n["resolved"] = {"at": notices._now_iso(), "how": "the creator decided"}
                        notices.save_hive(h)
                        done.append(n["id"])
            else:
                for n in notices.load():
                    if n.get("key") == key and not n.get("resolved"):
                        notices.resolve(n["id"], "the creator decided")
                        done.append(n["id"])
            continue
        elif c["state"] == "escalated":
            last = {m: _last(c, m) for m in c["council"]}
            n = notices.add("action", f"Council split - your call: {q}",
                            f"Case #{c['id']}. " + " | ".join(f"{m}: {r['verdict']} - {r['notes'][:180]}"
                                                               for m, r in last.items() if r)
                            + " | Reply in the chat with your decision.", by="hive", key=f"council-case-{c['id']}",
                            owner=owner)
        else:
            continue
        done.append(n["id"])
    return done


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m hive.council_cases")
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("show"); s.add_argument("id", type=int)
    r = sub.add_parser("review"); r.add_argument("id", type=int); r.add_argument("verdict", choices=VERDICTS)
    r.add_argument("--notes", required=True); r.add_argument("--answer-file")
    sub.add_parser("manus")
    sub.add_parser("notify")
    sub.add_parser("settle", help="settle any case whose reviews are all in (recovery after a failed write)")
    d = sub.add_parser("decide"); d.add_argument("id", type=int); d.add_argument("decision")
    a = ap.parse_args(argv)
    from memory.ledger import default_ledger
    led = default_ledger()
    try:
        if a.cmd == "show":
            st = state(led, a.id)
            print(json.dumps({k: v for k, v in st.items() if k != "material"}, indent=1, default=str))
            print("\n" + st["full_material"])
        elif a.cmd == "review":
            ans = Path(a.answer_file).read_text() if a.answer_file else None
            print(json.dumps(review(led, a.id, "claude", a.verdict, a.notes, ans)["state"]))
        elif a.cmd == "manus":
            print(json.dumps(manus_step(led), indent=1))
        elif a.cmd == "settle":
            print(json.dumps(settle_ready(led)))
        elif a.cmd == "notify":
            print(json.dumps(notify(led)))
        elif a.cmd == "decide":
            print(json.dumps(decide(led, a.id, a.decision)["state"]))
        else:
            fixed = settle_ready(led)
            if fixed:
                print(f"settled {fixed}: their reviews were in but the settling had not been written")
            for c in cases(led):
                if c["state"] not in ("settled", "decided_by_creator"):
                    print(f"#{c['id']} {c['state']} (round {c['round']}): {c['question'][:100]}")
    finally:
        led.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
