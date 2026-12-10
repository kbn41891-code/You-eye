# Hive AI recruitment and integration: final report (2026-12-10)

All evidence is either in the ledger (`python -m memory.ledger list`; entry numbers given as #n) or comes from a test run named below. Branch `ccr-8f4846f1-u3sjcf`.

## 1. Completed and tested

| Feature | Automated tests | Live evidence |
|---|---|---|
| **Observers in live debates.** Observers get the question and the members' answers and may add a note. Full members review each note (endorse or reject, with a reason). The final answer credits what it used (`USED:`). Everything goes to the ledger. | `tests/test_seats.py` (11) | Debate #86: 4 members, 3 rounds, verdict. SmolLM3's note was used and endorsed by 3 of 4 members. Debate #108: 7 observers took part, all outcomes recorded; Qwen3.5-9B's note was used. |
| **Every observer outcome recorded** (note / nothing to add / empty / error). This fixes a silent-drop gap found live (#94). | yes | #108 lists all 7 outcomes |
| **Measurable promotion with independent checks.** A full seat needs 3 or more counted contributions, over 2 or more questions, a usefulness rate of at least 0.4, and either endorsement by 2 or more *other* members or use in a final answer. Every evaluation is a ledger entry; promotion is a permission entry; nothing is overwritten. | yes | Evaluations after each debate, e.g. #92. No model is promoted yet (see 2). |
| **Fair rotation.** At most 2 observers per question, chosen by fewest turns taken, then smallest model. | yes | Added after debate #108 took 66 minutes with all 7 observers. |
| **Class A batch activation.** Smallest first, one process per model, strict 3-question test, failures recorded with their cause. | `tests/test_recruit.py` (9) | See the table in section 5 |
| **Specialist on CPU: speech.** Piper text-to-speech, then Faster-Whisper transcription. | `tests/test_specialists.py` | 100% of words recovered (#82; the earlier "fail" was a checker error, corrected in #81) |
| **Secure phone ↔ cloud relay** | `tests/test_relay.py` (10) | See below |
| **Autonomous discovery.** Searches the official publishers in turn and records new candidates, licences and hardware needs. | yes | #79: 25 new; #85: 30 new from many publishers (16 class A) |
| **Ledger integrity** | `tests/test_ledger.py` | `verify`: hash chain ok, SQLite integrity ok |

How the relay is secured:
- Encryption: AES-256-GCM, with a 32-byte pairing secret held only in the private Space's `config.js`.
- Topic names are derived from the secret, so nobody can find them.
- Forged requests get no answer.
- Each request id is accepted once, and requests older than 15 minutes are refused.
- Only two request types exist: `ask` and `status`. Nothing can run commands or read files.
- At most 20 requests per hour, and size limits.
- Every request goes to the ledger.

Live checks of the relay:
- A Python round trip was answered.
- The app's browser crypto was checked against the Python side in both directions.
- Phone UI (Playwright, iPhone 13):
  - The question is encrypted on the wire.
  - A forged reply is ignored.
  - A rate-limited send is retried.
  - A refused send shows an error.
- The deployed app matches the repository by SHA-256.

## 2. Partially completed

- **Promotion has not happened live yet.** SmolLM3 and Granite-4 are closest: 2 counted contributions each over 2 questions. Each needs one more. The rules are tested; the outcome isn't in yet.
- **The phone → cloud live test (Node, using the app's own code):**
  - First try: the send was lost silently; the app now checks it.
  - Second try: no reply within 40 minutes, because all 7 observers ran.
  - Third try, with the 2-observer limit: **passed**. The app's own code sent an encrypted request; 4 members plus the Granite-4 observer debated; verdict in round 1; the answer came back in 34 minutes (#124, #134). This is complete but slow, so it's listed here.
- **Class A coverage:** 69 are class A, but only 17 are text or coding models small enough for this machine.
  - All 17 have been tried, plus 2 CPU speech models. 8 passed, 4 scored 2/3, 2 had no trusted build, and 3 failed on this machine's limits (see 3).
  - Vision, image, video, 3D and audio models (beyond speech) need a GPU.
- **The from-scratch apprentice model** (`youeye-apprentice`) holds an observer seat, but there is no training loop yet.

## 3. Failed tests (all recorded in the ledger)

| Model | Result | Cause |
|---|---|---|
| Phi-4-mini, OLMo-2 1B, SmolLM2-135M, Olmo-3-7B | 2/3 | Wrong on the iron-or-feathers question (or Olmo's reasoning ran out) |
| Mamba-Codestral-7B, granite-8b-code | not run | No GGUF from a trusted publisher; untrusted copies are refused by design |
| Qwen2.5-Coder-7B | failed to load | Our bug (split GGUF), corrected in the ledger. **Retest 3/3**; now an observer. |
| Ministral-3-14B | failed | Cause unknown, probably out of memory (#107). The tester now records the exit code or signal. Retest with the machine idle. |
| Phi-4 (14B) | timed out after 60 minutes | CPU shared with a live debate. Retest idle. |
| Phi-4-reasoning | not run | 9.1 GB, over this machine's 9 GB limit |
| Qwen3-4B as an observer | empty reply in #108 | Its reasoning didn't finish within the observer token limit |

## 4. Remaining blockers

1. **GPU.** Kaggle (free, about 30 hours a week, no card) is waiting for the creator to sign up and send "Kaggle done". Plan: `docs/recruitment/gpu-plan.md`.
2. **The cloud hive answers only while a cloud session runs its relay worker.** There is no free always-on host yet.
3. **No automatic backup schedule** (B-2). Backups run by hand at the end of each session.
4. **Speed.** A tank-mode debate with local observers takes 10–60 minutes on 4 CPU cores.
5. **Still open from the audit:** M-1 (semantic search is off) and C-1 (capacity report). The phone approvals screen isn't built.
6. **Mistral** needs its free Experiment plan activated by the creator.

## 5. Activation results (strict, CPU)

| Model | Tests | Speed | Peak RAM | Seat |
|---|---|---|---|---|
| SmolLM3-3B | 3/3 | 11.6 tok/s | 4.1 GB | observer |
| Granite-4.0-h-micro | 3/3 | 7.5 tok/s | 4.0 GB | observer |
| Qwen3-4B | 3/3 | 9.2 tok/s | 5.4 GB | observer |
| Granite-3.3-8B | 3/3 | 4.0 tok/s | 10.2 GB | observer |
| InternLM3-8B | 3/3 | 3.9 tok/s | 10.5 GB | observer |
| Qwen3.5-9B | 3/3 | 3.2 tok/s | 10.7 GB | observer |
| Mistral-Nemo 12B | 3/3 | 2.4 tok/s | 11.7 GB | observer |
| Qwen2.5-Coder-7B | 3/3 | 3.4 tok/s | 8.5 GB | observer |
| Piper + Faster-Whisper small | 100% speech round trip | | | observer |

Leaderboard (`python -m memory.ledger leaderboard`): it ranks members and observers by the same contribution score.
