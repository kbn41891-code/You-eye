# BADE: two teams building from opposite ends

Creator directive, 2026-12-11. Code: `hive/bade.py`. Tests: `tests/test_bade.py`. Tasks: `registry/bade/<id>.json`.

## In plain words

You give the hive a job. The hive's free AI models are split at random into three groups:

- **Team A** starts from the bottom: it builds the basic parts first, then the finished feature.
- **Team B** starts from the top: it writes checks for the finished feature first, then builds down to the basic parts.
- **A council** that is on neither team.

Each team works in its own copy of the code, so neither can overwrite the other. Both teams must pass the same fixed checks, which they cannot edit. Then:

1. Each team reviews the other team's work and may improve its own.
2. Every way of combining Team A's basic parts and Team B's top layer is put together and tested. That includes each team's checks run against the other team's code, a security scan, and the hive's whole existing test suite.
3. If a combination breaks, the hive works out which team's part caused it, tells both teams, and the responsible team gets one try to fix it.
4. The council picks the winner. It can only pick a combination that passed every check, so agreement never outranks a failing test.
5. The winner becomes a normal upgrade proposal. Nothing changes in the live code until Claude or you approve it, and it can be rolled back.

## What was reused (section 10)

| Directive asks for | Existing piece used |
|---|---|
| Shared record, team notes, audit trail | ledger (`memory/ledger.py`): every step is an entry linked to the task |
| AI developers | free hive minds (`council.default_minds`), split at random with the seed recorded |
| Separate workspaces and branches | throwaway git worktrees, as in `upgrades.stage`; every team version is committed there and kept in the task file |
| Edit format and safety checks | `upgrades.parse_draft`, `upgrades.SECRETISH`, `upgrades.check_edits` |
| Known-good versions, rollback | `upgrades.propose / stage / approve / rollback`: BADE only stages, and approval stays with Claude or the creator |
| Automated tests | pytest (contract, unit, end-to-end, cross-team, full-suite regression) and ruff security rules (fail closed when ruff is missing) |

New code: only `hive/bade.py`, about 600 lines. Nothing existing was changed except `requirements-runner.txt`, which gained ruff.

## Plan, dependencies, risks

- **Order:** spec with contract tests → assign → build A and B → mutual review and revision → converge (with a repair round on failure) → council select → stage as an upgrade → Claude or creator approval.
- **Dependencies:** the free model tiers (Gemini, Groq, OpenRouter), git, pytest, ruff, and enough minds for two teams plus a council.
- **Risks, and how each is handled:**
  - *Weak free models produce nothing usable.* The members take turns over up to 3 rounds; if no candidate passes, the task fails safely and nothing is integrated.
  - *Teams game the tests.* Contract tests are fixed. Each team's own tests also run against the other team's code. Existing tests cannot be edited.
  - *The council rubber-stamps.* Only candidates that passed every check count; a vote for anything else is ignored.
  - *More AI is not automatically better.* Each team's own single-team version is measured next to the mixed ones, task by task.
  - *Cost.* Free tiers only, about 10 to 20 model calls a task.
  - *Slow regression runs.* The full suite runs only for combinations that already passed every other check.

## Measured per task

Time per step, model calls, characters in and out, defects (test failures during building), integration failures, rework rounds, which improvements were kept, and the best single-team result next to the mixed ones. `python -m hive.bade report <id>` prints the section 11 record.

## Multi-pair

`--pairs N` gives teams A1, B1, A2, B2 and so on. Each pair reviews within itself. Every team's base layer is tested with every team's top layer. The council works as the higher-level council across all pairs.
