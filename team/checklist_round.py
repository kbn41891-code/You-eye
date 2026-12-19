"""Round 1: each member independently turns the plan into a numbered checklist.

Usage: python3 -I team/checklist_round.py <repo_root> <member>
Writes team/round-01-checklists/<member>/part-NN.md and calls.jsonl.
"""
import json, re, sys, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from members import ask, MEMBERS

INSTRUCTIONS = """You are one member of a three-member AI team that will build "Betterment" from this plan.
Before anything is built, every member must prove they know every part of the plan.
Your task: turn the text below into a complete, numbered checklist of requirements.

Rules:
- One requirement per line, in this exact form:  {prefix}-<number> | <section> | <requirement>
- Cover EVERY requirement, rule, principle, layer, mechanism, example obligation and constraint in the text. Missing one is the worst error.
- Split compound sentences into separate requirements when they demand separate things.
- Keep the meaning exact. Do not weaken, strengthen, add or invent anything.
- Statements that are only estimates, explanations or history (not something to build or obey) go on lines starting  NOTE | <section> | <text>  instead.
- No other text before or after the list.

TEXT ({label}):
"""


def parts(root):
    spec = (root / "specs/01-betterment-master-reference.md").read_text()
    directives = (root / "specs/00-creator-directives.md").read_text()
    # split the spec at top-level headings, then pack into parts of <= ~1500 words
    blocks = re.split(r"(?m)^(?=# )", spec)
    out, cur = [], ""
    for b in blocks:
        if cur and len((cur + b).split()) > 1500:
            out.append(cur); cur = ""
        cur += b
    if cur:
        out.append(cur)
    return [("creator directives", directives)] + [(f"master reference part {i+1}", t) for i, t in enumerate(out)]


def halves(text):
    """Split a part in two at the heading nearest its middle."""
    lines = text.split("\n")
    heads = [i for i, l in enumerate(lines) if l.startswith("#") and 0 < i < len(lines) - 1]
    mid = min(heads, key=lambda i: abs(i - len(lines) / 2)) if heads else len(lines) // 2
    return "\n".join(lines[:mid]), "\n".join(lines[mid:])


def run_one(member, outdir, name, prefix, label, text, tpm):
    """Ask once. A cut-off answer is kept as <name>.cut-off.md and the part is re-asked in halves."""
    f = outdir / f"{name}.md"
    if f.exists():
        return True
    r = ask(member, INSTRUCTIONS.format(prefix=prefix, label=label) + text, max_tokens=4500)
    with open(outdir / "calls.jsonl", "a") as log:
        log.write(json.dumps({"part": name, "label": label, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                              "model": r["model"], "usage": r["usage"], "error": r["error"],
                              "cut_off": r["cut_off"]}) + "\n")
    if tpm:
        time.sleep(65)  # stay under the per-minute token allowance
    if r["text"] is None:
        print(f"{member} {name}: FAILED {r['error']}", flush=True)
        return False
    if r["cut_off"]:
        (outdir / f"{name}.cut-off.md").write_text(f"<!-- {member} ({r['model']}), {label}: CUT OFF at the length limit, kept for the record -->\n" + r["text"].strip() + "\n")
        print(f"{member} {name}: cut off, re-asking in halves", flush=True)
        a, b = halves(text)
        return (run_one(member, outdir, name + "a", prefix + "a", label + " (first half)", a, tpm) and
                run_one(member, outdir, name + "b", prefix + "b", label + " (second half)", b, tpm))
    f.write_text(f"<!-- {member} ({r['model']}), {label} -->\n" + r["text"].strip() + "\n")
    print(f"{member} {name} ({label}): {sum(1 for l in r['text'].splitlines() if '|' in l)} lines", flush=True)
    return True


def main(root, member):
    root = pathlib.Path(root)
    outdir = root / "team/round-01-checklists" / member
    outdir.mkdir(parents=True, exist_ok=True)
    tpm = MEMBERS[member]["tokens_per_minute"]
    for n, (label, text) in enumerate(parts(root)):
        name = f"part-{n:02d}"
        if (outdir / f"{name}.md").exists() or (outdir / f"{name}a.md").exists() and (outdir / f"{name}b.md").exists():
            continue
        prefix = "D" if n == 0 else f"P{n}"
        if (outdir / f"{name}.cut-off.md").exists():  # already known too long: go straight to halves
            a, b = halves(text)
            ok = (run_one(member, outdir, name + "a", prefix + "a", label + " (first half)", a, tpm) and
                  run_one(member, outdir, name + "b", prefix + "b", label + " (second half)", b, tpm))
        else:
            ok = run_one(member, outdir, name, prefix, label, text, tpm)
        if not ok:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
