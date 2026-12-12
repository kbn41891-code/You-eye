# Work task 20: Find the cause and a fix: Manus senior answer lost after spending 18 credits

| Field | Value |
|---|---|
| Record | work-20 |
| Type | Work task |
| Started | 2026-12-12T10:01:14Z |
| Active on | 2026-12-12 |
| Outcome | open |
| File | team-memory/2026-12-12/work-0020-find-the-cause-and-a-fix-manus-senior-answer-los.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |

### Contents

1. The task

## The task

Division: reasoning  |  Priority: 4  |  Added by: the work feeder (hive)

```
The hive recorded this failure (ledger entry 173):
Manus senior answer lost after spending 18 credits

Think-tank rerun: the Manus task ran (credits 763 -> 745) but logging to the relay ledger from a council worker thread raised a SQLite thread error, so the answer was dropped. Fixed: ManusProvider opens its own ledger connection in the calling thread; regression test tests/test_manus.py::test_provider_logs_from_worker_thread.

Find the most likely cause, say how sure you are and why, and propose the smallest change that would prevent it, with how to check that the fix works.
```
