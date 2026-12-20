"""Have team members check the spec coverage map against the full master reference.

Usage: python3 -I team/coverage_check.py <member> [<member> ...]
"""
import json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from members import ask

ROOT = pathlib.Path(__file__).parent.parent
OUT = ROOT / "team" / "round-04-spec-coverage"
PROMPT = """You are a reviewer on the Betterment build team. The creator asked: "Are you building this exactly as stated in the specification?"
The lead builder wrote a COVERAGE MAP saying what is built, missing, or different. Check it against the FULL SPECIFICATION and the CREATOR DIRECTIVES below. Be strict and specific; cite spec section or item numbers.

Answer in these sections, with short bullet points:
1. WRONG: rows of the map that misstate what the spec requires.
2. MISSED REQUIREMENTS: requirements in the spec that the map does not mention at all (especially anything that should already be done at this stage, steps 55-58).
3. DEVIATIONS NOT ADMITTED: places where the described build seems to contradict the spec but the map does not mark it.
4. ORDER: does building Layer 0 (fundamental particles) first follow the spec and the creator's directives? Anything that must be done before Layer 1?
Keep it under 700 words.

=== COVERAGE MAP ===
{coverage}

=== CREATOR DIRECTIVES ===
{directives}

=== FULL SPECIFICATION ===
{spec}
"""
text = PROMPT.format(coverage=(ROOT / "specs/02-spec-coverage.md").read_text(),
                     directives=(ROOT / "specs/00-creator-directives.md").read_text(),
                     spec=(ROOT / "specs/01-betterment-master-reference.md").read_text())
OUT.mkdir(parents=True, exist_ok=True)
for member in sys.argv[1:]:
    f = OUT / f"{member}.md"
    if f.exists():
        continue
    r = ask(member, text, max_tokens=8000)
    with open(OUT / "calls.jsonl", "a") as log:
        log.write(json.dumps({"member": member, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                              "usage": r["usage"], "error": r["error"], "cut_off": r["cut_off"]}) + "\n")
    if r["text"]:
        f.write_text(f"<!-- {member} check of specs/02-spec-coverage.md{' (CUT OFF)' if r['cut_off'] else ''} -->\n" + r["text"].strip() + "\n")
    print(member, "done" if r["text"] else f"FAILED {r['error']}", flush=True)
