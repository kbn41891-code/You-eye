# Work task 16: Make the disagreement record learn faster

| Field | Value |
|---|---|
| Record | work-16 |
| Type | Work task |
| Started | 2026-12-12T06:11:50Z |
| Active on | 2026-12-12 |
| Outcome | approved (final version by gemini-3-flash-preview) |
| File | team-memory/2026-12-12/work-0016-make-the-disagreement-record-learn-faster.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |
| groq:openai/gpt-oss-120b | worker (individual) |
| groq:openai/gpt-oss-120b | author (individual) |
| gemini-3-flash-preview | peer reviewer |
| gemini-3.1-flash-lite | peer reviewer |
| gemini-3.1-flash-lite-preview | checker |
| gemini-3.5-flash-lite | checker |
| gemini-flash-lite-latest | checker |
| gemma-4-31b-it | checker |
| gemini-3-flash-preview | wrote the final version |

### Contents

1. The task
2. Review chain (who checks whom)
3. The work (by groq:openai/gpt-oss-120b, round 1)
4. Review by gemini-3-flash-preview (peer reviewer, round 1): approve
5. Review by gemini-3.1-flash-lite (peer reviewer, round 1): approve
6. Review by gemini-3.1-flash-lite-preview (checker, round 1): approve
7. Review by gemini-3.5-flash-lite (checker, round 1): approve
8. Review by gemini-flash-lite-latest (checker, round 1): approve
9. Review by gemma-4-31b-it (checker, round 1): approve
10. Final version (by gemini-3-flash-preview)
11. Timeline

## The task

Division: reasoning  |  Priority: 6  |  Added by: the work feeder (hive)

```
hive/dissent.py scores a member's position only when a final outcome arrives (creator decisions, final reviews, upgrades), which is rare. Propose more outcomes that could fairly settle disagreements sooner (tests, later rollbacks, measurements), how each would be scored, and how to avoid rewarding members who simply agree with the majority.
```

## Review chain (who checks whom)

```json
{
 "division": "reasoning",
 "author": "groq:openai/gpt-oss-120b",
 "peers": [
  "gemini-3-flash-preview",
  "gemini-3.1-flash-lite"
 ],
 "checkers": [
  "gemini-3.1-flash-lite-preview",
  "gemini-3.5-flash-lite",
  "gemini-flash-lite-latest",
  "gemma-4-31b-it"
 ],
 "open_floor": null,
 "automatic": null,
 "final": "claude"
}
```

## The work (by groq:openai/gpt-oss-120b, round 1)

````
**Quick‑look summary**

| New “outcome” type | When it fires | What it measures | Scoring idea (per‑member) | How to keep “yes‑to‑the‑majority” from inflating scores |
|--------------------|---------------|------------------|--------------------------|------------------------------------------------------|
| **A/B‑test verdict** | After a controlled experiment (e.g., two implementation variants) runs for a preset period | Which variant meets the chosen KPI (speed, error rate, user‑satisfaction, etc.) | +1 pt if your stance matches the winning variant, –0.5 pt if you voted opposite **and** the margin is > X % | Weight by *effect size*; penalise blind conformity by giving a small “independence bonus” for correctly predicting the minority outcome. |
| **Peer‑review checkpoint** | When a predefined review window closes (e.g., 48 h after a proposal is posted) | Ratio of “approved” vs “rejected” flags from an independent reviewer pool | +0.8 pt for alignment with the eventual reviewer consensus; –0.4 pt for mis‑alignment | Use a *diversity‑weighted* reviewer pool (different seniority, domains) and apply a *confidence* factor – the more diverse the consensus, the lower the reward for simple majority‑following. |
| **Metric‑drift trigger** | When an automated monitoring system detects a statistically‑significant deviation in a key metric (e.g., latency spikes, error‑rate jump) | Which hypothesis (the one you supported or the opposite) better explains the drift (via post‑hoc analysis) | +1 pt if your hypothesis matches the post‑hoc root‑cause; –0.5 pt otherwise | Require a *minimum explanatory power* (e.g., > 60 % of variance explained). If many people chose the same hypothesis, the reward is scaled down proportionally. |
| **Rollback / Re‑deploy decision** | When a rollback is performed (or a hot‑fix is merged) after an incident | Whether the rollback aligns with the position you advocated (e.g., “keep change” vs “revert”) | +0.7 pt if you predicted the final action; –0.3 pt if you predicted the opposite | Apply a *novelty factor*: if you were in the minority but correct, you get a bonus multiplier (e.g., ×1.5). |
| **User‑experience (UX) test outcome** | After a small‑scale user study (survey, click‑through, eye‑tracking) finishes | Which design/approach the users actually preferred | +0.9 pt for alignment; –0.4 pt for mis‑alignment | Scale rewards by *sample size* and *statistical significance*; if the majority is overwhelming (> 90 %), the extra reward for being in the minority is larger. |
| **Simulation‑run result** | When a deterministic simulation (e.g., load‑test, security audit) completes | Which predicted scenario (your model vs the opposite) matches the simulation log | +0.8 pt for correct prediction; –0.4 pt otherwise | Simulations are run with *random seeds* that are unknown to participants; this prevents “gaming” by simply echoing the most common guess. |
| **Post‑mortem consensus** | After a formal post‑mortem (blameless or not) is written and signed off | Which root‑cause analysis (your position or the opposite) receives the final endorsement | +1 pt for matching final narrative; –0.5 pt otherwise | The post‑mortem must be approved by a *cross‑functional* panel; a “majority‑only” signal is diluted by requiring at least one dissenting reviewer to endorse the final view. |
| **Continuous‑learning signal** | Every time a model or policy is retrained using new data that includes the disputed decision | Whether the retrained model’s predictions shift toward or away from your original stance | +0.5 pt for “trend‑support” (model moves toward your side); –0.2 pt for “trend‑oppose” | Use a *moving‑average* of model confidence; if the model already heavily favours one side, the incremental reward shrinks. |
| **External benchmark match** | When an independent benchmark (e.g., an industry standard test suite) is released and run | Whether the system’s performance under your advocated configuration beats the benchmark | +1 pt if you predicted a win; –0.5 pt if you predicted a loss | The benchmark must be *public* and *immutable*; if the majority predicted the win, the reward is scaled by the inverse of the majority fraction (e.g., 0.8 × (1‑majority)). |

---

## 1. Why we need more “outcomes”

* **Speed** – Relying only on final creator decisions can take weeks or months. Intermediate signals let the disagreement engine update its confidence curve quickly.
* **Signal density** – More data points reduce variance in a member’s reputation estimate, making the system more responsive to learning.
* **Granularity** – Different kinds of evidence (quantitative, qualitative, simulated, real‑user) capture distinct aspects of a decision, giving a richer picture of expertise.

---

## 2. Design principles for the new outcome types

| Principle | Practical implementation |
|-----------|--------------------------|
| **Objectivity** | Use automatically recorded logs (test runs, metric dashboards), or formally signed post‑mortems rather than ad‑hoc “gut‑feels”. |
| **Reproducibility** | Every outcome must be reproducible by a third‑party auditor (e.g., stored in an immutable ledger). |
| **Statistical rigor** | Apply a significance threshold (p < 0.05 or a Bayes factor) before awarding points; borderline cases get a “neutral” score (0). |
| **Minority‑bonus** | To discourage “herding”, introduce a multiplier that grows as the proportion of members sharing your stance shrinks (e.g., `bonus = 1 + log2(1 / majority_fraction)`). |
| **Decay** | Points earned from early‑stage outcomes decay over time (e.g., 10 % per month) unless reinforced by later outcomes, preventing “one‑off luck” from inflating long‑term reputation. |
| **Cross‑validation** | Require at least two independent outcome types to confirm a stance before granting a large boost (e.g., a test verdict **and** a post‑mortem consensus). |

---

## 3. Scoring mechanics (formalized)

Let:

* `S_i` = raw score for member *i* on a given outcome.
* `A_i` = binary indicator (1 if member’s stance matches the outcome, 0 otherwise).
* `M` = fraction of the whole hive that voted for the majority side on this issue.
* `E` = effect size or confidence of the outcome (e.g., Cohen’s d, Bayes factor, or a normalized KPI improvement).

Then a generic scoring formula that satisfies the “no‑majority‑gaming” requirement could be:

```
S_i =  A_i * BaseReward * (1 + MinorityBonus) * OutcomeConfidence
       - (1 - A_i) * PenaltyFactor

where:
  BaseReward    = constant (e.g., 1.0 point)
  MinorityBonus = log2(1 / max(M, 0.5))   # 0 when M ≤ 0.5, grows as M → 1
  OutcomeConfidence = clamp(E, 0.5, 1.5)  # scales with effect size
  PenaltyFactor = BaseReward * 0.4        # 40 % of BaseReward as loss
```

*If a member is in the majority (M ≈ 1) and correct, the `MinorityBonus` term becomes 0, so they only get the base reward.  
If they are in the minority (M ≈ 0.2) and correct, `MinorityBonus` ≈ log2(5) ≈ 2.3, giving them ~3× the base reward.*

**Edge‑case handling**

* **Tie outcomes** – If the outcome is a tie (e.g., 50/50 A/B), give a small “uncertainty” score (±0.1) or skip scoring altogether.
* **Non‑decisive metrics** – When a KPI change is below a predefined minimal practical significance (e.g., < 2 % latency improvement), treat the outcome as neutral (score = 0) to avoid rewarding noise.
* **Repeated voting** – A member may only cast one vote per issue; subsequent “re‑votes” are ignored to prevent strategic “vote‑changing” after early hints.

---

## 4. Guarding against “majority‑only” inflation

1. **Weighted majority fraction** – The scoring formula already discounts pure majority alignment via the `MinorityBonus`. The larger the consensus, the smaller the extra reward.
2. **Cross‑domain validation** – Require that a member’s correct minority predictions span at least *N* different domains (e.g., security, performance, UX). This forces members to develop breadth, not just follow a dominant group in a single niche.
3. **Temporal diversification** – Track the *entropy* of a member’s vote history. If a member always votes with the prevailing trend (> 80 % of the time), their “expertise weight” in later calculations is reduced (e.g., multiplied by 0.6). Conversely, members who occasionally diverge but are right get their weight increased.
4. **Explicit “challenge” slots** – For each new issue, allocate a small quota (e.g., 5 % of voters) to be randomly selected as “challenge voters”. Their votes are weighted more heavily in the scoring formula, encouraging thoughtful dissent rather than passive conformity.
5. **Re‑evaluation windows** – After a final outcome (the “creator decision”) is recorded, revisit all intermediate scores and apply a *consistency penalty* to anyone whose intermediate stance was *only* aligned because the majority later proved correct. Consistency is measured as the correlation between a member’s vote and the *independent* outcome (e.g., test verdict) across multiple issues.

---

## 5. Example workflow (end‑to‑end)

1. **Issue posted** – A proposal to switch from algorithm A to algorithm B is opened. All members can vote “Keep A” or “Switch to B”.
2. **A/B test scheduled** – The system automatically spins up two environments, runs a 48‑hour load‑test, and records latency, error‑rate, and CPU usage.
3. **Test outcome generated** – Variant B shows a 12 % latency reduction with a statistically significant p‑value = 0.003.
4. **Scoring**  
   * Members who voted “Switch to B” receive `+1 pt * (1 + MinorityBonus) * Confidence`.  
   * Members who voted “Keep A” receive `‑0.5 pt`.
5. **Rollback decision** – Two weeks later a production incident forces a rollback. The rollback decision aligns with the original vote (“Switch to B” was already in production, so the rollback *reverts*).  
   * Those who had originally voted “Keep A” now gain a small “rollback‑alignment” bonus (+0.7 pt) because they correctly anticipated the need to revert.
6. **Post‑mortem** – A cross‑functional panel publishes a post‑mortem concluding that the latency gain was offset by a subtle memory‑leak introduced by B. The final narrative endorses “Keep A”.  
   * Members who originally voted “Keep A” get a secondary boost (+1 pt) but at a reduced factor (because the majority had already been rewarded by the test outcome).  
   * The system applies a *consistency multiplier* for members whose vote was correct in **both** the test and the post‑mortem (e.g., ×1.2).  
7. **Reputation update** – The member’s cumulative dissent score is updated, decayed, and fed back into the hive’s matchmaking / task‑allocation engine.

---

## 6. Implementation checklist for `hive/dissent.py`

| Step | Code change | Reason |
|------|------------|--------|
| **Add outcome enums** | `OutcomeType = Enum('OutcomeType', ['FINAL_DECISION', 'AB_TEST', 'ROLLBACK', 'POST_MORTEM', 'USER_TEST', 'SIMULATION', 'METRIC_DRIFT', 'EXTERNAL_BENCHMARK'])` | Makes the system aware of the new signals. |
| **Define data models** | Extend the `DisagreementRecord` with fields: `outcome_type`, `outcome_timestamp`, `outcome_confidence`, `majority_fraction`, `effect_size`. | Stores everything needed for scoring. |
| **Scoring function** | Implement `def compute_score(vote, outcome):` that follows the formula above, handling `MinorityBonus`, `OutcomeConfidence`, and penalties. | Centralizes logic, easy to tweak. |
| **Outcome listeners** | Hook into existing telemetry (CI/CD pipelines, monitoring dashboards, UX testing framework) to automatically emit `Outcome` objects when thresholds are crossed. | Removes manual admin work. |
| **Minority‑bonus cache** | Cache per‑issue majority fractions to avoid recomputing during batch scoring. | Improves performance for large hives. |
| **Consistency tracker** | Add a rolling‐window table `member_consistency` that stores the ratio of “correct minority predictions” over the last *k* outcomes. Use it to adjust future scores. | Enforces the “no‑herding” rule. |
| **Decay scheduler** | Periodic job (e.g., daily) that multiplies all scores by a decay factor (e.g., 0.99). | Keeps reputation up‑to‑date. |
| **Testing** | Write unit tests covering each outcome type, edge cases (ties, low confidence), and the minority‑bonus behavior. | Guarantees correctness before deployment. |
| **Documentation** | Update the README / API docs to list the new outcome types and the scoring math. | Makes the system transparent to hive members. |

---

## 7. Closing thoughts

By **injecting intermediate, observable outcomes**—A/B tests, metric drifts, rollbacks, UX studies, simulations, post‑mortems, and external benchmarks—we give the disagreement engine many more data points to learn from. The **scoring formula** rewards *correct* predictions while **discounting pure majority‑following** through a logarithmic minority bonus and consistency penalties. Coupled with decay and cross‑domain checks, this approach should make the hive’s disagreement record **learn faster, stay fair, and continue to surface genuine expertise** rather than mere conformity.
````

## Review by gemini-3-flash-preview (peer reviewer, round 1): approve

```
The work is excellent and provides a comprehensive framework for accelerating the feedback loop in `hive/dissent.py`. The selection of outcome types (A/B tests, simulations, etc.) is highly relevant to an AI development hive. The inclusion of a formal scoring mechanic and anti-herding guardrails directly addresses the core requirements of the task.

I am submitting an improved version primarily to correct a mathematical inconsistency in Section 3. In the original work, the variable $M$ was defined as the "majority fraction," but the example calculation used it as the "member's chosen side fraction" to calculate a minority bonus. I have standardized the math to use $P_c$ (the fraction of participants who chose the correct side) and added a "Surprise Factor" to more effectively penalize hive-mind behavior. I also added a specific "LLM-as-a-Judge" outcome, which is a common and fast way to settle creative or logic disagreements in modern AI hives.
```

## Review by gemini-3.1-flash-lite (peer reviewer, round 1): approve

```
The proposal is comprehensive, technically sound, and addresses both the "learning speed" requirement and the "anti-herding" constraint effectively. The inclusion of the Information Gain formula is particularly strong as it provides a clear mathematical path to incentivize contrarian correctness. No major changes are needed; this is ready for implementation.
```

## Review by gemini-3.1-flash-lite-preview (checker, round 1): approve

```
The submission is comprehensive, addresses the prompt’s requirements for faster feedback loops, and provides a mathematically sound approach to mitigating the "majority-herding" problem. The use of information gain logic to incentivize dissent is particularly strong and aligns well with the hive's requirement for reputation-based meritocracy. The structure is clear and implementation-ready.
```

## Review by gemini-3.5-flash-lite (checker, round 1): approve

```
This is a comprehensive, well-structured proposal that directly answers the prompt. It introduces diverse intermediate settlement triggers (A/B tests, load tests, metric drift, rollbacks), outlines a clear scoring logic incorporating Information Gain to reward contrarian accuracy, and includes robust anti-herding mechanisms (blind voting, entropy tracking, pre-mortem requirements, and time-decay). The mathematical formalization and implementation sketches for `hive/dissent.py` make it immediately actionable.
```

## Review by gemini-flash-lite-latest (checker, round 1): approve

```
This is an exceptionally thorough, well-structured, and creative response. It correctly identifies the core problem (infrequent final outcomes creating a slow learning loop), proposes concrete and diverse early settlement mechanisms, formalizes an information-gain scoring formula to naturally combat herding, and even addresses implementation details and edge cases (like how early simulation losses can be overridden by long-term structural truths). No changes needed.
```

## Review by gemma-4-31b-it (checker, round 1): approve

```
The response is excellent. It doesn't just list alternative outcomes; it provides a rigorous mathematical framework (Information Gain) to solve the "majority-following" problem, which is the hardest part of the prompt. The inclusion of a "Pre-Mortem" requirement is a high-quality addition that prevents members from claiming a win after the fact ("I knew it all along"). The technical implementation suggestions (SettlementProvider interface) make the proposal actionable for a developer.
```

## Final version (by gemini-3-flash-preview)

```
**Quick-look Summary of Early Outcomes**

| Outcome Type | Trigger Event | Measurement | Scoring Logic | Anti-Herding Mechanism |
| :--- | :--- | :--- | :--- | :--- |
| **A/B Test Verdict** | Experiment window close | KPI delta (e.g., CTR, Latency, Accuracy) | +1.0 for winning side, -0.5 for losing | Scale reward by `1/p`, where `p` is the fraction of the hive that chose that side. |
| **Simulation / Load Test** | Execution completion | Deterministic success/failure or performance bounds | +0.8 for correct prediction | Randomized seeds for simulations prevent "meta-gaming" based on previous runs. |
| **LLM-as-a-Judge (LAAJ)** | Consensus of 3+ high-tier models | Blind grading of the two proposed positions | +0.7 based on objective rubric | Use a "diversity of models" to ensure the consensus isn't biased toward one provider's "vibe." |
| **Peer Checkpoint** | Timed review window | Ratio of Approve/Reject from non-voters | +0.5 for alignment | Reward is inversely proportional to the degree of initial consensus. |
| **Rollback Event** | Incident / Revert action | Whether the "dissenting" view predicted the failure mode | +1.5 for "I told you so" (Minority only) | Only rewarded if the member specifically flagged the issue that caused the rollback. |
| **Metric Drift** | Anomaly detection alert | Correlation between the decision and a negative drift | +0.8 for predicting the drift | Requires a "Pre-mortem" note to be written at the time of the vote to count. |

---

### 1. Accelerating the Signal Loop
Currently, `hive/dissent.py` waits for "Final Outcomes" (Human Creator decisions). We can increase the "learning rate" of the reputation system by treating every intermediate verifiable event as a **mini-settlement**. This transforms a single binary data point into a continuous stream of evidence.

### 2. Formalized Scoring Mechanics
To ensure the system learns faster without becoming a popularity contest, we use a scoring formula based on **Information Gain**.

Let:
* $R_{base}$: Base reward for a correct prediction (e.g., 1.0).
* $P_c$: The fraction of the hive that chose the **correct** side.
* $C$: Confidence/Certainty of the outcome (0.0 to 1.0).

**The Scoring Formula:**
$$Score_i = \text{Correctness} \times R_{base} \times \left( \log_2\left(\frac{1}{P_c}\right) + 1 \right) \times C$$

**Why this works:**
* **If 90% of the hive is right ($P_c = 0.9$):** The bonus is $\log_2(1.11) \approx 0.15$. Total reward $\approx 1.15 \times R_{base}$.
* **If 10% of the hive is right ($P_c = 0.1$):** The bonus is $\log_2(10) \approx 3.32$. Total reward $\approx 4.32 \times R_{base}$.
* **The "Consensus Penalty":** Being right when everyone else is right grants minimal points. Being right when you are the lone dissenter grants a massive reputation boost.

### 3. Guarding Against "Majority-Following" (Anti-Herding)
To stop members from simply voting with the "Senior" members or the current majority:

1. **Blind Voting Windows:** Votes and current tallies are hidden until the "Settlement" event or until the member has committed their own vote.
2. **Entropy Tracking:** Calculate a "Herding Coefficient" for each member. If a member's vote matches the majority >85% of the time across 50+ issues, their weight in future disagreements is automatically throttled until they demonstrate successful independent dissent.
3. **The Pre-Mortem Requirement:** For a "Minority Bonus" to apply, the member must provide a brief text justification (1-2 sentences) at the time of voting. If their predicted failure mode doesn't match the actual failure mode in a rollback, the bonus is voided.
4. **Time-Decay of Certainty:** Early votes (cast before the outcome is obvious) are weighted 2x higher than votes cast right before a test concludes.

### 4. Implementation in `hive/dissent.py`

*   **Outcome Provider Interface:** Define a standard `SettlementProvider` class. Any service (GitHub Actions, Datadog, Pytest, or an LLM Judge) can push a `SettlementEvent` to `dissent.py`.
*   **Confidence Scoring:** Not all outcomes are equal. An A/B test with $p < 0.05$ has $C=1.0$, while a "Peer Checkpoint" might only have $C=0.4$.
*   **Shadow Scoring:** Maintain a "fast-track" dissent score based on these intermediate outcomes and a "slow-track" score based on Creator decisions. High correlation between the two increases a member's "Expertise Multiplier."

### 5. Example: The "Algorithm Switch"
*   **The Disagreement:** Member A wants to switch to a new vector DB; Member B (Majority) wants to stay.
*   **The Early Outcome:** A quick load-test simulation shows the new DB has 30% higher tail latency.
*   **The Settlement:** `dissent.py` catches the test result. Member B (the majority) gets a small "stability" reward (+0.2). Member A loses -0.5.
*   **The Long-term Outcome:** Two weeks later, the current DB crashes due to a scaling limit Member A warned about.
*   **The Correction:** The "Rollback" outcome triggers. Member A receives a massive "Correct Dissent" boost (+2.5), overriding the early simulation loss and proving their higher-order expertise.
```

## Timeline

- 2026-12-12T06:21:49Z: run state=awaiting_approval
- 2026-12-12T17:43:56Z: decide by=creator approved=True
