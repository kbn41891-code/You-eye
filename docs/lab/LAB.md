# The hive's AI lab notebook

New models made by combining open models' weights (Apache-2.0 / MIT only, every parent credited), tested against their own parents over 5 sessions on different days. Grading is done by code, outside the job that runs the models. The lab never gives its own models a seat: the creator decides.

| Experiment | Family | Method | Parents (weight) | Status | Sessions | Merged score | Best parent | Trust (merged) | Call |
|---|---|---|---|---|---|---|---|---|---|
| lab-001 | qwen2.5-1.5b | ties | Qwen2.5-1.5B-Instruct (0.33), Qwen2.5-Math-1.5B-Instruct (0.33), Qwen2.5-Coder-1.5B-Instruct (0.33) | on trial | 0 | - | - - | - | - |

## lab-001

**Why this combination:** The hive's weakest skills on the latest test: memory (62.5), coding (76.9), reasoning (82.1). qwen2.5-1.5b parents covering them: 3 skill matches across Qwen/Qwen2.5-1.5B-Instruct, Qwen/Qwen2.5-Math-1.5B-Instruct, Qwen/Qwen2.5-Coder-1.5B-Instruct. Method ties: 0 wins in 0 finished trials so far. Smaller families are tried first (1.5B). Parent weights follow how well each covers the weak skills (from their stated purpose; no lab data yet).

Merge recipe (mergekit):

```yaml
merge_method: ties
base_model: Qwen/Qwen2.5-1.5B
dtype: bfloat16
models:
  - model: Qwen/Qwen2.5-1.5B-Instruct
    parameters:
      weight: 0.33
      density: 0.6
  - model: Qwen/Qwen2.5-Math-1.5B-Instruct
    parameters:
      weight: 0.33
      density: 0.6
  - model: Qwen/Qwen2.5-Coder-1.5B-Instruct
    parameters:
      weight: 0.33
      density: 0.6
parameters:
  normalize: true
  int8_mask: true
```

Licences checked at the source: Qwen/Qwen2.5-1.5B-Instruct: apache-2.0, Qwen/Qwen2.5-Math-1.5B-Instruct: apache-2.0, Qwen/Qwen2.5-Coder-1.5B-Instruct: apache-2.0, Qwen/Qwen2.5-1.5B: apache-2.0
