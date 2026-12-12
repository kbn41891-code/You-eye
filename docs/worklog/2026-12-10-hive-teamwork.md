# 2026-12-10: the hive does the work, checks itself, and Claude and Manus decide

## Goal (the creator's words, summarised)
The hive should do most of the work. Members with similar skills check each other, then any member able to
check that kind of work checks it, and so on. Work goes to whoever is best at it, but anyone may critique or
improve it. Keep members busy as far as their free limits allow. Claude and Manus do the final check together
and debate; Claude rates after each task how close the hive is to doing the work itself.

## What was built, in the order work flows

1. `hive/divisions.py`: who is good at what.
   - Seven divisions: code, reasoning, writing, vision, image, speech_out, speech_in.
   - Why evidence per division: a cloud model that answers "hello" is reachable, not skilled. The first
     roster wrongly listed 23 cloud models as proven coders, so membership was changed to need evidence for
     each division: passed activation tests, council answers that were used (reasoning, writing), or approved
     upgrades (code). Everyone else is on probation; probation members still get work, because all work is
     checked.
   - Review chain: division peers, then the divisions that can check that output (vision checks images,
     speech-to-text checks speech, reasoning checks code), then one open-floor critic from elsewhere, then
     automatic checks (tests, CLIP), then the final review. Nobody reviews their own work.

2. `hive/work.py`: the queue.
   - A task names its division. The best available member does it; peers and checkers review it and may
     hand in an improved version, which replaces the draft and earns credit.
   - A member that hits a free limit (HTTP 429, daily caps) is rested until the limit is likely to reset;
     when everyone is resting, the run stops. Nothing paid is ever used.
   - Image and other GPU work waits for a Kaggle batch, because Kaggle gives 30 free GPU hours a week.

3. `hive/upgrades.py`: the hive changes its own code.
   - A mind drafts exact find-and-replace edits; the edits are applied in a throwaway git worktree and the
     FULL test suite runs there. The live code is untouched until approval.
   - Guard rails the hive cannot remove by proposal: this file, the content policy, the ledger, backups,
     secrets, CI settings, and existing tests. A proposal cannot pass by weakening a test.
   - Lesson from the first real run: Gemini answered with an invented "tool call" instead of text when asked
     for JSON. Drafts now use a plain marked-text format (`@@@ EDIT`, `@@@ FIND`, `@@@ REPLACE`), and if one
     mind fails the next one tries.
   - Lesson: the first proposal "failed tests" because the staging copy lacked the `.memory` folder. That was
     the stager's fault, not the author's. Always check whether a failure is the work's or the harness's
     before blaming the worker.
   - The peer review worked: both reviewers found that proposal #1 added no test and that its rule could not
     fire, because failed activations always record a summary. Proposal #1 was denied with those reasons.

4. `hive/final_review.py`: Claude and Manus decide together.
   - Claude writes a verdict and reasons; Manus checks independently and answers them. Agreement settles the
     review. Disagreement gets one more round. Still split: escalated to the creator, and nothing is approved.
   - If Manus's daily free share is used up, that is recorded, and Claude may decide alone only with a stated
     reason. Manus calls go through the spending guard: about 9 credits a review, 300 free credits a day.

5. `hive/readiness.py`: how close the hive is to leading the work.
   - After each checked task Claude scores, from 0 to 10: hive_share (how much of the work the hive did),
     quality (before Claude touched it), teamwork (did reviewers catch real issues), and ready.
   - A division counts as READY only after 5 ratings in a row with ready of at least 8, and when the measured
     approval rate is at least 80%.

## Model tests today
- FLUX.2-klein (image): 3/3, full seat. Its first run failed because the test script passed the prompt by
  position, where this pipeline expects an image. Pass arguments by name.
- Z-Image: 1/3, not seated.
- Qwen3-VL-8B and Qwen2.5-VL-7B (vision): both 2/3, observers. Both read the score and the colour, but each
  named "SCORE 42" as the cut-off text instead of "GAME OVER". The test was checked for fairness: with either
  font, "GAME OVER" really runs past the 720 px edge. The test now proves its own image is fair before
  asking.
- Devstral: 3/3, but measured on CPU; the GGUF job now verifies that the GPU is used.

## How to check work (the habits behind these choices)
- Test the change, then test the whole suite; never report done without seeing it pass.
- When something fails, first ask whether the test or the harness is wrong, then whether the work is.
- Two different models failing in the same way points at the test.
- Record every step in the ledger; never delete; correct with a new entry that points at the old one.
