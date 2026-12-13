"""Hive council: talk to the whole hive, get one coherent answer.

  python -m hive.council "question"          # one question
  python -m hive.council                     # conversation (type 'exit' to stop)
  python -m hive.council --show-minds "..."  # also print each mind's separate answer

How it works
1. Memory: relevant passages from the shared project memory are retrieved and given to every mind.
2. Independent answers: several different models (different companies where possible) answer in
   parallel without seeing each other, so their views stay independent (spec 04 §4).
3. One voice: a synthesis step merges them into a single answer. Agreement is stated plainly;
   real disagreement or uncertainty is said in the answer, never hidden (disagreements are
   retained, spec 04 §4). Nothing is presented as checked unless it was.
4. Continuity: the conversation is kept, so follow-ups work, and every exchange (with each mind's
   answer) is stored in shared memory.

5. Debate (optional, `debate_rounds`): minds see each other's positions and argue until every mind
   agrees, nobody changes position, or the round cap. The answer is built from the final positions.
6. Observer seats (optional, `observers`): recruited models in observation-only seats see the whole
   debate and may add findings: challenges, weaknesses, improvements. Full members review every
   observer note (endorse or reject, with a reason: this is the observers' training feedback). An
   observer note influences the answer only if a full member endorses it or the final answer uses it.
7. Ledger (optional, `ledger`): the question, every member's contribution (used? endorsed by whom?)
   and the reviews are recorded; observers are then evaluated for promotion (hive/seats.py).

Only free models are used (those that passed `python -m hive.pool check`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from pathlib import Path

from .providers import Provider, ProviderError, make_provider

REPO = Path(__file__).resolve().parent.parent
SESSIONS = REPO / ".memory" / "council"
from .policy import (
    CONTENT_RULE,
)

SLOW_S = None  # if set (seconds), models slower than this in their last live check are not asked

MIND_SYSTEM = """You are one mind in the You-eye hive, a platform that builds games and AI tools with many
cooperating AI models. Answer the creator's message directly and concretely. Use the project memory
below when it is relevant, and say so when it is not enough. Say plainly when you are unsure.
Never claim something was tested, run or verified unless the memory shows it was.
Keep it under 250 words unless the question needs more. Plain text and simple markdown, no LaTeX.
""" + CONTENT_RULE

SYNTH_SYSTEM = """You are the voice of the You-eye hive. Several independent minds answered the creator's message.
Write ONE answer, in the first person plural ("we"), as a single coherent mind:
- Keep what the minds agree on, stated plainly.
- Where they disagree on something that matters, say what is uncertain and give the options in one or two
  short sentences. Do not invent agreement.
- Drop errors that the other minds or the project memory contradict.
- Do not mention "minds", "models" or "answers" unless the disagreement itself is the point.
- Never claim something was tested or verified unless the memory shows it was.
- The creator reads on a phone: be concise and lead with the answer. Plain text and simple markdown only:
  no LaTeX, no tables wider than three columns.
""" + CONTENT_RULE

DEBATE_SYSTEM = MIND_SYSTEM + """
This is a debate between independent minds. You see your current position, the other minds' positions and any
OBSERVER NOTES from trainee models. Make your strongest points; point out concrete flaws in the other positions and
your own; concede where another is right; do not agree just to agree. Then give your updated position (under 220 words).
Review EVERY observer note on its own line, judging it strictly on its merit:
O<number>: endorse|reject - <one-sentence reason>
End with exactly these two lines:
CHANGED: yes or no
VERDICT: agree or disagree (with where the group is converging)"""

OBSERVER_SYSTEM = """You hold an OBSERVER seat in the You-eye hive: a trainee model watching a debate between senior AI minds.
Read the question, the project memory and their answers. Contribute only what adds value: a factual error you can
show, a weakness or risk they missed, a better idea, or a check that should be run. Be specific and short (under 120 words).
If you have nothing that adds value, reply exactly: NOTHING TO ADD
""" + CONTENT_RULE

OBSERVER_MOMENT = """THE SEATS HAVE DEBATED UNTIL NO NEW GROUND WAS BEING MADE. This is the observer moment: the only point
where an observer may give input. Their current positions are below. Add something ONLY if it is genuinely new and
useful: a detail, risk, error or check none of them has covered. If it is useful, the debate reopens with it.
Repeating or agreeing with a seat adds nothing: then reply exactly NOTHING TO ADD."""

PROMOTION_SYSTEM = MIND_SYSTEM + """
You hold a full seat in the hive. An OBSERVER (a trainee with no say in the debate) gave input at the observer moment
and it was used in the final draft (whether it moved any seat's position is stated below). Discuss how valuable that input really was:
did it add something the seats had missed, did it change the outcome, was it correct? Then vote on whether it shows
this observer has earned a full seat. Judge strictly on merit; one lucky remark is not enough if it was shallow.
End with exactly one line:
VOTE: seat or observer"""

CREDIT_RULE = """
After the answer add one final line listing whose input the answer actually used, by label:
USED: Mind 1, Mind 3, O1   (or USED: none)"""


@dataclass
class Turn:
    question: str
    answer: str
    minds: dict = field(default_factory=dict)  # mind name -> its own answer
    failed: dict = field(default_factory=dict)
    seconds: float = 0.0
    rounds: list = field(default_factory=list)       # debate rounds: [{mind: position}]
    observers: dict = field(default_factory=dict)    # observer -> {"note", "endorsed_by", "rejected_by", "used"}
    used: list = field(default_factory=list)         # labels the final answer credited
    stop: str = ""
    stages: list = field(default_factory=list)       # staged pipeline: what happened at each step (HIVE-DESIGN.md)
    case: int | None = None                          # council case (Claude + Manus) opened for this question


def default_minds(n: int = 4, off: set[str] | None = None) -> list[tuple[str, Provider]]:
    """Up to n verified free models, one per provider first (independence), then more. Models the creator switched
    off (hive/switches.py, plus `off` from the phone) are never picked; the next model takes the place."""
    from . import switches
    from .gemini_provider import DEFAULT_CHAIN
    from .pool import load
    off = switches.off_set() | set(off or ())
    # Strongest first. Slow models are kept unless SLOW_S is set (creator, 2026-12-09: do not trade
    # answer quality for speed before we know which works better).
    passed = [r for r in load() if r["status"] == "passed" and r["capability"] == "text"
              and (SLOW_S is None or (r.get("latency_s") or 0) < SLOW_S)
              and r["id"] not in off and f"gemini/{r['id']}" not in off]
    by_provider: dict[str, list[str]] = {}
    for r in passed:
        by_provider.setdefault(r["provider"], []).append(r["id"])
    order = {"gemini": 0, "groq": 1, "openrouter": 2}
    picks: list[tuple[str, str]] = []
    prefs = {"groq": ["groq:openai/gpt-oss-120b", "groq:qwen/qwen3.8-27b"],
             "openrouter": ["openrouter:nvidia/nemotron-3-ultra-550b-a55b:free", "openrouter:nvidia/nemotron-3.5-super-vl:free"]}
    rounds = 0
    while len(picks) < n and rounds < 3:
        for prov in sorted(by_provider, key=lambda p: order.get(p, 9)):
            ids = by_provider[prov]
            if prov == "gemini":
                gem = [m for m in DEFAULT_CHAIN if m in ids]
                if rounds < len(gem):
                    start = gem[rounds * 3 % len(gem):] + gem[:rounds * 3 % len(gem)]
                    picks.append((f"gemini/{start[0]}", "gemini:" + ",".join(start)))
            elif prov == "local":
                if rounds == 0 and "local-qwen" not in off:
                    picks.append(("local-qwen", "llamacpp"))
            else:
                ranked = [p for p in prefs.get(prov, []) if p in ids] + [i for i in ids if i not in prefs.get(prov, [])]
                if rounds < len(ranked):
                    picks.append((ranked[rounds], ranked[rounds]))
            if len(picks) >= n:
                break
        rounds += 1
    if not picks:
        raise SystemExit("no verified free model switched on: run `python -m hive.pool check`, or switch a mind on "
                         "in the app's council panel")
    return [(name, make_provider(spec)) for name, spec in picks[:n]]


def default_synth() -> Provider:
    from .gemini_provider import DEFAULT_CHAIN, GeminiProvider
    return GeminiProvider(DEFAULT_CHAIN)


def split_used(raw: str) -> tuple[str, list[str]]:
    """Separate the synthesis's USED credit line from the answer."""
    used = []
    def grab(m):
        used.extend(x.strip() for x in m.group(1).split(",") if x.strip() and x.strip().lower() != "none")
        return ""
    body = re.sub(r"^[ \t*_]*USED[*_]*:[*_]*[ \t]*(.*)$", grab, raw, flags=re.IGNORECASE | re.MULTILINE).strip()
    return body, [re.sub(r"[^\w ]", "", u).strip() for u in used]


class Council:
    def __init__(self, minds: list[tuple[str, Provider]], synth: Provider, memory=None,
                 session: str | None = None, history_turns: int = 6, timeout: float = 900,
                 quorum: int | None = None, grace: float = 20, debate_rounds: int = 0,
                 observers: list[tuple[str, Provider]] | None = None, ledger=None, senior: set[str] | None = None,
                 staged: bool = False, observer_cycles: int = 6, council: tuple[str, ...] = ()):
        self.minds, self.synth, self.memory = minds, synth, memory
        # The creator's question pipeline (docs/hive/HIVE-DESIGN.md): seats debate until no new ground is made, then
        # the observer moment (input only then; useful input reopens the debate), loop until nothing new, then the
        # final draft; observer input used in it goes to a seat vote; then the council (Claude + Manus) reviews it.
        self.staged, self.observer_cycles, self.council = staged, max(1, observer_cycles), tuple(council)
        # Senior seats: the hive's most capable (and costly) members. Their view carries the most weight in the
        # final answer, and they answer once: they do not spend a call on every debate round.
        self.senior = set(senior or ())
        self.debate_rounds, self.observers, self.ledger = debate_rounds, list(observers or []), ledger
        self.timeout, self.history_turns = timeout, history_turns
        # Default: wait for every mind (quorum = all). A smaller quorum stops waiting `grace` seconds
        # after that many have answered; only for experiments that measure the effect.
        self.quorum, self.grace = min(quorum or len(minds), len(minds)), grace
        self.session_file = (SESSIONS / f"{session}.json") if session else None
        self.history: list[Turn] = []
        if self.session_file and self.session_file.exists():
            self.history = [Turn(**t) for t in json.loads(self.session_file.read_text())]

    def _context(self, question: str) -> str:
        if not self.memory:
            return "(no project memory connected)"
        try:
            hits = self.memory.search(question, 5)
        except Exception as e:  # memory trouble must not stop the conversation
            return f"(memory search failed: {type(e).__name__})"
        if not hits:
            return "(nothing relevant in project memory)"
        return "\n\n".join(f"[{h.name}{'' if getattr(h, 'version', None) is None else f' v{h.version}'}] {h.text[:700]}"
                             for h in hits)

    def _conversation(self) -> str:
        recent = self.history[-self.history_turns:]
        return "\n".join(f"Creator: {t.question}\nHive: {t.answer[:800]}" for t in recent) or "(new conversation)"

    def ask(self, question: str) -> Turn:
        t0 = time.time()
        context, convo = self._context(question), self._conversation()
        user = (f"PROJECT MEMORY:\n{context}\n\nCONVERSATION SO FAR:\n{convo}\n\nCREATOR'S MESSAGE:\n{question}")
        answers, failed = {}, {}
        pool = ThreadPoolExecutor(max_workers=len(self.minds))
        futs = {pool.submit(p.complete, MIND_SYSTEM, user, max_tokens=4000): name for name, p in self.minds}
        deadline, pending = t0 + self.timeout, set(futs)
        quorum_at = None
        while pending:
            # once a quorum has answered, wait only a short grace period for the rest
            if quorum_at is not None:
                deadline = min(deadline, quorum_at + self.grace)
            done, pending = wait(pending, timeout=max(0.0, deadline - time.time()), return_when=FIRST_COMPLETED)
            if not done:
                break
            for f in done:
                name = futs[f]
                try:
                    text = f.result().text.strip()
                    (answers.__setitem__(name, text) if text else failed.__setitem__(name, "empty reply"))
                except Exception as e:
                    failed[name] = f"{type(e).__name__}: {str(e)[:160]}"
            if quorum_at is None and len(answers) >= self.quorum:
                quorum_at = time.time()
        for f in pending:
            failed[futs[f]] = "no answer before the time limit"
        pool.shutdown(wait=False, cancel_futures=True)
        if not answers:
            raise ProviderError("no mind could answer: " + "; ".join(f"{k}: {v}" for k, v in failed.items()))
        labels = {name: f"Mind {i + 1}" for i, name in enumerate(answers)}
        stages = []
        if self.staged:
            notes, rounds, position, stop, stages = self._staged(user, answers, labels)
        else:
            notes = self._observe(user, answers, labels)
            rounds, position, stop = self._debate(user, answers, notes) if (self.debate_rounds or notes) and len(answers) > 1 \
                else ([], dict(answers), "")
        olabels = {o: f"O{i + 1}" for i, o in enumerate(notes)}
        if len(answers) == 1 and not notes:
            answer, used = next(iter(answers.values())), [labels[next(iter(answers))]]
        else:
            block = "\n\n".join(f"--- {labels[n]} first answer ---\n{a}" + (f"\n--- {labels[n]} final position ---\n{position[n]}"
                                  if position[n] != a else "") for n, a in answers.items())
            for o, info in notes.items():
                block += (f"\n\n--- {olabels[o]} (observer note; endorsed by {len(info['endorsed_by'])}, "
                          f"rejected by {len(info['rejected_by'])}) ---\n{info['note']}")
            seniors = [labels[n] for n in answers if n in self.senior]
            if seniors:
                block = (f"SENIOR MEMBER: {', '.join(seniors)} (the hive's most capable member). Give its view the most "
                         "weight, but still correct it where another mind shows a concrete error.\n\n" + block)
            synth_user = (f"PROJECT MEMORY:\n{context}\n\nCONVERSATION SO FAR:\n{convo}\n\n"
                          f"CREATOR'S MESSAGE:\n{question}\n\nTHE HIVE:\n{block}"
                          + (f"\n\nDEBATE: {len(rounds)} round(s), {stop}" if rounds else ""))
            try:
                raw = self.synth.complete(SYNTH_SYSTEM + CREDIT_RULE, synth_user, max_tokens=4000).text.strip()
                answer, used = split_used(raw)
            except ProviderError as e:  # synthesis down: say so, give the best single answer
                failed["synthesis"] = str(e)[:160]
                answer = max(answers.values(), key=len) + "\n\n(Merging failed; this is one mind's answer.)"
                used = []
        ep_id = hashlib.sha1((question + str(t0)).encode()).hexdigest()[:12]
        for o, info in notes.items():
            info["used"] = olabels[o] in used
        if self.staged:   # observer input used in the final draft: the seats discuss its value and vote on a seat
            self._promotion_votes(user, answers, notes, olabels, answer, stages)
        if self.ledger is not None and self.observers:  # every observer keeps what it watched (hive/retention.py)
            watched = (f"QUESTION:\n{question}\n\nFINAL ANSWER:\n{answer}\n\nSEATS' ANSWERS:\n"
                       + "\n\n".join(f"[{labels[n]}] first answer:\n{a}"
                                       + (f"\n[{labels[n]}] final position:\n{position[n]}"
                                          if position.get(n, a) != a else "")
                                       for n, a in answers.items()))
            try:
                from . import retention
            except Exception as e:
                retention = None
                sys.stderr.write(f"[council] observer records unavailable: {type(e).__name__}: {e}\n")
            for name, _prov in (self.observers if retention is not None else []):
                info = notes.get(name)
                outcome = (self.observer_outcomes or {}).get(name, "")
                try:
                    retention.watch(name, episode=ep_id, kind="debate", watched=watched, division="think_tank",
                                    reopened=info.get("reopened") if info else None,
                                    input_text=info["note"] if info else None,
                                    used=info["used"] if info else None, draft=answer if info else None,
                                    error=outcome if outcome.startswith("error") else None, ledger=self.ledger)
                except Exception as e:  # never silently: an observer that stops learning must be visible
                    sys.stderr.write(f"[council] observer record failed for {name}: {type(e).__name__}: {e}\n")
        turn = Turn(question, answer, answers, failed, round(time.time() - t0, 1), rounds, notes, used, stop, stages)
        if self.ledger is not None:
            self._record(turn, labels, olabels)
        self.history.append(turn)
        self._save(turn)
        return turn

    def _observe(self, user: str, answers: dict, labels: dict, moment: str = "") -> dict:
        """Observer seats read the whole exchange and may add a note. One at a time (they share the CPU)."""
        notes, self.observer_outcomes = {}, {}
        user = f"{user}\n\n{moment}" if moment else user
        if not self.observers:
            return notes
        from .fit import prepare
        full = {labels[n]: a for n, a in answers.items()}  # every answer in full (hive/fit.py: fit or read in parts)
        for name, prov in self.observers:
            trail = []
            try:
                # room for the note, plus the research trail for observers that research first
                seen = prepare(prov, OBSERVER_SYSTEM, user, full, 4500 if getattr(prov, "researcher", False) else 1500)
                shown = seen["block"]
                try:  # feed the observer everything it has learned so far (hive/retention.py); never fatal
                    from . import retention
                    mem = retention.memory_block(name)
                except Exception as e:
                    sys.stderr.write(f"[council] observer memory unavailable for {name}: {type(e).__name__}: {e}\n")
                    mem = ""
                obs_user = (f"{mem}\n\n" if mem else "") + f"{user}\n\nTHE SENIOR MINDS' ANSWERS:\n{shown}"
                if getattr(prov, "researcher", False):  # independent research before judging (hive/research.py)
                    from .research import observe
                    r = observe(prov, obs_user)
                    text, trail = r["note"].strip(), r["research"]
                else:
                    text = prov.complete(OBSERVER_SYSTEM, obs_user, max_tokens=600).text.strip()
            except ProviderError as e:
                self.observer_outcomes[name] = f"error: {str(e)[:200]}"
                continue
            finally:
                if hasattr(prov, "unload"):
                    prov.unload()
            if not text:
                self.observer_outcomes[name] = "empty reply (unfinished thinking or nothing generated)"
            elif "NOTHING TO ADD" in text.upper()[:40]:
                self.observer_outcomes[name] = "nothing to add"
            else:
                self.observer_outcomes[name] = "note"
                notes[name] = {"note": text, "endorsed_by": [], "rejected_by": [], "reviews": {}, "used": False,
                               "research": trail, "read": seen["mode"], "read_passes": seen["passes"]}
        return notes

    def _debate(self, user: str, answers: dict, notes: dict, olabels: dict | None = None):
        """Rounds until verdict, no movement, or the cap. Observer notes are reviewed in every round."""
        position, rounds, stop = dict(answers), [], ""
        olabels = olabels or {o: f"O{i + 1}" for i, o in enumerate(notes)}
        self._moved = 0   # how many times a seat changed its position (the staged pipeline: did input reopen it?)
        obs_block = "\n\n".join(f"--- {olabels[o]} ---\n{info.get('pending', info['note'])}" for o, info in notes.items())
        cap = max(self.debate_rounds, 1)
        for rnd in range(1, cap + 1):
            said, changed, agree = {}, 0, 0

            def argue(name, prov):
                others = "\n\n".join(f"--- Another mind ---\n{p}" for n, p in position.items() if n != name)
                return name, prov.complete(DEBATE_SYSTEM, f"{user}\n\nDEBATE ROUND {rnd}.\nYOUR CURRENT POSITION:\n{position[name]}"
                                           f"\n\nTHE OTHER MINDS' POSITIONS:\n{others}"
                                           + (f"\n\nOBSERVER NOTES (review each):\n{obs_block}" if obs_block else ""),
                                           max_tokens=2000).text.strip()
            live = [(n, p) for n, p in self.minds if n in position and n not in self.senior]
            with ThreadPoolExecutor(max_workers=len(live)) as pool:
                for f in [pool.submit(argue, n, p) for n, p in live]:
                    try:
                        name, text = f.result(timeout=self.timeout)
                    except Exception:
                        continue
                    if not text:
                        continue
                    changed += bool(re.search(r"CHANGED\W*yes", text, re.IGNORECASE))
                    agree += bool(re.search(r"VERDICT\W*agree", text, re.IGNORECASE))
                    for o, lab in olabels.items():
                        m = re.search(rf"^\W*{lab}\W+(endorse|reject)\w*\W*(.*)$", text, re.IGNORECASE | re.MULTILINE)
                        if m:
                            notes[o]["reviews"][name] = f"{m.group(1).lower()}: {m.group(2).strip()[:200]}"
                    said[name] = re.sub(r"^\W*(CHANGED|VERDICT|O\d+)\b.*$", "", text, flags=re.IGNORECASE | re.MULTILINE).strip()
            position.update(said)
            rounds.append(said)
            self._moved += changed
            if len(said) < 2:
                stop = "too few minds answering"
            elif agree == len(said):
                stop = f"verdict reached in round {rnd}"
            elif changed == 0:
                stop = f"no new ground in round {rnd}"
            elif rnd == cap:
                stop = f"stopped at the {cap}-round cap"
            if stop:
                break
        for info in notes.values():  # latest review from each member counts
            info["endorsed_by"] = sorted(n for n, r in info["reviews"].items() if r.startswith("endorse"))
            info["rejected_by"] = sorted(n for n, r in info["reviews"].items() if r.startswith("reject"))
        return rounds, position, stop

    def _staged(self, user: str, answers: dict, labels: dict):
        """Seats debate to stagnation; then the observer moment, again and again while useful input reopens the debate,
        until nothing new comes. `observer_cycles` is only a safety bound against a loop that never settles; reaching it
        is recorded in the stages (and so in the council case), never silent."""
        stages, notes, outcomes = [], {}, {}
        debaters = [n for n in answers if n not in self.senior]
        if len(debaters) > 1:
            rounds, position, stop = self._debate(user, answers, {})
        else:
            rounds, position, stop = [], dict(answers), "one seat answering: nothing to debate"
        stages.append({"stage": "seats debate", "rounds": len(rounds), "stop": stop})
        for cycle in range(1, self.observer_cycles + 1):
            new = self._observe(user, position, labels, moment=OBSERVER_MOMENT)
            for o, why in self.observer_outcomes.items():
                if outcomes.get(o) != "note":
                    outcomes[o] = why
            if not new:
                stages.append({"stage": f"observer moment {cycle}", "notes": 0,
                               "result": "nothing new from the observers: the draft is final"})
                break
            for o, info in new.items():   # one record per observer; a later moment's input is added to it
                if o in notes:
                    notes[o]["note"] += f"\n\n[observer moment {cycle}] {info['note']}"
                    notes[o]["research"] += info.get("research", [])
                else:
                    notes[o] = info
                notes[o]["pending"] = info["note"]
                notes[o]["moments"] = notes[o].get("moments", []) + [cycle]
            olab = {o: f"O{i + 1}" for i, o in enumerate(notes)}
            shown = {o: notes[o] for o in new}
            if len(debaters) > 1:
                r2, position, stop = self._debate(user, position, shown, olabels={o: olab[o] for o in shown})
                rounds += r2
            else:
                r2 = []
            for o in shown:
                rv = notes[o]["reviews"]
                notes[o]["endorsed_by"] = sorted(n for n, r in rv.items() if r.startswith("endorse"))
                notes[o]["rejected_by"] = sorted(n for n, r in rv.items() if r.startswith("reject"))
                notes[o].pop("pending", None)
            useful = [olab[o] for o in shown if len(notes[o]["endorsed_by"]) > len(notes[o]["rejected_by"])]
            reopened = self._moved > 0 if r2 else False
            stages.append({"stage": f"observer moment {cycle}", "notes": len(shown), "useful": useful,
                           "reopened": reopened, "rounds": len(r2), "stop": stop if r2 else "no seats to review it"})
            for o in shown:
                notes[o]["reopened"] = notes[o].get("reopened", False) or reopened
            if not useful and not reopened:
                break
        else:
            stages.append({"stage": "observer moments stopped",
                           "result": f"stopped at the safety bound of {self.observer_cycles} observer moments while "
                                     "input was still reopening the debate; the draft may not have fully settled"})
        self.observer_outcomes = outcomes
        return notes, rounds, position, stop, stages

    def _promotion_votes(self, user: str, answers: dict, notes: dict, olabels: dict, answer: str, stages: list):
        """Observer input that was genuinely useful (endorsed by the seats, credited, and found in the final draft):
        the seats discuss how valuable it was and vote whether it warrants a full seat. A judgement, not a count."""
        try:
            from .retention import _landed
        except Exception:   # noqa: BLE001 - without the check nothing can be confirmed, so nothing goes to a vote
            _landed = lambda d, t: None   # noqa: E731
        voters = [(n, p) for n, p in self.minds if n in answers and n not in self.senior]
        for o, info in notes.items():
            useful = len(info["endorsed_by"]) > len(info["rejected_by"])
            landed = _landed(answer, info["note"])
            if not (info["used"] and useful and landed is True) or len(voters) < 2:   # too short to check: no vote
                continue
            moved = ("It moved at least one seat's position when the debate reopened." if info.get("reopened")
                     else "It did NOT move any seat's position; it was used in the final draft only.")
            case = (f"{user}\n\nOBSERVER {olabels[o]}'S INPUT:\n{info['note']}\n\n{moved}\n\nTHE SEATS' REVIEWS OF IT:\n"
                    + "\n".join(f"- {r}" for r in info["reviews"].values()) + f"\n\nTHE FINAL DRAFT:\n{answer}")
            views = {}
            for rnd in (1, 2):   # round 1: each seat's own view; round 2: they discuss, seeing each other's views
                said = {}
                for n, p in voters:
                    extra = "" if rnd == 1 else "\n\nTHE OTHER SEATS' VIEWS:\n" + "\n\n".join(
                        f"--- another seat ---\n{v}" for m, v in views.items() if m != n)
                    try:
                        said[n] = p.complete(PROMOTION_SYSTEM, case + extra, max_tokens=800).text.strip()
                    except ProviderError:
                        continue
                views = {**views, **said}
                if rnd == 1:
                    first = dict(said)
            votes = {}
            for n, v in views.items():
                m = re.search(r"VOTE\W*(seat|observer)", v, re.IGNORECASE)
                if m:
                    votes[n] = m.group(1).lower()
            yes = sum(1 for v in votes.values() if v == "seat")
            info["promotion"] = {"first_views": first, "discussion": views, "votes": votes, "for": yes,
                                 "against": len(votes) - yes,
                                 "result": "seat" if len(votes) >= 2 and yes > len(votes) - yes else "observer"}
            stages.append({"stage": f"seat vote on {olabels[o]}", "for": yes, "against": len(votes) - yes,
                           "result": info["promotion"]["result"]})

    def _record(self, turn: Turn, labels: dict, olabels: dict) -> None:
        """Question, contributions, reviews and seat evaluations go into the permanent ledger."""
        from . import seats
        led = self.ledger
        q = led.add("evidence", f"Hive question: {turn.question[:120]}", division="think_tank", actor="hive.council",
                    actor_type="system", body=turn.answer[:8000],
                    data={"question": turn.question, "minds": list(turn.minds), "observers": list(turn.observers), "used": turn.used,
                          "observer_outcomes": dict(getattr(self, "observer_outcomes", {})),
                          "rounds": len(turn.rounds), "stop": turn.stop, "seconds": turn.seconds, "stages": turn.stages})
        for name, first in turn.minds.items():
            led.contribution(name, q.id, used=labels[name] in turn.used, seat="seat", detail=first)
        for o, info in turn.observers.items():
            reviews = "\n".join(f"- {m}: {r}" for m, r in info["reviews"].items()) or "(not reviewed)"
            research = "".join(f"\n- {t['tool']}: {t['input'][:200]} -> {t['result'][:300]}" for t in info.get("research", []))
            led.contribution(o, q.id, used=info["used"], endorsed_by=info["endorsed_by"], seat="observer",
                             detail=f"NOTE:\n{info['note']}\n\nREVIEWS BY FULL MEMBERS:\n{reviews}"
                                    + (f"\n\nRESEARCH:{research}" if research else ""))
        current = led.seats()
        for o, info in turn.observers.items():   # the seats' vote on observer input (staged pipeline)
            pv = info.get("promotion")
            if not pv:
                continue
            d = led.add("decision", f"Seats voted {pv['for']}-{pv['against']} on {o}: {pv['result']}",
                        body="\n\n".join(f"{m} ({pv['votes'].get(m, 'no vote')}):\n{v}" for m, v in pv["discussion"].items())[:8000],
                        division="training", actor="hive.council", actor_type="system", refs=[q.id],
                        data={"seat_vote": o, "votes": pv["votes"], "result": pv["result"]})
            if pv["result"] == "seat" and current.get(o) == "observer":
                led.grant_seat(o, "seat", f"The seats voted {pv['for']}-{pv['against']} that its input on question "
                               f"#{q.id} earned a full seat (vote #{d.id})")
        seats.evaluate_all(led)
        if self.staged and self.council:   # the council (Claude + Manus) reviews the draft and every finding
            from . import council_cases
            turn.case = council_cases.open_case(led, q.id, turn, labels, olabels, self.council)
        from .team_memory import is_real_ledger, safe_update
        if is_real_ledger(led):   # the creator's team memory, after every real debate (hive/team_memory.py)
            safe_update(led)

    def _save(self, turn: Turn) -> None:
        if self.session_file:
            self.session_file.parent.mkdir(parents=True, exist_ok=True)
            self.session_file.write_text(json.dumps([t.__dict__ for t in self.history], indent=1))
        if self.memory:
            stamp = time.strftime("%Y%m%d-%H%M%S")
            body = (f"# Council exchange {stamp}\n\n## Creator\n{turn.question}\n\n## Hive (synthesised)\n{turn.answer}\n\n"
                    + "".join(f"## {n} (independent)\n{a}\n\n" for n, a in turn.minds.items())
                    + (f"## Failed\n{json.dumps(turn.failed)}\n" if turn.failed else ""))
            try:
                self.memory.remember(f"council/{stamp}.md", body, kind="conversation", source="hive.council",
                                     agent="council", tags=["council"])
            except Exception:
                pass  # memory is best effort here; the session file keeps the record


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="hive.council")
    ap.add_argument("question", nargs="*")
    ap.add_argument("--minds", type=int, default=4)
    ap.add_argument("--session", default="default", help="conversation name (kept between runs)")
    ap.add_argument("--show-minds", action="store_true")
    ap.add_argument("--no-memory", action="store_true")
    ap.add_argument("--debate", type=int, default=3, help="max debate rounds (0 = answer and merge only)")
    ap.add_argument("--no-seats", action="store_true", help="leave out recruited local models and the ledger")
    a = ap.parse_args(argv)
    memory = None
    if not a.no_memory:
        from memory import Memory, default_embedder, default_store
        root = REPO / ".memory"
        memory = Memory(root, default_embedder(), default_store(root))
    minds, observers, ledger = default_minds(a.minds), [], None
    if not a.no_seats:
        from memory.ledger import default_ledger

        from . import seats
        ledger = default_ledger()
        minds += seats.pick_live_members(ledger)         # promoted local models are full minds
        observers = seats.pick_observers(ledger)  # trainees take turns watching and may add notes
    council = Council(minds, default_synth(), memory, a.session, debate_rounds=a.debate, observers=observers, ledger=ledger)
    print("Minds: " + ", ".join(n for n, _ in council.minds)
          + (" | Observers: " + ", ".join(n for n, _ in observers) if observers else ""), file=sys.stderr)

    def show(turn: Turn):
        print(turn.answer)
        if a.show_minds:
            for n, ans in turn.minds.items():
                print(f"\n--- {n} ---\n{ans}")
        for o, info in turn.observers.items():
            print(f"\n[observer {o}] used={info['used']} endorsed by {info['endorsed_by'] or 'nobody'}"
                  f" rejected by {info['rejected_by'] or 'nobody'}\n{info['note'][:400]}", file=sys.stderr)
        note = f"({len(turn.minds)} minds, {len(turn.rounds)} debate rounds {turn.stop}, {turn.seconds}s"
        note += f"; not answering: {', '.join(turn.failed)})" if turn.failed else ")"
        print(note, file=sys.stderr)

    if a.question:
        show(council.ask(" ".join(a.question)))
        return 0
    while True:
        try:
            q = input("\nyou> ").strip()
        except EOFError:
            return 0
        if q.lower() in ("exit", "quit"):
            return 0
        if q:
            show(council.ask(q))


if __name__ == "__main__":
    sys.exit(main())
