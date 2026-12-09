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

Only free models are used (those that passed `python -m hive.pool check`).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from pathlib import Path

from .providers import Provider, ProviderError, make_provider

REPO = Path(__file__).resolve().parent.parent
SESSIONS = REPO / ".memory" / "council"
SLOW_S = None  # if set (seconds), models slower than this in their last live check are not asked

MIND_SYSTEM = """You are one mind in the You-eye hive, a platform that builds games and AI tools with many
cooperating AI models. Answer the creator's message directly and concretely. Use the project memory
below when it is relevant, and say so when it is not enough. Say plainly when you are unsure.
Never claim something was tested, run or verified unless the memory shows it was.
Keep it under 250 words unless the question needs more. Plain text and simple markdown, no LaTeX."""

SYNTH_SYSTEM = """You are the voice of the You-eye hive. Several independent minds answered the creator's message.
Write ONE answer, in the first person plural ("we"), as a single coherent mind:
- Keep what the minds agree on, stated plainly.
- Where they disagree on something that matters, say what is uncertain and give the options in one or two
  short sentences. Do not invent agreement.
- Drop errors that the other minds or the project memory contradict.
- Do not mention "minds", "models" or "answers" unless the disagreement itself is the point.
- Never claim something was tested or verified unless the memory shows it was.
- The creator reads on a phone: be concise and lead with the answer. Plain text and simple markdown only:
  no LaTeX, no tables wider than three columns."""


@dataclass
class Turn:
    question: str
    answer: str
    minds: dict = field(default_factory=dict)  # mind name -> its own answer
    failed: dict = field(default_factory=dict)
    seconds: float = 0.0


def default_minds(n: int = 4) -> list[tuple[str, Provider]]:
    """Up to n verified free models, one per provider first (independence), then more."""
    from .gemini_provider import DEFAULT_CHAIN
    from .pool import load  # noqa: I001
    # Strongest first. Slow models are kept unless SLOW_S is set (creator, 2026-12-09: do not trade
    # answer quality for speed before we know which works better).
    passed = [r for r in load() if r["status"] == "passed" and r["capability"] == "text"
              and (SLOW_S is None or (r.get("latency_s") or 0) < SLOW_S)]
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
                if rounds == 0:
                    picks.append(("local-qwen", "llamacpp"))
            else:
                ranked = [p for p in prefs.get(prov, []) if p in ids] + [i for i in ids if i not in prefs.get(prov, [])]
                if rounds < len(ranked):
                    picks.append((ranked[rounds], ranked[rounds]))
            if len(picks) >= n:
                break
        rounds += 1
    if not picks:
        raise SystemExit("no verified free model: run `python -m hive.pool check` first")
    return [(name, make_provider(spec)) for name, spec in picks[:n]]


def default_synth() -> Provider:
    from .gemini_provider import DEFAULT_CHAIN, GeminiProvider
    return GeminiProvider(DEFAULT_CHAIN)


class Council:
    def __init__(self, minds: list[tuple[str, Provider]], synth: Provider, memory=None,
                 session: str | None = None, history_turns: int = 6, timeout: float = 900,
                 quorum: int | None = None, grace: float = 20):
        self.minds, self.synth, self.memory = minds, synth, memory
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
        return "\n\n".join(f"[{h.name} v{h.version}] {h.text[:700]}" for h in hits)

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
        if len(answers) == 1:
            answer = next(iter(answers.values()))
        else:
            numbered = "\n\n".join(f"--- Mind {i + 1} ---\n{a}" for i, a in enumerate(answers.values()))
            synth_user = (f"PROJECT MEMORY:\n{context}\n\nCONVERSATION SO FAR:\n{convo}\n\n"
                          f"CREATOR'S MESSAGE:\n{question}\n\nINDEPENDENT ANSWERS:\n{numbered}")
            try:
                answer = self.synth.complete(SYNTH_SYSTEM, synth_user, max_tokens=4000).text.strip()
            except ProviderError as e:  # synthesis down: say so, give the best single answer
                failed["synthesis"] = str(e)[:160]
                answer = max(answers.values(), key=len) + "\n\n(Merging failed; this is one mind's answer.)"
        turn = Turn(question, answer, answers, failed, round(time.time() - t0, 1))
        self.history.append(turn)
        self._save(turn)
        return turn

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
    a = ap.parse_args(argv)
    memory = None
    if not a.no_memory:
        from memory import Memory, default_embedder, default_store
        root = REPO / ".memory"
        memory = Memory(root, default_embedder(), default_store(root))
    council = Council(default_minds(a.minds), default_synth(), memory, a.session)
    print("Minds: " + ", ".join(n for n, _ in council.minds), file=sys.stderr)

    def show(turn: Turn):
        print(turn.answer)
        if a.show_minds:
            for n, ans in turn.minds.items():
                print(f"\n--- {n} ---\n{ans}")
        note = f"({len(turn.minds)} minds, {turn.seconds}s"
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
