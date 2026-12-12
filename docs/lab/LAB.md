# The hive's AI lab notebook

New models made by combining open models' weights (Apache-2.0 / MIT only, every parent credited), tested against their own parents over 5 sessions on different days. Grading is done by code, outside the job that runs the models. The lab never gives its own models a seat: the creator decides.

| Experiment | Family | Method | Parents (weight) | Status | Sessions | Merged score | Best parent | Trust (merged) | Call |
|---|---|---|---|---|---|---|---|---|---|
| lab-001 | qwen2.5-1.5b | ties | Qwen2.5-1.5B-Instruct (0.33), Qwen2.5-Math-1.5B-Instruct (0.33), Qwen2.5-Coder-1.5B-Instruct (0.33) | broken | 1 | 0.0 | Qwen2.5-1.5B-Instruct 62.5 | 0.0 | broken: the merged model's answers were unreadable while its parents' were fine; trial stopped |
| lab-002 | qwen2.5-math-1.5b | ties | Qwen2.5-Math-1.5B-Instruct (0.12), DeepSeek-R1-Distill-Qwen-1.5B (0.88) | on trial | 0 | - | - - | - | - |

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

Base model of each parent (as stated by its maker): Qwen/Qwen2.5-1.5B-Instruct: Qwen/Qwen2.5-1.5B (model card base_model field), Qwen/Qwen2.5-Math-1.5B-Instruct: Qwen/Qwen2.5-Math-1.5B (model card base_model field), Qwen/Qwen2.5-Coder-1.5B-Instruct: Qwen/Qwen2.5-Coder-1.5B (model card base_model field)

**What we learned:** The three parents were fine-tuned from three different base models (Qwen2.5-1.5B, Qwen2.5-Math-1.5B, Qwen2.5-Coder-1.5B, as their model cards state). A TIES merge adds up each parent's change from ONE base; changes measured from different bases do not add up, and the result produced repeated fragments ('ro ro roex'). The lab now refuses any merge whose parents are not stated by their makers to come from the same base, and stops a trial at once when the merged model's output is unreadable.

| Skill | Merged | Best parent | Result |
|---|---|---|---|
| reasoning | 0/6 | 5/6 | worse |
| coding | 0/6 | 4/6 | worse |
| research | 0/2 | 0/2 | no measurable difference |
| memory | 0/2 | 1/2 | no measurable difference |

Trust (false premises, not inventing, contradictions, consistency): merged 0.0; parents: Qwen2.5-1.5B-Instruct 41.7, Qwen2.5-Math-1.5B-Instruct 0.0, Qwen2.5-Coder-1.5B-Instruct 25.0
- Session 2026-12-12T00:35: Kaggle complete; graded

## lab-002

**Why this combination:** The hive's weakest skills on the latest test: memory (62.5), coding (76.9), reasoning (82.1). qwen2.5-math-1.5b parents covering them: 3 skill matches across Qwen/Qwen2.5-Math-1.5B-Instruct, deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B. Method ties: 0 wins in 0 finished trials so far. Smaller families are tried first (1.5B). Parent weights follow how well each covers the weak skills (measured in earlier trials).

Merge recipe (mergekit):

```yaml
merge_method: ties
base_model: Qwen/Qwen2.5-Math-1.5B
dtype: bfloat16
models:
  - model: Qwen/Qwen2.5-Math-1.5B-Instruct
    parameters:
      weight: 0.12
      density: 0.6
  - model: deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B
    parameters:
      weight: 0.88
      density: 0.6
parameters:
  normalize: true
  int8_mask: true
```

Licences checked at the source: Qwen/Qwen2.5-Math-1.5B-Instruct: apache-2.0, deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B: mit, Qwen/Qwen2.5-Math-1.5B: apache-2.0

Base model of each parent (as stated by its maker): Qwen/Qwen2.5-Math-1.5B-Instruct: Qwen/Qwen2.5-Math-1.5B (model card base_model field), deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B: Qwen/Qwen2.5-Math-1.5B (model card, 'DeepSeek-R1-Distill Models' table: Base Model)
