"""Have a team member review entity cards. Answers are leads for the team, never facts.

Usage: python3 -I team/review_cards.py <round_dir> <member> <card.md> [<card.md> ...]
"""
import json, sys, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from members import ask, MEMBERS

PROMPT = """You are a reviewer on the Betterment build team. Below is the intelligence card of one entity, generated from saved source data (PDG 2026, NIST CODATA). Your answers are LEADS for the team to check against real sources; they will never be stored as facts, so be precise and say when you are unsure.

Answer in these sections, with short bullet points:
1. MISSING PROPERTIES: well-established properties of this entity that the card lacks (quantum numbers, interactions it takes part in, decay modes, magnetic moment, lifetime or width, etc.). For each, name the authoritative source where it is tabulated.
2. ERRORS: any value, status, relationship or statement on the card that looks wrong, and why.
3. MORE SOURCES: specific independent sources (named publications with year, databases, or experiments) that could confirm facts that currently have only one source (look at the Status column).
4. MISSING UNKNOWNS: open questions about this entity that science has not settled and the card does not list.
Keep it under 500 words.

CARD:
"""

if __name__ == "__main__":
    d = pathlib.Path(sys.argv[1]); member = sys.argv[2]
    out = d / member; out.mkdir(parents=True, exist_ok=True)
    tpm = MEMBERS[member]["tokens_per_minute"]
    for path in sys.argv[3:]:
        p = pathlib.Path(path); f = out / p.name
        if f.exists():
            continue
        r = ask(member, PROMPT + p.read_text(), max_tokens=MEMBERS[member].get("review_max_tokens", 2000))
        with open(out / "calls.jsonl", "a") as log:
            log.write(json.dumps({"card": p.name, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                  "usage": r["usage"], "error": r["error"], "cut_off": r["cut_off"]}) + "\n")
        if r["text"] is None:
            print(p.name, "FAILED", r["error"], flush=True); break
        f.write_text(f"<!-- {member} review of {p.name}{' (CUT OFF)' if r['cut_off'] else ''} -->\n" + r["text"].strip() + "\n")
        print(p.name, "reviewed", flush=True)
        if tpm:
            time.sleep(35)
