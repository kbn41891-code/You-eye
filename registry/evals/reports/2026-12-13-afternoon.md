# Hive test report: 2026-12-13 afternoon (2026-12-13-afternoon)

Run 7, started 2026-12-13T20:46:07Z UTC (2:46 PM CST), took 340 s. Members tested: 6; waiting their turn (free-limit rotation): 17.

## 1. Overall hive performance

| Score | Now | k / n |
|---|---|---|
| Overall capability | 71.1 | avg of 9 |
| Reasoning | 81.8 | 18 / 22 |
| Coding | 76.9 | 10 / 13 |
| Research | 84.6 | 11 / 13 |
| Memory | 55.6 | 5 / 9 |
| Creativity | 52.1 | avg of 4 |
| Collaboration | 50.0 | avg of 4 |
| Efficiency | 78.1 | avg of 5 |
| Training retention | 77.8 | 21 / 27 |
| Generalization | 83.3 | 10 / 12 |

Scores are 0-100. Reasoning, coding, research and memory: share of NEW questions answered right. Retention: the permanent private questions. Generalization: new versions of those questions. Creativity: blind panel. Collaboration: 50 = discussing changed nothing; above 50 = members fixed more answers than they broke after seeing each other's. Efficiency: right answers, with fewer words scoring higher.

## 2. Individual members

| Member | Overall | Reason | Code | Research | Memory | Creative | Retention | General. | Effic. | Calls | Errors | Median s | Tokens out |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gemini-flash-lite-latest | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | – | 100.0 | – | 100.0 | 8 | 0 | 6.6 | 1359 |
| gemini-3.5-flash-lite | 88.1 | 100.0 | 100.0 | 100.0 | 100.0 | 50.0 | 100.0 | 100.0 | 93.1 | 23 | 0 | 6.6 | 7897 |
| groq:openai/gpt-oss-120b | 84.2 | 100.0 | 100.0 | 100.0 | 50.0 | 65.0 | 100.0 | 100.0 | 93.0 | 23 | 0 | 0.7 | 7556 |
| groq:openai/gpt-oss-20b | 76.1 | 100.0 | 66.7 | 100.0 | 50.0 | 53.3 | 83.3 | 100.0 | 81.6 | 23 | 0 | 0.6 | 12574 |
| groq:allam-2-7b | 27.7 | 20.0 | 33.3 | 33.3 | 0.0 | 40.0 | 16.7 | 33.3 | 22.7 | 23 | 0 | 0.5 | 4402 |
| gemini-3.6-flash | – | – | – | – | – | – | – | – | – | 1 | 1 | – | 0 |

A dash for Overall means too few answers this time for a fair overall score (it needs at least 4 of: reasoning, coding, research, memory, retention, generalization).

Not tested this time (their free daily limits are shared with the hive's real work, so they are tested every N runs): gemini-3-flash-preview (every 3), gemini-3.1-flash-lite (every 2), gemini-3.1-flash-lite-preview (every 4), gemini-3.5-flash (every 3), gemini-3.7-flash (every 5), gemini-3.8-flash (every 5), gemini-flash-latest (every 5), gemma-4-31b-it (every 3), groq:qwen/qwen3.8-27b (every 2), openrouter:liquid/lfm-3-1.7b:free (every 20), openrouter:meta/muse-ember-1.1:free (every 20), openrouter:nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free (every 20), openrouter:nvidia/nemotron-3-ultra-550b-a55b:free (every 20), openrouter:nvidia/nemotron-3.5-lightning:free (every 20), openrouter:nvidia/nemotron-3.5-super-vl:free (every 20), openrouter:recursive/flint-v1.1:free (every 20), openrouter:~recursive/flint-latest:free (every 20)

## 3. Compared with the baseline

Against run 2026-12-11T2206-manual, over the 3 member(s) tested in both.

| Score | Then | Now | Change | Verdict |
|---|---|---|---|---|
| Reasoning | 66.7 | 73.3 | +6.6 | no measurable change |
| Coding | 66.7 | 66.7 | +0.0 | no measurable change |
| Research | 88.9 | 77.8 | -11.1 | no measurable change |
| Memory | 66.7 | 33.3 | -33.4 | no measurable change |
| Creativity | 53.3 | 52.8 | -0.5 | no measurable change |
| Collaboration | – | 50.0 |  | no data |
| Efficiency | 68.4 | 65.8 | -2.6 | no measurable change |
| Training retention | 66.7 | 66.7 | +0.0 | no measurable change |
| Generalization | 77.8 | 77.8 | +0.0 | no measurable change |
| Overall capability | 69.4 | 62.7 | -6.7 | no measurable change |

## 4. Compared with the previous test

Against run 2026-12-13-morning, over the 4 member(s) tested in both.

| Score | Then | Now | Change | Verdict |
|---|---|---|---|---|
| Reasoning | 80.0 | 76.5 | -3.5 | no measurable change |
| Coding | 75.0 | 70.0 | -5.0 | no measurable change |
| Research | 91.7 | 80.0 | -11.7 | no measurable change |
| Memory | 42.9 | 42.9 | +0.0 | no measurable change |
| Creativity | 58.9 | 52.8 | -6.1 | no measurable change |
| Collaboration | – | 50.0 |  | no data |
| Efficiency | 73.5 | 74.3 | +0.8 | no measurable change |
| Training retention | 72.2 | 71.4 | -0.8 | no measurable change |
| Generalization | 66.7 | 77.8 | +11.1 | no measurable change |
| Overall capability | 70.1 | 66.2 | -3.9 | no measurable change |

## 5. Compared with the previous day

Against run 2026-12-12-afternoon, over the 4 member(s) tested in both.

| Score | Then | Now | Change | Verdict |
|---|---|---|---|---|
| Reasoning | 66.7 | 73.3 | +6.6 | no measurable change |
| Coding | 66.7 | 66.7 | +0.0 | no measurable change |
| Research | 88.9 | 77.8 | -11.1 | no measurable change |
| Memory | 50.0 | 33.3 | -16.7 | no measurable change |
| Creativity | 47.8 | 52.8 | +5.0 | no measurable change |
| Collaboration | 55.6 | 50.0 | -5.6 | no measurable change |
| Efficiency | 68.0 | 65.8 | -2.2 | no measurable change |
| Training retention | 72.2 | 66.7 | -5.5 | no measurable change |
| Generalization | 77.8 | 77.8 | +0.0 | no measurable change |
| Overall capability | 66.0 | 62.7 | -3.3 | no measurable change |

## 6. Compared with the previous week

No earlier test to compare with yet.

## 7-9. What improved, declined, or did not change (against the previous test)

- Improved (beyond chance): none
- Declined (beyond chance): none
- No measurable change: Reasoning, Coding, Research, Memory, Creativity, Efficiency, Training retention, Generalization, Overall capability

## 10. Is training producing real improvements?

- Apprentice v3 (model weights; QLoRA fine-tuning (SFT on good notes + DPO on preference pairs)): latest overall 70.2; untrained foundation (control) 70.2. Verdict after 7 days of tests.

Cloud members cannot be trained by the hive: their changes come from their providers or from the hive's own prompts, memory, tools and teamwork (listed under resources). They are not counted as learning.

### Collective intelligence

On 11 new questions: the members' majority vote was right 90.9% of the time; the average member 76.4%; the best single member (gemini-3.5-flash-lite) 100.0%.

After seeing each other's answers on 3 disputed question(s): 0 answer(s) fixed, 0 broken, 12 unchanged.

## 11. Resources used

- Test requests: 101 (all free tiers; at most 20% of each model's daily allowance)
- Tokens: 52,335
- This test: 5.7 minutes. Test machine minutes this month before it: 123.2 of 1100; hive runner: 269.0
- Kaggle GPU hours left this week: 24.3
- Peak memory of the test machine: 103 MB
- Money spent: $0

Changes around the models since the last test (these can change scores without any model learning):
- orchestration and collaboration: 98096cd Second council seat: exam winner reviews after Claude, only once the creator appro; 832b284 Manus review #4: all six blockers fixed, follow-ups answered point by point; 4f7f6a3 Question pipeline, council cases, retention v4, honest picker, clear notice screen; 695471f Retention rework after Manus review; hive design spec and decisions 49-51; 0119cd0 Observer retention: observers actually keep what they watch and grow measurably

## 12. Problems found

- **gemini-3.6-flash: 1 of 1 requests failed** (free limit (resource)). Likely cause: free daily limit reached.
- **gemini-3.6-flash: 7 questions not reached (free limit)** (free limit (resource)). Likely cause: its free per-minute or daily limit ran out during the test.

## 13. Recommended adjustments

- check the provider status; lower this model's test share
- lower its test share or move it to the short form

---
Evidence: per-question results are in registry/evals/runs/2026-12-13-afternoon.json; the full questions and replies (new questions only) are in private storage: evals/evidence/2026-12-13-afternoon.json. Graders for creativity: groq:allam-2-7b, groq:openai/gpt-oss-120b, gemini-3.5-flash-lite, groq:qwen/qwen3.8-27b, gemini-3.1-flash-lite, openrouter:meta/muse-ember-1.1:free, openrouter:nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free, openrouter:recursive/flint-v1.1:free, openrouter:liquid/lfm-3-1.7b:free (never their own family's answers). Private test set fingerprint: a65a40aaa419e2c8.
