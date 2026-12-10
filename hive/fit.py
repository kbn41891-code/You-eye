"""Give a model ALL the information within its limits (creator, 2026-12-10: never cut the minds' answers short).

A model can read only what fits its context window (the trained maximum, and for local models whatever this machine's
free memory allows). `prepare()`:
1. If the question and every answer fit, in full, with room for the reply: the model gets everything in one pass.
2. Otherwise it reads each answer IN FULL, in parts when one answer alone is too long, writing its findings from each
   (what is right, wrong, missing or risky), then judges from all its findings. Nothing is cut or skipped unread.

Token counts are estimated conservatively (3 characters per token) so a prompt never overflows.
"""
from __future__ import annotations

CHARS_PER_TOKEN = 3.0
DEFAULT_CONTEXT = 32000      # cloud minds: all have at least this (most far more)
FINDINGS_TOKENS = 500        # reply budget for each reading pass
MARGIN = 256

READ_SYSTEM = """You are reading one senior mind's answer (or one part of it) to the question below, in full, as an
observer of the You-eye hive. List briefly what in it is correct, what is wrong (say why), what is missing or risky,
and any check that should be run. Be specific; quote short phrases when it helps. Under 200 words."""


def tokens(text: str) -> int:
    return int(len(text) / CHARS_PER_TOKEN) + 1


def context_of(prov) -> int:
    f = getattr(prov, "context_tokens", None)
    return int(f() if callable(f) else f or DEFAULT_CONTEXT)


def block(answers: dict[str, str]) -> str:
    return "\n\n".join(f"--- {label} ---\n{text}" for label, text in answers.items())


def split(text: str, max_chars: int) -> list[str]:
    """Split on paragraph, then line, then hard boundaries; every character kept, in order."""
    if len(text) <= max_chars:
        return [text]
    parts, cur = [], ""
    for para in text.split("\n"):
        piece = para + "\n"
        while len(piece) > max_chars:
            if cur:
                parts.append(cur)
                cur = ""
            parts.append(piece[:max_chars])
            piece = piece[max_chars:]
        if len(cur) + len(piece) > max_chars:
            parts.append(cur)
            cur = ""
        cur += piece
    if cur:
        parts.append(cur)
    return parts


def fits(system: str, head: str, body: str, reply_tokens: int, context: int) -> bool:
    return tokens(system) + tokens(head) + tokens(body) + reply_tokens + MARGIN <= context


def prepare(prov, system: str, head: str, answers: dict[str, str], reply_tokens: int) -> dict:
    """The answers block the model should see, plus how it was made ("full" or "read in parts")."""
    ctx = context_of(prov)
    full = block(answers)
    if fits(system, head, full, reply_tokens, ctx):
        return {"block": full, "mode": "full", "passes": 0}
    room = ctx - tokens(READ_SYSTEM) - tokens(head) - FINDINGS_TOKENS - MARGIN - 50
    per_chars = max(1000, int(room * CHARS_PER_TOKEN))
    findings, passes = [], 0
    for label, text in answers.items():
        parts = split(text, per_chars)
        for i, part in enumerate(parts):
            tag = label + (f" (part {i + 1} of {len(parts)})" if len(parts) > 1 else "")
            r = prov.complete(READ_SYSTEM, f"{head}\n\n--- {tag} ---\n{part}", max_tokens=FINDINGS_TOKENS)
            passes += 1
            findings.append(f"--- {tag}: your findings after reading it in full ---\n{r.text.strip()}")
    out = ("The answers were too long to show together, so you read each one in full, separately. "
           "Your findings from each:\n\n" + "\n\n".join(findings))
    return {"block": out, "mode": "read in parts", "passes": passes}


def pack(head: str, answers: dict[str, str], budget_tokens: int) -> str:
    """For fixed-length uses (training examples): everything if it fits, else every answer gets an equal share of the
    room, each cut marked with how much was not shown. Used only where no model can read in passes."""
    full = block(answers)
    if tokens(head) + tokens(full) <= budget_tokens:
        return full
    room = max(0, int((budget_tokens - tokens(head)) * CHARS_PER_TOKEN) - 80 * len(answers))
    # Short answers go in whole; the room left is shared equally among the longer ones.
    share, pending = {}, dict(answers)
    while pending:
        each = room // len(pending)
        short = {k: v for k, v in pending.items() if len(v) <= each}
        if not short:
            share.update({k: each for k in pending})
            break
        for k, v in short.items():
            share[k] = len(v)
            room -= len(v)
            del pending[k]
    out = {}
    for label, text in answers.items():
        n = share[label]
        out[label] = text if len(text) <= n else (
            text[:n] + f"\n[... {len(text) - n} more characters of this answer not shown ...]")
    return block(out)
