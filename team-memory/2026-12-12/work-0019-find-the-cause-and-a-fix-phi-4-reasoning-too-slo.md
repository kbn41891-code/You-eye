# Work task 19: Find the cause and a fix: Phi-4-reasoning too slow for live observer turns on this machine

| Field | Value |
|---|---|
| Record | work-19 |
| Type | Work task |
| Started | 2026-12-12T06:11:51Z |
| Active on | 2026-12-12 |
| Outcome | open |
| File | team-memory/2026-12-12/work-0019-find-the-cause-and-a-fix-phi-4-reasoning-too-slo.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |

### Contents

1. The task

## The task

Division: reasoning  |  Priority: 4  |  Added by: the work feeder (hive)

```
The hive recorded this failure (ledger entry 188):
Phi-4-reasoning too slow for live observer turns on this machine

Local observer note on debate #124: reasoning did not finish within 2500 tokens in 1194 s (~2.1 tok/s); no note. Marked live:false in its local record; pick_observers skips it. It reviews in Kaggle GPU batches instead (hive/kaggle_review.py, ~10.9 tok/s). Its local 3/3 activation (special tokens kept) stands.

Find the most likely cause, say how sure you are and why, and propose the smallest change that would prevent it, with how to check that the fix works.
```
