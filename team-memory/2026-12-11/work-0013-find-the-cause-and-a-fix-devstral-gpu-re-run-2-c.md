# Work task 13: Find the cause and a fix: Devstral GPU re-run #2 (CUDA 13 build flags): no result

| Field | Value |
|---|---|
| Record | work-13 |
| Type | Work task |
| Started | 2026-12-11T17:45:44Z |
| Active on | 2026-12-11 |
| Outcome | open |
| File | team-memory/2026-12-11/work-0013-find-the-cause-and-a-fix-devstral-gpu-re-run-2-c.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |

### Contents

1. The task

## The task

Division: reasoning  |  Priority: 8  |  Added by: the work feeder (hive)

```
The hive recorded this failure (ledger entry 302):
Devstral GPU re-run #2 (CUDA 13 build flags): no result

The local watcher was stopped at its time limit before Kaggle returned a result; the kernel status call now returns 403, so the outcome is unknown. GPU quota fell from 24.55 to 24.42 h during the attempt. Not retried: the build path needs a different approach (prebuilt CUDA wheel or an older CUDA image) before spending more GPU hours.

Find the most likely cause, say how sure you are and why, and propose the smallest change that would prevent it, with how to check that the fix works.
```
