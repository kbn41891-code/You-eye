# A. The Hive: complete master audit (full, fresh)

- **Audit ID:** HIVE-AUDIT-2026-12-12-F2
- **Time of inspection:** 2026-12-12, 06:44–08:00 UTC (00:44–02:00 US Central)
- **System version:** git `84f7c2d` on the working branch `ccr-8f4846f1-u3sjcf` (the last commit is from the unattended runner at 06:24 UTC); workflows on `main`.
- **Auditor:** the development agent ("Claude"). The auditor built most of what is audited, so this is **not** an independent audit. Document H adds 8 reviews by other models; Manus's own independent audit is a separate track (section 4, item 11).
- **Relation to F1:** the part-1 audit `docs/audit/2026-12-12-forensic/` (HIVE-AUDIT-2026-12-12-F1, 00:45–01:30 UTC) is kept unchanged as a historical record. It was used here **only as a checklist**. Every number below was re-gathered between 06:45 and 07:10 UTC. Where a value changed since F1, the change is marked **(was … in F1)**.
- **Rules followed:**
  - Nothing in the hive was changed, repaired, retrained or reconfigured.
  - No running job was interrupted. The lab job lab-002 session 1 has finished on Kaggle but has not been collected; it was left as it is.
  - Nothing was spent. The only paid service, Manus, was not called; its credit balance was read.
  - No credentials or personal details appear here: account names are shown as `<owner>` / `<owner-gh>`, and secrets only by name and location.
  - The only writes were this folder and scratch files. The full test suite was run; `git status` afterwards showed only this folder as new.

## How to read this report

**Status labels:** VERIFIED OPERATIONAL · PARTIALLY OPERATIONAL · INSTALLED BUT UNTESTED · DEVELOPMENT IN PROGRESS · PLANNED ONLY · FAILED · UNAVAILABLE · UNKNOWN / UNVERIFIED.

**Kinds of statement:**
- **[F]** Verified fact, with evidence.
- **[M]** Measured value.
- **[E]** Estimate.
- **[O]** The auditor's opinion.
- **[U]** Unknown or not inspectable.

Confidence is high for [F]/[M] unless stated.

**Evidence files** (`evidence/`, all gathered 2026-12-12 06:45–07:10 UTC):

| File | Content |
|---|---|
| E01 | Code modules |
| E02 | GitHub workflows, runs and settings |
| E03 | Ledger: the session copy and the newest off-site copy |
| E04 | Work tasks, upgrades, builds, apprentice, lab |
| E05 | Every runner pass with its logged outcome |
| E06 | Recruits, seats and members |
| E07 | Cloud pool |
| E08 | Hugging Face storage and Spaces |
| E09 | Service probes |
| E10 | Full test suite |
| E11 | Memory stores |
| E12 | Secret-pattern scan (file names and pattern names only) |
| E13 | Subsystems added on 2026-12-12: checker reliability, compute coordinators, Manus duty, test schedule |

"Ledger #N" is entry N of the hash-chained ledger. The newest copy (off-site, 525 entries) is the reference.

---

## The most important findings first

1. **[F] The hive has now produced work unattended: two scheduled passes in a row (was "never" in F1). None of that work has taken effect yet, because all of it waits for approval (the council's skeptic, H §5).**
   - 02:30 UTC pass: 5 work tasks (ledger #481). 06:11 UTC pass: 5 work tasks (#515). Both had outcome "ok" (E05).
   - The 06:11 pass also backed up and restore-checked everything (#516–#525) and tested one checker candidate.
   - Caveats:
     - Both passes started late (the 00:47 slot was skipped; 02:30 was 1 h 43 min late).
     - Every task it finished now waits for a human or Claude: **15 tasks are awaiting approval (was 5)**, so finished work is piling up.
     - The runner **cannot use Kaggle** (HTTP 401 on both passes), so it cannot collect lab results.
     - It **cannot use Manus** ("invalid api key"), so Manus's review and audit duty cannot run unattended.
2. **[F] The 3-a-day training test ran on schedule for the first time.**
   - The 10 PM Central slot started at 11:14 PM Central: 72 minutes late, inside its 3-hour window. This proves the Central-time setting is honoured.
   - It tested 11 members in 24 min, saved the run and report, sent the scoreboard to the phone Space (commit 05:38 UTC) and committed (f5c777c).
   - The 4 PM slot of 12-11 was logged as "missed": the workflow did not exist on `main` yet.
3. **[M] Still no demonstrated model-weight improvement. The apprentice scored lower than its untrained foundation this time, but the sample is too small to mean anything.**
   - The figures were 42.9 vs 63.1. In plain counts that is 8 of 12 versus 10 of 12 questions: 2 questions apart, which is within noise.
   - The first run had them tied (78.5 = 78.5).
   - The test design itself says "verdict after 7 days of tests".
4. **[F] Checking is no longer only Claude and Manus, but it is thin.**
   - 2 cloud models qualified as verified checkers on 24 objective, code-graded cases each: gpt-oss-20b (accuracy 0.917, 0 flawed approvals) and qwen3.8-27b (0.875, 0). Both are valid until 2026-12-26.
   - 4 failed. One of them, gemini-3-flash-preview, was **unavailable for 25 of 27 cases**, yet is recorded as "not verified, accuracy 0.042". That number measures quota, not skill (E13, #514).
   - An autonomous final review needs Manus plus 2 verified checkers of different families. The two checkers are different families (gpt-oss and Qwen), so that part is met. Manus is unusable from GitHub, so **no autonomous final review is possible today**.
   - Both checkers run on **one provider (Groq)**: one Groq outage removes both.
5. **[F] Manus's own audit failed for lack of usable credits.**
   - Attempt 1 stopped after 55 credits with a quota error and no report (`docs/audit/manus/2026-12-12/ATTEMPT-1.md`).
   - Manus now shows 300 credits, all of them the daily refresh. In the earlier measurement the API could not spend those.
   - The duty is built but paused in practice. Manus is UNAVAILABLE for autonomous work until the key is set in GitHub and spendable credits exist.
6. **[F] The ledger forked tonight and was repaired without loss.**
   - The runner and a Claude session both wrote it (491 vs 475 entries).
   - A join ("graft") was built. Both lines were merged; 1 entry is marked grafted (#492) and 4 are marked recorded late (#496–#499).
   - Now: the off-site copy has 525 entries, the chain verifies, and SQLite integrity is ok. The session copy (502) is a clean prefix of it, so there is no fork (E03).
   - Root cause: a session wrote without holding the writer lock.
7. **[F] Compute planning had failed; a check now exists but is barely used.**
   - The overnight teacher try-out was planned at 40 questions for 50 minutes. Measured cost: 16.2 s per call, so it needed about 91 minutes, and it finished 23 of 40.
   - A pre-start time check (preflight) now refuses or shrinks such jobs. It is wired into the teacher try-out only, not into the tests or other heavy jobs.
   - Two coordinators (gemini-3.1-flash-lite and gpt-oss-20b) passed a 12-case planning test, with a weekly retest.
   - The record of measured job costs is still **empty** (`registry/dispatch/jobs.jsonl`). Preflight runs on seeded numbers.
8. **[M] The code base grew and stays healthy.**
   - 69 modules, 19,066 lines (was 68 / 17,978).
   - Tests: 303 passed, 1 skipped in 4 min 10 s (was 284).
   - Lint: 131 ruff findings in code (was 119).
   - No secrets in tracked files (E12).
   - 9 modules over 30 lines have no test that names them.
9. **[F] Single points of failure remain.**
   - Approval by Claude or the creator (15 waiting).
   - One GitHub runner on a free-minute budget (50 of 1,250 used).
   - Local models exist only on the session disk (41 GB, disk 89% full, 8.2 GB free).
   - Gemini supplies most "independent" text members from one account.

---

## Section 1. Complete system inventory

The full table of components (purpose, status, location, dependencies, connections, resources, limitations, testing, role) is **B-COMPONENT-INVENTORY.md** and `J-machine-readable/inventory.json`, components C01–C48.

| Layer | Components and status (2026-12-12 07:00 UTC) |
|---|---|
| Code and hosting | **Private GitHub repository C01: VERIFIED.** 3 branches. Size 7.5 MB.<br>**Workflows:**<br>• runner C02: PARTIALLY OPERATIONAL (was FAILED). 11 runs; the last 2 scheduled runs were "ok".<br>• tests C03: VERIFIED for scheduling (2 of 2 runs ok, 1 scheduled).<br>• teachers C04: PARTIAL (2 manual runs, no sound result).<br>• Android build C05: VERIFIED (13 of 20 runs succeeded). |
| Backend | `hive/` (54 modules), `memory/` (8), `storage/` (6), `scripts/recover.py`. No permanent server; all batch jobs. |
| Frontend / UI | Phone web app on a private HF Space C22: RUNNING, last updated 06:22 UTC by the runner. Android widget C24. Public invite page C25 (RUNNING). Identity vault C26: not deployed. |
| Admin interfaces | Command line (`python -m hive …`). Phone inbox C28: 15 decisions waiting, 11 problems. GitHub manual runs. No web console. |
| Databases (SQLite, `.memory/`) | Ledger: 525 off-site, 502 in the session. Memory: 339 docs, 2,990 chunks and vectors. Originals: 338. Backups index: 136 records. Gemini state: 322 docs. Manus spend log: 12 rows. Relay: 12. All `integrity_check` ok (E11). Registries `registry/`: 3.8 MB. |
| File storage | `.memory/`: 178 MB in the session.<br>HF datasets:<br>• `<owner>/youeye-storage`: 538 files, 61.6 MB<br>• `<owner>/youeye-backups`: 344 files, 162 MB (was 120 MB)<br>`/root/models`: 41 GB, 17 entries, session only. |
| Cloud | GitHub Actions (2,000 free min/month). Hugging Face (2 datasets, 2 Spaces). Kaggle (30 GPU h/week, all 30 unused this week). Gemini, Groq and OpenRouter free APIs. Manus (credits). ntfy. |
| Local | Session container: 4 CPU, 16.9 GB RAM, 8.2 GB free of 270 GB, no GPU. The GitHub runner machine: 2 CPU, 8.3 GB RAM, 14.7 GB free (#503). |
| Orchestration | Planner, council, BADE, work queue, upgrades, compute coordinators C18 (now chosen and tested), divisions and seats, dissent, trials, **checker reliability C43 (new), Manus duty C44 (new), preflight C45 (new), ledger fork join C46 (new)**. |
| Scheduling | Runner cron `47 */4 * * *` UTC (actual start times drift by up to 1 h 45 min). Tests cron `2 6,14,22 * * *` America/Chicago (honoured, verified). Session-platform reminders (not part of the hive). |
| Monitoring | Resource probe, continuity check (06:24: "1 at risk: 33 uncommitted changes"), scoreboard, inbox notices, ntfy. Still **no alert when a scheduled pass is skipped or late**. |
| Logging | Ledger (canonical), Actions logs, Kaggle logs, registries, `team-memory/` (3 days). |
| Security | Spending guards, writer lock, protected paths, secrets only in GitHub secrets or the session proxy, redaction for anything sent to Manus. |
| Backup and recovery | Backups with restore checks: 4 verified backups in the 06:11 pass. Code mirror outside GitHub: 235 commits, verified. Recovery rehearsal 3 (#412). Backup guard: not inspectable. |

**[F] Exists but is unused:**
- The swarm controller and drill pipeline (last used 2026-12-09).
- `lab/scratch_model` (README only).
- The `links` table (0 rows).
- The `youeye-storage-selftest` branch.
- Teachers' daily lessons: "no teachers assigned yet" (#515).
- The coordinators' split planning: no plan has used it in real work yet.
- The `registry/dispatch/jobs.jsonl` cost log: empty.

**[F] Used but not properly documented:**
- The GitHub runner has **no Kaggle credentials and an invalid Manus key**. No component doc lists which secrets the runner needs or has.
- The checker test counts "unavailable" answers as wrong, which turns quota exhaustion into a low accuracy score.
- The resource registry carries a stale "kaggle-gpu expired 2026-12-12T00:00" warning on every pass, while the live quota says it renews 2026-12-19 (E09).

## Section 2. Complete AI model and agent inventory

Per-model data: `J-machine-readable/inventory.json` (`cloud_pool`, `activations`, `members`, `checkers`, `coordinators`).

**Cloud pool** (E07). 97 identifiers. **The last full pool check is 3 days old (2026-12-09 06:58 UTC)**, so availability between full checks is known only from use.

| Provider | Passed | Other | Notes |
|---|---|---|---|
| Gemini (free tier, one account) | 18 | 21 not free, 22 skipped (agents, live audio, image), 4 unavailable, 1 failed, 1 quota, 1 busy | Many are aliases or minor versions of one family. Tonight 6 were resting after free limits (E13 status). |
| Groq (free) | 4: gpt-oss-120b, gpt-oss-20b, qwen3.8-27b, allam-2-7b | – | The workhorse tonight: gpt-oss-120b authored 10 of the 15 tasks awaiting approval (E04). |
| OpenRouter (free, credit limit 0) | 8 | 3 quota, 1 failed | Nemotron Ultra resting until 18:16 UTC. |
| Mistral | 0 | 10 need a paid plan | Excluded. |
| Anthropic (Claude) | – | – | Development agent and senior reviewer. Never a checker candidate, never training data. |
| Manus | – | – | Agent API. 300 credits shown (refresh). **UNAVAILABLE from GitHub (invalid key).** |
| Cerebras | – | – | Excluded (card required). |

**Self-run models** (E06): 31 activation records, **19 passed** (was 18; recount from the registry).
- **Local CPU (session only):** granite-4.0-h-micro, SmolLM3-3B, Qwen3-4B, Qwen2.5-Coder-7B, granite-3.3-8b, internlm3-8b, Qwen3.5-9B, Mistral-Nemo; speech Kokoro-82M, piper, faster-whisper. 2.4–11.6 tok/s [M, from F1 records; not re-measured].
- **Kaggle GPU (2× T4):** Phi-4-reasoning, R1-Distill-Qwen-32B, Mistral-Small-3.1-24B, Devstral-Small-2-24B (0.1 tok/s), Qwen3-Coder-30B-A3B (27.6 tok/s), Sage-Evolve-35B (52.4 tok/s), FLUX.2-klein, Z-Image-Turbo; VL observers Qwen3-VL-8B and Qwen2.5-VL-7B (vision 2 of 3).
- **Recruit queue:** 30 entries; 7 never tested.
- **Hive-trained:** the apprentice, v3 (LoRA on SmolLM3-3B).
- **Lab-made:** lab-001 broken. lab-002 session 1 **complete on Kaggle but uncollected** (E09 status check 07:00 UTC).
- **Seats** (ledger): 3 observers (two VL models and the apprentice) and the seat holders listed in E06.

**Roles added on 2026-12-12** [F]:

| Role | Holders | Basis |
|---|---|---|
| Verified checkers | groq gpt-oss-20b, groq qwen3.8-27b | 24 objective cases, ≥0.85 accuracy, ≤1 flawed approval; valid 14 days |
| Compute coordinators | gemini-3.1-flash-lite, groq gpt-oss-20b; stand-in Nemotron Ultra | 12 known-answer planning cases, 12 of 12 |

**Capabilities by kind:**
- **Text, reasoning and code:** many members.
- **Images:** FLUX.2-klein and Z-Image-Turbo on Kaggle (slow).
- **Vision:** Gemini members; the local VL observers are below threshold.
- **Speech:** piper, Kokoro, faster-whisper, Gemini TTS.
- **Video and 3D:** none.
- **Embeddings:** a local Qwen3 embedding model and Gemini.
- **Tool use:** only Manus has real tool autonomy; the hive's own code calls tools for the members.

**Duplicates** [F]:
- 18 Gemini identifiers from one family.
- Two gpt-oss sizes from one family.
- Flint listed twice.
- The checker and coordinator rules count *families* (`reliability.family()`), which fixes this for those roles only. The planner still counts providers.

**Licensing and privacy:** unchanged from F1.
- Open-weight members are mostly Apache-2.0 or MIT.
- Gemma, Nemotron and LFM are used through APIs only.
- Gemini, Claude and Manus outputs are excluded from training.
- Free-tier data use by providers was not checked [U].

## Section 3. Complete hive architecture

Diagram: **B §3**. The flow as implemented [F]:

1. **Entry.** Five sources:
   - the phone inbox (relay, 0 requests applied in the last 2 passes);
   - Claude sessions (CLI);
   - the feeder, which created tasks #15–#19 at 06:11 (#504–#508);
   - eval problems (9 logged);
   - the two schedules.
2. **Interpretation.** Typed jobs only; there is no natural-language router.
3. **Assignment.**
   - The planner fills roles by status, limits and rests.
   - The work queue picks the best member of the division with quota left. Tonight Gemini 3.8 flash was out of quota, so Groq gpt-oss-120b took over within seconds: tasks #8 and #12 show the fallback (E04).
   - The coordinators now plan splits for large tasks. No real task has used a split yet.
   - **New: preflight** checks time against measured cost before a job starts (teacher try-out only).
4. **Communication.** Code pastes one member's output into the next member's prompt. No direct agent-to-agent channel; calls are stateless.
5. **Shared memory.** Ledger, semantic memory (no new document since 2026-12-11 17:02), registries, team memory (3 days).
6. **Decisions.**
   - Council debate and synthesis; BADE vote; work review chain.
   - Then final approval by Claude or the creator. **New:** an autonomous path (Manus plus 2 verified checkers of different families, any split escalates), which **cannot run today** (finding 4).
7. **Disagreements.** Dissent records (3 disagreement entries in the ledger). Scoring needs final outcomes, which are rare. The feeder opened task #16 to address this.
8. **Failure handling.**
   - Limit errors rest a member, and the task falls back to another member.
   - Runner exceptions are caught per step and logged: the lab step errored on both passes, and the runner still finished "ok".
   - **No alert** for a skipped or late pass, or for a step that errors on every pass.
9. **Resuming.** JSON state per task, lab and teacher job; the Manus duty keeps one pending task.
10. **Results.** Registries (git), the ledger (backed up to HF after each pass), team memory.
11. **Learning from work.** Observer lessons for the apprentice, member promotion, learned limits, eval problems fed back into tasks. Teachers' lessons are not running.

**Bottlenecks and single points of failure:**
- (a) Approval: 15 tasks plus 2 upgrades wait.
- (b) The writer lock and the fork risk: a session that writes without the lock forks the ledger. This happened tonight; it is repaired by grafting, but not prevented by code.
- (c) The single GitHub runner. It is late by up to 1 h 45 min.
- (d) The session disk, for local models.
- (e) Gemini concentration.
- (f) Missing runner secrets: Kaggle and Manus.
- (g) Context cuts for small members.

## Section 4. AI council and collaboration audit

| Question | Finding |
|---|---|
| 1. Independent analysis? | **[F] Yes:** parallel first answers. The new checkers are also asked separately, without seeing each other. |
| 2. Can models disagree? | **[F] Yes.** Dissent is recorded; an autonomous review escalates on any split. |
| 3. Competing solutions? | **[F] Yes, in BADE.** The work queue has one author per round. |
| 4. Can a model challenge another's conclusions? | **[F] Yes,** through review verdicts. |
| 5. Evidence checked independently? | **[F] Partly.** Code is checked by tests; checker qualification is code-graded. Text claims in work tasks are not fact-checked. |
| 6. Can the council reject weak work? | **[F] In principle, yes.** In practice Claude did all the rejecting: 2 of 4 upgrades denied, 0 merged. The hive's own reviewers have approved everything they finished tonight. All 15 waiting tasks passed their chains; whether any is good is unverified. |
| 7. Several contributors per solution? | **[F] Yes.** 49 contribution entries. |
| 8. Is the output improved by collaboration? | **[M] Not demonstrated.** Tonight's test: majority vote 90.9% vs average member 75.2%; the best single member is also 90.9%, on 11 questions. Burst: hive = single agents (25/25). Task #1: hive reviewers missed the substantive problems (#283). |
| 9. Same model behind several "independent" reviewers? | **[F] Risk present** in work chains. Groq gpt-oss-120b authored most of tonight's tasks, and several reviewers in a chain can share a family. Fixed for checkers (one per family) but not for review chains. |
| 10. Is the final decision traceable? | **[F] Yes,** through the ledger. |
| 11. Is Manus an independent auditor? | **[F] Built, not achieved.** Attempt 1 failed for credits. It is designed to work from a redacted snapshot without Claude's audits, then be compared. |

**Weaknesses** [O]:
- Self-approval: Claude still builds, tests and approves.
- The checker pool is only 2 models (2 families) on one provider.
- The consensus check for checkers is "pending" because only 3 joint Claude-and-Manus verdicts exist (5 needed).
- A synthesis written by one model can bury a minority view.

## Section 5. Memory and knowledge system audit

| System | Status | Fresh findings |
|---|---|---|
| Ledger | VERIFIED | 525 entries off-site; chain and integrity ok.<br>**Forked tonight; grafted** (finding 6).<br>Off-site lag is now small: the runner backs up every pass, and the newest backup is 06:24 UTC.<br>The session copy is 23 entries behind (it is not the writer). |
| Semantic memory | PARTIAL | 339 docs, 2,990 chunks and vectors; **unchanged since 2026-12-11 17:02** (no writes in 14 h). Retrieval accuracy never measured. `links` 0. |
| Agent memory | PLANNED ONLY | Stateless calls. Study notes are empty (no teachers). |
| Project and team memory | PARTIAL | team-memory: 3 days; the runner refreshes it each pass (35 records). |
| Conversation history | PARTIAL | `.memory/council/`: 3 live files plus 11 pre-restore copies. Phone chat is on the Space [U]. |
| Gemini tiers | PARTIAL | 322 docs, unchanged. |
| Compression / expiry | none | Side copies accumulate: 9 `backups.sqlite.before-sync-*` files and council `before-restore-*` copies. |
| Backup | VERIFIED (improved) | 4 backups, all restore-checked, in the 06:11 pass. |
| Recovery | VERIFIED once | Rehearsal 3 (#412). Not repeated. |

**Lost or at risk:**
- The session-only model files.
- Uncommitted work: the continuity check found 33 uncommitted changes at 06:24 on the runner machine; they were committed in 84f7c2d.
- Context beyond each window.

**Retrieval of lessons:** never measured [U].

## Section 6. Actual learning and intelligence development

Full report: **D-TRAINING-AND-LEARNING.md**.

- **A. Weights:** none demonstrated.
  - Apprentice v3: 7 SFT examples and 6 preference pairs; trained 6.8 min on a Kaggle T4.
  - Test 1: tied, 11/12 vs 11/12. Test 2: 8/12 vs 10/12, i.e. lower, but within noise.
  - lab-001 broken; lab-002 uncollected.
- **B. Prompts:** the approved reviewer guide.
- **C. Memory:** unmeasured.
- **D. Software and orchestration:** most progress, including tonight's checkers, preflight, coordinators and fork join.
- **E. Collaboration:** no measured gain.
- **F. Not yet shown:** any weight gain; any teacher effect; any lab merge beating its parents; autonomous final review; checker usefulness on real reviews (no canary has run yet).

**What genuine improvement needs** [O]:
- Hundreds or more verified examples. The generators exist; the 15 waiting tasks include #8 (held-out test set) and #9 (legal training data).
- Larger test samples per model (12 questions cannot separate models).
- A fixed held-out set.
- Several runs before any verdict.
- Kaggle GPU time, all of it unused this week.

## Section 7. Training, research and development labs

| Environment | Status | Fresh notes |
|---|---|---|
| `lab/scratch_model` | PLANNED ONLY | README only. |
| AI lab (`hive/lab.py`) | DEVELOPMENT IN PROGRESS, blocked | lab-002 session 1 finished on Kaggle (status "complete") but the runner gets **HTTP 401 from Kaggle** on every pass, so it is never collected. Trials need 5 sessions over ≥5 days, and the schedule is stalled. |
| Apprentice training | PARTIAL | v1 and v2 errored; v3 complete. No v4. |
| Kaggle kernels | VERIFIED | 26 kernels. |
| Evals harness | VERIFIED for scheduling; PARTIAL for statistical power | 2 runs. |
| Teachers | FAILED twice | 2 try-outs: 1 withdrawn, 1 inconclusive. 0 teachers. |
| Sandboxes | PARTIAL | Unchanged from F1: subprocess limits for code grading; Kaggle machines hold no tokens. |

**Can experiments damage production?** [O] Low risk. The same note as F1 applies, with one addition: the checker test once wrote into the real registry from a unit test. That is fixed, and was found and removed tonight.

## Section 8. Hardware, compute and resources

Full report: **E-INFRASTRUCTURE.md**.

| Resource | Capacity | Use now [M] | Cost |
|---|---|---|---|
| Session container | 4 CPU, 16.9 GB, 8.2 GB disk free | Local models, development | none (temporary) |
| GitHub runner machine | 2 CPU, 8.3 GB, 14.7 GB free | Each pass | free |
| GitHub minutes | 2,000/month; runner budget 1,250; shared cap 1,800 | Runner 50 min in 11 runs; tests 46.1 min in 2 runs | free |
| Kaggle | 30 GPU h/week | 30.0 left (0 used this week); renews 2026-12-19; pay-to-scale off | free |
| HF | 100 GB private | 0.16 GB | free |
| Gemini / Groq / OpenRouter | free daily caps | 6 Gemini/OpenRouter members resting tonight | free |
| Manus | 300 credits shown (refresh); 57 spent today (55 on the failed audit) | – | credits; auto top-up said to be off [U] |

**Optimisation** [F]:
- New: preflight (time fit) and coordinators (splits). Both are barely used.
- Still missing: a response cache, difficulty routing, and a measured cost log (empty).

## Section 9. Capability audit

See **C-CAPABILITY-MATRIX.md** (30 capabilities).

## Section 10. Autonomy and permissions

See **F-SECURITY-PERMISSIONS.md**.

- **Without a human, verified tonight:**
  - call free APIs;
  - do work tasks;
  - test checker candidates;
  - back up and restore-check;
  - push to the working branch;
  - publish to the private Space.
- **Built but blocked:** Kaggle lab collection (401); Manus review and audit (invalid key, no spendable credits); autonomous final review (too few checker families).
- **Needs approval:** final approval of work and upgrades (except an autonomous review settled for a work task); spending; publishing apps; permissions; seats.

## Section 11. Security and data protection

See **F**.

- **Secrets:** no secrets in tracked files. The one pattern hit is a fake key in a guard-rail test (`tests/test_upgrades.py:84`).
- **Repository settings:** the secret names in GitHub cannot be listed through this session's proxy [U]. The working branch cannot be protected on this plan (HTTP 403).
- **What leaves for Manus:** a redacted zip (names and secret patterns removed; the audits excluded).
- **Ledger exposure:** the ledger itself contains the Kaggle account name inside error messages (#481, #515). It is private, but it would leak if the ledger were ever published unredacted.

## Section 12. Performance and reliability [M]

| Metric | Value |
|---|---|
| Runner scheduled passes | 7 total: 2 ok with work, 3 skipped (lock), 2 failed. **Last 2 ok.** Start delay: 0–1 h 45 min. |
| Work done unattended | 10 tasks in 2 passes (13 and 14.5 min per pass). |
| Tests | 2 of 2 ok; 21.5 and 24 min; 11 of 25 members per run (rotation). |
| Test API failures (tonight) | lfm-3-1.7b 1/1 failed; gemini-3.7-flash 1/2 failed, 6 unreached; qwen3.8-27b 18 unreached (free limits). |
| Checker tests | 6 candidates: 2 verified. 1 measured mostly unavailable (25 of 27). |
| Coordinator test | 4 of 6 scored 12/12. qwen 6/12 (rate limits). gemini-3.8-flash 0 (quota). |
| Teacher try-out | 23 of 40 in 45 min; preflight later showed it needed about 91 min. |
| Android builds | 13 of 20. |
| Manus | 1 of 1 audit attempts failed (55 credits). |
| Cost | $0 money. Manus credits 57 today. |
| Memory retrieval accuracy | not measured [U]. |

## Section 13. Existing tests and experiments

Full table: **G §3**. New since F1:
- the checker qualification (6 runs);
- the coordinator test (6 models);
- the first scheduled training test;
- Manus audit attempt 1 (failed);
- the graft unit test, plus 2 real-ledger tests.

Test rules and fingerprints were not changed by this audit [F].

## Section 14. Unused resources and missed opportunities

Ranked in **I §1**. Top items:
1. Add the Kaggle and Manus secrets to GitHub. Zero cost; unblocks the lab and Manus.
2. Clear the 15-task approval queue, or qualify a third checker family so that autonomous review can run.
3. Use the 30 unused Kaggle GPU hours (apprentice v4 with generator data).
4. Count "unavailable" as "not tested" in checker tests.
5. Log real job costs so preflight stops relying on seeds.
6. Raise test sample sizes for the apprentice.
7. Refresh the 3-day-old pool check.

## Section 15. Failure analysis and technical debt

See **G**.

## Section 16. Independent council review

See **H-COUNCIL-ASSESSMENT.md**: 8 reviewers, done in this audit.

## Section 17. Master improvement roadmap

See **I-ROADMAP.md**. Nothing was implemented during this audit.

## Section 18. Deliverables

A–J are in this folder. The index is `00-INDEX.md`; a plain-text combined copy is `FULL-AUDIT-COPY-PASTE.txt`.
