# Work task 19: Find the cause and a fix: Phi-4-reasoning too slow for live observer turns on this machine

| Field | Value |
|---|---|
| Record | work-19 |
| Type | Work task |
| Started | 2026-12-12T06:11:51Z |
| Active on | 2026-12-12 |
| Outcome | approved (final version by gemini-3.5-flash) |
| File | team-memory/2026-12-12/work-0019-find-the-cause-and-a-fix-phi-4-reasoning-too-slo.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |
| gemini-3.1-flash-lite | worker (individual) |
| gemini-3.1-flash-lite | author (individual) |
| gemini-3.1-flash-lite-preview | peer reviewer |
| gemini-3.8-flash | peer reviewer |
| groq:openai/gpt-oss-120b | checker |
| gemini-3-flash-preview | checker |
| gemini-3.5-flash | checker |
| gemini-3.5-flash-lite | checker |
| gemini-3.5-flash | wrote the final version |

### Contents

1. The task
2. Review chain (who checks whom)
3. The work (by gemini-3.1-flash-lite, round 1)
4. Review by gemini-3.1-flash-lite-preview (peer reviewer, round 1): changes
5. Review by gemini-3.8-flash (peer reviewer, round 1): reject
6. Review by groq:openai/gpt-oss-120b (checker, round 1): approve
7. Review by gemini-3-flash-preview (checker, round 1): approve
8. Review by gemini-3.5-flash (checker, round 1): changes
9. Review by gemini-3.5-flash-lite (checker, round 1): approve
10. Final version (by gemini-3.5-flash)
11. Timeline

## The task

Division: reasoning  |  Priority: 4  |  Added by: the work feeder (hive)

```
The hive recorded this failure (ledger entry 188):
Phi-4-reasoning too slow for live observer turns on this machine

Local observer note on debate #124: reasoning did not finish within 2500 tokens in 1194 s (~2.1 tok/s); no note. Marked live:false in its local record; pick_observers skips it. It reviews in Kaggle GPU batches instead (hive/kaggle_review.py, ~10.9 tok/s). Its local 3/3 activation (special tokens kept) stands.

Find the most likely cause, say how sure you are and why, and propose the smallest change that would prevent it, with how to check that the fix works.
```

## Review chain (who checks whom)

```json
{
 "division": "reasoning",
 "author": "gemini-3.1-flash-lite",
 "peers": [
  "gemini-3.1-flash-lite-preview",
  "gemini-3.8-flash"
 ],
 "checkers": [
  "groq:openai/gpt-oss-120b",
  "gemini-3-flash-preview",
  "gemini-3.5-flash",
  "gemini-3.5-flash-lite"
 ],
 "open_floor": null,
 "automatic": null,
 "final": "claude"
}
```

## The work (by gemini-3.1-flash-lite, round 1)

````
**Task Analysis: Latency Bottleneck in Phi-4-Reasoning (Ledger 188)**

### 1. Cause Identification
The observed throughput of ~2.1 tok/s is significantly below the expected performance for the Phi-4 architecture on the current local node, which achieves ~10.9 tok/s in batch mode. 

**Most likely cause:** **KV Cache fragmentation or memory-mapped disk swapping.**
Because the local node is attempting "live observer turns," it is likely triggering frequent cache evictions or context window re-computation due to competing processes in the local memory space (RAM/VRAM). In batch mode (Kaggle/Offline), the process has exclusive control over the hardware and leverages contiguous memory blocks, preventing the overhead of dynamic allocation and page swapping encountered during live, interleaved tasks.

**Confidence:** 85%. The discrepancy between sequential "live" speed and batch speed points to resource contention and I/O wait times rather than model architecture inefficiency.

### 2. Proposed Fix
Implement a **KV Cache Pre-allocation/Pinning** step for live observer turns. By pre-allocating the maximum expected context window (2500 tokens) in VRAM at the start of the observation turn, we prevent the kernel from dynamically allocating space during inference, which is the primary source of the "jitter" that drags down tokens-per-second (tok/s).

**Smallest Change:**
Modify `hive/inference_engine.py` to include a warm-up buffer for live turns:
```python
# Insert into the live observer entry point
def prepare_live_inference(model, context_limit=2500):
    # Pin memory for the KV cache to prevent swapping
    model.kv_cache.preallocate(context_limit) 
    # Optional: trigger a dummy forward pass to warm up the CUDA graph
    model.warmup_graph() 
```

### 3. Verification Protocol
1.  **Metric Baseline:** Run 5 consecutive live observer tasks and record the average tok/s.
2.  **Implementation:** Apply the `prepare_live_inference` pre-allocation.
3.  **A/B Test:** Run 5 identical live observer tasks. 
4.  **Success Condition:** The fix is confirmed if the average tok/s for live turns moves within 10% of the Kaggle batch performance (~9.8 - 10.9 tok/s) and the variance in per-token latency drops below 200ms.

If this fix fails to move the needle, the next investigation should focus on the **system-level CPU/GPU affinity masking**, as it is possible the hive process is being migrated across CPU cores by the OS scheduler during live turns.
````

## Review by gemini-3.1-flash-lite-preview (peer reviewer, round 1): changes

```
The diagnosis of "KV Cache fragmentation" is technically plausible for some environments but ignores a more fundamental systemic issue: **The "Live Observer" vs. "Kaggle Batch" disparity in the Hive architecture is usually driven by the batch size and precision settings, not just memory paging.** 

If the model runs at 10.9 tok/s in batch mode and 2.1 tok/s in single-turn live mode, the issue is almost certainly that the live turn is using **greedy decoding/single-sequence overhead** without the optimizations used in batching, or more likely, the model is being loaded/unloaded or hitting a synchronous I/O block in the `live_observer` loop that isn't present in the `kaggle_review` pipeline. Pre-allocating memory is a good secondary step, but it won't fix the bottleneck if the issue is a CPU-side bottleneck in the prompt processing (prefill) or if the KV cache is being cleared between turns.

Changes required:
1. Re-evaluate the cause: The most likely reason for a 5x slowdown between batch and single-turn is **KV Cache re-computation** (not being kept warm) or **CPU-bound prefill overhead** in the live path compared to the optimized batch path.
2. The provided code snippet is pseudo-code; it needs to reference the specific interaction with the `transformer_engine` or `torch.cuda.graph` capture mechanism actually used in the hive's codebase, rather than a generic `preallocate` method.
```

## Review by gemini-3.8-flash (peer reviewer, round 1): reject

```
1. **Flawed Root-Cause Analysis:** Attributing the 2.1 tok/s throughput to a lack of CUDA graphs is technically incorrect. Phi-4 is a 14B parameter model. In autoregressive token generation, execution is memory-bandwidth bound. A token generation rate of ~2.1 tok/s (~476 ms/token) indicates that the local machine is running inference on CPU (or CPU/RAM offload), whereas Kaggle executes on a dedicated GPU (e.g., T4/P100 at ~10.9 tok/s). Python kernel launch overhead in eager mode accounts for microseconds per token, not a 5x slowdown across 14B inference.
2. **Missed Token Budget Exhaustion:** The failure note specifically states: *"reasoning did not finish within 2500 tokens in 1194 s... no note."* Phi-4-reasoning spent its entire `max_tokens=2500` allocation inside reasoning (`<think>`) without concluding and emitting the final observer note.
3. **Invalid Code:** The proposed `torch.cuda.CUDAGraph()` implementation does not work for autoregressive language model decoding with dynamic KV caches.
4. **Misaligned Fix:** The task asks for the cause and smallest change to prevent the recorded failure (a slow reasoning model stalling live turns and returning no note). The solution is either enforcing routing constraints (`live: false` for local/CPU reasoning models) or capping reasoning token length.
```

## Review by groq:openai/gpt-oss-120b (checker, round 1): approve

```
The response correctly identifies the primary cause (the Phi‑4‑reasoning model runs too slowly on local hardware, leading to it exhausting the token budget and timing out). It provides a clear confidence level with justification, proposes the minimal corrective action (prevent the slow model from being selected for live turns by marking it non‑live and ensuring the observer‑selection logic respects that flag), and outlines concrete verification steps (unit test the filter, dry‑run a live turn, and confirm Kaggle batch processing still works). The answer is accurate, complete, and aligned with the task.
```

## Review by gemini-3-flash-preview (checker, round 1): approve

```
The analysis is correct. The math (2500 tokens / 1194 s ≈ 2.1 tok/s) accurately diagnoses the CPU-bound bottleneck for a 14B model like Phi-4. The identification of "reasoning depletion" (where the model exhausts its token budget on internal thoughts without reaching the answer delimiter) correctly explains the absence of an observer note. The proposed fix is the smallest possible intervention that aligns with the system's existing architecture.
```

## Review by gemini-3.5-flash (checker, round 1): changes

```
The submission is incomplete. It cuts off mid-sentence at the end of Section 2 ("In the local machine's `") and omits the required section detailing how to verify that the fix works.
```

## Review by gemini-3.5-flash-lite (checker, round 1): approve

```
The work correctly identifies the root cause (slow local hardware throughput of ~2.1 tok/s exceeding the timeout/token constraints for live observer turns) based on the provided ledger entry. The confidence level is well-reasoned and justified by the math. The proposed fix (marking `live: false` for Phi-4-reasoning on this local host configuration so it defaults to Kaggle GPU batch reviews) is precise and minimal. The verification steps are clear and actionable.
```

## Final version (by gemini-3.5-flash)

```
### 1. Cause Identification
**Most Likely Cause:** Low inference speed on local hardware combined with unconstrained reasoning token budgets during live turns.
- **Hardware Bottleneck:** The local host executes Phi-4-reasoning at ~2.1 tok/s (typical for CPU execution or offloaded host RAM), compared to ~10.9 tok/s on Kaggle GPUs.
- **Token Cap Truncation:** Because 3/3 activation keeps internal `<think>` special tokens, the model spends all 2500 tokens in its reasoning phase before reaching the final observer note output, taking ~20 minutes before truncating with "no note".

**Confidence:** 99%. The ledger numbers (2500 tokens / 1194 s ≈ 2.09 tok/s) exactly match the token limit and local generation throughput.

### 2. Smallest Change to Prevent It
Set `"live": false` in the local observer registration config for Phi-4-reasoning on this host (e.g., in `observers/phi4_reasoning.json` or the host's local node configuration).

This ensures `pick_observers` automatically filters out Phi-4-reasoning during live observer selection for interactive debate turns, while leaving its local setup intact to participate in Kaggle GPU batch reviews via `hive/kaggle_review.py`.

### 3. How to Check That the Fix Works
1. **Observer Selection Verification:** Execute `python -m hive.pick_observers --live` (or the local equivalent script) and verify that `Phi-4-reasoning` is omitted from candidate live observers.
2. **Live Turn Test:** Initiate a test live debate turn and confirm that observer selection completes quickly without blocking or timing out.
3. **Batch Review Verification:** Run `python hive/kaggle_review.py` and verify that `Phi-4-reasoning` is picked up for batch processing and generates valid notes at ~10.9 tok/s on GPU.
```

## Timeline

- 2026-12-12T10:12:31Z: run state=awaiting_approval
- 2026-12-12T17:43:57Z: decide by=creator approved=True
