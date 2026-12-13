# The Hive — the creator's design (canonical spec)

Written 2026-12-13 from the creator's own words over that morning, after an audit showed much of it was not
built or not working. This is the contract every Claude session, Manus and the hive itself build against. Where
the code disagrees with this file, the code is wrong. Tracking: `docs/BACKLOG.md`, section "THE HIVE DESIGN"
(items D1–D12).

## The one idea

One ever-growing mind made of many AIs — a hive, like the bee — whose only goal is to be **right**. The creator owns
it and commands it from the phone; it never depends on any single mind; it keeps expanding and improving itself on
its own; only major changes go to the creator, as one-touch approvals.

## 1. Accuracy over everything (D1)

"I don't care if it took a year to get back to me if it was 100% accurate." Speed and cost never override being
right. No answer is shortened, rushed or capped to save time.

## 2. Tiers — earned, never assigned (D2)

| Tier | Who | Role |
|---|---|---|
| Council | Claude runs it (the creator, 13 Dec afternoon: "I'll let you run the show"); the second seat goes to the winner of the blind council-seat exam, once the creator approves it (decision 54) | Final review of what the seats produced, with every finding; anything Claude cannot settle -> the creator decides |
| Auditor | Manus — not a council member | Twice a day audits ALL of Claude's work, the council's answers included: finds problems and anything left undone, writes the fixes, and gives its own opinion; Claude applies and documents (decision 53) |
| Seats | Every agent that passed its activation test | Answer and debate, within their proven division |
| Observers | Every newly acquired agent, automated or not | Watch, learn, give input only at the deadlock; earn a seat by useful input |

## 3. What happens when the creator asks a question (D3, D4)

1. **Drop-down** — every agent with its proven specialty and honest capacity %; the creator picks who is in.
2. **Seats debate** — point out each other's flaws, what is wrong, where they agree and disagree, back and forth.
3. **Stagnation** — no new points, no new conclusions, nobody moving: the debate pauses.
4. **Observers' moment** — each observer, having read everything, gives its input. A genuinely useful new detail
   **reopens** the debate. If that detail lands in the final draft, the seats **discuss how valuable it was and vote**
   on whether it earns that observer a full seat (a judgement, not automatic).
5. Repeat 2–4 until it stagnates with no useful observer detail left.
6. **Council** (Claude) reviews the final draft and all findings and gives the answer, or corrects it. What Claude
   cannot settle goes to the creator. Manus checks the council's answers in its twice-daily audit (decision 53),
   not one by one.
7. **All findings passed on** — every point, agreement and disagreement; nothing relevant left out; recorded
   permanently in the ledger.

The capacity % is a true balance where the provider exposes one; otherwise the % of a daily budget the hive sets and
counts; where there is no signal at all it says so. Never a made-up number.

## 4. Learning and growth (D5, D6, D7)

**Observe -> learn -> grow.** Everything an observer watches and every input it gives is kept (`hive/retention.py`),
scored when the outcome is known, fed back into it as accumulated lessons, and measured. An observer that watches
but is never judged, or is judged but never improves, is flagged and shown — none can coast for months.

**Ground rules for every trainable AI (observers and the apprentice):**

- **No self-rewrite without safeguards.** The hive may never rewrite its own underlying training system without
  independent testing, version control and rollback. Every trained version is kept; one that measures worse is
  rolled back; changes to the training code go through the normal upgrade gate (full test suite + independent
  review), never straight in.
- **The three approaches are the guidelines:**
  - **A. From scratch** — build weights from random initialisation and train on large datasets (the scratch-model
    project in `lab/scratch_model/`).
  - **B. Hybrid intelligence** — a smaller network combined with reasoning engines, memory, experiments and
    specialised learning modules.
  - **C. Evolving multi-AI ecosystem** — many independent models learn, compete, collaborate, experiment and develop
    better learning methods.
- **Growth is measured, never claimed.** A trained version counts as better only if it beats its previous version
  on held-out tests.

**The apprentice watches everything** — every member's work (Claude's and Manus's included), every lesson, failure,
outcome and tested scenario — and learns from all of it. One honest limit: Claude, Manus and Gemini's terms forbid
using their text to train other models, so the apprentice learns from their work through **memory and outcomes**
(what was tried, what proved right or wrong, what the tests showed), while its **weights** train on open-licensed
model outputs and verified results. Nothing it sees is wasted; nothing breaks a provider's terms.

## 5. What-If — a real simulator (D8)

The What-If app should produce as real a simulation as possible of what would physically result. It is a broad
domain, so it must keep expanding and learning: numbers come only from validated models in `lab/` (decision 28),
and new kinds of What-If grow new validated models over time.

## 6. Autonomy, monitoring and approvals (D9, D10, D11, D12)

- Everything is monitored; anything running low is addressed automatically; the hive expands without the creator.
- **Only major changes go to the creator**, as a **one-touch "Agree"** that states plainly what is being approved.
  Anything the hive needs in order to expand — anything — becomes such a button. If it needs further setup, the
  button is a **fingerprint scan** (the phone's own biometric, via a passkey) so the hive knows it is the creator.
- As many autonomous agents as possible work at once, with internet access: scanning for issues, fixing them,
  expanding, answering questions.
- Manus audits ALL of Claude's work twice a day — problems, anything left undone, fixes, and its own opinion — and
  Claude applies and documents it (decisions 52-53). Claude does not wait for Manus change by change.

## What is real today (13 Dec)

Honest status, kept current in `docs/BACKLOG.md`: tiers and switches exist. The question pipeline (section 3)
is built in code and tested with scripted models (`hive/council.py` staged mode, `hive/council_cases.py`,
`tests/test_pipeline.py`): seats debate to stagnation, observers speak only at the observer moment, useful input
reopens the debate, used input goes to a seat discussion and vote, then a council case for Claude, and what Claude
cannot settle goes to the creator. It has NOT yet run on a live phone question. Claude's council turn happens in Claude
sessions (CLAUDE.md rule 8), so a case waits until a session runs. Observer retention is built and under Manus's
review. The apprentice has not improved over its untrained base and no lesson has ever been taught; persistent
autonomous agents need the always-on foundation (decision 48) and the Kaggle GPU key.
