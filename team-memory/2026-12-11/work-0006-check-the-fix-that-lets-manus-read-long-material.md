# Work task 6: Check the fix that lets Manus read long material (attached as a file)

| Field | Value |
|---|---|
| Record | work-6 |
| Type | Work task |
| Started | 2026-12-11T06:38:07Z |
| Active on | 2026-12-11 |
| Outcome | open |
| File | team-memory/2026-12-11/work-0006-check-the-fix-that-lets-manus-read-long-material.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |

### Contents

1. The task

## The task

Division: reasoning  |  Priority: 8  |  Added by: the work feeder (hive)

```
Claude implemented this on 2026-12-11 (hive/manus.py message_content): material over 15,000 characters now goes whole as an attached file, per Manus's official API docs (text capped near 5,000 tokens; inline files up to 20 MB). Review the change for anything that could still lose material or cost extra credits, and say how to confirm on the next real long Manus review that Manus read the END of the material (for example, ask it to quote the last line). Judged on: concrete risks with line references, and a verification step that would catch a silent cut.
```
