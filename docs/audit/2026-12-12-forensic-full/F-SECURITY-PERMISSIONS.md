# F. Security and permissions report (HIVE-AUDIT-2026-12-12-F2)

No credential values appear in this report. Credentials are named by type, location and status only.

## 1. Autonomy and permissions

| Action | Without a human? | Mechanism and evidence |
|---|---|---|
| Read files | Yes | Runner checkout |
| Create / edit files | Yes, its registries, team memory and docs | Runner commit 84f7c2d (06:24 UTC) |
| Execute code | Yes | Workflows; sandboxed code grading (subprocess, `-I`, 1 GB / 10 s limits) |
| Run tests | Yes | 3-a-day tests (scheduled run 05:13 UTC) |
| Access APIs | Yes, free APIs | Gemini, Groq, OpenRouter keys in GitHub secrets (both passes used them) |
| Install software | Only inside its job machines | pip in workflows; none on the creator's devices |
| External services | Yes: HF (write), ntfy; **Kaggle and Manus fail with 401** | #481, #515 |
| Create agents | No | Members and seats are granted by the ledger; the lab never seats its own models |
| Train models | Only through Kaggle jobs started by a session; collection is blocked on the runner | E09 |
| Manage infrastructure | No | – |
| Spend money | **No** | Manus allowance plus purchase tripwire; OpenRouter credit limit 0; no card on Kaggle (pay-to-scale off) |
| Publish applications | Only the private Space scoreboard and inbox (sealed with the phone's key) | Space commits 05:38 and 06:22 UTC |
| Modify production | Pushes to the working branch only; code changes from the hive need approval | upgrades: 0 merged |
| Final approval | **Claude or the creator**. Hive-settled approval of *work tasks* is allowed only for an autonomous review (Manus plus ≥2 verified checkers of different families), and none can run today | `work.decide(by="hive")` check |

**Can agents exceed their permissions?** [O]
- Models never hold credentials or tools; code calls them.
- The upgrade guard rails refuse protected paths (this now includes `reliability`, `manus_duty`, `registry/reliability/`, `registry/manus_duty/`, `docs/audit/`), path escapes, and files containing keys. These are tested (`tests/test_upgrades.py`).
- The largest overreach risk remains the development agent, which has broad repository access.

**Safeguards:**
- Against deletion: append-only ledger; side copies are moved aside, not deleted; restore checks.
- Against spending: the guards above.
- Against irreversible changes: protected paths; approvals; graft instead of overwrite.

## 2. Security architecture

| Area | Finding | Status |
|---|---|---|
| Authentication | GitHub (private repo); HF token; phone pairing secret derives keys for sealing and notifications | VERIFIED |
| Authorisation | Workflow `permissions:` blocks (runner has `contents: write`, `actions: read`) | VERIFIED |
| Secrets management | GitHub secrets (names read from the workflow files: HF_TOKEN, GEMINI_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY, MANUS_API_KEY, KAGGLE_API_TOKEN). The session uses a proxy that injects keys. **Whether each secret is set could not be listed** (the proxy blocks the secrets API, HTTP 403) [U]. Behaviour shows MANUS_API_KEY and KAGGLE_API_TOKEN are missing or wrong on GitHub. | PARTIAL |
| Secrets in the repository | Scan of 433 tracked files, 11 patterns: 0 real secrets. 1 hit is a fake key in a guard-rail test (`tests/test_upgrades.py:84`). History search for the Groq pattern: 0. | VERIFIED |
| `.memory` in git | Ignored (`.gitignore`) | VERIFIED |
| Encryption | Phone data sealed with the pairing-derived key before upload; HF datasets private | VERIFIED |
| Branch protection | Not available on this plan (HTTP 403) | WEAKNESS |
| Public surface | The invite Space is public (4 files); everything else is private | ACCEPTED (by design) |
| Data sent to Manus | Redacted zip: account names → `<owner>`, emails and secret patterns removed, audits excluded (tested) | VERIFIED |
| Identifying data in the ledger | The Kaggle account name appears inside stored error messages (#481, #515) | WEAKNESS (private store; must be redacted if ever shared) |
| Sandbox isolation | Code grading in a limited subprocess without secrets; Kaggle jobs carry no tokens | PARTIAL |
| Audit logs | Hash-chained ledger; Actions logs; Space commit history | VERIFIED |
| Backup security | HF private dataset; the runner's HF token can overwrite backups (versioned, restore-checked); the separate backup guard is not inspectable [U] | PARTIAL |
| Identity vault | Designed (passkey plus CAPTCHA, the hive cannot grant itself access); not deployed | PLANNED / BUILT, NOT DEPLOYED |
| Concurrent writers | Lock exists; a session wrote without it, the ledger forked, and graft repaired it. **Not enforced by code.** | WEAKNESS |

## 3. Risks, ranked [O]

1. An unprotected working branch plus a write token on the runner: a bad commit can rewrite history. Mitigated by the code mirror outside GitHub (235 commits, verified 06:22).
2. Unenforced writer lock: forks recur if a session forgets the lock.
3. A self-approving development agent.
4. Identifying names in ledger error text.
5. Provider data use of free-tier inputs [U].
