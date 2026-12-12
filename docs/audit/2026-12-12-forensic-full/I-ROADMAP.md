# I. Prioritised improvement roadmap (HIVE-AUDIT-2026-12-12-F2)

Based only on the verified findings in A–G. **Nothing here was implemented during the audit.**

Cost is in money, since every item is designed to be $0; where a resource is used, it is named. Difficulty: L (low), M (medium), H (high).

## 1. Ranked opportunities (impact ÷ effort)

| Rank | Item | Impact | Difficulty | Cost |
|---|---|---|---|---|
| 1 | Valid Kaggle and Manus secrets on GitHub | Unblocks lab, training, Manus duty, autonomous review | L (creator action) | $0 |
| 2 | Clear or delegate the 15-task approval queue | Makes finished work count | L–M | $0 |
| 3 | Checker test: "unavailable" = not tested, not wrong | Correct reliability records | L | $0 |
| 4 | Apprentice v4 on generator data, using unused Kaggle hours | First real chance of a weight gain | M | 30 Kaggle GPU h available |
| 5 | Bigger apprentice test samples (≥50 items) | Separates real effects from noise | L | more free API calls (small) |
| 6 | Enforce the writer lock in code | Prevents forks | M | $0 |
| 7 | Alert on skipped, late or always-failing passes | Ends silent degradation | L | $0 |
| 8 | Record real job costs; preflight for tests and lab | Stops over-commitment everywhere | L | $0 |
| 9 | Third checker family on another provider | Survives a Groq outage | L | free calls |
| 10 | Refresh the pool check weekly; fix the stale Kaggle warning | Fewer surprise failures | L | free calls |

## 2. Recommendations by category

### Immediate

**I-1. Runner secrets.**
- Problem: Kaggle and Manus return 401 on every pass (G1, G2).
- Solution: the creator sets valid `KAGGLE_API_TOKEN` and `MANUS_API_KEY` in the repository's Actions secrets.
- Benefit: the lab collects lab-002, training can run unattended, Manus duty runs.
- Resources: the creator, 5 min. Cost $0. Difficulty L. Risk: low (secrets stay in GitHub). Dependencies: none.
- Success measure: the next pass shows no 401 and a "lab" result or a Manus status that is not an error.

**I-2. Approval backlog.**
- Problem: 15 tasks are waiting (G4).
- Solution: the creator or Claude reviews in batches. Later, autonomous review for work tasks (needs I-1 and spendable Manus credits).
- Benefit: work takes effect.
- Cost $0. Difficulty L. Risk: approving weak work. Mitigation: verified checkers read first.
- Success measure: queue below 5; approvals logged with reasons.

### No-cost

**I-3. Checker scoring.**
- Problem: unavailable answers are counted as wrong (G6).
- Solution: record "not tested (unavailable n/24)" and retry later.
- Benefit: honest records. Difficulty L. Risk: none.
- Success measure: gemini-3-flash-preview re-tested with ≥20 answered cases.

**I-4. Writer lock enforcement.**
- Problem: an unlocked write forked the ledger (G8).
- Solution: the ledger refuses writes without the lock, except for read-only tools.
- Difficulty M. Risk: blocking a legitimate writer (needs a clear error).
- Success measure: no graft is needed over 2 weeks.

**I-5. Alerts.**
- Problem: skipped passes and a repeated lab error were silent (G11, G12).
- Solution: a notice to the phone when a slot is missed by more than 2 h, or a step errors on 2 passes in a row.
- Success measure: alerts appear within one pass of a problem.

**I-6. Cost log and preflight everywhere.**
- Problem: G9.
- Solution: call `record_job` in tests, lab and work; preflight before them.
- Success measure: measured costs replace seeds; no job ends on its time limit.

**I-7. Stale warning.**
- Problem: G10.
- Solution: the resource row for Kaggle follows the live quota's refresh date.
- Success measure: no false "expired" warnings.

### Low-cost (free quotas only)

**I-8. Third checker family on another provider.**
- Problem: G5.
- Solution: qualify gemini-3.8-flash or gemma-4-31b when rested, and an OpenRouter model.
- Success measure: ≥3 verified checkers on ≥2 providers.

**I-9. Weekly pool check.**
- Problem: G16.
- Solution: run the free-model pool check weekly, within limits.

### Infrastructure

**I-10. Local models on the runner.**
- Problem: G17.
- Solution: keep 1–2 small GGUF members in the GitHub Actions cache, as the tests already do for the foundation model.
- Cost: cache space, $0.
- Success measure: a local member takes part in an unattended pass.

**I-11. GitHub minute budget.**
- Problem: a full 14-minute pass every 4 h would exceed the cap later in the month [E].
- Solution: skip empty passes early (no open work, nothing to collect).
- Success measure: stay under 1,800 minutes with no lost work.

### AI capability

**I-12. Checker in every review chain.**
- Problem: hive reviewers missed problems before (#283).
- Solution: one verified checker per chain, with its canary.
- Success measure: canary pass rate; fewer issues found later by Claude or Manus.

**I-13. Memory writes from approved work.**
- Problem: G15.
- Solution: approved results go to semantic memory; add a retrieval test.
- Success measure: retrieval accuracy measured and above a set bar.

### Genuine model learning

**I-14. Apprentice v4.**
- Problem: G7.
- Solution:
  - 500+ code-labelled examples from the generators (no Claude, Manus or Gemini outputs);
  - a narrow target (format and false premises);
  - 2 seeds;
  - a pre-registered rule: beat the foundation by ≥10 points over ≥150 items.
- Resources: about 2–4 Kaggle GPU h. Cost $0. Difficulty M.
- Risk: no effect. That is still a valid result.
- Dependencies: I-1 for unattended runs (a session can start it otherwise).
- Success measure: the rule met in 2 of 2 seeds.

**I-15. Teachers.**
- Problem: G13.
- Solution: a try-out that fits the time limit by preflight (28 questions ≈ 83 min with a 90-min limit).
- Success measure: a sound ranking and ≥1 teacher.

### Research and development

**I-16. Collect and continue lab-002.**
- Depends on I-1.
- Success measure: 5 sessions over ≥5 days; a merged model beats both parents on held-out items.

**I-17. A research division.**
- Unify the lab, apprentice and teachers under one GPU-hour budget and experiment queue.
- Success measure: one experiment per week finished and recorded.

### Long-term architecture

**I-18. Independence from a single approver.**
- Solution: autonomous review (Manus plus checkers) for low-risk work, with escalation on any split; the creator keeps permissions, spending and publishing.
- Success measure: share of tasks settled without Claude, with no increase in later-found problems.

**I-20. Unit economics (from the council).**
- Solution: log calls, minutes and quota per task.
- Success measure: cost per approved task is reported weekly.

**I-21. Apprentice data quality (from the council).**
- Solution: before v4, check the labels and hold out 20% of the training examples to detect memorising.

**I-19. Independent audit cadence.**
- Solution: Manus audits weekly from a redacted snapshot, without Claude's audits; then the two audits are compared and the differences become tasks.
- Success measure: Manus produces a report, and the comparison is recorded.
