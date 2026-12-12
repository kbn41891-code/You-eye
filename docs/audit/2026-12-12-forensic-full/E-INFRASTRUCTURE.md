# E. Infrastructure and resource report (HIVE-AUDIT-2026-12-12-F2)

All values were measured 2026-12-12 06:45–07:10 UTC (E09, E02, E08) unless marked.

## 1. Compute

| Resource | Capacity | Current use | Availability | Limits | Cost |
|---|---|---|---|---|---|
| Claude session container | 4 CPU, 16.9 GB RAM, 270 GB disk (**8.2 GB free, 89% full**), no GPU | Development; 41 GB of local models | Only while a session runs; rebuilt on restart | Temporary; models are not kept by the runner | Part of the creator's Claude plan |
| GitHub Actions runner machine | 2 CPU, 8.3 GB RAM, 76.9 GB disk (14.7 GB free) (#503) | Runner every 4 h; tests 3×/day | Scheduled; delays up to 1 h 45 min observed | No GPU; no local models; **no Kaggle credentials; invalid Manus key** | Free |
| GitHub minutes | 2,000/month (private repo) | Runner 50 min / 11 runs; tests 46.1 min / 2 runs (December) [M] | Runner budget 1,250 left 1,214 (status.json); shared cap 1,800 | ≈ 6 runner passes/day × 14 min ≈ 2,500 min/month **if every pass ran fully**. This is over budget [E]; the budget code will stop runs when the cap is reached. | Free |
| Kaggle | 30 GPU h/week (2× T4 16 GB), CPU sessions | **0 h used this week**; 26 kernels | Renews 2026-12-19; pay-to-scale off [M] | 12 h per session; the runner cannot authenticate | Free |
| Free model APIs | Gemini ~100 req/day/model [E]; Groq ~1,000 req/day/model, token caps per minute [M]; OpenRouter ~50 req/day shared [E] | Tests use ≤20%; work tasks fell back from Gemini to Groq tonight | 6 members resting at 07:00 UTC | Daily caps | Free |
| Manus | 300 credits shown (daily refresh); 57 spent today | Audit attempt failed (55) | **Unavailable from GitHub (invalid key)**; refresh credits not spendable by the API in the earlier measurement | Allowance guard; purchase tripwire | Credits; auto top-up said to be off [U] |

## 2. Storage

| Store | Capacity | Used | Notes |
|---|---|---|---|
| HF private datasets | 100 GB (free account, docs) | 0.16 GB: youeye-storage 61.6 MB / 538 files; youeye-backups 162 MB / 344 files | Backups grew from 120 MB (F1) |
| HF Spaces | 2 free CPU Spaces | youeye-hive (private, RUNNING); youeye-invite (public, RUNNING) | – |
| GitHub repository | ~1 GB recommended | 7.5 MB | – |
| `.memory/` (session) | – | 178 MB | 9 side copies of backups.sqlite plus 11 council pre-restore copies |
| `/root/models` (session) | – | 41 GB, 17 entries | Lost on container rebuild; re-downloadable |

## 3. Resource optimisation: can the hive…

| Ability | Status | Evidence |
|---|---|---|
| Choose models by task difficulty | No | Planner checks feasibility only |
| Route simple tasks to small models | No | – |
| Use large models only when needed | Partly | Fallback order, not difficulty |
| Batch workloads | Partly | Kaggle review batches |
| Compress context | Cut only (`fit.py`) | – |
| Reduce API calls | Partly | Rotation in tests; rests after limits |
| Reuse cached results | No | No response cache |
| Distribute work | Partly | Coordinators chosen; no real split used yet |
| Avoid redundant computation | Partly | Registries skip re-tests |
| Choose hardware automatically | Partly | Recruit routes; lab GPU rule |
| **Check that a job fits before starting** | **New, partly** | `dispatch.preflight`, wired into teacher try-outs only; cost log empty |

## 4. Recommendations (cost-aware)

1. Set valid `KAGGLE_API_TOKEN` and `MANUS_API_KEY` GitHub secrets (the runner workflow already reads both; both are rejected with 401 today, so each is missing or wrong). Zero cost; unblocks the lab, training and Manus.
2. Run preflight before the 3-a-day tests and the lab as well, and record real job costs (`record_job`) so the measurements replace the seeds.
3. Use Kaggle's unused 30 h for apprentice v4 with generator data.
4. Add a small response cache for repeated prompts (checker cases, coordinator cases).
5. Watch GitHub minutes. The runner at full length every 4 h would exceed the cap later in the month [E]; the code already enforces the cap.
6. Prune old side copies in `.memory` only with the creator's approval. They are safety copies.
