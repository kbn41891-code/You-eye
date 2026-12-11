# Work task 14: Find the cause and a fix: Devstral GPU re-run: llama.cpp could not be built with CUDA on Kaggle

| Field | Value |
|---|---|
| Record | work-14 |
| Type | Work task |
| Started | 2026-12-11T17:45:44Z |
| Active on | 2026-12-11 |
| Outcome | open |
| File | team-memory/2026-12-11/work-0014-find-the-cause-and-a-fix-devstral-gpu-re-run-lla.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |

### Contents

1. The task

## The task

Division: reasoning  |  Priority: 8  |  Added by: the work feeder (hive)

```
The hive recorded this failure (ledger entry 294):
Devstral GPU re-run: llama.cpp could not be built with CUDA on Kaggle

The prebuilt cu124 wheel did not give GPU offload (Kaggle now runs Python 3.13) and the source build failed with no visible output. The GPU guard stopped the run, so no false CPU speed was recorded. Next attempt captures the full build log and environment. Devstral keeps its seat (3/3 correct); only its GPU speed is unknown.

Find the most likely cause, say how sure you are and why, and propose the smallest change that would prevent it, with how to check that the fix works.
```
