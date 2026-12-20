"""Assemble team/master-checklist.md (directive D5) from Claude's round 1 list, the items for directives written
after it (D6-D8), and the round 2 additions the lead accepted (team/round-05-master-checklist/accepted.md).

Each item carries its state, taken from specs/02-spec-coverage.md at the level of its section.

    python3 -I team/build_master.py
"""
import pathlib, re

ROOT = pathlib.Path(__file__).parent.parent
BASE = ROOT / "team/round-01-checklists/claude/checklist.md"
ACCEPTED = ROOT / "team/round-05-master-checklist/accepted.md"
OUT = ROOT / "team/master-checklist.md"

# State of each section, from specs/02-spec-coverage.md (2026-12-20).
STATE = {
    "D1": "Followed", "D2": "Followed", "D3": "Rule built; not yet met for most charges and spins",
    "D4": "Built for Layer 0", "D5": "In progress (this checklist)", "D6": "Done", "D7": "Decided; applies from Layer 3",
    "D8": "Decided; literature watch already proposes leads; full self-proposal at step 59",
    "Front": "Recorded", "Integrity": "Followed (spec kept unedited)",
    "I": "Partly (goal; layers 0 built)", "II": "Partly (physical layers only)",
    "III": "Built, except State and connected compositions", "IV": "Built (14-24, learning); item 25 partly",
    "V": "Not started (Layer 1)", "VI": "Partly", "VII": "Not started", "VIII": "Partly built",
    "IX": "Built; differs: memory in one file", "X": "Classification built; discovery not started",
    "XI": "Not started (step 59)", "XII": "Built (multi-provider team)", "XIII": "Built",
    "XIV": "Not started", "XV": "Not started", "XVI": "Not started", "XVII": "See items 17-25",
    "17": "Built", "18": "Partly", "19": "Missing", "20": "Built", "21": "Built", "22": "Forecast written",
    "23": "Partly", "24": "Not started", "25": "Tests only",
    "XVIII": "Partly (identify to verify done for Layer 0)", "XIX": "Note only", "XX": "Guiding principle",
    "XXI": "Steps 55-58 in progress", "XXII": "See coverage map, principles row", "XXIII": "Note only",
    "A1": "Note", "A2": "Built", "A3": "Not set up (needs human experts)", "A4": "Differs (evidence statuses, not review outcomes)",
    "A5": "Partly", "A6": "Not set up (human)", "A7": "AI reviews saved; human version not set up", "A8": "Partly",
    "A9": "Followed", "A10": "Note",
}

NEW_DIRECTIVES = [
    ("D-30", "D5", "Team from 2026-12-20 also includes GPT-OSS-20B, Nemotron-3.5-Super, GLM-5.3 and Gemma-4-31B (free APIs) and Phi-4-reasoning and Mistral-Small-3.1-24B (Kaggle free GPU); Kaggle jobs refuse to run if paid time is possible."),
    ("D-31", "D7", "Foundation layers (particles, composite particles, elements and isotopes) are filled completely."),
    ("D-32", "D7", "From molecules up, each kind of entity is built the first time something needs it, then kept and reused; never built twice."),
    ("D-33", "D7", "A type is built once; individuals are recorded only when one must be told apart."),
    ("D-34", "D8", "After the foundation, the system proposes on its own (entities, relationships, gaps, hypotheses, calculations, experiments) without waiting for a person."),
    ("D-35", "D8", "Proposals are worked on at once, but stay Hypothesis until evidence supports them; new or field-changing claims still get the review the 1.2 addendum requires."),
]


def parse(text):
    out = []
    for line in text.splitlines():
        m = re.match(r"^([A-Z]+-\d+[a-z]?) \| ([^|]+) \| (.+)$", line.strip())
        if m:
            out.append([m.group(1), m.group(2).strip(), m.group(3).strip(), "Claude (round 1)"])
    return out


def main():
    items = parse(BASE.read_text()) + [[i, s, r, "creator directive"] for i, s, r in NEW_DIRECTIVES]
    if ACCEPTED.exists():
        for line in ACCEPTED.read_text().splitlines():
            m = re.match(r"^([A-Z]+-\d+) \| ([^|]+) \| ([^|]+) \| (.+)$", line.strip())
            if m:  # id | section | requirement | found by
                items.append([m.group(1), m.group(2).strip(), m.group(3).strip(), m.group(4).strip()])
    lines = ["# Betterment master checklist", "",
             "Directive D5: every member proved they know the whole plan by writing an independent checklist",
             "(team/round-01-checklists/). In round 2 the members checked each other's lists and the lead's list",
             "against the specification (team/round-05-master-checklist/). Everything any member found missing",
             "was added, marked with who found it. The creator approves this list before Layer 1, and members",
             "re-read it before every section.", "",
             "State comes from specs/02-spec-coverage.md, judged at the level of each item's section.", "",
             f"{len(items)} items.", "", "| ID | Section | Requirement | Found by | State |", "|---|---|---|---|---|"]
    for i, s, r, by in items:
        key = s.split()[0].rstrip(".")
        lines.append(f"| {i} | {s} | {r.replace('|', '/')} | {by} | {STATE.get(key, STATE.get(s, '—'))} |")
    OUT.write_text("\n".join(lines) + "\n")
    print(len(items), "items written")


if __name__ == "__main__":
    main()
