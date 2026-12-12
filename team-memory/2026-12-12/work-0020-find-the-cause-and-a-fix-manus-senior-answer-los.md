# Work task 20: Find the cause and a fix: Manus senior answer lost after spending 18 credits

| Field | Value |
|---|---|
| Record | work-20 |
| Type | Work task |
| Started | 2026-12-12T10:01:14Z |
| Active on | 2026-12-12 |
| Outcome | approved (final version by gemma-4-31b-it) |
| File | team-memory/2026-12-12/work-0020-find-the-cause-and-a-fix-manus-senior-answer-los.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |
| gemma-4-31b-it | worker (individual) |
| gemma-4-31b-it | author (individual) |
| groq:openai/gpt-oss-120b | peer reviewer |
| gemini-3.1-flash-lite | peer reviewer |
| gemini-3-flash-preview | checker |
| gemini-3.1-flash-lite-preview | checker |
| gemini-3.5-flash-lite | checker |
| gemini-3.6-flash | checker |
| gemma-4-31b-it | wrote the final version |

### Contents

1. The task
2. Review chain (who checks whom)
3. The work (by gemma-4-31b-it, round 1)
4. Review by groq:openai/gpt-oss-120b (peer reviewer, round 1): approve
5. Review by gemini-3.1-flash-lite (peer reviewer, round 1): approve
6. Review by gemini-3-flash-preview (checker, round 1): error
7. Review by gemini-3.1-flash-lite-preview (checker, round 1): approve
8. Review by gemini-3.5-flash-lite (checker, round 1): approve
9. Review by gemini-3.6-flash (checker, round 1): error
10. Final version (by gemma-4-31b-it)
11. Timeline

## The task

Division: reasoning  |  Priority: 4  |  Added by: the work feeder (hive)

```
The hive recorded this failure (ledger entry 173):
Manus senior answer lost after spending 18 credits

Think-tank rerun: the Manus task ran (credits 763 -> 745) but logging to the relay ledger from a council worker thread raised a SQLite thread error, so the answer was dropped. Fixed: ManusProvider opens its own ledger connection in the calling thread; regression test tests/test_manus.py::test_provider_logs_from_worker_thread.

Find the most likely cause, say how sure you are and why, and propose the smallest change that would prevent it, with how to check that the fix works.
```

## Review chain (who checks whom)

```json
{
 "division": "reasoning",
 "author": "gemma-4-31b-it",
 "peers": [
  "groq:openai/gpt-oss-120b",
  "gemini-3.1-flash-lite"
 ],
 "checkers": [
  "gemini-3-flash-preview",
  "gemini-3.1-flash-lite-preview",
  "gemini-3.5-flash-lite",
  "gemini-3.6-flash"
 ],
 "open_floor": null,
 "automatic": null,
 "final": "claude"
}
```

## The work (by gemma-4-31b-it, round 1)

```
**Cause**
The failure was caused by a `sqlite3.ProgrammingError`. A "council worker thread" attempted to write to the relay ledger using a SQLite connection object that was created in a different thread. By default, SQLite connections in Python cannot be shared across threads, leading to a crash or exception during the logging phase. Because the credit deduction happened before the answer was logged, the credits were spent but the output was dropped.

**Confidence**
100%. The provided think-tank rerun explicitly identifies the SQLite thread error and the specific credit delta (763 -> 745).

**Proposed Smallest Change**
Modify the `ManusProvider` to instantiate its own local connection to the relay ledger within the worker thread's scope, rather than attempting to use a connection passed from the parent/coordinator thread.

*Implementation detail:* Instead of calling `ledger.log(data)`, the provider should call a method that opens a connection, writes the entry, and closes the connection (or uses a thread-local storage pattern for the connection).

**Verification**
Run the regression test specifically designed for this failure:
`pytest tests/test_manus.py::test_provider_logs_from_worker_thread`

If the test completes without a `ProgrammingError` and the ledger entry is successfully recorded, the fix is verified.
```

## Review by groq:openai/gpt-oss-120b (peer reviewer, round 1): approve

```
The response correctly identifies the SQLite thread‑safety issue, states a clear confidence level with justification, proposes the minimal fix (opening a separate ledger connection in the worker thread), and provides a concrete verification step (running the specified regression test). All elements of the task are addressed.
```

## Review by gemini-3.1-flash-lite (peer reviewer, round 1): approve

```
The analysis correctly identifies the core issue (thread-local SQLite constraints) and provides a sound architectural fix. The reasoning aligns perfectly with the provided think-tank log. The verification plan using the suggested regression test is appropriate and follows standard development practices. No changes are required.
```

## Review by gemini-3-flash-preview (checker, round 1): error

```
ProviderError: gemini: every Gemini model is out of free quota or unavailable (tried ['gemini-3-flash-preview'])
```

## Review by gemini-3.1-flash-lite-preview (checker, round 1): approve

```
The analysis correctly identifies the core issue (thread-local nature of SQLite connections in Python) and proposes the industry-standard fix for this limitation. The reasoning is sound, and the verification step is specific and actionable. No changes required.
```

## Review by gemini-3.5-flash-lite (checker, round 1): approve

```
The work accurately extracts the cause, confidence level, proposed fix, and verification steps straight from the provided think-tank rerun text. It is complete, correct, and well-structured.
```

## Review by gemini-3.6-flash (checker, round 1): error

```
ProviderError: gemini: every Gemini model is out of free quota or unavailable (tried ['gemini-3.6-flash'])
```

## Final version (by gemma-4-31b-it)

```
**Cause**
The failure was caused by a `sqlite3.ProgrammingError`. A "council worker thread" attempted to write to the relay ledger using a SQLite connection object that was created in a different thread. By default, SQLite connections in Python cannot be shared across threads, leading to a crash or exception during the logging phase. Because the credit deduction happened before the answer was logged, the credits were spent but the output was dropped.

**Confidence**
100%. The provided think-tank rerun explicitly identifies the SQLite thread error and the specific credit delta (763 -> 745).

**Proposed Smallest Change**
Modify the `ManusProvider` to instantiate its own local connection to the relay ledger within the worker thread's scope, rather than attempting to use a connection passed from the parent/coordinator thread.

*Implementation detail:* Instead of calling `ledger.log(data)`, the provider should call a method that opens a connection, writes the entry, and closes the connection (or uses a thread-local storage pattern for the connection).

**Verification**
Run the regression test specifically designed for this failure:
`pytest tests/test_manus.py::test_provider_logs_from_worker_thread`

If the test completes without a `ProgrammingError` and the ledger entry is successfully recorded, the fix is verified.
```

## Timeline

- 2026-12-12T19:03:19Z: run state=awaiting_approval
- 2026-12-12T21:46:23Z: decide by=creator approved=True
