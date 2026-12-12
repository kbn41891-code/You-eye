# H. Independent council assessment (HIVE-AUDIT-2026-12-12-F2)

## 1. How the review was run

- **Material.** Each reviewer worked alone, without seeing any other reviewer's answer, and was asked six fixed questions.
  - Reviewers with large context windows got documents A, C, D, E, F and G in full (about 18,000 tokens).
  - Groq reviewers (8,000-token request cap) got a condensed copy: the key findings, the list of open problems, and the document for their role (about 3,600 tokens).
- **Cost.** Every reviewer is a free model. No Manus credits were used. Claude was not a reviewer.
- **Raw replies** are in `H-council-raw/`, one JSON per role (reviewer, material, timing, full text).

| Role | Reviewer | Family | Material | Reply time |
|---|---|---|---|---|
| 1 Architecture | gemini-3.1-flash-lite | Gemini | full | 4.3 s |
| 2 AI capability | gemma-4-31b-it | Gemma | full | 165 s |
| 3 Model training | groq qwen3.8-27b | Qwen | condensed + D | 7.4 s |
| 4 Infrastructure | groq gpt-oss-20b | gpt-oss | condensed + E | 2.9 s |
| 5 Security | groq gpt-oss-120b | gpt-oss | condensed + F | 3.8 s |
| 6 Performance | OpenRouter muse-ember-1.1 | Muse | full | 24 s (2nd attempt) |
| 7 Research and innovation | gemini-flash-lite-latest | Gemini | full | 5.0 s |
| 8 Independent skeptic | gemma-4-31b-it | Gemma | full | 230 s |

**Departures from the plan, recorded honestly:**
- **Three reviewers were replaced.** The skeptic was planned for gemini-3.8-flash. At 07:12 UTC every Gemini model was out of its free daily quota (raw errors in `H-council-raw/failed/`), so the skeptic role went to gemma-4-31b-it, the same model as reviewer 2, run as a separate, independent call. Infrastructure was planned for OpenRouter Nemotron and research for OpenRouter Flint. Both were refused: "Rate limit exceeded: free-models-per-day", the shared 50 free requests a day (replies kept in `H-council-raw/failed/`). OpenRouter's message offered paid credits; that was **not** taken (standing rule: free only).
- **Families repeat.** 8 reviewers came from only 5 families: Gemini ×2, gpt-oss ×2, Gemma ×2 (the same model twice, in different roles), Qwen, Muse. Gemini 3.1 flash-lite and Gemini flash-lite-latest are close relatives, so roles 1 and 7 are not fully independent of each other.
- **The draft changed after some reviewers read it.** Reviewers 1–7 read a version of A and G that said autonomous final review was blocked partly because both checkers are on Groq. The auditor then found that the two checkers *are* different families (gpt-oss and Qwen), so the family rule is met. The real blocker is Manus (no valid key on GitHub, no usable credits); Groq is a provider-concentration risk, not a rule failure. A and G were corrected. Reviewers 2, 4 and 5 repeat the old wording ("missing checker families"); that part of their reviews is superseded by the correction, and the rest stands.

## 2. Where the reviewers agree (high confidence)

Agreement was counted only where at least 5 of 7 reviewers raised the point on their own.

1. **Set the Kaggle and Manus keys on GitHub first.** All 7 ranked this first or second. Zero cost; it unblocks the lab, training, the Manus audit and the autonomous review.
2. **No model-learning gain is shown, and the tests are too small to show one.** All 7. Reviewers 3, 6 and 7 independently asked for at least 50 items per test and a pre-registered rule.
3. **The approval backlog is the throughput limit.** 6 of 7. More generation without approvals only grows the queue (reviewer 6).
4. **Silent failures need alerts:** skipped or late passes, steps that fail every pass. 5 of 7.
5. **Preflight runs on seeded numbers.** Measured job costs must be logged and preflight applied to all heavy jobs. 5 of 7.
6. **The writer lock must be enforced in code.** 5 of 7.

## 3. Disagreements and challenges, each with the auditor's response

| # | Raised by | Point | Auditor's response | Resolution |
|---|---|---|---|---|
| D1 | 1 (Architecture) | "Within noise" for 8/12 vs 10/12 is asserted without a statistical test | Fair. Fisher's exact test, two-sided: **p = 0.64**. The difference is far from significant. Detecting a 10-point difference needs on the order of hundreds of items per arm. | Accepted; added to D |
| D2 | 3 (Training) | "0 Kaggle hours used this week" contradicts apprentice v3's training on a T4 | No contradiction. The Kaggle week reset on 2026-12-12 00:00 UTC (next refresh 12-19); v3 trained on 12-11, the previous week. | Clarified |
| D3 | 3 (Training) | The training data (9 lessons → 7 SFT examples) was never checked for label noise or overfitting | Correct; never checked. With 7 examples, memorising is likely. | Accepted as a gap (G7) |
| D4 | 1, 7 | Checkers qualified on code-graded cases may not judge open-ended text reviews as well | Correct; this is untested. Canaries are planned for live reviews but have not run. | Accepted; stays UNVERIFIED |
| D5 | 1 | Grafting may leave downstream inconsistencies (renumbered references) | Partly. Grafted entries keep their original time and hash in `data.grafted`, and references are renumbered. Systems that cached old entry numbers were not checked. | Open: needs a check |
| D6 | 4 (Infrastructure) | Add a second runner or **upgrade to a paid plan** | Rejected by the creator's standing rule (free only, no paid services). The free alternative: skip empty passes and alert on delays (I-5, I-11). | Rejected (rule) |
| D7 | 5 (Security) | "Models never hold credentials" is a design claim, not proven at runtime | Fair. Models get no keys in prompts, and code grading runs in a subprocess without secrets. There is no runtime test proving that no model output can reach a key. | Downgraded to PARTIAL evidence |
| D8 | 5 | No check of the runner's outbound network traffic | Correct; not inspected. GitHub runners have open internet. | Added as UNKNOWN |
| D9 | 2 (Capability) | "Creative invention" is credited without any product | Agreed. The status stays PARTIAL, based only on a blind panel score of 50.9. | Accepted |
| D10 | 6 (Performance) | No unit economics (cost per task, minutes per task, calls per task) | Correct. Partial figures exist: about 2.8 runner minutes per finished task tonight (≈28 min of runner time for 10 tasks, backups included). Calls per task are not logged. | Accepted; roadmap addition |
| D11 | 7 | Groq gpt-oss-120b dominates authoring, so a correlated family runs through the review chains | Agreed. It authored 10 of the 15 waiting tasks; family diversity is enforced for checkers but not in review chains (I-12). | Accepted |
| D12 | 4 | "The ledger repair lost no data" rests only on chain verification | Partly fair. Evidence: the session copy (502) is an exact prefix of the off-site copy (525) by fork point; both chains verify. Entry-by-entry comparison with the pre-fork runner copy was not repeated in this audit. | Confidence: medium-high |

## 4. Points raised that the audit had missed (added to G as UNKNOWN or OPEN)

- **Provider data use:** the free-tier retention policies of Groq, Gemini and OpenRouter are not checked (raised by 1, 2 and 7).
- **Retrieval accuracy and drift** of semantic memory (1, 2, 7).
- **Outbound network monitoring** of the runner (5).
- **Context fragmentation** across stateless prompt chains (1, 7).
- **Unit economics** per task (6, 7).
- **Label quality and overfitting** of the apprentice's data (3).

## 5. Reviewer 8 (independent skeptic): main challenges

Full reply: `H-council-raw/8-skeptic.json`. Its verdict: "a functioning orchestration framework with significant 'plumbing' success, but … a hollow shell lacking genuine autonomous decision-making and any proven intelligence gains."

| Challenge | Auditor's response |
|---|---|
| "The hive has done unattended work" overstates it: none of the results take effect without human or Claude approval | **Accepted.** Finding 1 is reworded: the hive *produced* work unattended; nothing it produced has taken effect unattended. |
| "Within noise" needs a significance test | Done (D1): Fisher p = 0.64. |
| Two families on one provider is not real independence | **Accepted as a risk.** The rule counts families; provider diversity is not required. Roadmap I-8. |
| Reviewer effectiveness is unproven (#283) | Agreed; it stays unverified. |
| Software progress does not make up for no intelligence gain | Agreed; this is the central conclusion of D. |
| Repeats the old "insufficient checker families" wording | Superseded by the correction in §1. |

## 6. Consolidated assessment

There is no forced consensus. Where the evidence supports it, the reviewers and the auditor agree on these points.

- **Working (VERIFIED):**
  - unattended runner passes, 2 in a row;
  - scheduled training tests;
  - backups with restore checks;
  - the ledger and its fork repair;
  - the test suite.
- **Not working:** unattended Kaggle and Manus (credentials); autonomous final review (Manus); model learning (not shown, and not measurable at current sample sizes).
- **The real limit on progress is not code.** It is three things:
  - two missing or invalid credentials (creator action);
  - the approval queue;
  - training data and test sizes too small to show learning.
- **Still unsettled:**
  - whether code-qualified checkers judge text reviews well;
  - whether refresh credits can fund Manus API work;
  - provider data use.
