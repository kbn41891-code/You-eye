# Repository audit: what actually works (2026-12-09)

Requested by the creator before any further change to the system ("Do not modify the existing system until a
repository audit establishes what is actually functional"). Nothing was modified to produce this audit; every
check below was run on 2026-12-09 on branch `ccr-8f4846f1-u3sjcf` at commit `04f2361`.

## Status levels used (creator requirement 6)

| Level | Meaning |
|---|---|
| Proposed | Described in a spec or doc; no code |
| Implemented | Code exists |
| Executed | Run for real (not only in tests), with the output seen |
| Tested | Automated tests exist and pass |
| Independently verified | Confirmed by a check that does not rely on the component's own report (e.g. data restored from a different system and compared by hash). **No human or second-AI review has happened yet**, so no component has a reviewer-level verification. |

A component's level is the highest that the evidence supports; gaps are listed, not hidden.

## Whole-suite evidence

- `python3 -m pytest -q`: **71 passed, 1 skipped** (the skipped test is the live Gemini test, gated on `YOUEYE_LIVE_GEMINI=1`).
- `python3 registry/tools/registry.py validate`: **478 entries, 0 errors**.
- SQLite `PRAGMA integrity_check` on `.memory/memory.sqlite`, `.memory/originals.sqlite` and `.memory/gemini-state.sqlite`: all `ok`.

## Component by component

| # | Component | Files | Level | Evidence | Gaps / defects |
|---|---|---|---|---|---|
| 1 | AI Capability Registry | `registry/` | Executed, Tested | Validator: 478 entries, 0 errors | Entries are *advertised* data, not verified capability |
| 2 | Live AI pool check | `hive/pool.py` | Executed, Tested (3) | Last run 06:58 UTC: 30 text models passed. Of those, Gemini 18 (all capabilities), Groq 4, OpenRouter 8. Mistral 10 `needs_plan`. | Results age; no schedule |
| 3 | Provider layer | `hive/providers.py`, `gemini_provider.py` | Executed, Tested | Live calls through Gemini, Groq, OpenRouter today | `anthropic_provider.py`: implemented, **never executed** (paid; excluded by the $0 rule) |
| 4 | Service onboarding | `hive/onboard.py` | Executed, Tested (2) | Groq, OpenRouter, Hugging Face connected; Mistral "key ok, not usable yet"; Cerebras excluded | — |
| 5 | Development swarm: think tank → parallel builds → QA → repair → review → release candidate | `hive/controller.py`, `thinktank.py`, `tasks.py`, `qa.py`, `repair.py`, `workspace.py`, `record.py` | Tested (17). Executed **offline only** | `python3 -m hive drill` today: release candidate, QA 15 passed / 0 failed, $0, scripted agents | **Never completed with real AI.** Three live attempts (04:38–04:58 UTC): the best stopped after the design stage (`task_failed` ×2, `task_reassigned` ×2). Games paused by the creator since |
| 6 | Hive council (Python) | `hive/council.py` | Executed, Tested (4) | Two saved sessions in `.memory/council/` | Sessions are stored only on this machine (see 15) |
| 7 | Hive phone app | `apps/hive-chat/index.html` | Implemented, Executed, Tested (mocked UI) | Core executed live in Node through the proxy: 9 minds asked, 8 answered, debate stopped with a verdict in round 1, 228 s. Deployed copy on the private Space matches the repository byte for byte (SHA-256) | Phone UI tested only with mocked AI replies (Playwright, iPhone 13). Not yet seen working on the creator's phone. **Its memory, projects, missions and usage live only in that phone's browser storage**: not shared with the platform memory, no backup |
| 8 | Shared memory (keyword + semantic) | `memory/memory.py`, `memory/embed.py` | Executed, Tested (12) | 30 documents, 43 versions, 456 chunks | **Defect M-1: semantic search is silently off.** The index holds Gemini 768-dimension vectors, but the default embedder is now the local model, so searches return keyword hits only. `stats` warns, `search` does not |
| 9 | Gemini memory tiers (Files API short-term, File Search long-term) | `memory/gemini_tiers.py` | Tested (6). Executed earlier today | Store `youeyedevelopment-…` holds 30 documents | **Live check failed now**: 429 on generate, Files API and File Search. Today's testing used up the shared free Gemini quota, and the app and platform draw on the same quota. Resets daily |
| 10 | Object store (hashing, versions, dedup, compression, soft delete) | `storage/store.py`, `backends.py` | Executed, Tested (21) | 43 objects, 0 integrity problems, project files stored at 31.2% of raw size | — |
| 11 | Hugging Face replica (free-only guard) | `storage/hf_backend.py` | **Independently verified** | All 43 memory originals downloaded back from Hugging Face; 43 of 43 match their SHA-256, 0 bad | — |
| 12 | Git-branch replica | `storage/git_backend.py` | Tested (4), Executed (self-test) | Only `youeye-storage-selftest` exists on the remote | Not used for memory (needs the creator's permission) |
| 13 | Capacity report | `storage/capacity.py` | Executed | Runs | **Defect C-1:** reports "VERIFIED provisioned 0 GB" although Hugging Face is connected and restore-verified |
| 14 | Free local models | `hive/local_server.py`, `/home/user/models` | Executed earlier today | Qwen3-Coder-30B (11.8 GB) and Qwen3-Embedding (0.6 GB) on disk; the server ran with the low-memory settings | Not re-run in this audit. The pool lists `local` as unavailable when the server is off. Models live on an ephemeral machine (re-downloaded by the setup script) |
| 15 | Backups and restore | `storage/store.py` (`backup_manifest`, `recover`) | Implemented, Tested, Executed once | 1 manifest backup in the audit log | **Critical gap B-1.** No schedule. Never restored except in tests. Copies exist **nowhere**: `.memory/` and `projects/` are git-ignored and stay on this ephemeral cloud machine. That covers the memory index (rebuildable from originals), council sessions, project records (`record.sqlite`) and Gemini state. The app's data is on one phone only |
| 16 | Approvals, staging, promotion, rollback | `hive/controller.py` (release *candidate* awaiting approval) | Partly implemented | The release report says what passed, is unresolved or is unverified | No approval interface, no staging or promotion flow for platform changes, no rollback beyond git |
| 17 | Audit trail | `storage` audit table, project `events` | Implemented (per component) | 131 storage audit rows; project events | Nothing platform-wide: no ledger of AI contributions, decisions, resource use or approvals across components. App usage is counted only on the phone |
| 18 | Earned permissions for new AI modules | `StoreHandle` (read/write/delete per principal) | Proposed (basis exists) | — | No observation-only mode, no evaluation, no promotion of modules |
| 19 | Status taxonomy | Various (`passed`, `Done`, …) | Not unified | — | The five levels above are not yet recorded anywhere machine-readable |
| 20 | $0 operating rule | `hive/onboard.py` (`ALLOWED_FREE`), HF `canPay` guard, OpenRouter $0 cap | Executed | Cerebras excluded; Anthropic never called; usage in the app shows $0 | No platform-wide spend ledger (see 17) |

## Requirement map (creator's 12 architectural additions)

| # | Requirement | Today |
|---|---|---|
| 1 | Audit before change | This document |
| 2 | Shared persistent memory with division responsibilities | Partial: one shared document memory; no divisions, no record types for decisions, disagreements or experiments; the app's memory is separate |
| 3 | Never silently destroy canonical records | Partial: object store keeps all versions, and only `purge` removes data. But Defect M-1 shows silent degradation, and nothing forbids edits to SQLite records |
| 4 | Staging, independent testing, approval, promotion, versioning, rollback | Versioning only (git, object versions) |
| 5 | Phone approvals plus Markdown audit record | Not built |
| 6 | Five status levels | Defined here; not yet in the data |
| 7 | New modules start observation-only | Not built |
| 8 | SQLite foundation; external storage optional and replaceable | Mostly true already: everything is SQLite plus pluggable back ends |
| 9 | Automated backups with verified restore | Not built (B-1) |
| 10 | $0 | Holding |
| 11 | Complete audit trail | Per component only |
| 12 | Don't rebuild working parts | Plan below extends `storage/`, `memory/` and the app; nothing is replaced |

## Staged plan (each stage tested before the next)

1. **Canonical ledger (SQLite):** an append-only, hash-chained record of decisions, disagreements, experiments, failures, solutions, evidence, approvals, AI contributions and resource use, each with a division, a status level and a timestamp. Database triggers forbid edits and deletes. A status change is a new entry; a summary is a new entry that points to its sources and never replaces them. It is built on the existing SQLite and object store, then seeded from existing history (`docs/decisions.md`, project records, this audit).
2. **Backups with verified restore:** scheduled snapshots of every SQLite database go to the object store (local and Hugging Face). Each backup is restored into a scratch location, integrity-checked and compared with the original (row counts and hash-chain head). The result is recorded in the ledger. Corruption detection runs on start-up. Fixes B-1.
3. **Fix the audited defects:** M-1 (semantic search: rebuild or match the embedder, and say so in search results) and C-1 (count verified back ends).
4. **Approvals and promotion:** a staged-change record (proposed → staged → tested → approved → promoted, or rolled back) in the ledger, approvals from the phone app, and a Markdown report written for every decision as the permanent fallback.
5. **App ↔ platform memory:** the app writes its decisions and contributions into the shared ledger (by export/import first, since a static app cannot reach this machine directly), so phone memory is no longer the only copy.
6. **Module probation:** new AI modules join observation-only, are scored against existing history, and earn permissions through recorded evaluations.
