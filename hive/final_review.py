"""Final review: Claude and Manus check the finished work together and debate before anything is approved.

The creator (2026-12-10): wherever Claude was the last check, Manus checks too; the two share their opinions
and hold a final debate, as the hive does.

  open    Claude writes its verdict and reasons on a finished piece of work (an upgrade, a work task, ...).
          Manus gets the same material and Claude's view, checks it independently and gives its own verdict.
  agree   both say approve (or both deny): the review is SETTLED and the decision can be made.
  debate  they disagree: Claude answers Manus's points (`reply`), Manus gives its final word. Still split after
          the final round: ESCALATED to the creator; nothing is approved until the creator decides.
  Manus unavailable (its free daily share is spent, or no credits): recorded as such; Claude may decide alone
  only with a stated reason, and that is visible in the ledger and to the creator.

Senior council (the creator, 2026-12-10): when Claude thinks a model may perform at Claude's or Manus's level,
it is tested; if it passes it joins the final review beside Claude and Manus. The test (`senior_test`) is blind:
the candidate reads the material of past final reviews that Claude and Manus SETTLED, without their notes, and
gives its own verdict and findings. To be promoted (`promote`) it needs at least MIN_CASES cases, verdict
agreement of at least MIN_AGREEMENT, and Claude's grade of its findings of at least MIN_GRADE (are they
specific, correct, and did they catch what mattered?). Members are listed in registry/council.json; a review
settles only when every available member agrees with Claude.

Manus is never asked to build anything and never causes a purchase (hive/manus.py's spending guard and
purchase tripwire apply to every call). Its words are read-only for training, like Claude's.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "registry" / "reviews"
COUNCIL = ROOT / "registry" / "council.json"
MIN_CASES, MIN_AGREEMENT, MIN_GRADE = 5, 0.8, 8
MAX_MATERIAL = 12000

MANUS_SYSTEM = """You are a senior reviewer in an AI hive, doing the final check of finished work together
with Claude. Check the work independently: is it correct, safe, complete, and does it do what was asked? Then
weigh Claude's view: say where you agree and where you do not, with reasons. Be specific; do not just agree.
Reply in text only:
VERDICT: approve | deny | changes
NOTES: <your findings and your response to Claude's view>"""


def _ts():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _path(rid, store):
    return store / f"{rid:04d}.json"


def load(rid: int, store: Path = STORE) -> dict:
    return json.loads(_path(rid, store).read_text())


def _save(r: dict, store: Path):
    store.mkdir(parents=True, exist_ok=True)
    _path(r["id"], store).write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n")


def all_reviews(store: Path = STORE) -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(store.glob("*.json"))] if store.exists() else []


def parse(text: str) -> dict:
    v = re.search(r"VERDICT:\s*(approve|deny|changes)", text, re.IGNORECASE)
    n = re.search(r"NOTES:\s*(.+)", text, re.DOTALL)
    return {"verdict": v.group(1).lower() if v else "unclear", "notes": (n.group(1) if n else text).strip()[:6000]}


def _agree(a: str, b: str) -> bool:
    return a == b or {a, b} <= {"deny", "changes"}


def _manus(provider=None):
    if provider is not None:
        return provider
    from .manus import ManusProvider
    return ManusProvider("max", ledger=True)


def _ask(r: dict, provider, who: str = "manus") -> dict:
    turns = "\n\n".join(f"{t['who'].upper()} ({t['verdict']}): {t['notes']}" for t in r["turns"])
    user = (f"SUBJECT: {r['subject']}\n\nMATERIAL:\n{r['material']}\n\nDEBATE SO FAR:\n{turns}\n\n"
            + ("This is the FINAL round: give your final verdict." if r["round"] >= 2 else ""))
    try:
        text = provider.complete(MANUS_SYSTEM, user, max_tokens=3000, role="final-review").text
    except Exception as e:  # noqa: BLE001 - Manus may be out of its daily share; that is recorded, not hidden
        return {"who": who, "verdict": "unavailable", "notes": f"{type(e).__name__}: {str(e)[:300]}", "ts": _ts()}
    return {"who": who, **parse(text), "ts": _ts()}


def council(path: Path = COUNCIL) -> list[dict]:
    """Senior members besides Claude and Manus: [{"name", "spec", "since", "test"}]."""
    return json.loads(path.read_text()).get("members", []) if path.exists() else []


def _seniors(seniors):
    if seniors is not None:
        return seniors
    from .providers import make_provider
    return [(m["name"], make_provider(m["spec"])) for m in council()]


def _round(r: dict, provider, seniors):
    r["turns"].append(_ask(r, _manus(provider)))
    for name, prov in _seniors(seniors):
        r["turns"].append(_ask(r, prov, who=name))


def _settle(r: dict, ledger=None):
    ci = max(i for i, t in enumerate(r["turns"]) if t["who"] == "claude")
    c, others = r["turns"][ci], r["turns"][ci + 1:]
    m = next(t for t in others if t["who"] == "manus")
    voices = [t for t in others if t["verdict"] != "unavailable"]
    if m["verdict"] == "unavailable":
        r["state"] = "manus_unavailable"
    elif all(_agree(c["verdict"], t["verdict"]) for t in voices):
        r.update(state="settled", outcome="approve" if c["verdict"] == "approve" else "deny")
    elif r["round"] >= 2:
        r["state"] = "escalated"
    else:
        r["state"] = "debating"
    if ledger is not None:
        ledger.add("decision" if r["state"] == "settled" else "disagreement" if r["state"] in ("debating", "escalated")
                   else "note", f"Final review #{r['id']} of {r['subject']}: {r['state']}"
                   + (f" ({r['outcome']})" if r.get("outcome") else ""),
                   body="\n\n".join(f"{t['who']} ({t['verdict']}): {t['notes']}" for t in r["turns"])[-8000:],
                   division="qa", actor="claude", actor_type="ai", refs=[r["ledger_id"]] if r.get("ledger_id") else [],
                   data={"final_review": r["id"], "subject": r["subject"], "state": r["state"]})


def open_review(subject: str, material: str, verdict: str, notes: str, *, provider=None, seniors=None, ledger=None,
                store: Path = STORE) -> dict:
    if verdict not in ("approve", "deny", "changes"):
        raise ValueError("verdict: approve, deny or changes")
    rid = max([x["id"] for x in all_reviews(store)] or [0]) + 1
    r = {"id": rid, "subject": subject, "material": material[:MAX_MATERIAL], "round": 1, "created": _ts(),
         "turns": [{"who": "claude", "verdict": verdict, "notes": notes, "ts": _ts()}]}
    if ledger is not None:
        r["ledger_id"] = ledger.add("note", f"Final review #{rid} opened: {subject}", body=notes, division="qa",
                                    actor="claude", actor_type="ai", data={"final_review": rid}).id
    _round(r, provider, seniors)
    _settle(r, ledger)
    _save(r, store)
    return r


def reply(rid: int, verdict: str, notes: str, *, provider=None, seniors=None, ledger=None, store: Path = STORE) -> dict:
    r = load(rid, store)
    if r["state"] not in ("debating", "manus_unavailable"):
        raise ValueError(f"review #{rid} is {r['state']}")
    if r["state"] == "debating":
        r["round"] += 1
    r["turns"].append({"who": "claude", "verdict": verdict, "notes": notes, "ts": _ts()})
    _round(r, provider, seniors)
    _settle(r, ledger)
    _save(r, store)
    return r


def clearance(subject: str, *, without_manus: str = "", store: Path = STORE) -> dict:
    """What lets `subject` be approved: a settled 'approve' review, or Claude alone with a reason when Manus was
    unavailable. Raises otherwise (escalated, still debating, settled as deny, or never reviewed)."""
    rs = [r for r in all_reviews(store) if r["subject"] == subject]
    last = rs[-1] if rs else None
    if last and last["state"] == "settled":
        if last["outcome"] != "approve":
            raise PermissionError(f"final review #{last['id']} settled on deny")
        if last.get("mode") == "autonomous":
            return {"final_review": last["id"], "with": "manus and verified sources",
                    "voices": [t["who"] for t in last["turns"]]}
        return {"final_review": last["id"], "with": "manus"}
    if last and last["state"] in ("waiting_for_manus", "not_enough_sources"):
        raise PermissionError(f"final review #{last['id']} is {last['state'].replace('_', ' ')}")
    if last and last["state"] == "escalated":
        raise PermissionError(f"final review #{last['id']} is escalated to the creator: Claude and Manus disagree")
    if last and last["state"] == "debating":
        raise PermissionError(f"final review #{last['id']} is still being debated")
    if without_manus.strip() and (last is None or last["state"] == "manus_unavailable"):
        return {"final_review": last["id"] if last else None, "with": "claude alone", "reason": without_manus}
    raise PermissionError(f"{subject} needs a final review with Manus first (python -m hive.final_review open ...)")


# ---- without Claude (the creator, 2026-12-12: do not rely on Claude alone) ---------------------------------------
# Manus and the sources that passed hive/reliability.py check the work independently; nobody sees another's
# verdict first. All approve: settled approve. All deny: settled deny. Anything else: escalated to the creator.
MIN_SOURCES = 2


def open_autonomous(subject: str, material: str, source_turns: list[dict], *, ledger=None,
                    store: Path = STORE) -> dict:
    rid = max([x["id"] for x in all_reviews(store)] or [0]) + 1
    voices = [t for t in source_turns if t["verdict"] not in ("unavailable", "unclear")]
    r = {"id": rid, "subject": subject, "material": material[:MAX_MATERIAL], "round": 1, "created": _ts(),
         "mode": "autonomous", "turns": list(source_turns),
         "state": "waiting_for_manus" if len(voices) >= MIN_SOURCES else "not_enough_sources"}
    _save(r, store)
    if ledger is not None:
        ledger.add("note", f"Final review #{rid} of {subject} without Claude: {r['state'].replace('_', ' ')}",
                   body="\n\n".join(f"{t['who']} ({t['verdict']}): {t['notes']}" for t in r["turns"])[-8000:],
                   division="qa", actor="manus-duty", actor_type="system", data={"final_review": rid, "mode": "autonomous"})
    return r


def settle_autonomous(rid: int, manus_turn: dict, *, ledger=None, store: Path = STORE) -> dict:
    r = load(rid, store)
    if r.get("mode") != "autonomous" or r["state"] != "waiting_for_manus":
        raise ValueError(f"review #{rid} is not waiting for Manus")
    r["turns"].append(manus_turn)
    voices = [t for t in r["turns"] if t["verdict"] not in ("unavailable", "unclear")]
    if manus_turn["verdict"] in ("unavailable", "unclear"):
        r["state"] = "manus_unavailable"
    elif all(t["verdict"] == "approve" for t in voices):
        r.update(state="settled", outcome="approve")
    elif all(t["verdict"] in ("deny", "changes") for t in voices):
        r.update(state="settled", outcome="deny")
    else:
        r["state"] = "escalated"
    r["settled"] = _ts()
    _save(r, store)
    if ledger is not None:
        ledger.add("decision" if r["state"] == "settled" else "disagreement" if r["state"] == "escalated" else "note",
                   f"Final review #{rid} of {r['subject']} without Claude: {r['state']}"
                   + (f" ({r['outcome']})" if r.get("outcome") else ""),
                   body="\n\n".join(f"{t['who']} ({t['verdict']}): {t['notes']}" for t in r["turns"])[-8000:],
                   division="qa", actor="manus-duty", actor_type="system",
                   data={"final_review": rid, "mode": "autonomous", "state": r["state"]})
    return r


SENIOR_SYSTEM = MANUS_SYSTEM.replace("weigh Claude's view: say where you agree and where you do not, with reasons",
                                     "give your own independent judgement")


def senior_test(name: str, provider, *, store: Path = STORE) -> dict:
    """Blind test of a council candidate on every SETTLED final review: its verdict vs the agreed outcome."""
    cases = [r for r in all_reviews(store) if r["state"] == "settled"]
    out = []
    for r in cases:
        try:
            text = provider.complete(SENIOR_SYSTEM, f"SUBJECT: {r['subject']}\n\nMATERIAL:\n{r['material']}",
                                     max_tokens=3000, role="senior-test").text
            got = parse(text)
        except Exception as e:  # noqa: BLE001 - an unanswered case counts as a miss, never as a pass
            got = {"verdict": "unavailable", "notes": f"{type(e).__name__}: {str(e)[:200]}"}
        want = r["outcome"]
        out.append({"review": r["id"], "subject": r["subject"], "agreed_outcome": want, "verdict": got["verdict"],
                    "match": _agree("approve" if want == "approve" else "deny", got["verdict"]),
                    "notes": got["notes"], "agreed_findings": next((t["notes"] for t in reversed(r["turns"])
                                                                     if t["who"] == "manus"), "")[:1500]})
    n = len(out)
    return {"candidate": name, "cases": n, "agreement": round(sum(c["match"] for c in out) / n, 2) if n else None,
            "enough_cases": n >= MIN_CASES, "results": out}


def promote(name: str, spec: str, test: dict, grade: float, note: str, *, ledger=None, path: Path = COUNCIL) -> dict:
    """Claude adds a tested candidate to the senior council (and can be overruled by the creator)."""
    if test.get("candidate") != name:
        raise ValueError("the test is for another candidate")
    if not test.get("enough_cases"):
        raise PermissionError(f"needs at least {MIN_CASES} settled final reviews to test on (has {test.get('cases')})")
    if (test.get("agreement") or 0) < MIN_AGREEMENT:
        raise PermissionError(f"verdict agreement {test.get('agreement')} is below {MIN_AGREEMENT}")
    if grade < MIN_GRADE:
        raise PermissionError(f"Claude graded its findings {grade}/10; needs {MIN_GRADE}")
    members = [m for m in council(path) if m["name"] != name]
    entry = {"name": name, "spec": spec, "since": _ts(), "test": {"cases": test["cases"], "agreement": test["agreement"],
                                                                  "grade": grade, "note": note}}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"members": [*members, entry]}, indent=1) + "\n")
    if ledger is not None:
        ledger.add("permission", f"{name}: senior council (final reviews with Claude and Manus)", body=note,
                   division="qa", actor="claude", actor_type="ai", data={"senior_council": entry})
    return entry


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hive.final_review")
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("open"); o.add_argument("subject"); o.add_argument("--material-file", required=True)
    o.add_argument("--verdict", required=True); o.add_argument("--notes", required=True)
    r = sub.add_parser("reply"); r.add_argument("id", type=int); r.add_argument("--verdict", required=True)
    r.add_argument("--notes", required=True)
    sub.add_parser("list")
    s = sub.add_parser("show"); s.add_argument("id", type=int)
    t = sub.add_parser("senior-test", help="blind-test a council candidate"); t.add_argument("spec")
    a = ap.parse_args(argv)
    from memory.ledger import default_ledger
    led = default_ledger()
    if a.cmd == "open":
        out = open_review(a.subject, Path(a.material_file).read_text(), a.verdict, a.notes, ledger=led)
    elif a.cmd == "reply":
        out = reply(a.id, a.verdict, a.notes, ledger=led)
    elif a.cmd == "show":
        out = load(a.id)
    elif a.cmd == "senior-test":
        from .providers import make_provider
        res = senior_test(a.spec, make_provider(a.spec))
        (STORE / "senior-tests").mkdir(parents=True, exist_ok=True)
        (STORE / "senior-tests" / f"{a.spec.replace('/', '_').replace(':', '_')}.json").write_text(json.dumps(res, indent=1))
        out = {k: v for k, v in res.items() if k != "results"}
    else:
        for x in all_reviews():
            print(f"#{x['id']} [{x['state']}] {x['subject']}" + (f" -> {x.get('outcome')}" if x.get("outcome") else ""))
        return
    print(json.dumps({k: v for k, v in out.items() if k != "material"}, indent=1))


if __name__ == "__main__":
    main()
