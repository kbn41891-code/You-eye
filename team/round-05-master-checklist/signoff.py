"""Directive D5: each member signs off the round 2 merge (the additions and the reasons for leaving the rest out),
or objects with reasons. Answers go to signoff-<member>.md beside this file.

    python3 -I team/round-05-master-checklist/signoff.py <member> [<member> ...]
"""
import json, pathlib, sys, time
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from members import ask

PROMPT = """You are a member of the Betterment build team. Directive D5: a section is done only when every member
signs off. This is the round 2 merge of the requirement checklists. Mistral-Small compared the lead's list with
the other members' lists and with the specification; the lead accepted four additions and rejected the rest,
with reasons. Check both: is any addition wrong or misstated, and does any rejection drop a real requirement
(one the base list does not cover even in other words)? The base list has 225 items covering D1-D8, the front
matter, spec I-XXIII and the 1.2 addendum.

Reply with exactly one of:
SIGN OFF
OBJECT | <item or line> | <what is wrong, citing the spec>
(one OBJECT line per objection; no other text)

=== ACCEPTED ===
{accepted}

=== REJECTED, WITH REASONS ===
{rejected}
"""

for member in sys.argv[1:]:
    out = HERE / f"signoff-{member}.md"
    if out.exists():
        print(member, "already answered"); continue
    r = ask(member, PROMPT.format(accepted=(HERE / "accepted.md").read_text(),
                                  rejected=(HERE / "rejected.md").read_text()), max_tokens=3000, retries=3)
    with open(HERE / "calls.jsonl", "a") as log:
        log.write(json.dumps({"name": "signoff", "checker": member, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                              "usage": r["usage"], "error": r["error"], "cut_off": r["cut_off"]}) + "\n")
    if r["text"]:
        out.write_text(f"<!-- {member}: round 2 sign-off -->\n" + r["text"].strip() + "\n")
    print(member, (r["text"] or f"FAILED {r['error']}").strip()[:600], flush=True)
