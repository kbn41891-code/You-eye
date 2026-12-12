"""Security task force: one free local model plays three roles in turn.

  1. Lead Architect  - plans the security review of the code.
  2. Static Analyst  - follows the plan and lists concrete flaws with line numbers.
  3. Auditor         - re-checks every finding against the code and keeps only what holds up.

One model, three prompts, run one after another, so it fits in free Colab (T4 GPU) or a plain CPU.
The model is a GGUF file run by llama-cpp-python. Output is a short Markdown "security notes" block.

Command line (CPU or GPU):
  python -m security.task_force --model path/to/model.gguf path/to/code.py [more files...]
In Colab, see notebooks/security_task_force.ipynb.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import pathlib
import sys
import time

ARCHITECT = """You are the Lead Architect of a code security review team.
Read the code and write a SHORT review plan (at most 10 bullet points):
- what the code does and where untrusted input enters (files, network, user text, environment);
- which risk areas to check, by name (e.g. command injection, path traversal, secrets in code,
  unsafe deserialization, SSRF, missing input validation, race conditions, error handling);
- which functions or line ranges deserve the closest look.
Do not list findings yet. Be specific to THIS code; skip risk areas that cannot apply."""

ANALYST = """You are the Static Analyst of a code security review team.
Follow the Architect's plan and inspect the code. Report each real weakness as:

### F<n>: <short title>
- Lines: <line numbers from the code listing>
- Severity: High | Medium | Low
- Problem: <what is wrong, quoting the exact code>
- Exploit: <how an attacker or bad input triggers it>
- Fix: <one-line concrete change, no code block>

Rules:
- Report each weakness ONCE. Never repeat a finding with a different severity.
- Also check for secrets (keys, passwords, tokens) written directly in the code.
- Only report problems you can point to in the code. If you find nothing serious, say so.
- At most 8 findings, most severe first. No summary at the end."""

AUDITOR = """You are the Auditor of a code security review team. You are skeptical.
For EACH finding from the Static Analyst, re-read the cited lines in the code listing and decide:
- CONFIRMED: the quoted code exists at those lines and the exploit really works as described;
- FALSE POSITIVE: the code is not there, is already safe, or the exploit cannot happen (say why);
- UNVERIFIED: it depends on code or context that is not shown;
- DUPLICATE: same problem as an earlier finding (drop it from the table).
Check the severity too: code execution, injection and leaked live secrets are High.
Then write the final notes in exactly this format:

## Security notes
| ID | Verdict | Severity | Lines | Issue | Fix |
|----|---------|----------|-------|-------|-----|
(one row per finding)

**Summary:** <one or two sentences: overall risk and the first thing to fix>

Do not add new findings of your own unless they are obvious and you mark them UNVERIFIED."""


# Cheap pattern checks. Small models miss some obvious things (e.g. a key in the code); these hits
# are passed to the Analyst as hints to confirm or reject, never reported on their own.
PATTERNS = [
    (r"""(?i)(api[_-]?key|secret|token|passw(or)?d|private[_-]?key)\w*\s*[:=]\s*['"][^'"]{8,}['"]""",
     "possible hardcoded secret"),
    (r"(?i)-----BEGIN [A-Z ]*PRIVATE KEY-----", "private key in code"),
    (r"shell\s*=\s*True", "subprocess with shell=True"),
    (r"\bos\.(system|popen)\(", "shell command via os.system/os.popen"),
    (r"\b(pickle|marshal|dill)\.loads?\(", "unsafe deserialization"),
    (r"\byaml\.load\((?![^)]*SafeLoader)", "yaml.load without SafeLoader"),
    (r"(?<![\w.])(eval|exec)\(", "eval/exec"),
    (r"""(?i)execute\(\s*f?['"].*(\{|%s|\+)""", "SQL built from strings"),
    (r"verify\s*=\s*False", "TLS verification disabled"),
    (r"(?i)\b(md5|sha1)\(", "weak hash"),
]


def quick_scan(listing: str) -> str:
    """Return pattern hits as '<file>:<line>: <label>' lines for a numbered listing."""
    import re
    hits, current = [], "?"
    for raw in listing.splitlines():
        if raw.startswith("=== FILE: "):
            current = raw[10:].split(" (")[0]
            continue
        num, sep, code = raw.partition(" | ")
        if not sep or not num.strip().isdigit():
            continue
        for pat, label in PATTERNS:
            if re.search(pat, code):
                hits.append(f"{current}:{num.strip()}: {label}")
    return "\n".join(hits[:40])


def dedupe_table(notes: str) -> tuple[str, int]:
    """Drop table rows that repeat an earlier row's lines + issue (small models repeat findings)."""
    seen, out, dropped = set(), [], 0
    for line in notes.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.lstrip().startswith("|") and len(cells) >= 5 and cells[0][:1] in "FfUu" \
                and not set(cells[0]) <= set("-: "):
            key = (cells[3].replace(" ", ""), cells[4].lower())
            if key in seen or "DUPLICATE" in cells[1].upper():
                dropped += 1
                continue
            seen.add(key)
        out.append(line)
    return "\n".join(out), dropped


def number_lines(name: str, text: str) -> str:
    lines = text.splitlines()
    width = len(str(len(lines)))
    body = "\n".join(f"{i:>{width}} | {line}" for i, line in enumerate(lines, 1))
    return f"=== FILE: {name} ({len(lines)} lines) ===\n{body}"


class TaskForce:
    def __init__(self, model_path: str, n_ctx: int = 8192, n_gpu_layers: int = -1,
                 max_tokens: int = 1200, verbose: bool = False):
        from llama_cpp import Llama  # imported here so the prompts can be used without it
        self.llm = Llama(model_path=model_path, n_ctx=n_ctx, n_gpu_layers=n_gpu_layers,
                         verbose=verbose)
        self.n_ctx = n_ctx
        self.max_tokens = max_tokens
        self.log: list[tuple[str, str, float]] = []  # (role, text, seconds)

    def tokens(self, text: str) -> int:
        return len(self.llm.tokenize(text.encode("utf-8", "ignore")))

    def ask(self, role: str, system: str, user: str, echo: bool = True) -> str:
        budget = self.n_ctx - self.max_tokens - 64
        used = self.tokens(system) + self.tokens(user)
        if used > budget:
            raise ValueError(f"{role}: input is {used} tokens, over the {budget} that fit. "
                             "Review fewer or smaller files, or raise n_ctx.")
        if echo:
            print(f"\n--- {role} is working ({used} tokens in) ---", flush=True)
        start = time.time()
        out = self.llm.create_chat_completion(
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            max_tokens=self.max_tokens, temperature=0.2, top_p=0.9, repeat_penalty=1.05)
        text = out["choices"][0]["message"]["content"].strip()
        secs = time.time() - start
        self.log.append((role, text, secs))
        if echo:
            print(text, flush=True)
            print(f"--- {role} done in {secs:.0f}s ---", flush=True)
        return text

    def run(self, code_listing: str, goal: str = "Find security flaws.", echo: bool = True) -> dict:
        plan = self.ask("Lead Architect", ARCHITECT,
                        f"Goal: {goal}\n\nCode to review:\n{code_listing}", echo)
        hints = quick_scan(code_listing) or "(none)"
        if echo:
            print(f"\n--- Pattern check hits ---\n{hints}", flush=True)
        findings = self.ask("Static Analyst", ANALYST,
                            f"Architect's plan:\n{plan}\n\nPattern check hits (automatic, may be false "
                            f"positives; confirm or reject each):\n{hints}\n\nCode to review:\n{code_listing}",
                            echo)
        notes = self.ask("Auditor", AUDITOR,
                         f"Static Analyst's findings:\n{findings}\n\nCode listing:\n{code_listing}", echo)
        notes, dropped = dedupe_table(notes)
        if dropped:
            notes += f"\n\n_{dropped} repeated finding(s) removed automatically._"
            if echo:
                print(f"\n--- removed {dropped} repeated row(s) from the final table ---", flush=True)
        return {"plan": plan, "findings": findings, "notes": notes}


def report(result: dict, sources: list[str], model_name: str) -> str:
    stamp = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    return (f"# Security task force report\n\n- When: {stamp}\n- Model: {model_name}\n"
            f"- Code: {', '.join(sources)}\n- Status: AI review, not a proof of safety. "
            f"Re-check CONFIRMED items by hand before relying on them.\n\n"
            f"{result['notes']}\n\n<details><summary>1. Architect's plan</summary>\n\n"
            f"{result['plan']}\n\n</details>\n\n<details><summary>2. Analyst's raw findings</summary>\n\n"
            f"{result['findings']}\n\n</details>\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--model", required=True, help="path to a .gguf model file")
    ap.add_argument("--goal", default="Find security flaws.")
    ap.add_argument("--ctx", type=int, default=8192)
    ap.add_argument("--gpu-layers", type=int, default=-1, help="-1 = all on GPU (ignored on CPU builds)")
    ap.add_argument("--out", help="write the Markdown report here")
    a = ap.parse_args(argv)
    listing = "\n\n".join(number_lines(f, pathlib.Path(f).read_text(errors="replace")) for f in a.files)
    tf = TaskForce(a.model, n_ctx=a.ctx, n_gpu_layers=a.gpu_layers)
    res = tf.run(listing, a.goal)
    text = report(res, a.files, pathlib.Path(a.model).name)
    if a.out:
        pathlib.Path(a.out).write_text(text)
        print(f"\nReport written to {a.out}")
    print("\nTimings: " + ", ".join(f"{r} {s:.0f}s" for r, _, s in tf.log))
    return 0


if __name__ == "__main__":
    sys.exit(main())
