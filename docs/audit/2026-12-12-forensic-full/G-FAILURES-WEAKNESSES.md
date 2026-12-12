# G. Failure and weakness report (HIVE-AUDIT-2026-12-12-F2)

## 1. Failures and open problems (fresh, ranked by consequence)

| # | Problem | Since | Consequence | Status | Evidence |
|---|---|---|---|---|---|
| G1 | Runner cannot authenticate to **Kaggle** (401) | every pass | lab-002 s1 finished but is never collected; no unattended training or lab | OPEN | #481, #515, E09 |
| G2 | Runner's **Manus key invalid** (401) | ledger #314 onward | Manus duty (independent audit, reviews) cannot run unattended; autonomous final review impossible | OPEN (creator action) | #515 |
| G3 | **Manus audit attempt 1 failed**: out of usable credits after 55, plus internal error 10091 | 01:33 UTC | No independent audit by Manus yet | OPEN | ATTEMPT-1.md |
| G4 | **Approval backlog**: 15 work tasks plus 2 upgrades waiting | growing | Finished work has no effect; the feeder keeps adding | OPEN | E04, inbox notice |
| G5 | **Checker pool too narrow**: 2 verified (2 families), both served by Groq | 03:09 UTC | Meets the 2-family rule, but one provider outage removes both; with Manus unavailable (G2), no autonomous review can run | OPEN | E13 |
| G6 | Checker test counts "unavailable" as wrong (gemini-3-flash-preview: 25 of 27 unavailable → "accuracy 0.042") | 06:22 UTC | Misleading record; a good model can be marked unreliable for a quota problem | OPEN (design flaw) | #514 |
| G7 | **No model-weight improvement shown**; apprentice tests use 12 items | – | Cannot tell real effects from noise | OPEN | D |
| G8 | **Ledger fork** (runner vs session) | 12-12 night | Repaired by graft, no loss; the cause (writing without the lock) is not prevented by code | REPAIRED, root cause OPEN | E03, #492, #496–#499 |
| G9 | Preflight uses seeded costs; the job cost log is empty; only teacher try-outs use it | 12-12 | Over-commitment is still possible in tests, lab and work | PARTIAL | E13 |
| G10 | **Stale resource warning** "kaggle-gpu expired 2026-12-12T00:00" every pass; the live quota says it renews 12-19 | every pass | Noise in warnings; real expiries could be ignored | OPEN | E09, #515 |
| G11 | Runner schedule late or skipped (00:47 skipped, 02:30 1 h 43 min late) | GitHub behaviour | Fewer passes than planned; no alert | OPEN | E05 |
| G12 | No alert when a pass is skipped or a step fails on every pass | – | Silent degradation (the lab error repeated twice unnoticed) | OPEN | E05 |
| G13 | Teachers: 0 assigned after 2 try-outs (1 withdrawn, 1 inconclusive) | 12-11 | Daily lessons don't run | OPEN | registry/teachers |
| G14 | lab-001 broken (merge of different bases) | 12-11 | Lineage rule added; no lab success yet | CLOSED with lesson | E04 |
| G15 | Semantic memory not written for 14 h | 12-11 17:02 | Work results don't reach retrieval | OPEN | E11 |
| G16 | Cloud pool check 3 days old | 12-09 | Unavailable models found only by failing | OPEN | E07 |
| G17 | Local models only on the session disk (41 GB, disk 89% full) | – | 11 members disappear when no session runs | OPEN | E09 |
| G18 | 131 lint findings (was 119); 9 modules without a named test | – | Debt growing with features | OPEN | E01 |
| G19 | Upgrades: 0 of 4 merged (2 denied, 2 "tested") | 12-10 | The hive has not improved its own code | OPEN | E04 |
| G20 | Android build 6 of 20 failed | 12-11 | Fixed by later builds | CLOSED | E02 |
| G21 | Scheduled-test result file lacks the `phone` field (publish result not stored, though the Space commit proves it published) | 05:38 | Can't audit the publish from the record alone | OPEN (minor) | evals.py run(): `rec["phone"]` is set after the save |
| G22 | Apprentice training data never checked for label noise or overfitting (7 SFT examples) | – | A null or negative result can't be interpreted | OPEN (from council D3) | H §3 |
| G23 | Grafting renumbers ledger references; systems that cached old numbers were not checked | 12-12 | Possible stale references | OPEN (council D5) | H §3 |
| G24 | Runner outbound network traffic not monitored; GitHub runners have open internet | – | Exfiltration risk unmeasured | UNKNOWN (council D8) | H §3 |
| G25 | No unit economics (calls, minutes and quota per task); ≈2.8 runner minutes per finished task tonight is the only figure | – | Can't plan capacity | OPEN (council D10) | H §3 |

## 2. Unverified claims (do not treat as fact)

- "Manus auto top-up is off": the creator's statement; not checkable here.
- "Refresh credits are not usable by the API": measured once (stopped at 0 non-daily credits). A tiny task cost 0 credits, so this is not fully settled.
- The backup guard repository protects backups: not inspectable.
- Provider training on free-tier inputs: not checked.
- Quality of the 15 waiting work outputs: reviewed only by hive chains, whose reviewers missed problems before (#283).

## 3. Tests and experiments

| Test / experiment | Purpose | Designed by (role) | Run? | Conditions | Criteria | Result | Reproducible? |
|---|---|---|---|---|---|---|---|
| Unit and integration suite (45 files) | Code correctness | development agent | yes, 06:45 UTC | session container | all pass | **303 pass, 1 skip, 4 min 10 s** | yes |
| 3-a-day training tests | Measure members and the apprentice | creator's directive; development agent | 2 runs (1 scheduled) | GitHub runner; code-graded fresh plus private items | scores vs baseline | evening: hive overall 73.0; apprentice 42.9 vs foundation 63.1 (n=12) | yes, from seeds |
| Checker qualification | Find reliable non-Claude, non-Manus checkers | development agent (cases labelled by code) | 6 candidates | 24 objective cases, seed 424242 (session) / random (runner) | ≥0.85, ≤1 flawed approval | 2 verified, 3 not, 1 not answered | yes, from seed |
| Coordinator test | Choose compute planners | development agent | 6 models | 12 known-answer fit cases, seed 20261212 | ≥0.9, no overcommit | 4 pass (12/12) | yes |
| Preflight check | Refuse jobs that can't fit | development agent | unit tests plus a replay of the overnight try-out | measured 16.2 s/call | – | would have refused 40 q / 50 min | yes |
| Ledger graft | Join forks | development agent | unit test plus real use | real ledgers | chain verifies | joined; chain OK (525) | yes |
| Manus independent audit | Second auditor | creator's request; development agent built the duty | 1 attempt | redacted snapshot | report produced | **FAILED** (credits) | – |
| Sealed Burst tests | Hive vs single agents | development agent, sealed | yes | sha 8f06ac48… | hidden tests | 25/25 each | yes |
| Teacher try-outs | Find teachers | development agent | 2 | 40 q / 45 min | sound ranking | withdrawn; inconclusive | yes |
| Lab sessions | Merge experiments | development agent | 1 graded, 1 finished but uncollected | Kaggle CPU | beat parents | lab-001 broken | yes |
| Recovery rehearsal 3 | Rebuild without GitHub | development agent | yes (#412) | – | – | passed | yes |
| Independence trial criteria v1 | Grading rules for promotion | evaluation council | frozen (#396) | – | – | no trial graded | – |
| Activation tests | Admit models | development agent | 31 | 3 prompts | 3/3 | 19 pass | yes |

No test rules or fingerprints were changed by this audit.
