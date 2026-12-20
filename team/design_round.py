"""Ask a member for an independent design proposal. It never sees other proposals.

Usage: python3 -I team/design_round.py <round_dir> <member>
Reads <round_dir>/brief.md + requirements-in-scope.md, writes <round_dir>/<member>-proposal.md.
"""
import json, sys, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from members import ask

d = pathlib.Path(sys.argv[1]); member = sys.argv[2]
prompt = (d / "brief.md").read_text() + "\n\nREQUIREMENTS IN SCOPE:\n" + (d / "requirements-in-scope.md").read_text()
r = ask(member, prompt, max_tokens=4000)
with open(d / "calls.jsonl", "a") as log:
    log.write(json.dumps({"member": member, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                          "model": r["model"], "usage": r["usage"], "error": r["error"], "cut_off": r["cut_off"]}) + "\n")
if r["text"] is None:
    sys.exit(f"{member}: FAILED {r['error']}")
note = " (CUT OFF at the length limit)" if r["cut_off"] else ""
(d / f"{member}-proposal.md").write_text(f"<!-- {member} ({r['model']}): independent proposal{note} -->\n" + r["text"].strip() + "\n")
print(member, "done", r["usage"], note)
