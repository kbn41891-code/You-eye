# Work task 21: Find the cause and a fix: Activation failed microsoft/Phi-4-reasoning: killed by out-of-memory

| Field | Value |
|---|---|
| Record | work-21 |
| Type | Work task |
| Started | 2026-12-12T10:01:14Z |
| Active on | 2026-12-12 |
| Outcome | approved (final version by gemma-4-31b-it) |
| File | team-memory/2026-12-12/work-0021-find-the-cause-and-a-fix-activation-failed-micro.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |
| gemma-4-31b-it | worker (individual) |
| gemma-4-31b-it | author (individual) |
| groq:openai/gpt-oss-120b | peer reviewer |
| gemini-3.1-flash-lite | peer reviewer |
| gemini-3.1-flash-lite-preview | checker |
| gemini-3.5-flash-lite | checker |
| gemini-3.7-flash | checker |
| gemini-flash-latest | checker |
| gemma-4-31b-it | wrote the final version |

### Contents

1. The task
2. Review chain (who checks whom)
3. The work (by gemma-4-31b-it, round 1)
4. Review by groq:openai/gpt-oss-120b (peer reviewer, round 1): approve
5. Review by gemini-3.1-flash-lite (peer reviewer, round 1): approve
6. Review by gemini-3.1-flash-lite-preview (checker, round 1): approve
7. Review by gemini-3.5-flash-lite (checker, round 1): approve
8. Review by gemini-3.7-flash (checker, round 1): error
9. Review by gemini-flash-latest (checker, round 1): error
10. Final version (by gemma-4-31b-it)
11. Timeline

## The task

Division: reasoning  |  Priority: 4  |  Added by: the work feeder (hive)

```
The hive recorded this failure (ledger entry 147):
Activation failed microsoft/Phi-4-reasoning: killed by out-of-memory

unsloth/Phi-4-reasoning-GGUF Q4_K_M (9.1 GB) loaded and was running (13.5 GB RSS with a 4,608-token context). The kernel OOM killer stopped it at about 10 GB anonymous memory, when the full test suite and the relay worker (loading observer models) started at the same time. Not a verdict on the model. Retest alone, or with IQ4_XS (8.0 GB).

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
  "gemini-3.1-flash-lite-preview",
  "gemini-3.5-flash-lite",
  "gemini-3.7-flash",
  "gemini-flash-latest"
 ],
 "open_floor": null,
 "automatic": null,
 "final": "claude"
}
```

## The work (by gemma-4-31b-it, round 1)

```
**Cause:**
The cause is **resource contention due to concurrent initialization**. The system experienced a memory spike that exceeded available physical RAM and swap when three memory-intensive events occurred simultaneously: the loading of the `Phi-4-reasoning` model (13.5 GB RSS), the loading of observer models by the relay worker, and the execution of the full test suite. The Linux kernel OOM killer terminated the Phi-4 process because it was the largest consumer of anonymous memory during this peak pressure period.

**Confidence:**
**95%**. The ledger explicitly notes that the failure occurred specifically "when the full test suite and the relay worker (loading observer models) started at the same time," and confirms the model was running successfully until that moment.

**Proposed Fix:**
The smallest change is to **stagger the startup sequence (Sequential Activation)**. 

Instead of launching all components in parallel, implement a dependency-based startup or a simple delay:
1. Initialize and load the `Phi-4-reasoning` model first.
2. Wait for a "Ready" signal or a health-check heartbeat from the model server.
3. Only then trigger the relay worker and the test suite.

(If modifying the orchestration logic is not possible, the alternative "smallest change" is to swap the model version to `IQ4_XS` to reduce the base memory footprint by ~1.1 GB, though this slightly degrades model precision.)

**How to verify the fix:**
1. **Log Timestamp Analysis:** Review the system logs to confirm a chronological gap between the "Model Loaded" event and the "Relay Worker/Test Suite Started" event.
2. **Memory Peak Monitoring:** Use a tool like `htop` or `vmstat` during startup to ensure that the RSS of the model stabilizes before the observer models are loaded, verifying that the combined memory ceiling is not breached.
3. **Stress Test:** Run the activation sequence three times consecutively to ensure no race conditions trigger the OOM killer during the handoff.
```

## Review by groq:openai/gpt-oss-120b (peer reviewer, round 1): approve

```
The response correctly identifies the most likely cause (simultaneous loading of large models causing a memory spike), provides a clear confidence level with justification, proposes a minimal and practical change (staggering the startup sequence) that directly addresses the issue, and outlines concrete steps to verify the fix (log analysis, memory monitoring, stress testing). The answer is complete, accurate, and aligned with the task requirements.
```

## Review by gemini-3.1-flash-lite (peer reviewer, round 1): approve

```
The analysis correctly identifies the issue as resource contention during concurrent initialization. The distinction between the root cause (parallel resource acquisition) and the suggested mitigations (orchestration change vs. footprint reduction) is well-reasoned and actionable. No further improvements are required as the work is accurate and professional.
```

## Review by gemini-3.1-flash-lite-preview (checker, round 1): approve

```
The analysis correctly identifies the bottleneck as a concurrency issue rather than a model defect. The reasoning is sound, the confidence level is appropriately justified by the ledger data, and the proposed fix (staggering startup) is the standard engineering solution for OOM events caused by race conditions in resource allocation. The verification steps are clear and actionable.
```

## Review by gemini-3.5-flash-lite (checker, round 1): approve

```
The analysis correctly identifies the root cause from the ledger entry (concurrent resource contention during startup), states a high and well-justified confidence level, proposes a precise and minimal fix (staggering startup / serialization), and offers clear verification steps.
```

## Review by gemini-3.7-flash (checker, round 1): error

```
ProviderError: gemini: every Gemini model is out of free quota or unavailable (tried ['gemini-3.7-flash'])
```

## Review by gemini-flash-latest (checker, round 1): error

```
ProviderError: gemini: every Gemini model is out of free quota or unavailable (tried ['gemini-flash-latest'])
```

## Final version (by gemma-4-31b-it)

```
**Cause:**
The cause is **resource contention due to concurrent initialization**. The system experienced a memory spike that exceeded available physical RAM and swap when three memory-intensive events occurred simultaneously: the loading of the `Phi-4-reasoning` model (13.5 GB RSS), the loading of observer models by the relay worker, and the execution of the full test suite. The Linux kernel OOM killer terminated the Phi-4 process because it was the largest consumer of anonymous memory during this peak pressure period.

**Confidence:**
**95%**. The ledger explicitly notes that the failure occurred specifically "when the full test suite and the relay worker (loading observer models) started at the same time," and confirms the model was running successfully until that moment.

**Proposed Fix:**
The smallest change is to **stagger the startup sequence (Sequential Activation)**. 

Instead of launching all components in parallel, implement a dependency-based startup or a simple delay:
1. Initialize and load the `Phi-4-reasoning` model first.
2. Wait for a "Ready" signal or a health-check heartbeat from the model server.
3. Only then trigger the relay worker and the test suite.

(If modifying the orchestration logic is not possible, the alternative "smallest change" is to swap the model version to `IQ4_XS` to reduce the base memory footprint by ~1.1 GB, though this slightly degrades model precision.)

**How to verify the fix:**
1. **Log Timestamp Analysis:** Review the system logs to confirm a chronological gap between the "Model Loaded" event and the "Relay Worker/Test Suite Started" event.
2. **Memory Peak Monitoring:** Use a tool like `htop` or `vmstat` during startup to ensure that the RSS of the model stabilizes before the observer models are loaded, verifying that the combined memory ceiling is not breached.
3. **Stress Test:** Run the activation sequence three times consecutively to ensure no race conditions trigger the OOM killer during the handoff.
```

## Timeline

- 2026-12-12T19:04:40Z: run state=awaiting_approval
- 2026-12-12T21:46:24Z: decide by=creator approved=True
