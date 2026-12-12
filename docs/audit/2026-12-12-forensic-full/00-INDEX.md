# Master index: HIVE-AUDIT-2026-12-12-F2 (full, fresh)

- **Started:** 2026-12-12 06:44 UTC (00:44 US Central), by the creator's scheduled request
- **Finished:** 2026-12-12 07:18 UTC
- **System version:** git `84f7c2d`, working branch `ccr-8f4846f1-u3sjcf`
- **Auditor:** the development agent. It is not independent (see A, "Auditor"); H holds 8 reviews by other models.
- **Rules:**
  - Read-only: no changes, no interruptions, no spending.
  - No secrets, only credential names. No personal details: account names are shown as `<owner>`.
- **Replaces:** the planned "second half" of F1. F1 (`../2026-12-12-forensic/`) stays unchanged as a historical record. It was used only as a checklist, and every fact here was re-gathered.

## Contents and status

| Part | File | Status |
|---|---|---|
| Evidence E01–E13 | `evidence/` | DONE, all gathered 06:45–07:10 UTC |
| A. Master audit (sections 1–18) | `A-MASTER-AUDIT.md` | DONE |
| B. Component inventory and diagram | `B-COMPONENT-INVENTORY.md` | DONE (48 components) |
| C. Capability matrix (30) | `C-CAPABILITY-MATRIX.md` | DONE |
| D. Training and learning | `D-TRAINING-AND-LEARNING.md` | DONE |
| E. Infrastructure and resources | `E-INFRASTRUCTURE.md` | DONE |
| F. Security and permissions | `F-SECURITY-PERMISSIONS.md` | DONE |
| G. Failures and weaknesses | `G-FAILURES-WEAKNESSES.md` | DONE (25 problems) |
| H. Independent council (8 reviewers) | `H-COUNCIL-ASSESSMENT.md`, raw replies in `H-council-raw/` | DONE (8 of 8; 3 reviewers replaced after free-quota refusals) |
| I. Roadmap | `I-ROADMAP.md` | DONE (21 items) |
| J. Machine-readable | `J-machine-readable/` inventory.json, components.csv, findings.json, capabilities.csv | DONE |
| Plain-text copy for the phone | `FULL-AUDIT-COPY-PASTE.txt` | DONE |

## Evidence files

| ID | File | What |
|---|---|---|
| E01 | E01-code-modules.json | 69 modules, lines, functions, tests per module, lint |
| E02 | E02-github.json | Workflows, all runs, repository settings |
| E03 | E03-ledger.json | Session copy (502) and newest off-site copy (525), chain checks, fork point |
| E04 | E04-work-upgrades-builds.json | 19 tasks, 4 upgrades, 4 builds, apprentice, lab |
| E05 | E05-runner-outcomes.txt | Every runner pass with its logged outcome |
| E06 | E06-recruits-members.json | 31 activations, recruit queue, seats, members |
| E07 | E07-cloud-pool.json | 97 cloud model identifiers |
| E08 | E08-huggingface.json | Datasets and Spaces, sizes, last commits |
| E09 | E09-services-probe.json | Kaggle, Manus, Gemini, Groq, OpenRouter, container, storage |
| E10 | E10-test-suite.txt | Full test suite (303 passed, 1 skipped) |
| E11 | E11-memory-stores.json | All SQLite stores with integrity checks |
| E12 | E12-secret-scan.json | Secret-pattern scan: file and pattern names only |
| E13 | E13-new-subsystems.json | Checkers, coordinators, Manus duty, test schedule |

## Requires additional access (not inspectable from this session)

- **The list of GitHub secrets.** The session's proxy blocks that API (HTTP 403). Which secrets work was inferred from runner behaviour.
- **The separate backup-guard repository.**
- **Provider account settings:** Manus auto top-up, the OpenRouter credit limit, HF billing.
- **Provider data-use policies** for free tiers.
- **Real-device phone behaviour, and the phone chat history** on the Space.
- **Manus's view of its own credits.** Whether refresh credits can be spent by the API is not settled.
