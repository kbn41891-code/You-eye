# Hive test report: 2026-12-12 afternoon (2026-12-12-afternoon)

Run 4, started 2026-12-12T20:54:20Z UTC (2:54 PM CST), took 830 s. Members tested: 9; waiting their turn (free-limit rotation): 14.

## 1. Overall hive performance

| Score | Now | k / n |
|---|---|---|
| Overall capability | 73.2 | avg of 9 |
| Reasoning | 75.9 | 22 / 29 |
| Coding | 82.4 | 14 / 17 |
| Research | 93.8 | 15 / 16 |
| Memory | 54.5 | 6 / 11 |
| Creativity | 48.0 | avg of 5 |
| Collaboration | 53.3 | avg of 5 |
| Efficiency | 80.1 | avg of 7 |
| Training retention | 84.8 | 28 / 33 |
| Generalization | 85.7 | 12 / 14 |

Scores are 0-100. Reasoning, coding, research and memory: share of NEW questions answered right. Retention: the permanent private questions. Generalization: new versions of those questions. Creativity: blind panel. Collaboration: 50 = discussing changed nothing; above 50 = members fixed more answers than they broke after seeing each other's. Efficiency: right answers, with fewer words scoring higher.

## 2. Individual members

| Member | Overall | Reason | Code | Research | Memory | Creative | Retention | General. | Effic. | Calls | Errors | Median s | Tokens out |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | – | 100.0 | – | 100.0 | 8 | 0 | 0.8 | 1254 |
| groq:openai/gpt-oss-120b | 86.7 | 100.0 | 100.0 | 100.0 | 100.0 | 56.7 | 83.3 | 100.0 | 90.3 | 23 | 0 | 0.7 | 9620 |
| groq:openai/gpt-oss-20b | 80.0 | 100.0 | 100.0 | 100.0 | 50.0 | 50.0 | 83.3 | 100.0 | 86.4 | 23 | 0 | 0.5 | 12392 |
| gemini-3.1-flash-lite-preview | 79.9 | 80.0 | 100.0 | 100.0 | 50.0 | 50.0 | 100.0 | 100.0 | 89.5 | 23 | 0 | 1.0 | 5706 |
| groq:qwen/qwen3.8-27b | 79.0 | 80.0 | 100.0 | 100.0 | 50.0 | 46.7 | 100.0 | 100.0 | 84.7 | 22 | 0 | 5.2 | 10101 |
| groq:allam-2-7b | 31.2 | 0.0 | 0.0 | 66.7 | 0.0 | 36.7 | 50.0 | 33.3 | 27.3 | 23 | 0 | 0.4 | 3817 |
| gemini-3.6-flash | – | – | – | – | – | – | – | – | – | 1 | 1 | – | 0 |
| gemini-3-flash-preview | – | – | – | – | – | – | – | – | – | 1 | 1 | – | 0 |
| gemma-4-31b-it | – | 100.0 | 100.0 | – | – | – | – | – | 82.5 | 4 | 1 | 41.0 | 1778 |

A dash for Overall means too few answers this time for a fair overall score (it needs at least 4 of: reasoning, coding, research, memory, retention, generalization).

Not tested this time (their free daily limits are shared with the hive's real work, so they are tested every N runs): gemini-3.5-flash (every 4), gemini-3.5-flash-lite (every 4), gemini-3.7-flash (every 5), gemini-3.8-flash (every 3), gemini-flash-latest (every 3), gemini-flash-lite-latest (every 4), openrouter:liquid/lfm-3-1.7b:free (every 20), openrouter:meta/muse-ember-1.1:free (every 20), openrouter:nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free (every 20), openrouter:nvidia/nemotron-3-ultra-550b-a55b:free (every 20), openrouter:nvidia/nemotron-3.5-lightning:free (every 20), openrouter:nvidia/nemotron-3.5-super-vl:free (every 20), openrouter:recursive/flint-v1.1:free (every 20), openrouter:~recursive/flint-latest:free (every 20)

## 3. Compared with the baseline

Against run 2026-12-11T2206-manual, over the 4 member(s) tested in both.

| Score | Then | Now | Change | Verdict |
|---|---|---|---|---|
| Reasoning | 73.7 | 70.0 | -3.7 | no measurable change |
| Coding | 66.7 | 75.0 | +8.3 | no measurable change |
| Research | 88.9 | 91.7 | +2.8 | no measurable change |
| Memory | 66.7 | 50.0 | -16.7 | no measurable change |
| Creativity | 53.3 | 47.5 | -5.8 | no measurable change |
| Collaboration | – | 54.2 |  | no data |
| Efficiency | 75.9 | 72.2 | -3.7 | no measurable change |
| Training retention | 66.7 | 79.2 | +12.5 | no measurable change |
| Generalization | 77.8 | 81.8 | +4.0 | no measurable change |
| Overall capability | 71.2 | 69.1 | -2.1 | no measurable change |

## 4. Compared with the previous test

Against run 2026-12-12-morning, over the 4 member(s) tested in both.

| Score | Then | Now | Change | Verdict |
|---|---|---|---|---|
| Reasoning | 80.0 | 70.0 | -10.0 | no measurable change |
| Coding | 83.3 | 75.0 | -8.3 | no measurable change |
| Research | 91.7 | 91.7 | +0.0 | no measurable change |
| Memory | 62.5 | 50.0 | -12.5 | no measurable change |
| Creativity | 68.3 | 47.5 | -20.8 | declined |
| Collaboration | – | 54.2 |  | no data |
| Efficiency | 70.1 | 72.2 | +2.1 | no measurable change |
| Training retention | 79.2 | 79.2 | +0.0 | no measurable change |
| Generalization | 41.7 | 81.8 | +40.1 | improved |
| Overall capability | 72.1 | 69.1 | -3.0 | no measurable change |

## 5. Compared with the previous day

Against run 2026-12-11T2206-manual, over the 4 member(s) tested in both.

| Score | Then | Now | Change | Verdict |
|---|---|---|---|---|
| Reasoning | 73.7 | 70.0 | -3.7 | no measurable change |
| Coding | 66.7 | 75.0 | +8.3 | no measurable change |
| Research | 88.9 | 91.7 | +2.8 | no measurable change |
| Memory | 66.7 | 50.0 | -16.7 | no measurable change |
| Creativity | 53.3 | 47.5 | -5.8 | no measurable change |
| Collaboration | – | 54.2 |  | no data |
| Efficiency | 75.9 | 72.2 | -3.7 | no measurable change |
| Training retention | 66.7 | 79.2 | +12.5 | no measurable change |
| Generalization | 77.8 | 81.8 | +4.0 | no measurable change |
| Overall capability | 71.2 | 69.1 | -2.1 | no measurable change |

## 6. Compared with the previous week

No earlier test to compare with yet.

## 7-9. What improved, declined, or did not change (against the previous test)

- Improved (beyond chance): Generalization
- Declined (beyond chance): Creativity
- No measurable change: Reasoning, Coding, Research, Memory, Efficiency, Training retention, Overall capability

## 10. Is training producing real improvements?

- Apprentice v3 (model weights; QLoRA fine-tuning (SFT on good notes + DPO on preference pairs)): latest overall 42.9; untrained foundation (control) 63.1. Verdict after 7 days of tests.

Cloud members cannot be trained by the hive: their changes come from their providers or from the hive's own prompts, memory, tools and teamwork (listed under resources). They are not counted as learning.

### Collective intelligence

On 11 new questions: the members' majority vote was right 90.9% of the time; the average member 76.2%; the best single member (groq:openai/gpt-oss-120b) 100.0%.

After seeing each other's answers on 3 disputed question(s): 1 answer(s) fixed, 0 broken, 10 unchanged.

## 11. Resources used

- Test requests: 128 (all free tiers; at most 20% of each model's daily allowance)
- Tokens: 65,774
- This test: 13.8 minutes. Test machine minutes this month before it: 59.7 of 1100; hive runner: 172.0
- Kaggle GPU hours left this week: 24.3
- Peak memory of the test machine: 106 MB
- Money spent: $0

Changes around the models since the last test (these can change scores without any model learning):
- retrieval and memory: 738e34a Scout covers medicine: Europe PMC source (peer-review and retraction flags, review; 6c94038 Experimental intelligence lab, autonomous research scout, 🔭 discovery alerts [skip

## 12. Problems found

- **gemini-3.6-flash: 1 of 1 requests failed** (free limit (resource)). Likely cause: free daily limit reached.
- **gemini-3.6-flash: 22 questions not reached (free limit)** (free limit (resource)). Likely cause: its free per-minute or daily limit ran out during the test.
- **gemini-3-flash-preview: 1 of 1 requests failed** (free limit (resource)). Likely cause: free daily limit reached.
- **gemini-3-flash-preview: 22 questions not reached (free limit)** (free limit (resource)). Likely cause: its free per-minute or daily limit ran out during the test.
- **gemma-4-31b-it: 1 of 4 requests failed** (free limit (resource)). Likely cause: free daily limit reached.
- **gemma-4-31b-it: 4 questions not reached (free limit)** (free limit (resource)). Likely cause: its free per-minute or daily limit ran out during the test.
- **groq:qwen/qwen3.8-27b: 1 questions not reached (time)** (too slow for the test window). Likely cause: its answers take too long to finish the test in the time a run has.

## 13. Recommended adjustments

- check the provider status; lower this model's test share
- lower its test share or move it to the short form
- test it with the short form, or give slow members a separate run

---
Evidence: per-question results are in registry/evals/runs/2026-12-12-afternoon.json; the full questions and replies (new questions only) are in private storage: evals/evidence/2026-12-12-afternoon.json. Graders for creativity: groq:allam-2-7b, groq:openai/gpt-oss-120b, groq:qwen/qwen3.8-27b, gemini-3.1-flash-lite, gemini-3-flash-preview, openrouter:meta/muse-ember-1.1:free, openrouter:nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free, openrouter:recursive/flint-v1.1:free, openrouter:liquid/lfm-3-1.7b:free (never their own family's answers). Private test set fingerprint: a65a40aaa419e2c8.
