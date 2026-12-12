# You-eye Hive: full systems audit

12 December 2026, about 19:20 UTC. Prepared by Claude (the development agent) from the live registries, GitHub Actions logs, Kaggle job records and the test suite. Every number was read or measured today. No keys, passwords or personal details.

## 1. Bottom line

- The hive runs on its own. All 7 runner passes today succeeded (5 scheduled, 2 started by Claude). Tests: 351 passed, 1 skipped.
- Two keys were never added to GitHub's Actions secrets: KAGGLE_API_TOKEN and MANUS_API_KEY (both empty in the job logs). Because of that, every scheduled pass since at least 11 Dec 21:22 UTC has failed its Kaggle and Manus steps. The AI lab's finished job sat uncollected for 18 hours.
- Training has produced no measurable gains yet:
  - The apprentice scores the same as its untrained base model.
  - No teacher passed a tryout, so no lessons are given.
  - Both merged models so far failed. One of those failures was partly the lab pipeline's own fault; it is fixed today and the trial is being rerun.
- The cloud session that ran the daily model try-outs was stopped at 17:24 UTC by a false-positive safety flag. A new session took over today.

## 2. Needs the creator

1. **Add the Kaggle key to GitHub (free, important).**
   1. On kaggle.com, open Settings → API and create a new token.
   2. In GitHub, open the You-eye repository → Settings → Secrets and variables → Actions → New repository secret.
   3. Name it `KAGGLE_API_TOKEN` and paste the token as the value.

   This lets the 4-hourly runner collect lab jobs and read GPU hours. Until then, Claude cloud sessions do the Kaggle work once a day.
2. **Manus key (paid, your choice).** `MANUS_API_KEY` is also missing. Without it, the weekly independent audit and Manus final reviews do not run. Leaving it off keeps the hive free-only.
3. **Optional:** pause the old scheduled task "Daily model try-outs after GPU refresh". It fires into the blocked session at 00:53 UTC; I could not pause it because the auto-mode safety check refused the change. The new task "Kaggle duties: model try-outs + AI lab" replaces it.
4. **7 finished work tasks are waiting for your approval** on the phone.

## 3. Training progress, model by model

**Hive tests (3 runs so far: 11 Dec evening, 11 Dec manual, 12 Dec morning; scores 0-100)**

| Score | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| Overall | 73.0 | 86.6 | 78.0 |
| Reasoning | 78.1 | 82.1 | 87.1 |
| Coding | 87.5 | 76.9 | 88.9 |
| Research | 93.8 | 92.3 | 94.4 |
| Memory | 45.5 | 62.5 | 72.7 |
| Creativity | 50.9 | 53.3 | 68.3 |
| Efficiency | 80.2 | 83.6 | 81.9 |
| Retention | 78.8 | 70.8 | 83.9 |
| Generalization | 69.2 | 80.0 | 46.7 |

- Memory and creativity rose steadily.
- Generalization fell sharply (80 → 46.7), which is the main reason the overall score dropped. Checked after this audit: it rests on only 15 questions (3 per member), and the hive's own statistics call the change "no measurable change". It is noise until more test runs accumulate, not a real loss.
- Collaboration is not measured yet.
- Three runs are too few to call trends.
- Correction (found after this audit): the columns above follow the runs' names, not the order they ran. The "11 Dec evening" run actually ran at 05:14 UTC on 12 Dec, after the manual run, and the scoreboard sorted runs by name too. Fixed. In true order, overall went 86.6 → 73.0 → 78.0 and generalization 80.0 → 69.2 → 46.7.

Members' latest scores:
- Gemini 3.1 flash-lite and 3.5 flash: 100 (one test each).
- Gemini flash-latest: 99.4.
- Groq gpt-oss-120b: 92.0.
- Groq qwen3.8-27b: 90.9.
- Groq gpt-oss-20b: 79.3, down from 96.3.
- Groq allam-2-7b: 26.2.

**Apprentice (the hive's own model: SmolLM3-3B + LoRA)**
- Versions 1 and 2 errored. Version 3 completed on 10 Dec: SFT loss 2.09 (3 epochs), DPO loss 0.53 (2 epochs).
- It trained on only 7 examples and 6 preference pairs, drawn from 9 lessons.
- Correction (found after this audit, in the raw test records): in the latest test that included it the apprentice scored 42.9 against its untrained base's 63.1; in the run before, they tied. The scoreboard page shows 78.5 for both, which does not match the records. With 2-3 questions per skill this is no measurable difference either way, but there is no sign of a gain. It holds an observer seat only.
- No training round since 10 Dec. The limit is data, not GPU time.

**Teachers (models that help weaker members fix their own mistakes)**
- 2 tryouts: 11 Dec 22:52 and 12 Dec 00:04. The best teaching gain was 6%: 2 of 17 fixed with a hint versus 1 of 17 by simply retrying. That is not a real effect.
- The first pair appointed was withdrawn: its leak check was flawed and it had too few wrong answers to judge.
- There are no teachers now, so every runner pass skips daily lessons.

**AI lab (new models made by merging open models)**
- **lab-001:** a TIES merge of three Qwen2.5-1.5B models. Its output was unreadable. The parents come from three different base models, so that family is retired.
- **lab-002:** Qwen2.5-Math-1.5B-Instruct (0.12) + DeepSeek-R1-Distill-Qwen-1.5B (0.88).
  - Its first Kaggle session finished about 04:00 UTC today. It was never collected because the runner has no Kaggle key. I collected it this afternoon.
  - The merged model never stopped: all 28 replies ran 6,000-13,000 characters. It scored 4 of 16 (25%); the best parent, R1-Distill, scored 9 of 16 (56%). The Math-Instruct parent degenerated into "= = =" and scored 0 of 16.
  - The job had run the merged model with the base model's tokenizer and chat format, while each parent ran with its own. That made the test unfair.
  - Fixed: the merged model now gets its main parent's tokenizer, and every model stops at any of the family's end tokens. The stop guard was tested on a real model.
  - Session 1 is kept on record as void. The rerun (youeye-lab-002-s2) is running on Kaggle now and will show whether the merge itself is broken. 0 of 5 sessions counted.

**Model try-outs on Kaggle GPUs (recruitment)**
- 30 models in the queue: 12 tested, 18 still to test (7 new models and 11 retries by other routes).
- Passed 3/3:

  | Model | Speed |
  |---|---|
  | Sage-Evolve-35B | 52.4 tok/s |
  | Qwen3-Coder-30B-A3B | 27.6 tok/s |
  | DeepSeek-R1-Distill-Qwen-32B | 5.5 tok/s |
  | Mistral-Small-3.1-24B | 3.3 tok/s |
  | Devstral-Small-2-24B | 0.1 tok/s (too slow to use) |

- Images:
  - FLUX.2-klein-4B: 3/3 at 87 s per image.
  - Z-Image-Turbo: 3/3 at 351 s per image.
  - Z-Image: 0/3.
- Vision: Qwen2.5-VL-7B and Qwen3-VL-8B both 2/3.
- Qwen3-Next-80B failed: too big for the hardware, and a cache write error.
- Route record: GGUF 2/2, standard transformers 3/7, one-layer-at-a-time image route 1/2.
- Kaggle GPU: 27.98 of 30 free hours left this week (they refresh 19 Dec), so this week's GPU time is mostly unused.

## 4. Experimental intelligence (spec 05)

- **Models:** 30 physics models answering 17 questions, with competing models side by side. Each has assumption checks, conservation or convergence checks, and linear plus Monte Carlo uncertainty.
- **Model library:** a dedicated session adds models every day; 6 were added today.
- **Validation:** the ledger holds 0 real measurements, so no model has been checked against reality yet. Simulations stay labelled SIMULATION-ONLY.
- **Discoveries:** 0 so far. This is correct: nothing has passed the gate.

## 5. Research scout

- **Sources:**
  - arXiv: physics, astronomy, computing, maths, materials.
  - Europe PMC: medicine and biology.
  - OpenAlex chemistry and engineering journals and preprints (added today).
  - OpenAlex physics, astronomy, earth and planetary science journals (added today).
- **Topics:** 36 seed topics, plus 8 physics and astronomy topics on the next pass. The agenda grows itself daily after automatic checks.
- **Output so far:** 10 papers screened in 2 passes. The best "least impressed screener" score was 6 of 10. No candidates and no 🔭 alerts, which is correct.
- **Limits:**
  - The last pass screened only 3 of 10 papers before its time limit.
  - OpenRouter's free daily quota is often used up (429).

## 6. Work, upgrades and the record

- **Work tasks:** 29 in total: 17 approved, 7 waiting for the creator, 5 open.
- **Self-upgrades:** 4 in total: 2 denied, 2 tested and waiting for final review.
- **Record:** the permanent ledger holds 696 entries, hash-chained. The code copy outside GitHub passed its restore check.

## 7. Infrastructure and rules

| Item | State |
|---|---|
| Runner (GitHub Actions) | 16 runs and 128 minutes this month (self-imposed cap 1,500 of 2,000 free) |
| Hive tests workflow | 3 runs, 60 minutes |
| Phone app build | Last build passed 18:05 UTC (🔭 discovery channel live) |
| Hugging Face storage | 0.19 of 100 GB |
| Free AI providers | Gemini, Groq, OpenRouter answering. Mistral excluded (asks for payment). |
| Kaggle (from Actions) | No key: every pass gets 401 |
| Manus (from Actions) | No key: every pass gets 401 |

- Rules checked: free services only (Kaggle "pay to scale" is off), no keys in the repository, no paid models.

## 8. Fixed or added today

- **Scout:** new sources for chemistry, engineering, physics and astronomy journals. Each topic now takes at most 10 papers per pass, with sources taking turns. New red flags for those fields. Two new seed batches.
- **AI lab:**
  - Found and fixed the unfair tokenizer setup.
  - Collected lab-002's stranded result and restarted its trial.
  - Void sessions are now kept on record but not counted.
  - The lab notebook shows them.
- **Kaggle duties:** a new daily cloud session runs model try-outs and the lab step (19:18 Central). A follow-up check at 00:13 UTC collects the lab rerun.
- **Tests:** 351 pass.

## 9. Next, without asking

1. Collect and judge the lab-002 rerun, then continue its 5-day trial.
2. Run model try-outs on this week's unused GPU hours.
3. Grow the apprentice's training data. Seven examples cannot teach a model anything measurable.
4. Find out why generalization fell in the latest hive test.
5. Raise scout throughput: skip quota-exhausted models for the rest of the day instead of retrying them every pass.
