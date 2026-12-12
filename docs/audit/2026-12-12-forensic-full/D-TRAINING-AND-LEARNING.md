# D. AI training and learning report (HIVE-AUDIT-2026-12-12-F2)

This report separates **model learning** (changed weights) from **software, prompt, memory and collaboration improvements**. It was re-checked at 06:45–07:30 UTC.

## 1. Every model the hive has tried to train or make

| Model | Method | Attempts | Successful | Data | Hardware, duration | Cost | Before → after | Generalises? | Persists? |
|---|---|---|---|---|---|---|---|---|---|
| Apprentice v1 | QLoRA SFT + DPO on SmolLM3-3B | 1 | no (error) | 9 lessons → 7 SFT, 6 pairs | Kaggle T4, 2.0 min | $0 | – | – | – |
| Apprentice v2 | same | 1 | no (error) | same | Kaggle T4, 4.7 min | $0 | – | – | – |
| Apprentice v3 | same | 1 | yes (train loss SFT 2.09, DPO 0.53) | same | Kaggle T4, 6.8 min | $0 | Test 1 (manual, 12-11 22:06 UTC): **11/12 vs foundation 11/12** (78.5 = 78.5).<br>Test 2 (scheduled, 12-12 05:14 UTC): **8/12 vs 10/12** (42.9 vs 63.1). | Not shown | The adapter is stored on HF (`youeye-storage`) and reloaded by the tests: yes, persists |
| lab-001 | TIES merge, Kaggle CPU | 1 session | no: broken (score 0, repeated fragments; parents from different bases) | – | Kaggle CPU | $0 | Parent best 62.5 → merged 0 | – | – |
| lab-002 | TIES merge Qwen2.5-Math-1.5B + R1-Distill-Qwen-1.5B | session 1 of 5 | **finished on Kaggle, not collected** (the runner gets HTTP 401) | – | Kaggle CPU | $0 | unknown | – | – |

**Reading test 2 correctly** [O]:
- 42.9 vs 63.1 looks large, but it is the difference between 8 and 10 correct answers out of 12.
- With samples this small, a 2-question gap can be chance.
- It is *not* evidence that training harmed the model, and the tie in test 1 is *not* evidence that it did nothing.
- The test design waits 7 days before a verdict. That is right, but even 7 days × 3 runs × 12 items gives only about 250 items. That is enough to detect only large effects.

## 2. Improvement types

| Type | Status | Evidence |
|---|---|---|
| A. Model-weight improvement | **NOT DEMONSTRATED** | Table above |
| B. Better prompts and instructions | Real but unmeasured | Reviewer guide (task #1, approved); checker prompt fixes (reply limit 1500 → 4000/8000 after thinking models returned empty replies) |
| C. Better memory and retrieval | Unmeasured | Semantic memory unchanged for 14 h; no retrieval test |
| D. Better software and orchestration | **Most progress** | Tonight: checker qualification, autonomous final review, Manus duty, preflight, coordinator tests, ledger graft. 303 tests. |
| E. Better collaboration | Not shown | Majority vote 90.9% = best single member 90.9% (11 items) |
| F. Not yet demonstrated | – | Weight gains; teacher effect (0 teachers); lab merges; autonomous final review; checker usefulness on live reviews |

## 3. Training infrastructure (verified)

- **Data:** observer lessons (9). Teacher lessons: 0.
  - The evalbank generators can make unlimited code-graded items; they are not used for training yet.
  - Task #9 (legal training data) and task #8 (held-out test set) were finished by the hive tonight and await approval.
- **Checkpoints and versions:** `registry/apprentice/versions.json` (3 versions). The adapter is on HF. Rollback is possible by version.
- **Independent evaluation:** the 3-a-day tests compare against the untrained foundation as a control. Grading is by code; the creativity panel is blind.
- **Compute:** Kaggle 30 GPU h/week, **0 used this week** [M].

## 4. What genuine, measurable, repeatable improvement needs [O]

1. **Data:**
   - 500+ training examples labelled by code (generators), never by Claude, Manus or Gemini outputs (standing rule).
   - Plus teacher lessons once a sound teacher exists.
2. **A held-out set fixed before training:**
   - Use the permanent private bank.
   - Give the apprentice **at least 50 items per test** rather than 12.
3. **A pre-registered success rule:** for example, "v4 beats the foundation by ≥10 points over ≥150 items, p<0.05" before any claim.
4. **A narrow target the 3B model can learn:** answer format, false-premise detection, simple code fixes.
5. **Repeats:** 2 training seeds to show the effect is not luck.
6. **Unblock:** the Kaggle secret on GitHub, so that training and lab jobs can run and be collected unattended.
