"""Round 2 of the checklists (directive D5): members check each other's lists, and the lead's list against the spec.

    python3 -I team/master_round.py compare <other_member> [<checker>]   # what <other_member>'s list has that the base lacks
    python3 -I team/master_round.py spec [<checker>]                    # what the base misses from the spec itself
    python3 -I team/master_round.py kaggle [<kaggle member>]            # both of the above as one free GPU job

The base is Claude's round 1 list. Answers are saved under team/round-05-master-checklist/; the lead merges them
into team/master-checklist.md, recording every addition with the member that found it.
"""
import json, pathlib, re, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from members import ask

ROOT = pathlib.Path(__file__).parent.parent
OUT = ROOT / "team" / "round-05-master-checklist"
BASE = (ROOT / "team/round-01-checklists/claude/checklist.md").read_text()

COMPARE = """You are a member of the Betterment build team, doing round 2 of the requirement checklists.
BASE is one member's numbered checklist of every requirement in the Betterment plan. OTHER is part of another
member's independent checklist of the same plan. Find every requirement in OTHER that NO item in BASE covers,
even partly. Ignore differences of wording; report only real omissions. Also report any OTHER item that
CONTRADICTS a BASE item.

Reply with lines only, in exactly these forms (no other text):
MISSING | <OTHER id> | <section> | <the requirement, in your words, complete and exact>
CONTRADICTS | <OTHER id> | <BASE id> | <what differs>
If nothing is missing, reply: NONE

=== BASE ===
{base}

=== OTHER ({label}) ===
{other}
"""

SPEC = """You are a member of the Betterment build team, doing round 2 of the requirement checklists.
Check the BASE checklist against the full SPECIFICATION and the CREATOR DIRECTIVES (D1 to D8). List every
requirement, rule, principle, mechanism or obligation that NO BASE item covers, even partly, and any BASE item
that misstates the source. Be exhaustive; cite the section or item number.

Reply with lines only, in exactly these forms (no other text):
MISSING | <section or item> | <the requirement, complete and exact>
WRONG | <BASE id> | <what the source actually says>

=== BASE ===
{base}

=== CREATOR DIRECTIVES ===
{directives}

=== SPECIFICATION ===
{spec}
"""


SPEC_PART = """You are a member of the Betterment build team, doing round 2 of the requirement checklists.
Check the BASE checklist against the SOURCE TEXT below (one part of the plan). List every requirement, rule,
principle, mechanism or obligation in the SOURCE TEXT that NO BASE item covers, even partly, and any BASE item
that misstates it. Cite the section or item number. Report only real omissions, not wording differences.

Reply with lines only, in exactly these forms (no other text):
MISSING | <section or item> | <the requirement, complete and exact>
WRONG | <BASE id> | <what the source actually says>
If nothing is missing, reply: NONE

=== BASE ===
{base}

=== SOURCE TEXT ({label}) ===
{text}
"""


def items(member):
    """A member's round 1 list, whole parts only (cut-off parts were re-asked in halves)."""
    d = ROOT / "team/round-01-checklists" / member
    lines = []
    for f in sorted(d.glob("part-*.md")):
        if ".cut-off" in f.name:
            continue
        lines += [l for l in f.read_text().splitlines() if "|" in l and not l.startswith("<!--")]
    return lines


def run(name, prompt, checker, max_tokens=8000):
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / f"{name}.md"
    if f.exists():
        print(name, "already done"); return
    r = ask(checker, prompt, max_tokens=max_tokens, retries=3)
    with open(OUT / "calls.jsonl", "a") as log:
        log.write(json.dumps({"name": name, "checker": checker, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                              "usage": r["usage"], "error": r["error"], "cut_off": r["cut_off"]}) + "\n")
    if r["text"]:
        f.write_text(f"<!-- {checker}: {name}{' (CUT OFF)' if r['cut_off'] else ''} -->\n" + r["text"].strip() + "\n")
    print(name, "done" if r["text"] else f"FAILED {r['error']}", flush=True)


def prompts():
    """Every round 2 prompt, by output name: comparisons with the other lists, then the spec part by part."""
    from checklist_round import parts
    out = {}
    for other in ("qwen3.8-27b", "gpt-oss-120b"):
        lines, step = items(other), 150
        for i in range(0, len(lines), step):
            out[f"compare-{other}-{i // step + 1:02d}.md"] = COMPARE.format(
                base=BASE, other="\n".join(lines[i:i + step]),
                label=f"{other}, items {i + 1}-{min(i + step, len(lines))}")
    for i, (label, text) in enumerate(parts(ROOT)):
        out[f"spec-check-{i:02d}.md"] = SPEC_PART.format(base=BASE, label=label, text=text)
    return out


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "kaggle":
        from kaggle import KAGGLE_MEMBERS, review
        member = sys.argv[2] if len(sys.argv) > 2 else "mistral-small-3.1-24b"
        KAGGLE_MEMBERS[member].update(max_new_tokens=2000, hours=4.0)
        print(review(OUT, member, prompts(), "", wait_for_it=False))
        sys.exit()
    if mode == "compare":
        other = sys.argv[2]
        checker = sys.argv[3] if len(sys.argv) > 3 else "nemotron-3.5-super"
        lines = items(other)
        step = 150
        for i in range(0, len(lines), step):
            chunk = "\n".join(lines[i:i + step])
            run(f"compare-{other}-{i // step + 1:02d}-by-{checker}",
                COMPARE.format(base=BASE, other=chunk, label=f"{other}, items {i + 1}-{min(i + step, len(lines))}"),
                checker)
    elif mode == "spec":
        # One part of the source at a time: the whole specification at once left no room for the answer.
        from checklist_round import parts
        checker = sys.argv[2] if len(sys.argv) > 2 else "nemotron-3.5-super"
        for i, (label, text) in enumerate(parts(ROOT)):
            run(f"spec-check-{i:02d}-by-{checker}",
                SPEC_PART.format(base=BASE, label=label, text=text), checker, 8000)
