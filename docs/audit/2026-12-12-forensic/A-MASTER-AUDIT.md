# A. The Hive: complete master audit

- **Audit ID:** HIVE-AUDIT-2026-12-12-F1
- **Time of inspection:** 2026-12-12, 00:45–01:30 UTC
- **System version:** git `f019e73` plus the tryout result commit `40bf9b2` on the working branch `ccr-8f4846f1-u3sjcf`
- **Auditor:** the development agent ("Claude"). The auditor built most of what is audited, so this is not an independent audit. Section 16 adds reviews by other models; external reviewers should treat this report as a self-report backed by evidence files.
- **Rules followed:** nothing was changed, repaired, retrained or reconfigured. The running experiments were left running: lab session lab-002-s1 on Kaggle, and the teacher tryout, which finished during the audit. No money was spent and no credentials or personal details are reproduced; account names are shown as `<owner>`. The only writes were this audit folder and evidence files. The full test suite was run; it writes nothing to the registries (checked with `git status`).

## How to read this report

**Status labels**

| Label | Meaning |
|---|---|
| VERIFIED OPERATIONAL | Works, with evidence of real use |
| PARTIALLY OPERATIONAL | Some parts work, others don't or haven't run |
| INSTALLED BUT UNTESTED | Built, never run for real |
| DEVELOPMENT IN PROGRESS | Being built or tested now |
| PLANNED ONLY | Described but not built |
| FAILED | Tried and didn't work |
| UNAVAILABLE | Not reachable |
| UNKNOWN / UNVERIFIED | Couldn't be checked |

**Kinds of statement**
- **[F]** Verified fact, with evidence.
- **[M]** Measured value.
- **[E]** Estimate.
- **[O]** Opinion of the auditor.
- **[U]** Unknown or not inspectable.

**Evidence files** are in `evidence/` and the machine-readable inventory is in `J-machine-readable/`. "Ledger #N" refers to entry N of the hash-chained ledger `.memory/ledger.sqlite`. It had 474 entries at audit time, and its chain verified OK (E03).

---

## The most important findings first

These are a summary for orientation; the full detail is in the sections below.

1. **[F] The "always-on" hive has never done unattended work.**
   - Evidence: E05, the logs of all 9 runner passes.
   - 4 were started by hand. Across them, one work task was done (the pass of 2026-12-11 00:14).
   - 3 scheduled passes did nothing, because a Claude session held the writer lock for hours.
   - The last 2 failed: a file path recorded on another machine was unreadable (`PermissionError` under `/root/models`). A fix was committed at 21:41 UTC, after the last failure, and has not run yet.
   - The pass due at 00:47 UTC had not started when inspected at 01:00 UTC. GitHub was running the schedule late.
   - Everything the hive has produced so far was done inside Claude-attended sessions.
2. **[F] The off-site copy of the ledger lagged badly.**
   - From 2026-12-11 06:41 to 2026-12-12 00:44 the remote backup held 354 entries, while the session container held up to 470.
   - About 116 entries existed only on a temporary machine for about 18 hours. A container restart did happen during this period (at about 00:44 UTC); the data survived.
   - Cause: backups run only from the runner (blocked or failing) or by hand.
3. **[M] There is no demonstrated improvement of any model's weights.**
   - The only trained model, the apprentice (LoRA v3 on SmolLM3-3B, 7 SFT examples and 6 preference pairs), scored exactly the same as its untrained foundation: 78.5 vs 78.5 on the one test run.
   - Every improvement so far is in software, prompts, orchestration and process (types B, D and E in section 6).
4. **[F] Local models exist only on the session container's disk.**
   - 11 "local" members, 41 GB in `/root/models`.
   - The GitHub runner cannot use them, so they take part only while a Claude session is running.
   - The disk was 89% full (8.4 GB free) [M].
5. **[F] Many systems are new and barely exercised.**
   - Built in the last 24 hours with unit tests and at most 1–2 live runs: the 3-a-day tests (1 manual run), teachers (2 tryouts, no teacher assigned), the AI lab (1 failed merge, 1 running), the compute coordinators (never run live), the identity vault (not deployed).
6. **[F] Independence is limited.**
   - Claude builds the system, writes the tests, runs the sessions, approves work and writes this audit.
   - Hive reviewers missed every substantive problem in the one fully reviewed task (ledger #283).
   - Many "independent" members are variants from the same provider families (18 Gemini models pass the pool check).
7. **[M] The code base is healthy for its age.**
   - 284 tests pass, 1 is skipped (E10), taking 3 min 21 s.
   - 68 Python modules, 17,978 lines.
   - 119 lint findings remain (ruff).
   - The ledger hash chain and SQLite integrity verify.

---

## Section 1. Complete system inventory

The full table of 42 components, each with purpose, status, location, dependencies, connections, resources, limitations, testing and role, is in **B-COMPONENT-INVENTORY.md** and `J-machine-readable/inventory.json` (components C01–C42). The architecture by layer:

| Layer | Components (status) |
|---|---|
| Code and hosting | Private GitHub repository C01 (VERIFIED). 4 workflows: runner C02 (FAILED as an unattended worker), tests C03 (PARTIAL), teachers C04 (PARTIAL), Android build C05 (VERIFIED). |
| Backend | Python package `hive/` (52 modules), `memory/` (7), `storage/` (6), `scripts/recover.py`. No server process runs permanently; everything is batch jobs started by GitHub Actions or a Claude session. |
| Frontend / UI | Phone web app on a private HF Space C22 (VERIFIED, RUNNING). Android widget C24 (VERIFIED in CI). Public invite page C25. Identity vault UI C26 (not deployed). |
| Admin interfaces | The command line (`python -m hive …`, `python -m memory …`). The phone inbox C28. GitHub Actions manual runs. There is no web admin console. |
| Databases | SQLite files in `.memory/`: ledger (474 entries), memory (339 documents, 2,990 chunks and vectors), originals (338 objects), backups (84 objects), gemini-state (322 docs), manus (spend log, 10 rows), relay (12). Plus JSON registries in `registry/` (3.3 MB). |
| File storage | Local `.memory/` (136 MB). HF private datasets `<owner>/youeye-storage` (537 files, about 60 MB, mostly the apprentice adapter) and `<owner>/youeye-backups` (280 files, about 120 MB). `/root/models` (41 GB, session only). |
| Cloud infrastructure | GitHub Actions (2,000 free minutes a month). Hugging Face (datasets, 2 Spaces). Kaggle (30 GPU hours a week, plus CPU sessions). Free model APIs: Gemini, Groq, OpenRouter. Manus (credits). ntfy (push alerts). |
| Local infrastructure | The Claude session container: 4 CPUs, about 16 GB RAM, 8.4 GB free disk, no GPU [M]. It is temporary and was restarted during the audit. |
| AI orchestration | Planner C17, council C13, BADE C14, work queue C11, upgrades C16, coordinators C18, divisions and seats C31, dissent C32, trials C33. |
| Agent frameworks | In-house, no third-party agent framework. Providers through official SDKs (google-genai, OpenAI-compatible HTTP), llama-cpp-python for GGUF, Kaggle kernels for GPU. |
| Testing environments | pytest suite (47 test files), Playwright with Chromium, emulator phone tests in CI, the evals harness C03, sandboxed code grading (subprocess with limits). |
| Production / experimental | No separate production environment. "Production" is the working branch plus the HF Space. Experiments run in Kaggle kernels (lab, apprentice training, activation tests) and in the scratch area of the session. |
| Background processes | None run permanently. Scheduled: runner every 4 h (cron `47 */4`), tests at 06:02, 14:02 and 22:02 Central. Lab jobs on Kaggle run up to 6 h after being started. |
| Scheduled tasks | The two workflow schedules above, plus reminders created by Claude in its own session platform (not part of the hive). |
| Monitoring | Resource probes C29, the compute status of the coordinators C18 (not yet run), the eval scoreboard, ntfy alerts, team memory. No uptime monitoring of the runner itself: the failures in finding 1 raised no alert. |
| Logging | Ledger (canonical), GitHub Actions logs, Kaggle kernel logs, registry JSON files, `team-memory/`. |
| Security | Spending guards C41, writer lock C10, protected paths in self-upgrades, secrets only in GitHub secrets or the session proxy, the identity vault design C26. |
| Backup and recovery | C08 backups with restore checks, C09 code mirror, `scripts/recover.py` (rehearsal 3 passed, ledger #412), the backup guard C42 (not inspectable). |
| Internal communication | Function calls inside one process. Relay messages to the phone. No message bus. |

**[F] Components that exist but are not used:**
- The swarm controller, think tank, QA, repair and drill pipeline (C37), last used 2026-12-09.
- The scratch model lab (C20, a README only).
- The `links` table in memory (0 rows).
- The branch `youeye-storage-selftest`.
- The teachers' daily lessons, which don't run because no teachers are assigned.

**[F] Components used but not properly documented:**
- The writer lock's effect on the runner. No document says that a session starves the runner.
- The fact that local members exist only on the session disk.
- The pass-through of Groq, OpenRouter, HF, Kaggle and Manus keys by the session proxy. Code calls these "proxy" key sources, but they are not in the component docs.

## Section 2. Complete AI model and agent inventory

The full per-model data is in `J-machine-readable/inventory.json` (`local_and_kaggle_models`, `cloud_pool`, `members`). The structured view per model is in **B-COMPONENT-INVENTORY.md §2**.

**Cloud models** (verified pool, last full check 2026-12-10; E07): 97 model identifiers checked.

| Provider | Passed | Other results | Text models | Free limits |
|---|---|---|---|---|
| Gemini (Google AI Studio free tier) | 18 | 21 not free, 24 skipped (agents, live audio, image), 5 unavailable, 1 failed, 1 quota, 1 busy | e.g. gemini-3.8-flash, 3.5-flash, flash-lite variants; also 3 embedding and 4 speech models pass | about 100 requests a day assumed per model [E], tightened as limits are hit |
| Groq (free) | 4: gpt-oss-120b, gpt-oss-20b, qwen3.8-27b, allam-2-7b | – | 4 | about 1,000 requests a day each; per-request token caps measured from headers, e.g. allam 6,000 tokens [M] |
| OpenRouter (free models; account credit limit 0) | 8 | 3 quota, 1 failed | e.g. Nemotron 3 Ultra / Nano / Lightning / Super, LFM-3 1.7B, Muse Ember, Flint v1.1 | about 50 requests a day shared by all free models [E] |
| Mistral | 0 | 10 need a paid plan | – | excluded (paid) |
| Anthropic (Claude) | – | – | – | not a hive member: the development agent and a senior reviewer. Its outputs are never training data. |
| Manus | – | – | – | agent API, senior reviewer only. Credits [M]: 353 free; allowance 300 today, 2 spent (the Burst test). |
| Cerebras | – | – | – | excluded (card required) |

**Self-run models** (activation records, E06): 31 records, 18 passed and 13 failed.
- **Local CPU, session container only:** 11 members. Text: granite-4.0-h-micro, SmolLM3-3B, Qwen3-4B, Qwen2.5-Coder-7B, granite-3.3-8b, internlm3-8b, Qwen3.5-9B, Mistral-Nemo. Speech: Kokoro-82M, piper, faster-whisper. Text speed ranges from 2.4 tok/s (Mistral-Nemo, 11.7 GB RAM) to 11.6 tok/s (SmolLM3, 4.1 GB) [M].
- **Kaggle GPU (2× T4, 4-bit or GGUF):** 10 members. Phi-4-reasoning, DeepSeek-R1-Distill-Qwen-32B, Mistral-Small-3.1-24B, Devstral-Small-2-24B (0.1 tok/s, practically unusable), Qwen3-Coder-30B-A3B (27.6 tok/s), Sage-Evolve-35B (52.4 tok/s), FLUX.2-klein (images), Z-Image-Turbo (images, 351 s per image), plus the observers Qwen3-VL-8B and Qwen2.5-VL-7B, which failed vision 2 of 3.
- **Failed:** Phi-4-mini, OLMo-2-1B, SmolLM2-135M, Olmo-3-7B (2 of 3 tests each). Ministral-3-14B (load error). phi-4 (timeout). Qwen3-Next-80B (read-only file system on Kaggle). Z-Image (0 of 3). Mamba-Codestral and granite-8b-code (no trusted GGUF).
- **Hive-trained:** the apprentice (LoRA v3 on SmolLM3-3B).
- **Lab-made:** lab-001 (FAILED, unreadable output), lab-002 (session 1 running).

**Capabilities by kind** [F]:

| Kind | What is available |
|---|---|
| Text, reasoning, code | Many members |
| Images | FLUX.2-klein, Z-Image-Turbo (Kaggle; slow). Gemini image models are not free. |
| Image analysis (vision) | Gemini members (multimodal); local VL observers below threshold |
| Speech | piper and Kokoro (voice out), faster-whisper (speech in), Gemini TTS (2 pass) |
| Video, 3D | None tested. No video or 3D model is in the hive. |
| Embeddings | Qwen3-embedding-0.6B (local file), 3 Gemini embedding models |
| Tool use / autonomy | Members do not call tools themselves. The orchestration code calls them. The only agent with real tool autonomy is Manus (external, paid credits), used only for review. |

**Licensing** [F]:
- Open-weight members are mostly Apache-2.0 or MIT: Qwen, Mistral, granite, SmolLM3, DeepSeek distills, Phi (MIT).
- Gemma, Nemotron and LFM carry restricted licences and are used only through APIs.
- Gemini, Claude and Manus outputs are excluded from training by rule, labelled in `memory/knowledge.py`.

**Data privacy** [F]: everything sent to Gemini, Groq, OpenRouter and Manus leaves the system under each provider's terms. Free tiers may use inputs for training (provider policy, not checked here) [U].

**Duplicates and redundancy** [F]:
- 18 Gemini identifiers pass, but many are aliases or minor versions (e.g. `gemini-flash-latest`, `gemini-3.5-flash`, `gemini-3.7-flash`, `gemini-3.8-flash`, flash-lite and preview variants). Counted as independent minds they overstate diversity.
- Flint appears twice (`flint-v1.1:free` and `~flint-latest:free`).
- Several members are reachable both as a local GGUF and through Kaggle.

**Available but not connected** [F]:
- The 18 untested recruits in the queue.
- Kaggle-only open models that could serve as teachers or judges.
- Local VL models for vision work.

## Section 3. Complete hive architecture

See the diagram in **B-COMPONENT-INVENTORY.md §3**. The flow as implemented [F]:

1. **Entry.** Requests come from: the creator through the phone (relay → inbox); Claude in a session (CLI); the feeder, which generates improvement tasks; the eval problems, which become tasks via the feeder; and the runner schedule.
2. **Interpretation.** No natural-language router. Each entry point creates a typed job: a work task (`registry/work`), a council question, a BADE spec, an upgrade proposal or a test run.
3. **Assignment.**
   - The planner (C17) checks each member's status, limits, rests and credits, and fills roles. Distinct providers come first, and 20% of seats are filled at random so that newer members get chances.
   - The work queue picks the best member of the task's division with quota left (proven members first).
   - For large tasks the coordinators (C18) were added on 2026-12-12 but have not run.
4. **Agent communication.** Indirect only. Text produced by one member is pasted into the next member's prompt, by code. Members never talk to each other directly and keep no state between calls.
5. **Information transfer.** Prompts are built by `hive/fit.py`, which gives each member as much material as fits its limits, with fair shares and marked cuts. Context limits therefore cut information for small-context members [F].
6. **Shared memory.** The ledger (decisions and evidence), semantic memory (retrieval for council and research), the registries and team memory. There is no per-agent memory; each call is stateless.
7. **Decisions.**
   - Council: independent answers → observer notes → debate rounds until a verdict or no movement → synthesis.
   - BADE: a council vote chooses between builds.
   - Work: the review chain, then Claude or the creator approves.
   - Self-upgrades: the full test suite, peer review, then Claude approves.
8. **Disagreements.** Kept as dissent records (2 so far). The planner can weight judges by whose calls held up, but there is too little data to matter yet.
9. **Final answers.** The council synthesis; or the last improved version in a work chain; or the integrated BADE build.
10. **Output review.** In-division peers, checker divisions, an open-floor critic, then final review by Claude, with Manus for some.
11. **Failure handling.** Limit errors rest a member until its limit resets. Tasks become `waiting_for_quota`. BADE integration failures become feeder tasks. Runner exceptions end the run: there is no partial-run recovery and no alert.
12. **Resuming.** Tasks persist as JSON and resume on the next run. Lab and teacher jobs keep pending-state files.
13. **Storage of results.** Registries (git), the ledger (SQLite, backed up to HF), team memory, docs.
14. **Learning from work.** Observer notes become apprentice lessons. Contributions and approvals move members from probation to proven. Learned limits. The eval problems feed the feeder. Teachers' lessons are built but not running.

**Bottlenecks and single points of failure** [F/O]:
- (a) **Claude is the approver.** Final approval of every task and upgrade waits on Claude or the creator: 5 tasks and 2 upgrades are waiting.
- (b) **The writer lock** lets a session starve the runner.
- (c) **One runner on GitHub Actions.** Its free-minute budget is shared with the tests; a failure there stops everything unattended.
- (d) **The session container** holds the local models and, between backups, the newest ledger entries.
- (e) **Provider concentration.** Gemini (one account) supplies most text members.
- (f) **Small daily caps.** OpenRouter's shared 50 requests a day.
- (g) **Context cuts** for small members.
- (h) **Information loss.** Text passed by copy-paste between members: no structured hand-off format apart from reviews (VERDICT/NOTES).

## Section 4. AI council and collaboration audit

Evidence: ledger "Hive question" entries (7), contribution entries (49), dissent records (2), the BADE selections, readiness #283 and the Burst result #471.

| Question | Finding |
|---|---|
| 1. Independent analysis? | **[F] Yes, structurally.** First-round answers are produced in parallel without seeing each other (council.py). |
| 2. Can models disagree? | **[F] Yes.** Debate rounds keep positions; dissent is recorded (2 records). |
| 3. Genuinely competing solutions? | **[F] Yes in BADE** (two teams, opposite ends). In the work queue there is one author per round. |
| 4. Can a model challenge another's conclusions? | **[F] Yes.** Reviewers return VERDICT approve, changes or reject, and may replace the work. |
| 5. Is evidence checked independently? | **[F] Partly.** Code is checked by tests the members did not write (BADE contract tests; sealed hidden tests for Burst). Text claims are not fact-checked except by research observers. Research use is unmeasured [U]. |
| 6. Can the council reject weak proposals? | **[F] Yes in principle**, but in practice humans and Claude did the rejecting. 2 of 4 upgrades were denied by Claude, not the hive. |
| 7. Do several models contribute to one final solution? | **[F] Yes.** Contributions are credited in the ledger (49). |
| 8. Is the output improved by collaboration? | **[M] Not demonstrated.** In the one fully measured case (work task #1) hive reviewers missed every substantive problem; Manus and Claude found them (#283). Burst: the hive tied with single agents (25/25 each), so collaboration showed no measurable gain. Evals: majority vote 100% vs average member 80.7% on one run (small sample). |
| 9. Same model influencing several "independent" reviewers? | **[F] Risk present.** Several Gemini variants can sit in one chain. The planner prefers distinct providers, but provider ≠ model family is not enforced for Gemini variants, and two Groq members are both gpt-oss. |
| 10. Is the final decision traceable? | **[F] Yes.** The ledger records author, reviewers, votes and the approver; team memory shows the chain. |

**Hierarchy and permissions** [F]:
- Seats (vote) and observers (notes only; the apprentice and VL models).
- Divisions with proven and probation members.
- Senior final review (Claude plus Manus).
- The creator holds final authority.
- Consensus mechanism: debate until a verdict or no movement, then synthesis. Votes are counted only in BADE selection.

**Weaknesses** [O]:
- Self-approval risk: Claude builds, reviews and approves.
- Groupthink risk from same-family members.
- Weak reviewers (#283).
- Synthesis by one model can override minority views.
- The independent evaluation council (trial criteria #396) included Manus and three cloud models, but no independently graded trial verdict exists yet.

## Section 5. Memory and knowledge system audit

| System | Status | Findings |
|---|---|---|
| Persistent ledger | VERIFIED | 474 entries; hash chain and integrity OK. Append-only by design. Off-site lag of about 18 h (finding 2). |
| Short-term memory | – | None beyond the prompt of each call. Stateless calls. |
| Long-term / shared semantic memory | PARTIAL | 339 documents, 2,990 chunks, 2,990 vectors, full-text index. Last write 2026-12-11 17:02. Retrieval accuracy never measured. Embeddings need a local model file or Gemini. `links` table unused (0). Access log 349 rows. |
| Agent-specific memory | PLANNED ONLY / none | Members keep nothing between calls. Study notes per member (teachers) are built but empty, because no teachers are assigned. |
| Project memory | PARTIAL | Registries per subsystem. 4 project folders from the old pipeline. `team-memory/` daily audit (2 days). |
| Conversation history | PARTIAL | Council transcripts are in `.memory/council/` (11 files including pre-restore copies) and in the ledger. Phone chat history lives on the HF Space side [U]. |
| Knowledge base | PARTIAL | `memory/knowledge.py` labels what may be trained on. Used by the apprentice. |
| Gemini memory tiers | PARTIAL | 322 docs staged in Gemini file stores, last 2026-12-11 02:32. Unmeasured. |
| Vector database | VERIFIED (as SQLite vectors) | No external vector DB. |
| Compression / expiration | none | No summarisation or expiry. Pre-restore copies accumulate (`*.before-restore-*`, `*.before-sync-*`, 8 copies of backups.sqlite). |
| Backup | PARTIAL | Works when run (E08, restore checks). Runs too rarely (finding 2). |
| Recovery | VERIFIED once | Rehearsal 3 rebuilt code, dependencies, memory and ledger from backups without GitHub (#412). |

**What gets lost** [F]:
- Anything on the session container that isn't backed up before the container is reclaimed.
- Local model files: re-downloadable, 41 GB.
- Context beyond each member's window: cut with markers by `fit.py`.

**Inaccessible to other agents** [F]: the Kaggle members don't see memory; jobs are given the material directly.

**Retrieval of lessons** [U]: never measured. No test asks a member to recall a lesson from memory. The "memory" category in evals tests in-prompt recall, not the memory system.

**Persistence across model replacement** [F]: knowledge is in the ledger and memory, not in model weights, so it survives model swaps. Retrieval quality after a swap of the embedding model is untested.

## Section 6. Actual learning and intelligence development

See **D-TRAINING-AND-LEARNING.md** for the full report. In summary:

**A. Model-weight improvements.** None demonstrated.

| Model | Attempts | Data | Result |
|---|---|---|---|
| Apprentice (QLoRA SFT + DPO on SmolLM3-3B, Kaggle T4) | 3 (v1 error, 2.0 min; v2 error, 4.7 min; v3 complete, 6.8 min) | 9 lessons → 7 SFT examples and 6 preference pairs | Train loss SFT 2.09, DPO 0.53. Eval 2026-12-11: apprentice 78.5 = untrained foundation 78.5 [M], so **no measurable effect**. Generalisation and persistence: not applicable, since there is no effect. |
| Lab merges | lab-001 failed (unreadable output); lab-002 running | – | No result yet |
| Scratch model | none (README only) | – | – |

**B. Prompts and instructions.**
- The reviewer guide (work task #1) was approved and is used in review prompts.
- Study notes are built but none exist yet.
- Prompt changes are tracked in eval reports as "prompt" changes.

**C. Memory and retrieval.** Semantic memory and Gemini tiers exist; their effect on quality is unmeasured.

**D. Software and orchestration.** Almost all progress is here: planner, divisions, BADE, upgrades, final review, coordinators, evals, lab.

**E. Collaboration between existing models.** Exists. Measured gain over single models: not shown (section 4, item 8).

**F. Not yet demonstrated.** Weight learning; teacher effect; lab merges that beat their parents; unattended autonomy; reviewer quality.

**What genuine, repeatable improvement needs** [O]:
- Far more training data with verified labels. Code-graded problems from `evalbank` generators and checked teacher lessons could give hundreds to thousands of examples, versus 7 today.
- A held-out evaluation that is fixed before training. The permanent private bank exists and should be used per version.
- Repeated measurement over several test runs before claiming a change.
- Training on Kaggle within the 30 weekly GPU hours.
- A target task the small model can plausibly learn: format discipline, false-premise detection, code fixing. Not general reasoning.

## Section 7. Training, research and development labs

| Environment | Status | Notes |
|---|---|---|
| `lab/scratch_model` | PLANNED ONLY | README only; no code, data or runs. The README says it is backed up by a separate backup-guard repository, which cannot be verified from this session. |
| AI lab (`hive/lab.py`, `registry/lab`) | DEVELOPMENT IN PROGRESS | Merges on Kaggle CPU. lab-001 FAILED: its parents came from different bases, and it produced repeated fragments. The lineage rule was added after. lab-002 (Qwen2.5-Math-1.5B-Instruct + DeepSeek-R1-Distill-Qwen-1.5B, TIES) session 1 running. Trials need 5 sessions over at least 5 days. Results are preserved (append-only sessions, notebook `docs/lab/LAB.md`). Promotion is only a recommendation to the creator. |
| Apprentice training | PARTIAL | Kaggle kernel per version; adapter stored on HF; versions kept for rollback (registry/apprentice/versions.json). |
| Activation and test kernels | VERIFIED | 26 Kaggle kernels exist (activation, vision, image, GGUF, self-host trial, apprentice, lab, app icon). |
| Evals harness | PARTIAL | Code-graded fresh items, a private permanent set, sandboxed code grading. |
| Sandboxes | PARTIAL | Code grading: subprocess, `-I`, 1 GB memory and 10 s CPU limits, no secrets in its environment. Kaggle kernels: separate machines with internet, isolated from production storage (no tokens given). Self-upgrades: staged in a work tree and tested before merge. |

**Can experiments damage production?** [O] Low risk. Kaggle jobs hold no credentials. Lab and teacher records are protected paths that self-upgrades cannot change. Experiments in the session container could, in principle, change the working tree, but only Claude runs them there.

**Datasets** [F]:
- evalbank generators: unlimited fresh code-graded items.
- Observer lessons: 9.
- Teacher lessons: 0.
- No external datasets downloaded. Work task #9, "find legally usable training data", is open and unattempted.

**Opportunity** [O]: a research and training division with its own GPU-hour budget, data pipeline (generator and teacher lessons), held-out evals and an experiment queue (the lab plus the apprentice) would unify what is now scattered across three modules.

## Section 8. Hardware, compute and resource audit

See **E-INFRASTRUCTURE.md**. Measured capacities:

| Resource | Capacity | Use | Cost |
|---|---|---|---|
| Session container | 4 CPU, ~16 GB RAM, 270 GB disk (8.4 GB free), no GPU | Local models, dev, tests | none to the creator (part of the Claude plan) [O]; temporary |
| GitHub Actions | 2,000 min/month (private repo, free) | Runner budget 1,250 (used 21); tests budget 1,100 (used 22.1); shared cap 1,800 [M] | free |
| Kaggle | 30 GPU h/week (2× T4, 16 GB each), renewed weekly; CPU sessions | 30.0 h left at audit (refresh 2026-12-19). Last week's use was 16.76 h left before the reset [M] | free; pay-to-scale off [M] |
| HF storage | private datasets ~0.18 GB used | backups, private bank, apprentice | free |
| HF Spaces | 2 (one private RUNNING, one public) | phone app, invite page | free CPU |
| Gemini free tier | ~100 requests/day per model [E] | tests take ≤20% | free |
| Groq free | ~1,000 requests/day per model, per-minute token caps [M] | tests ≤20% | free |
| OpenRouter free | ~50 requests/day shared [E] | tests ≤20% | free; credit limit 0 (account setting) |
| Manus | 353 credits; daily allowance 300 [M] | 2 used today | credits; auto top-up off (creator's statement, not verifiable here) [U] |

**Optimisation capabilities** [F]:
- Select by difficulty: partly. The planner checks feasibility, not difficulty. The coordinators (untested) plan splits.
- Route small tasks to small models: no explicit difficulty routing.
- Batching: Kaggle review batches (kaggle_review.py).
- Compress context: `fit.py` cuts; no summarisation.
- Reduce calls: short-form tests, learned limits, rests after limits.
- Cache results: no response cache.
- Distribute work: planner, plus coordinators untested.
- Avoid redundant computation: partly (registries prevent re-testing passed recruits).
- Automatic hardware choice: the lab uses GPU only for 4B+ models; recruit routes choose CPU, Kaggle GPU or CPU.

**Recommendations** are in section 17 / I-ROADMAP.

## Section 9. Complete capability audit

See **C-CAPABILITY-MATRIX.md** (30 capabilities, each with what works, what doesn't, supporting resources, what improvement needs, and evidence).

## Section 10. Autonomy and permissions audit

See **F-SECURITY-PERMISSIONS.md §1**. In summary:
- **Without a human:** call free model APIs; read and write its registries; run tests; push to the working branch (runner and tests workflows, `contents: write`); start Kaggle jobs (lab); publish to the private Space (tests scoreboard).
- **Needs approval:** merging hive-written code (Claude or creator); approving work; spending (never automatic; guards); seats for lab models; publishing apps; permissions.
- **Can't do at all:** change protected paths through self-upgrades; read the identity vault; run paid jobs (guards).

**Can agents exceed permissions?** [O] Models never hold credentials or run tools directly; code calls them. The main overreach risk is the development agent itself, which has broad repository access.

## Section 11. Security and data protection audit

See **F-SECURITY-PERMISSIONS.md**. Key points:
- **Secrets:** only in GitHub secrets or the session proxy. None in the repository (checked by grep for key patterns, E12).
- **The working branch is unprotected:** the plan doesn't allow branch protection (HTTP 403, E02), so anyone or anything with push access can rewrite history.
- **Account identifiers** (GitHub and HF owner names, the Kaggle username) appear in code and Kaggle URLs. These are identifying but not secret.
- **A public Space exists** (the invite page).
- **The identity vault** is designed with passkey, CAPTCHA and encryption, but not deployed.
- **The HF token has write access** to the backups. A compromised runner could overwrite backups, mitigated by the separate backup guard (unverified).

## Section 12. Performance and reliability

All values are [M] unless marked.

| Metric | Value |
|---|---|
| Runner success at doing work unattended | 0 of 5 scheduled passes; 1 task in 4 manual passes |
| Runner workflow conclusion | 7 success / 2 failure. 3 of the "successes" were skips, so the workflow status overstates health. |
| Android build success | 13 of 20 runs |
| Eval run | 1 of 1 succeeded; 21.5 min; 9 members tested, 16 deferred by rotation |
| Work tasks | 14 created; 6 completed by the hive (1 approved, 5 awaiting); 8 never attempted |
| BADE builds | 4 (1 aborted) |
| Self-upgrades | 4; 0 merged |
| Model latency | pool check `latency_s` per model (E07). Local CPU 2.4–11.6 tok/s; Kaggle 0.1–52.4 tok/s |
| API failures | eval run: qwen3.8-27b reached its free limit with 18 items unanswered; gemini-3.5-flash 20 unanswered, 1 of 3 requests failed; gemini-flash-latest 3 unanswered |
| Teacher tryout | 23 of 40 items in 45 min (time limit) |
| Cost per task | $0 money. Manus: 2 credits for the Burst build; earlier reviews are in the spend log (10 rows). |
| Memory retrieval accuracy | not measured [U] |
| Collaboration overhead | not measured; a full work task used 1–2 author calls plus 7–14 review calls [M from registry] |

## Section 13. Existing tests and experiments

See **G-FAILURES-WEAKNESSES.md §3** for the full table. Summary:

| Test / experiment | Designed by | Run? | Result |
|---|---|---|---|
| Unit and integration suite (47 files) | development agent | yes (this audit) | 284 pass, 1 skip |
| Activation tests (3 prompts) | development agent | 31 models | 18 pass. Shallow test [O]. |
| Pool live check | development agent | 2026-12-10 | 30 pass |
| Training-effectiveness tests | creator's directive; development agent | 1 manual run | baseline set; apprentice = foundation |
| Sealed hidden Burst tests | development agent; sealed (sha 8f06ac48…, ledger #413) | yes | hive 25/25, Claude 25/25, Manus 25/25 |
| BADE contract tests | development agent | 4 builds | see registry/bade |
| Self-host trial on BADE task 3 | development agent | yes (#430) | Qwen3-Coder-30B team A 24 passed; others had failures |
| Independence trial criteria v1 | evaluation council (3 cloud models + Manus) | frozen (#396) | no graded trial yet |
| Recovery rehearsal 3 | development agent | yes (#412) | passed |
| Teacher tryouts | development agent | 2 runs | 1 withdrawn, 1 inconclusive |
| Lab sessions | development agent | 1 graded, 1 running | lab-001 broken |
| Identity vault tests | development agent | local only | 9 node tests plus browser test pass; not deployed |
| Readiness rating | development agent | 1 rating (#283) | not independent |

**Reproducibility** [F]: eval items rebuild from seeds; sealed tests have fingerprints; Kaggle kernels keep their code. The private permanent set is deliberately not in the repository (stored on HF).

**Test rules and fingerprints were not modified during this audit** [F].

## Section 14. Unused resources and missed opportunities

See **I-ROADMAP.md §1**, ranked. The top items:
- Make the runner actually run: release the lock policy, alert on failure.
- Back up the ledger at the end of every session.
- Use evalbank generators to build thousands of verified training examples.
- Use Kaggle's 30 GPU hours a week. About 13 h were used last week and none this week [M].
- Use Groq, which works from the session proxy too, for reviews.
- Retire duplicate Gemini aliases from "independent" counts.
- Cache answers.
- Run the 18 queued recruits.

## Section 15. Failure analysis and technical debt

See **G-FAILURES-WEAKNESSES.md**.

## Section 16. Independent council review

See **H-COUNCIL-ASSESSMENT.md**.

## Section 17. Master improvement roadmap

See **I-ROADMAP.md**. Nothing was implemented during this audit.
