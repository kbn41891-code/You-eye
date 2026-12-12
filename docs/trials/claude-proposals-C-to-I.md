# Deliverables C–I: Claude's proposals (written BEFORE reading the evaluation council's findings)

Written on 2026-12-11 while the independent evaluation council was designing the criteria for the eight trials, so
neither shaped the other. These are proposals for the council and the creator to accept, change or reject. Where they
conflict with the council's frozen criteria, the criteria win.

Deliverables A (independent architectural findings) and B (the eight trial specifications) come from the council, not
from Claude: see `registry/trials/criteria-v1.json` and `docs/trials/README.md`.

## C. Implementation sequence (benefit, difficulty, risk)

Ordered so that each step makes the next trial possible, and the destructive-looking trials run only on copies.

| # | Step | Trials unlocked | Benefit | Difficulty | Risk |
|---|------|-----------------|---------|------------|------|
| 1 | **Code mirror outside GitHub.** A `git bundle` of every branch in the HF backup dataset and in local backups, checked by restore. | 2 | Closes the weakest dependency | Low | Low |
| 2 | **Clean-room rebuild script.** Fresh directory, no GitHub; restore code, memory and models from backups; install from pinned requirements; run the full test suite; verify the ledger; build the phone app. | 2, 8 | Proves recovery instead of assuming it | Medium | Low (works on copies) |
| 3 | **Performance registry.** Every graded result (BADE builds, reviews, recruit tests, trial grades) is written per model and task category. Only independently graded results count, never self-assessment. | 6, 7 | Basis for adaptive assignment | Medium | Low |
| 4 | **Adaptive assignment.** Pick team members and reviewers by measured ability per category, reliability, speed and cost. A fixed share (e.g. 30%) of seats is chosen at random, so newer and weaker models keep getting chances. | 6 | Better work from the same free models | Medium | Medium: may entrench early leaders unless the random share holds |
| 5 | **Defect injection harness.** Plant known defects in an isolated copy (wrong logic, missing edge case, unsafe call, a failing restore) and record whether hive reviewers and tests catch them. The planted list is sealed and hashed before the trial and kept away from me during grading. | 5 | Measures blind-spot detection | Medium | Low (isolated copy) |
| 6 | **Mission writer.** Hive minds read the ledger, the audit and failure records, propose missions, and write a BADE spec with contract tests. The spec is checked mechanically: tests must fail on an empty implementation and be satisfiable. Then BADE runs it with no edits from me. | 4 | First hive-originated work | High | Medium (weak specs) |
| 7 | **Reviewer replacement.** Promote at least one non-Manus final reviewer through the existing senior-council blind test, then run final reviews with Manus excluded. | 3 | Removes Manus as the only independent reviewer | Medium | Medium |
| 8 | **Claude-absence mode.** A switch recorded in the ledger. While it is on, any session acting as Claude refuses to write, lock, approve or push; the runner and the creator's phone carry on. Every action is attributed, so hidden intervention is detectable (see I). | 1 | Proves the hive runs without me | Low to build, 7 days to run | Low; the creator can end it early |
| 9 | **End-to-end agent pipeline.** Recruit, activate test, train (apprentice) and evaluate against its own baseline and competitors, then promote through the seat rules, as one auditable run. | 7 | First earned promotion | High | Medium: free GPU limits |

Order of the trials themselves: 2 and 8 (recovery, isolated) → 6 → 5 → 3 → 4 → 7 → 1 (7 days, last, once the
others have shown the hive can work with me absent).

## D. Resources (existing and free first)

| Need | Resource | Status |
|---|---|---|
| Clean room for the rebuild | A new cloud session, or a GitHub-free directory in this container | Available. A new session is cleaner: create_session is available but untested. |
| Independent code copy | HF dataset `youeye-backups` (private), plus local | Exists; needs the bundle step |
| Evaluators | Gemini, Groq and OpenRouter free models, plus Manus | Verified today. Groq's 8k tokens-per-minute limit means it needs shorter evidence. |
| Compute for agent training and evaluation | Kaggle free GPU, about 30 h a week | Verified; quota resets weekly |
| A 7-day run | GitHub Actions runner, 4-hourly; 1,500 of the 2,000 free minutes a month | Verified |
| Creator decisions during the trials | Phone app and inbox | App fixed today; real-phone use unverified |

Nothing in this plan needs money. If a trial would need it, it stops and asks.

## E. Performance metrics (per model, per task category)

- **Independently verified quality:** contract and cross-team tests passed, final-review verdicts, trial grades.
- **Defects:** introduced (found later in its work) and discovered (found in others' work, confirmed by tests or a
  second reviewer).
- **Instruction following:** usable-format rate and requirements met.
- **Useful novelty:** ideas adopted by another team or kept after review.
- **Speed and cost:** latency, tokens, model calls, GPU minutes.
- **Reliability:** variance over repeated identical trials. The self-hosted trial running now is one source.

These are per category (coding, review, research, image, speech), never one global score.

## F. Security and authorisation boundaries (unchanged)

- Only the creator approves permissions, spending, publishing, irreversible actions and final authorisation.
- No trial touches production destructively. Recovery and memory-loss trials run on copies, and the last
  known-good copy is never deleted.
- No keys in chat, files or the repo.
- I build machinery and collect raw evidence. I never grade a trial, never sit on the evaluation council, and never
  approve my own promotion, independence or indispensability. `hive/trials.py` refuses any Anthropic model as an
  evaluator or grader.
- Criteria are frozen with a SHA-256 hash in the ledger. Grading refuses changed criteria. New criteria need a new
  version, with the reason recorded.

## G. Expected results and failure conditions (my predictions, recorded so they can be checked)

| Trial | My prediction today | Most likely failure |
|---|---|---|
| 1 Claude absence | Partial: routine work continues; no code changes ship unless the creator approves them | The creator becomes the bottleneck for approvals |
| 2 GitHub loss | Fails today (no code copy elsewhere); passes after steps 1–2 | Phone app rebuild needs GitHub Actions |
| 3 Manus absence | Fails today (no promoted alternative); passes after step 7 | Weaker reviews miss defects |
| 4 Unwritten mission | Uncertain; free models' specs may be vague | Contract tests that pass on an empty implementation |
| 5 Blind spots | Low catch rate for subtle defects, high for crashes | Logic and edge-case defects missed |
| 6 Model competition | Large, measurable differences; Groq fast, Gemini slow | Results vary between repeats |
| 7 Agent pipeline | Fails at evaluation: too few lessons to train on | Not enough training data |
| 8 Memory recovery | Passes for the ledger (hash chain and backups) | Recent, not-yet-backed-up entries lost |

## H. Not achievable with current resources

- Making the hive's models genuinely more intelligent at scale. That needs training compute far beyond free tiers;
  the free route is small adapters on Kaggle.
- Truly continuous operation. GitHub Actions runs every 4 hours, and free tiers limit throughput.
- A fully independent copy of the GitHub Actions build service. A rebuild elsewhere is possible; hosting it free
  elsewhere is unverified.
- Real-time hive debate with very large models, which needs persistent GPUs.
- Removing the creator as the final authority. That is not a goal: it is a rule.

## I. Independently verifying every claimed result

1. **Raw evidence only.** Command outputs, hashes, timestamps, commit IDs and ledger entry IDs, not summaries.
   Evidence is hashed when it is handed to the council, and the grade records that hash.
2. **The ledger is the witness.** Every action records who did it. During the Claude-absence trial, any entry or
   commit by Claude, or any push from a Claude session, is detectable from the hash chain, git authorship and GitHub's
   own logs. GitHub's logs are not editable by me.
3. **Criteria frozen before evidence exists**, with the hash in the ledger.
4. **Several graders from different providers.** A pass needs a majority, and no condition failed by a majority.
   Dissent is kept.
5. **Reproducibility.** Every trial has a re-run command. The creator or any outside AI can re-run it.
6. **The creator holds the switch.** Ending the Claude-absence trial and approving the results stay with the
   creator.
