# Work task 21: Find the cause and a fix: Activation failed microsoft/Phi-4-reasoning: killed by out-of-memory

| Field | Value |
|---|---|
| Record | work-21 |
| Type | Work task |
| Started | 2026-12-12T10:01:14Z |
| Active on | 2026-12-12 |
| Outcome | open |
| File | team-memory/2026-12-12/work-0021-find-the-cause-and-a-fix-activation-failed-micro.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |

### Contents

1. The task

## The task

Division: reasoning  |  Priority: 4  |  Added by: the work feeder (hive)

```
The hive recorded this failure (ledger entry 147):
Activation failed microsoft/Phi-4-reasoning: killed by out-of-memory

unsloth/Phi-4-reasoning-GGUF Q4_K_M (9.1 GB) loaded and was running (13.5 GB RSS with a 4,608-token context). The kernel OOM killer stopped it at about 10 GB anonymous memory, when the full test suite and the relay worker (loading observer models) started at the same time. Not a verdict on the model. Retest alone, or with IQ4_XS (8.0 GB).

Find the most likely cause, say how sure you are and why, and propose the smallest change that would prevent it, with how to check that the fix works.
```
