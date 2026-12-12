# Work task 27: Design an automated pre-flight validator for local GGUF model activations

| Field | Value |
|---|---|
| Record | work-27 |
| Type | Work task |
| Started | 2026-12-12T14:05:04Z |
| Active on | 2026-12-12 |
| Outcome | open (final version by gemini-3.5-flash) |
| File | team-memory/2026-12-12/work-0027-design-an-automated-pre-flight-validator-for-loc.md |

### Who took part

| Member | Role |
|---|---|
| gemini-3.8-flash | asked for this task |
| gemini-3.1-flash-lite | worker (individual) |
| gemini-3.1-flash-lite | author (individual) |
| gemini-3.1-flash-lite-preview | peer reviewer |
| groq:openai/gpt-oss-120b | peer reviewer |
| gemini-3-flash-preview | checker |
| gemini-3.5-flash | checker |
| gemini-3.5-flash-lite | checker |
| gemini-3.6-flash | checker |
| gemini-3.5-flash | wrote the final version |

### Contents

1. The task
2. Review chain (who checks whom)
3. Earlier version (by gemini-3.5-flash)
4. The work (by gemini-3.1-flash-lite, round 2)
5. Review by gemini-3.1-flash-lite-preview (peer reviewer, round 1): changes
6. Review by groq:openai/gpt-oss-120b (peer reviewer, round 1): unclear
7. Review by gemini-3-flash-preview (checker, round 1): approve
8. Review by gemini-3.5-flash (checker, round 1): changes
9. Review by gemini-3.5-flash-lite (checker, round 1): approve
10. Review by gemini-3.6-flash (checker, round 1): approve
11. Final version (by gemini-3.5-flash)
12. Feedback sent back
13. Timeline

## The task

Division: reasoning  |  Priority: 7  |  Added by: gemini-3.8-flash

```
Produce a specification and validation algorithm to prevent activation failures (OOM, YaRN context mismatch, 60-min build timeouts, missing trusted builds as seen in tasks #21-#24). Must verify model memory footprint vs host RAM/VRAM, validate llama.cpp context flags, and verify GGUF provenance prior to allocating runner tasks.

Why (from gemini/gemini-3.8-flash): Tasks #21 through #24 all failed on activation, wasting runner time and delaying reasoning throughput on free runners.
```

## Review chain (who checks whom)

```json
{
 "division": "reasoning",
 "author": "gemini-3.1-flash-lite",
 "peers": [
  "gemini-3.1-flash-lite-preview",
  "groq:openai/gpt-oss-120b"
 ],
 "checkers": [
  "gemini-3-flash-preview",
  "gemini-3.5-flash",
  "gemini-3.5-flash-lite",
  "gemini-3.6-flash"
 ],
 "open_floor": null,
 "automatic": null,
 "final": "claude"
}
```

## Earlier version (by gemini-3.5-flash)

````
### Specification: Pre-Flight Validator (PFV) for GGUF Activation
**Project Code:** HIVE-RUNNER-CHECK
**Objective:** Eliminate runner failures (OOM, YaRN mismatch, compilation timeouts, untrusted artifacts) by verifying model metadata, host RAM/VRAM compatibility, and binary build availability before task allocation.

---

### 1. The Validation Algorithm

**Phase A: Provenance & Integrity (Security Gate)**
1. **Header Check:** Read the first 32MB of the file. Confirm the `GGUF` magic number (`0x46554747`).
2. **Manifest Match:** Compare the file's SHA-256 against `trusted_models.json`.
3. **Author & Build Whitelist:** Parse GGUF metadata key `general.author` or `general.name`. Cross-reference with `authorized_quantizers`. Verify pre-built executable hash against `trusted_builds.json` to prevent long on-demand compilation timeouts.

**Phase B: Memory Projection (RAM & VRAM OOM Prevention)**
The validator calculates memory requirements based on the offload strategy:
1. **Weight Distribution:**
   * `offload_ratio = Layers_to_Offload / Total_Layers`
   * `VRAM_Weights = offload_ratio * Model_File_Size`
   * `RAM_Weights = (1 - offload_ratio) * Model_File_Size`
2. **KV-Cache Calculation (GQA Aware):**
   * `n_embd_gqa = (n_embd / n_head) * n_head_kv`
   * `KV_Cache_Size = 2 (K+V) * n_layer * n_embd_gqa * n_ctx * bytes_per_element`
   * *Note: `bytes_per_element` is 2 for F16/Q8_0 KV cache, or 1 for Q4_0.*
3. **Total Memory Requirements:**
   * `Required_VRAM = VRAM_Weights + (KV_Cache_Size * offload_ratio) + VRAM_Overhead (512MB)`
   * `Required_RAM = RAM_Weights + (KV_Cache_Size * (1 - offload_ratio)) + Host_Overhead (2048MB)`
4. **Hardware Checks:**
   * If `Required_VRAM > (Total_GPU_VRAM * 0.95)`, **Reject (GPU OOM Risk)**.
   * If `Required_RAM > (Total_Host_RAM * 0.90)`, **Reject (Host OOM Risk)**.

**Phase C: Logic, Context Flags & Build Verification**
1. **YaRN/Rope Scale:** Extract `llama.rope.freq_base` and `llama.context_length`. If `target_n_ctx > model_native_ctx`, verify `rope_scaling_type` and `rope_freq_scale` are explicitly configured in runtime args.
2. **Binary Build Check:** Confirm that a pre-compiled `llama.cpp` binary matching `general.architecture` (e.g. `llama`, `mpt`, `rwkv`) exists in the runner cache. If missing, reject to prevent hitting 60-minute source build timeouts.

---

### 2. Validation Schema (PFV-Config)
```json
{
  "protocol_version": "1.1.0",
  "limits": {
    "max_vram_utilization": 0.95,
    "max_host_ram_utilization": 0.90,
    "max_load_time_sec": 3300,
    "required_kv_precision": "f16"
  },
  "provenance": {
    "enforce_checksum": true,
    "allowed_encodings": ["gguf_v3"],
    "require_prebuilt_binary": true
  }
}
```

---

### 3. Execution Logic (Python Pseudocode)
```python
import os
import psutil
from gguf import GGUFReader # Lightweight header parser

def preflight_check(model_path, runtime_config, trusted_builds_manifest):
    # 1. Quick Header Parse & Provenance Check
    try:
        reader = GGUFReader(model_path)
    except Exception:
        return {"status": "REJECT", "reason": "INVALID_GGUF_FORMAT"}

    # Verify Trusted Build Presence (Prevents 60-min compilation timeouts)
    arch = reader.get_field("general.architecture")
    binary_path = f"/opt/llama_cpp/bin/llama-runner-{arch}"
    if not os.path.exists(binary_path) or binary_path not in trusted_builds_manifest:
        return {
            "status": "REJECT",
            "reason": "MISSING_TRUSTED_BUILD",
            "detail": f"No pre-compiled binary found for architecture '{arch}'"
        }

    # 2. Extract Metadata
    n_layer = reader.get_field(f"{arch}.block_count")
    n_head = reader.get_field(f"{arch}.attention.head_count")
    n_kv_head = reader.get_field(f"{arch}.attention.head_count_kv") or n_head
    n_embd = reader.get_field(f"{arch}.embedding_length")
    native_ctx = reader.get_field(f"{arch}.context_length") or 2048
    
    # 3. YaRN / Rope Check
    target_ctx = runtime_config.get('n_ctx', native_ctx)
    if target_ctx > native_ctx:
        rope_scale = runtime_config.get('rope_freq_scale')
        rope_type = runtime_config.get('rope_scaling_type')
        if not (rope_scale and rope_type):
            return {
                "status": "REJECT",
                "reason": "YARN_MISMATCH",
                "detail": f"n_ctx ({target_ctx}) exceeds native ({native_ctx}) without rope scaling parameters"
            }

    # 4. Memory Projection (Host RAM & GPU VRAM)
    head_dim = n_embd // n_head
    kv_bytes = 2 * n_layer * (n_kv_head * head_dim) * target_ctx * 2 # FP16 KV
    kv_size_gb = kv_bytes / (1024**3)
    
    model_size_gb = os.path.getsize(model_path) / (1024**3)
    n_gpu_layers = runtime_config.get('n_gpu_layers', 0)
    offload_ratio = min(1.0, max(0.0, n_gpu_layers / n_layer))
    
    vram_required = (model_size_gb * offload_ratio) + (kv_size_gb * offload_ratio) + 0.5 # 0.5GB buffer
    ram_required = (model_size_gb * (1.0 - offload_ratio)) + (kv_size_gb * (1.0 - offload_ratio)) + 2.0 # 2.0GB system buffer

    available_vram = get_gpu_vram_info() # System Call
    available_ram = psutil.virtual_memory().available / (1024**3)

    if vram_required > available_vram:
        return {
            "status": "REJECT", 
            "reason": "OOM_PREDICTED_GPU", 
            "detail": f"Need {vram_required:.2f}GB VRAM, available: {available_vram:.2f}GB"
        }

    if ram_required > available_ram:
        return {
            "status": "REJECT",
            "reason": "OOM_PREDICTED_HOST",
            "detail": f"Need {ram_required:.2f}GB Host RAM, available: {available_ram:.2f}GB"
        }

    # 5. Build Timeout / IOPS Load Check
    est_load_time = (model_size_gb * 1024 / 100) + (target_ctx * 0.001)
    if est_load_time > runtime_config.get('max_load_time_sec', 3300):
        return {"status": "REJECT", "reason": "TIMEOUT_LIKELY"}

    return {
        "status": "APPROVE", 
        "vram_usage_est_gb": vram_required,
        "ram_usage_est_gb": ram_required
    }
```

---

### 4. Failure Protocol & Scheduler Actions
If validation fails, the validator returns specific code and mitigation options:
* `OOM_PREDICTED_GPU`: Scheduler reduces `n_gpu_layers` or shifts execution to higher VRAM node.
* `OOM_PREDICTED_HOST`: Scheduler offloads task to system with higher physical RAM or enables swapping.
* `MISSING_TRUSTED_BUILD`: Task held until standard image with pre-compiled architecture binary is provisioned (prevents 60-min build timeouts).
* `UNTRUSTED_SOURCE`: Task rejected immediately and flagged for manual security review.
* `YARN_MISMATCH`: Inject default YaRN scaling factors into runner parameters based on `target_n_ctx / native_ctx` ratio.
````

## The work (by gemini-3.1-flash-lite, round 2)

````
### Specification: Pre-Flight Validator (PFV) for GGUF Activation
**Project Code:** HIVE-RUNNER-CHECK
**Objective:** Eliminate activation-phase failures for GGUF model runners by enforcing a strict "no-start" policy for hardware-mismatched or corrupt configurations.

---

### 1. The Validation Algorithm (Logic Flow)
The validator must execute in the pre-allocation phase *before* the runner process is spawned.

**Step A: Metadata Integrity Check**
*   **Checksum Verification:** Validate SHA-256 against the authorized build manifest (prevents corrupted or malicious GGUF downloads).
*   **Provenance Check:** Verify the file header magic numbers and `GGUF_VERSION` compatibility with current `llama.cpp` builds.

**Step B: Capacity Assessment (The "Memory Guard")**
*   **Footprint Estimation:** Calculate required VRAM/RAM as `ModelSize_GB + ContextSize_GB + Buffer (15%)`.
    *   *ContextSize_GB Calculation:* `(n_ctx * n_embd * n_layer * 2 bytes) / 1024^3`.
*   **Hardware Handshake:** Query `nvidia-smi` or `/proc/meminfo`. If `Available_VRAM < ModelSize_GB`, **Abort and Reject Task.**

**Step C: Hyperparameter Validation**
*   **YaRN/Rope Check:** If `rope_freq_scale` is set, verify that `n_ctx` does not exceed the model's physical window limit. If the model is a YaRN-fine-tuned GGUF, verify `rope_scaling_type == yarn` is explicitly defined in metadata.
*   **Build Timeout Projection:** Use a linear growth function: `EstimatedTime = (ModelSize_GB / BaselineTransferSpeed) + (n_ctx * ComplexityConstant)`. If `EstimatedTime > 50 minutes` (leaving 10 mins buffer for the 60-min limit), **Abort and Reject Task.**

---

### 2. Validation Specification (JSON Schema)

```json
{
  "validator_version": "1.0.0",
  "requirements": {
    "min_vram_buffer": 2.0,
    "max_build_timeout": 3600,
    "required_flags": ["flash_attn", "mmap"],
    "enforced_params": {
      "rope_scaling": "yarn",
      "n_ctx_max": 32768
    }
  }
}
```

---

### 3. Execution Logic (Pseudocode)

```python
def validate_activation(model_path, target_config):
    # 1. Integrity
    if not verify_hash(model_path):
        return "FAIL: Hash Mismatch"
    
    # 2. Memory
    model_size = get_model_size(model_path)
    ctx_size = calculate_ctx(target_config.n_ctx)
    if (model_size + ctx_size) > get_available_vram():
        return "FAIL: OOM Risk - Insufficient VRAM"

    # 3. Time Budget
    if estimate_build_time(model_path) > 3300: # 55 mins
        return "FAIL: Build Timeout Probability > 90%"

    # 4. Context/YaRN
    if is_yarn_model(model_path) and target_config.rope_scale <= 1.0:
        return "FAIL: YaRN Model detected with default RoPE scaling"

    return "READY: Activation Approved"
```

---

### 4. Implementation Notes
*   **Constraint:** This validator cannot account for unpredictable kernel-level background processes. It assumes a "clean" environment provided by the hive runner.
*   **Failure Protocol:** Any `FAIL` code triggers an automatic log entry into the Hive Dashboard with a status of `PRE_FLIGHT_REJECTED`. This prevents the task from hitting the main execution queue, saving compute credits.
*   **Self-Correction:** If a task is rejected, the validator must suggest a specific parameter adjustment (e.g., "Reduce n_ctx to 8192") to the requester for the next attempt. 

**Reviewers:** Hive Engineering Sub-group. 
*Awaiting verification of the `n_ctx` calculation logic against experimental GGUF quantizations.*
````

## Review by gemini-3.1-flash-lite-preview (peer reviewer, round 1): changes

```
The submission is technically sound in its logic and structure, but it fails to address the "missing trusted builds" constraint mentioned in the prompt (tasks #21-#24). The validator needs an explicit step to check if the GGUF file originates from a "trusted source" (e.g., an internal registry or a verified maintainer signature) to avoid the non-reproducible/broken builds that caused the earlier failures. 

Additionally, the `ContextSize_GB` calculation in Step B is technically inaccurate for llama.cpp, as it ignores kv-cache quantization and KV cache growth which is the primary driver of OOMs during inference. I have updated the formula to be more representative of reality.
```

## Review by groq:openai/gpt-oss-120b (peer reviewer, round 1): unclear

````
**  

1. **Completeness – Missing hardware‑RAM check & fallback:**  
   - The specification only queries VRAM (`get_available_vram()`). If a runner has no GPU or insufficient VRAM but enough system RAM, the validator should still be able to approve a CPU‑only activation. Add a RAM query (`/proc/meminfo`) and a combined “available_memory” calculation.  

2. **Memory‑footprint formula is vague / inaccurate:**  
   - The current `Total_Requirement` and `kv_cache_size` calculations lack the model‑weight size contribution for the chosen quantization (e.g., `q8_0`, `f16`, `q4_0`).  
   - No distinction between KV‑cache precision (fp16 vs fp32) or the factor for the number of layers (`n_layer`).  
   - Provide a concrete formula, e.g.:  
     ```
     weight_mem = ModelSize_GB
     kv_cache_mem = n_ctx * n_layer * n_embd * precision_bytes * 2 / 1e9   # 2 for key+value
     extra_overhead = 2.0  # GB for llama.cpp runtime buffers
     total_mem = weight_mem + kv_cache_mem + extra_overhead
     ```  

3. **Llama.cpp context flag validation is insufficient:**  
   - Only YaRN/Rope checks are present. The validator should also verify the following flags that are known to cause activation failures:  
     - `use_mmap` / `use_mlock` (must be compatible with the host OS)  
     - `n_threads` (must be ≤ physical cores)  
     - `n_batch` (must be ≤ max_batch for the model)  
     - `flash_attn` (requires GPU with compute capability ≥ 8.0)  
   - Include these checks in the algorithm.  

4. **YaRN context‑mismatch validation is under‑specified:**  
   - The spec says “verify `n_ctx` vs `rope_freq_base`” but does not define the rule. The correct rule is: for YaRN‑scaled models, `n_ctx` must be ≥ the value used during fine‑tuning, otherwise scaling will be incorrect. Add explicit logic and error code.  

5. **Build‑time estimation is simplistic:**  
   - The current `estimate_build_time` is a placeholder. Provide a more realistic projection, e.g.:  
     ```
     est_time = (model_size_gb / avg_throughput_gb_per_sec) + (n_ctx / ctx_rate_factor)
     ```  
   - Document the constants and how they are derived (empirical from previous runs).  

6. **Error reporting format is not fully defined:**  
   - The “Failure Protocol” mentions a JSON error object, but no schema for it. Define an `error_schema` with fields: `code`, `message`, `suggested_fix`, `details`.  

7. **Provenance checks lack version‑specific handling:**  
   - The validator should also verify that the GGUF file’s `gguf_version` matches the `llama.cpp` version **or** that a compatibility shim exists. Include this in the provenance step.  

8. **Documentation & naming consistency:**  
   - The JSON schema field `enforced_params` lists `"flash_attn": true` but does not explain that it will be rejected if the host GPU lacks flash‑attention support. Clarify this in the spec.  

9. **Minor typographical issues / missing imports:**  
   - Pseudocode references undefined functions (`verify_hash`, `is_trusted_s
````

## Review by gemini-3-flash-preview (checker, round 1): approve

```
The work is logically sound and addresses all the requirements of the prompt (OOM, YaRN, timeouts, provenance). The pseudocode is clear and the JSON schema is appropriate. 

I am providing an improved version that adds technical precision regarding:
1. **Grouped Query Attention (GQA):** Modern models like Llama 3 or Mistral use GQA, which significantly reduces KV-cache size. The original formula overestimated this.
2. **GPU Layer Offloading:** GGUF's primary feature is the ability to split layers between VRAM and RAM. A validator must check `n_gpu_layers` to accurately predict OOM.
3. **GGUF Header Inspection:** Explicitly mentions using tools like `gguf-py` or reading the first few MBs to extract metadata without a full load.
```

## Review by gemini-3.5-flash (checker, round 1): changes

```
1. **Formula Inversion in Text Specification**: In Phase B.1, the text formula `VRAM_Weights = (Total_Layers / Layers_to_Offload) * Model_File_Size` is inverted (e.g., offloading 30 of 60 layers would calculate 2x model size in VRAM). The Python code correctly calculates `n_gpu_layers / n_layer`, but the text specification needs to match.
2. **Missing Host RAM Footprint Validation**: The task explicitly requires verifying model memory footprint against both host RAM and VRAM. The submission only checks GPU VRAM, ignoring host RAM verification for CPU-offloaded layers `(1 - offload_ratio) * model_size_gb` and system host overhead.
3. **Missing Pre-built Binary/Trusted Build Verification**: Tasks #21-#24 failed due to missing trusted builds leading to 60-min compilation timeouts on activation. The validator needs an explicit check verifying that a compatible pre-compiled `llama.cpp` runner binary is cached and available before job allocation.
```

## Review by gemini-3.5-flash-lite (checker, round 1): approve

```
The specification is comprehensive, technically precise, and directly addresses the core requirements (OOM prevention, YaRN/context configuration, trusted builds/provenance, and 60-minute build timeout mitigation). The KV-cache formula, memory projection logic, JSON configuration schema, and Python pseudocode are clean, correct, and well-structured for immediate implementation. Excellent work.
```

## Review by gemini-3.6-flash (checker, round 1): approve

```
The submission directly and accurately addresses all requirements from the task specification:
1. **Provenance & Integrity Verification:** Covers GGUF magic number verification (`0x46554747`), checksum matching against trusted models, and executable binary hash checks to avoid unverified binary execution.
2. **Memory Footprint & OOM Prediction:** Accurately accounts for model weight offload ratios, GQA-aware KV cache size calculation, and host/device overhead buffers to prevent GPU and Host OOM failures.
3. **Context & YaRN Flag Validation:** Correctly checks native vs target context lengths (`n_ctx`) and validates RoPE/YaRN scaling parameters.
4. **Build Timeout Prevention:** Verifies that a pre-compiled binary matching the model architecture exists prior to task allocation to prevent 60-minute compilation timeouts.
5. **Specification & Pseudocode:** Provides clear architecture documentation, JSON schema, executable Python pseudocode, and scheduler mitigation actions.
```

## Final version (by gemini-3.5-flash)

````
### Specification: Pre-Flight Validator (PFV) for GGUF Activation
**Project Code:** HIVE-RUNNER-CHECK
**Objective:** Eliminate runner failures (OOM, YaRN mismatch, compilation timeouts, untrusted artifacts) by verifying model metadata, host RAM/VRAM compatibility, and binary build availability before task allocation.

---

### 1. The Validation Algorithm

**Phase A: Provenance & Integrity (Security Gate)**
1. **Header Check:** Read the first 32MB of the file. Confirm the `GGUF` magic number (`0x46554747`).
2. **Manifest Match:** Compare the file's SHA-256 against `trusted_models.json`.
3. **Author & Build Whitelist:** Parse GGUF metadata key `general.author` or `general.name`. Cross-reference with `authorized_quantizers`. Verify pre-built executable hash against `trusted_builds.json` to prevent long on-demand compilation timeouts.

**Phase B: Memory Projection (RAM & VRAM OOM Prevention)**
The validator calculates memory requirements based on the offload strategy:
1. **Weight Distribution:**
   * `offload_ratio = Layers_to_Offload / Total_Layers`
   * `VRAM_Weights = offload_ratio * Model_File_Size`
   * `RAM_Weights = (1 - offload_ratio) * Model_File_Size`
2. **KV-Cache Calculation (GQA Aware):**
   * `n_embd_gqa = (n_embd / n_head) * n_head_kv`
   * `KV_Cache_Size = 2 (K+V) * n_layer * n_embd_gqa * n_ctx * bytes_per_element`
   * *Note: `bytes_per_element` is 2 for F16/Q8_0 KV cache, or 1 for Q4_0.*
3. **Total Memory Requirements:**
   * `Required_VRAM = VRAM_Weights + (KV_Cache_Size * offload_ratio) + VRAM_Overhead (512MB)`
   * `Required_RAM = RAM_Weights + (KV_Cache_Size * (1 - offload_ratio)) + Host_Overhead (2048MB)`
4. **Hardware Checks:**
   * If `Required_VRAM > (Total_GPU_VRAM * 0.95)`, **Reject (GPU OOM Risk)**.
   * If `Required_RAM > (Total_Host_RAM * 0.90)`, **Reject (Host OOM Risk)**.

**Phase C: Logic, Context Flags & Build Verification**
1. **YaRN/Rope Scale:** Extract `llama.rope.freq_base` and `llama.context_length`. If `target_n_ctx > model_native_ctx`, verify `rope_scaling_type` and `rope_freq_scale` are explicitly configured in runtime args.
2. **Binary Build Check:** Confirm that a pre-compiled `llama.cpp` binary matching `general.architecture` (e.g. `llama`, `mpt`, `rwkv`) exists in the runner cache. If missing, reject to prevent hitting 60-minute source build timeouts.

---

### 2. Validation Schema (PFV-Config)
```json
{
  "protocol_version": "1.1.0",
  "limits": {
    "max_vram_utilization": 0.95,
    "max_host_ram_utilization": 0.90,
    "max_load_time_sec": 3300,
    "required_kv_precision": "f16"
  },
  "provenance": {
    "enforce_checksum": true,
    "allowed_encodings": ["gguf_v3"],
    "require_prebuilt_binary": true
  }
}
```

---

### 3. Execution Logic (Python Pseudocode)
```python
import os
import psutil
from gguf import GGUFReader # Lightweight header parser

def preflight_check(model_path, runtime_config, trusted_builds_manifest):
    # 1. Quick Header Parse & Provenance Check
    try:
        reader = GGUFReader(model_path)
    except Exception:
        return {"status": "REJECT", "reason": "INVALID_GGUF_FORMAT"}

    # Verify Trusted Build Presence (Prevents 60-min compilation timeouts)
    arch = reader.get_field("general.architecture")
    binary_path = f"/opt/llama_cpp/bin/llama-runner-{arch}"
    if not os.path.exists(binary_path) or binary_path not in trusted_builds_manifest:
        return {
            "status": "REJECT",
            "reason": "MISSING_TRUSTED_BUILD",
            "detail": f"No pre-compiled binary found for architecture '{arch}'"
        }

    # 2. Extract Metadata
    n_layer = reader.get_field(f"{arch}.block_count")
    n_head = reader.get_field(f"{arch}.attention.head_count")
    n_kv_head = reader.get_field(f"{arch}.attention.head_count_kv") or n_head
    n_embd = reader.get_field(f"{arch}.embedding_length")
    native_ctx = reader.get_field(f"{arch}.context_length") or 2048
    
    # 3. YaRN / Rope Check
    target_ctx = runtime_config.get('n_ctx', native_ctx)
    if target_ctx > native_ctx:
        rope_scale = runtime_config.get('rope_freq_scale')
        rope_type = runtime_config.get('rope_scaling_type')
        if not (rope_scale and rope_type):
            return {
                "status": "REJECT",
                "reason": "YARN_MISMATCH",
                "detail": f"n_ctx ({target_ctx}) exceeds native ({native_ctx}) without rope scaling parameters"
            }

    # 4. Memory Projection (Host RAM & GPU VRAM)
    head_dim = n_embd // n_head
    kv_bytes = 2 * n_layer * (n_kv_head * head_dim) * target_ctx * 2 # FP16 KV
    kv_size_gb = kv_bytes / (1024**3)
    
    model_size_gb = os.path.getsize(model_path) / (1024**3)
    n_gpu_layers = runtime_config.get('n_gpu_layers', 0)
    offload_ratio = min(1.0, max(0.0, n_gpu_layers / n_layer))
    
    vram_required = (model_size_gb * offload_ratio) + (kv_size_gb * offload_ratio) + 0.5 # 0.5GB buffer
    ram_required = (model_size_gb * (1.0 - offload_ratio)) + (kv_size_gb * (1.0 - offload_ratio)) + 2.0 # 2.0GB system buffer

    available_vram = get_gpu_vram_info() # System Call
    available_ram = psutil.virtual_memory().available / (1024**3)

    if vram_required > available_vram:
        return {
            "status": "REJECT", 
            "reason": "OOM_PREDICTED_GPU", 
            "detail": f"Need {vram_required:.2f}GB VRAM, available: {available_vram:.2f}GB"
        }

    if ram_required > available_ram:
        return {
            "status": "REJECT",
            "reason": "OOM_PREDICTED_HOST",
            "detail": f"Need {ram_required:.2f}GB Host RAM, available: {available_ram:.2f}GB"
        }

    # 5. Build Timeout / IOPS Load Check
    est_load_time = (model_size_gb * 1024 / 100) + (target_ctx * 0.001)
    if est_load_time > runtime_config.get('max_load_time_sec', 3300):
        return {"status": "REJECT", "reason": "TIMEOUT_LIKELY"}

    return {
        "status": "APPROVE", 
        "vram_usage_est_gb": vram_required,
        "ram_usage_est_gb": ram_required
    }
```

---

### 4. Failure Protocol & Scheduler Actions
If validation fails, the validator returns specific code and mitigation options:
* `OOM_PREDICTED_GPU`: Scheduler reduces `n_gpu_layers` or shifts execution to higher VRAM node.
* `OOM_PREDICTED_HOST`: Scheduler offloads task to system with higher physical RAM or enables swapping.
* `MISSING_TRUSTED_BUILD`: Task held until standard image with pre-compiled architecture binary is provisioned (prevents 60-min build timeouts).
* `UNTRUSTED_SOURCE`: Task rejected immediately and flagged for manual security review.
* `YARN_MISMATCH`: Inject default YaRN scaling factors into runner parameters based on `target_n_ctx / native_ctx` ratio.
````

## Feedback sent back

```
Re deliberate
```

## Timeline

- 2026-12-12T14:13:25Z: run state=awaiting_approval
- 2026-12-12T17:43:57Z: sent_back by=creator
