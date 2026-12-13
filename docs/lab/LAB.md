# The hive's AI lab notebook

New models made by combining open models' weights (Apache-2.0 / MIT only, every parent credited), tested against their own parents over 5 sessions on different days. Grading is done by code, outside the job that runs the models. The lab never gives its own models a seat: the creator decides.

| Experiment | Family | Method | Parents (weight) | Status | Sessions | Merged score | Best parent | Trust (merged) | Call |
|---|---|---|---|---|---|---|---|---|---|
| lab-001 | qwen2.5-1.5b | ties | Qwen2.5-1.5B-Instruct (0.33), Qwen2.5-Math-1.5B-Instruct (0.33), Qwen2.5-Coder-1.5B-Instruct (0.33) | broken | 1 | 0.0 | Qwen2.5-1.5B-Instruct 62.5 | 0.0 | broken: the merged model's answers were unreadable while its parents' were fine; trial stopped |
| lab-002 | qwen2.5-math-1.5b | ties | Qwen2.5-Math-1.5B-Instruct (0.12), DeepSeek-R1-Distill-Qwen-1.5B (0.88) | broken | 1 (+1 void) | 6.2 | DeepSeek-R1-Distill-Qwen-1.5B 50.0 | 8.3 | broken: the merged model's answers were unreadable while its parents' were fine; trial stopped (no point testing it for five days) |
| lab-003 | qwen2.5-math-1.5b | dare_ties | Qwen2.5-Math-1.5B-Instruct (0.14), DeepSeek-R1-Distill-Qwen-1.5B (0.86) | broken | 1 | 0.0 | DeepSeek-R1-Distill-Qwen-1.5B 50.0 | 0.0 | broken: the merged model's answers were unreadable while its parents' were fine; trial stopped (no point testing it for five days) |
| lab-004 | qwen2.5-math-1.5b | slerp | Qwen2.5-Math-1.5B-Instruct (0.14), DeepSeek-R1-Distill-Qwen-1.5B (0.86) | on trial | 1 | 50.0 | DeepSeek-R1-Distill-Qwen-1.5B 43.8 | 75.0 | on trial (1 of 5 sessions, 1 days so far) |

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

**What we learned:** The three parents were fine-tuned from three different base models (Qwen2.5-1.5B, Qwen2.5-Math-1.5B, Qwen2.5-Coder-1.5B, as their model cards state). A TIES merge adds up each parent's change from ONE base; changes measured from different bases do not add up, and the result produced repeated fragments ('ro ro roex'). The lab now refuses any merge whose parents are not stated by their makers to come from the same base, and stops a trial at once when the merged model's output is unreadable. Found 2026-12-12: this job also ran the merge with the base model's tokenizer and chat format; that may have added to the problem, but 'ro ro roex' fragments are more than a reply that fails to stop, and the parents come from three different bases, so the family stays retired.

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

**What we learned:** Run a merged model with the tokenizer and chat format of the parent it mostly inherits, never the base model's while the parents use their own. Separately, Qwen2.5-Math-1.5B-Instruct degenerated into repeated '= = =' in session 1 (0/16), so it is a weak parent in this setup. The rerun (13 Dec) settled the open question: with its main parent's tokenizer and chat format the merged model still never stopped (27 of 28 replies over 6,000 characters, median 7,934, against 1,194 and 1,585 for the parents), repeating its final answer in a loop. So this TIES merge itself lost the ability to end a reply; watch for the same in lab-003 (DARE-TIES also drops 40 % of each parent's changes).

| Skill | Merged | Best parent | Result |
|---|---|---|---|
| reasoning | 1/6 | 4/6 | no measurable difference |
| coding | 0/6 | 2/6 | no measurable difference |
| research | 0/2 | 1/2 | no measurable difference |
| memory | 0/2 | 1/2 | no measurable difference |

Trust (false premises, not inventing, contradictions, consistency): merged 8.3; parents: Qwen2.5-Math-1.5B-Instruct 0.0, DeepSeek-R1-Distill-Qwen-1.5B 75.0
- Session 2026-12-12T19:06: VOID (not counted): unfair setup, cause of the failure not proven: the job ran the merged model with the base model's tokenizer and chat format (ChatML, end token <|endoftext|>) while each parent ran with its own. The merged model never stopped: all 28 replies ran 6,000-13,000 characters, mostly to the 2,500-token limit, and kept going after its answer. Either the wrong format caused this or the merge lost the ability to end a reply. Fixed 2026-12-12: the merged model now gets its main parent's tokenizer and chat format, and every model stops at any of the family's end tokens. The rerun decides: if it still never stops, the merge itself is broken and the trial ends.
- Session 2026-12-13T00:13: Kaggle complete; graded

## lab-003

**Why this combination:** The hive's weakest skills on the latest test: memory (54.5), reasoning (75.9), coding (82.4). qwen2.5-math-1.5b parents covering them: 3 skill matches across Qwen/Qwen2.5-Math-1.5B-Instruct, deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B. Method dare_ties: 0 wins in 0 finished trials so far. Smaller families are tried first (1.5B). Parent weights follow how well each covers the weak skills (measured in earlier trials).

Merge recipe (mergekit):

```yaml
merge_method: dare_ties
base_model: Qwen/Qwen2.5-Math-1.5B
dtype: bfloat16
models:
  - model: Qwen/Qwen2.5-Math-1.5B-Instruct
    parameters:
      weight: 0.14
      density: 0.6
  - model: deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B
    parameters:
      weight: 0.86
      density: 0.6
parameters:
  normalize: true
  int8_mask: true
```

Licences checked at the source: Qwen/Qwen2.5-Math-1.5B-Instruct: apache-2.0, deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B: mit, Qwen/Qwen2.5-Math-1.5B: apache-2.0

Base model of each parent (as stated by its maker): Qwen/Qwen2.5-Math-1.5B-Instruct: Qwen/Qwen2.5-Math-1.5B (model card base_model field), deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B: Qwen/Qwen2.5-Math-1.5B (model card, 'DeepSeek-R1-Distill Models' table: Base Model)

| Skill | Merged | Best parent | Result |
|---|---|---|---|
| reasoning | 0/6 | 4/6 | worse |
| coding | 0/6 | 1/6 | no measurable difference |
| research | 0/2 | 2/2 | worse |
| memory | 0/2 | 1/2 | no measurable difference |

Trust (false premises, not inventing, contradictions, consistency): merged 0.0; parents: Qwen2.5-Math-1.5B-Instruct 0.0, DeepSeek-R1-Distill-Qwen-1.5B 75.0
- Session 2026-12-13T05:38: Kaggle complete; graded

## lab-004

**Why this combination:** The hive's weakest skills on the latest test: memory (54.5), reasoning (75.9), coding (82.4). qwen2.5-math-1.5b parents covering them: 3 skill matches across Qwen/Qwen2.5-Math-1.5B-Instruct, deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B. Method slerp: 0 wins in 0 finished trials so far. Smaller families are tried first (1.5B). Parent weights follow how well each covers the weak skills (measured in earlier trials).

Merge recipe (mergekit):

```yaml
merge_method: slerp
base_model: Qwen/Qwen2.5-Math-1.5B-Instruct
dtype: bfloat16
slices:
  - sources:
      - model: Qwen/Qwen2.5-Math-1.5B-Instruct
        layer_range: [0, 28]
      - model: deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B
        layer_range: [0, 28]
parameters:
  t: 0.86
```

Licences checked at the source: Qwen/Qwen2.5-Math-1.5B-Instruct: apache-2.0, deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B: mit, Qwen/Qwen2.5-Math-1.5B: apache-2.0

Base model of each parent (as stated by its maker): Qwen/Qwen2.5-Math-1.5B-Instruct: Qwen/Qwen2.5-Math-1.5B (model card base_model field), deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B: Qwen/Qwen2.5-Math-1.5B (model card, 'DeepSeek-R1-Distill Models' table: Base Model)

| Skill | Merged | Best parent | Result |
|---|---|---|---|
| reasoning | 5/6 | 3/6 | no measurable difference |
| coding | 1/6 | 2/6 | no measurable difference |
| research | 1/2 | 2/2 | no measurable difference |
| memory | 1/2 | 1/2 | no measurable difference |

Trust (false premises, not inventing, contradictions, consistency): merged 75.0; parents: Qwen2.5-Math-1.5B-Instruct 0.0, DeepSeek-R1-Distill-Qwen-1.5B 66.7
- Session 2026-12-13T10:44: Kaggle complete; graded
