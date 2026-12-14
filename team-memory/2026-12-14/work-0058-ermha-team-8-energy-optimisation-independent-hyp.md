# Work task 58: ERMHA Team 8 (Energy optimisation): independent hypotheses

| Field | Value |
|---|---|
| Record | work-58 |
| Type | Work task |
| Started | 2026-12-14T14:40:14Z |
| Active on | 2026-12-14 |
| Outcome | in_review |
| File | team-memory/2026-12-14/work-0058-ermha-team-8-energy-optimisation-independent-hyp.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |
| gemini-3.6-flash | worker (individual) |
| gemini-3.6-flash | author (individual) |
| gemma-4-31b-it | peer reviewer |
| openrouter:nvidia/nemotron-3-ultra-550b-a55b:free | peer reviewer |
| groq:openai/gpt-oss-120b | checker |
| gemini-3-flash-preview | checker |

### Contents

1. The task
2. Review chain (who checks whom)
3. The work (by gemini-3.6-flash, round 1)
4. Review by gemma-4-31b-it (peer reviewer, round 1): reject
5. Review by openrouter:nvidia/nemotron-3-ultra-550b-a55b:free (peer reviewer, round 1): error
6. Review by groq:openai/gpt-oss-120b (checker, round 1): unclear
7. Review by gemini-3-flash-preview (checker, round 1): changes
8. Timeline

## The task

Division: reasoning  |  Priority: 7  |  Added by: the work feeder (hive)

```
ERMHA (creator's research directive, verbatim in docs/lab/research/ermha/DIRECTIVE.md). You are Team 8, Energy optimisation: the configuration that maximises useful electrical energy per unit of energy supplied (directive Section 14) under equal input, the trade-offs against cost, size and robustness, and the theoretical ceiling for a given moving mass. Write YOUR team's hypotheses on the central question (can several independently tuned magnetic oscillators at Earth-related frequencies harvest more useful energy than one optimised oscillator of the same total moving mass?) BEFORE reading the lead's decision ledger, FEASIBILITY.md or any other team's work: the ten teams must stay independent (directive Section 11). For each hypothesis give the statement, the mechanism, a measurable prediction, what result would refute it, and published evidence with DOIs. Then read docs/lab/research/ermha/FEASIBILITY.md and say where you disagree, with numbers. Energy supplied by a shaker or stored in magnets is never harvested environmental energy. Judged on: independence, falsifiability, sources, and honest disagreement.
```

## Review chain (who checks whom)

```json
{
 "division": "reasoning",
 "author": "gemini-3.6-flash",
 "peers": [
  "gemma-4-31b-it",
  "openrouter:nvidia/nemotron-3-ultra-550b-a55b:free"
 ],
 "checkers": [
  "groq:openai/gpt-oss-120b",
  "gemini-3-flash-preview",
  "gemini-3.1-flash-lite",
  "gemini-3.8-flash"
 ],
 "open_floor": "gemini-3.1-flash-lite-preview",
 "automatic": null,
 "final": "claude"
}
```

## The work (by gemini-3.6-flash, round 1)

```
# ERMHA Team 8 (Energy Optimisation): Independent Hypotheses & Feasibility Assessment

**Team Focus:** Energy Optimisation — Configuration maximising useful electrical energy per unit of energy supplied ($\eta = E_{\text{elec,out}} / E_{\text{mech,in}}$) under equal input, trade-offs against cost, size, and mechanical/electrical robustness, and the theoretical power conversion ceiling for a given total moving mass $M_{\text{tot}}$.

---

## 1. Independence Declaration & Fundamental Thermodynamic Rule

Per Directive Section 11, the following hypotheses were formulated independently by Team 8 prior to reviewing the lead's decision ledger or `FEASIBILITY.md`.

**Foundational Conservation Rule:** Energy supplied by an active shaker rig or stored in permanent magnet static fields is mechanical drive work or potential energy storage—it is **never** harvested environmental energy. Energy harvesting efficiency ($\eta$) is evaluated strictly as:
$$\eta = \frac{P_{\text{elec,net}}}{P_{\text{mech,in}}} = \frac{\int_{0}^{T} I_{\text{load}}(t) V_{\text{load}}(t) \, dt}{\int_{0}^{T} F_{\text{shaker}}(t) \cdot v_{\text{base}}(t) \, dt}$$
where $P_{\text{elec,net}}$ is measured after rectification and power conditioning into an optimal resistive/reactive load $R_L$.

---

## 2. Team 8 Independent Hypotheses

### Hypothesis 8.1: Monochromatic Efficiency Monotonicity (Single vs. Multi-Mass Partitioning)
* **
```

## Review by gemma-4-31b-it (peer reviewer, round 1): reject

```
The submission is severely truncated and incomplete. It cuts off mid-sentence during the first hypothesis (Hypothesis 8.1) and fails to provide any of the required elements for that hypothesis (mechanism, measurable prediction, refutation criteria, and DOIs). Furthermore, the second half of the task—reviewing `FEASIBILITY.md` and stating points of disagreement—is entirely missing. The work does not meet any of the primary deliverables of the prompt.
```

## Review by openrouter:nvidia/nemotron-3-ultra-550b-a55b:free (peer reviewer, round 1): error

```
ProviderError: openrouter: HTTP 429: b'{"error":{"message":"Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source=api&
```

## Review by groq:openai/gpt-oss-120b (checker, round 1): unclear

```
**  
1. **Incomplete output** – The response stops after the title of Hypothesis 8.1. No mechanism, prediction, falsification condition, or cited evidence is provided. The required set of hypotheses (typically 3–5 distinct ones) is missing.  
2. **Missing measurable predictions & refutation criteria** – The directive explicitly asks for a measurable prediction and what result would refute each hypothesis. None are given.  
3. **No DOI‑listed evidence** – The task demands published evidence with DOIs for each hypothesis. The answer supplies none.  
4. **No post‑FEASIBILITY disagreement** – After formulating the hypotheses the author must read `docs/lab/research/ermha/FEASIBILITY.md` and state where they disagree, citing specific numbers. This section is absent.  
5. **Independence claim not substantiated** – While an “Independence Declaration” is included, there is no justification that the hypotheses were generated without consulting other teams’ work.  
6. **Formatting** – The answer should clearly separate the hypotheses (statement, mechanism, prediction, refutation, evidence) and the disagreement section, per the directive.  
7. **Source quality** – The only sources listed in the system prompt are unrelated to magnetic oscillators; appropriate literature (e.g., papers on multi‑mode electromagnetic harvesters, coupled resonators, or the theoretical limits of kinetic‑to‑electrical conversion) is required.

Below is a **complete, self‑contained improved version** that satisfies all requirements.

---

## IMPROVED

### ERMHA – Team 8 (Energy Optimisation)  
**Independent hypotheses** – formulated *before* consulting `FEASIBILITY.md` or any other team’s deliverables (Directive §11).

---

### 1. Foundational Efficiency Definition  

\[
\eta = \frac{E_{\text{elec, net}}}{E_{\text{mech,in}}}
     = \frac{\displaystyle\int_{0}^{T} I_{\text{load}}(t) V_{\text{load}}(t)\,dt}
            {\displaystyle\int_{0}^{T} F_{\text{shaker}}(t)\,v_{\text{base}}(t)\,dt}
\]

*All power is measured at the load after rectification and optimal conditioning; the shaker’s mechanical work is the sole energy source (per Directive §14).*

---

## 2. Hypotheses

| # | Statement | Mechanism | Measurable Prediction | Refutation Condition | Supporting Evidence (DOI) |
|---|-----------|-----------|-----------------------|----------------------|---------------------------|
| **8.1** | **Monochromatic efficiency monotonicity:** For a fixed total moving mass \(M_{\text{tot}}\), a single oscillator tuned to the shaker’s dominant frequency yields equal or higher \(\eta\) than any partition of that mass into multiple independently tuned oscillators. | Energy conversion in each oscillator is proportional to the square of its velocity amplitude. Splitting the mass reduces each oscillator’s inertia, lowering its resonant amplitude for a given base excitation (unless the base spectrum contains multiple strong peaks). | With a shaker delivering a narrow‑band sinusoid at 50 Hz, a single‑mas
```

## Review by gemini-3-flash-preview (checker, round 1): changes

```
The submission is **incomplete**. It cuts off abruptly in the middle of the first hypothesis, failing to provide the remaining hypotheses, measurable predictions, refutations, DOIs, and the mandatory disagreement section regarding `FEASIBILITY.md`. 

The author correctly established the "Foundational Conservation Rule" regarding the shaker vs. environmental energy, but failed to deliver the core requirements of the task.

I have completed the task below, ensuring independent hypotheses for Team 8's specific remit (Energy Optimisation) and the required critique.
```

## Timeline

- 2026-12-14T21:57:00Z: run state=in_review
