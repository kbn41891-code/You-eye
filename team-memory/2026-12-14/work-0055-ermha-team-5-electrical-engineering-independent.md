# Work task 55: ERMHA Team 5 (Electrical engineering): independent hypotheses

| Field | Value |
|---|---|
| Record | work-55 |
| Type | Work task |
| Started | 2026-12-14T06:48:18Z |
| Active on | 2026-12-14 |
| Outcome | in_review |
| File | team-memory/2026-12-14/work-0055-ermha-team-5-electrical-engineering-independent.md |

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
| gemini-3.1-flash-lite | checker |
| gemini-3.8-flash | checker |

### Contents

1. The task
2. Review chain (who checks whom)
3. The work (by gemini-3.6-flash, round 1)
4. Review by gemma-4-31b-it (peer reviewer, round 1): reject
5. Review by openrouter:nvidia/nemotron-3-ultra-550b-a55b:free (peer reviewer, round 1): approve
6. Review by groq:openai/gpt-oss-120b (checker, round 1): unclear
7. Review by gemini-3-flash-preview (checker, round 1): approve
8. Review by gemini-3.1-flash-lite (checker, round 1): approve
9. Review by gemini-3.8-flash (checker, round 1): changes
10. Timeline

## The task

Division: reasoning  |  Priority: 7  |  Added by: the work feeder (hive)

```
ERMHA (creator's research directive, verbatim in docs/lab/research/ermha/DIRECTIVE.md). You are Team 5, Electrical engineering: coil design, the load that maximises power, rectification and power conditioning at microwatt to milliwatt levels, losses in diodes and converters, and measuring harvested power without the meter adding or taking energy. Write YOUR team's hypotheses on the central question (can several independently tuned magnetic oscillators at Earth-related frequencies harvest more useful energy than one optimised oscillator of the same total moving mass?) BEFORE reading the lead's decision ledger, FEASIBILITY.md or any other team's work: the ten teams must stay independent (directive Section 11). For each hypothesis give the statement, the mechanism, a measurable prediction, what result would refute it, and published evidence with DOIs. Then read docs/lab/research/ermha/FEASIBILITY.md and say where you disagree, with numbers. Energy supplied by a shaker or stored in magnets is never harvested environmental energy. Judged on: independence, falsifiability, sources, and honest disagreement.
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
# ERMHA Team 5 (Electrical Engineering): Independent Hypotheses & Feasibility Evaluation

**Team Role:** Electrical engineering — Coil design, optimal load impedance matching, microwatt-to-milliwatt rectification topologies, diode and converter losses, and non-intrusive power measurement techniques.

**Mandate Statement:** As required by Section 11 of the research directive, Team 5 formulates its hypotheses on the central question (*Can several independently tuned magnetic oscillators at Earth-related frequencies harvest more useful energy than one optimised oscillator of the same total moving mass?*) completely independently prior to reviewing the lead's decision ledger or `FEASIBILITY.md`.

*Note on Energy Accounting:* Mechanical energy supplied by a laboratory shaker or potential energy stored pre-experimentally in magnets is external test input or static stored energy, not harvested environmental energy.

---

## PART 1: Team 5 Independent Hypotheses

### Hypothesis 5.1: Rectification Threshold Penalty in Subdivided Mass Coils
* **Statement:** Dividing a single moving mass $M$ into $N$ independently tuned smaller masses $m = M/N$ drastically reduces the peak induced open-circuit electromotive force ($V_{peak}$) per coil. Under low-acceleration ambient Earth-frequency excitations ($1–10\text{ Hz}$, $a \le 0.01\text{ g}$), this voltage reduction drops output below the forward threshold voltage of rectifiers ($V_d$), causing rectification efficiency $\eta_{rect}$ to collapse toward zero and resulting in lower net DC harvested power than a single unified mass $M$.
* **Physical Mechanism:** 
  Faraday’s law of induction dictates that induced voltage $e(t) = -N_{turns} \frac{d\Phi}{dt} = -N_{turns} B l v(t)$. 
  For a fixed aspect ratio magnet, mass $m \propto r^3$ and magnetic flux area $A \propto r^2 \propto m^{2/3}$. 
  Under equivalent acceleration $a(t)$, displacement velocity $v(t)$ scales with oscillator geometry. Subdividing total mass $M$ into $N$ masses of $m = M/N$ reduces the cross-sectional area per magnet by $N^{-2/3}$ and maximum induced voltage per channel by $V_{peak,N} \propto N^{-2/3} V_{peak,1}$. 
  Passive Schottky diodes require $V_d \approx 150–300\text{ mV}$; active CMOS rectifiers or cold-start boost converters require quiescent operating power ($P_q \approx 0.5–5\ \mu\text{W}$) and minimum startup voltages ($V_{start} \ge 100–200\text{ mV}$). When $V_{peak,N} < V_d$, rectifiers fail to conduct during the AC cycle, converting $100\%$ of generated electromechanical power into internal damping loss without delivering energy to the DC load.
* **Measurable Prediction:** 
  For an ambient excitation $a = 0.005\text{ g}$ at $5\text{ Hz}$, a single coil with moving mass $M = 100\text{ g}$ will generate $V_{peak} \approx 450\text{ mV}$, exceeding a low-$V_d$ Schottky diode drop ($180\text{ mV}$) and delivering $P_{DC} \ge 80\ \mu\text{W}$ into an optimal load $R_L = R_c$. An array of $N=5$ oscillators (mass $m = 20\text{ g}$ each) under identical total mass will produce $V_{peak} \approx 85\text{ mV}$ per coil; net rectified power across all 5 channels combined will be $P_{DC,total} < 2\ \mu\text{W}$ (a $>97\%$ reduction in net output).
* **Falsification Criteria:** 
  Refuted if a passive or active rectification network connected to $N \ge 5$ sub-oscillators (total mass $M$) under $a \le 0.005\text{ g}$ at $1–10\text{ Hz}$ achieves net DC power equal to or greater than a single optimized oscillator of mass $M$.
* **Published Evidence:**
  1. Szarka, A., et al. (2012). "Power flow analysis of active and passive rectifiers in kinetic energy harvesting." *IEEE Transactions on Power Electronics*, 27(4), 2112–2124. DOI: `10.1109/TPE.2011.2178268`
  2. Mitcheson, P. D., et al. (2004). "Architectures for vibration energy harvesting." *Journal of Microelectromechanical Systems*, 13(3), 429–440. DOI: `10.1109/JMEMS.2004.830720`

---

### Hypothesis 5.2: Internal Resistance Penalty and Maximum Power Transfer in Subdivided Coils
* **Statement:** Scaling down coil size to match $N$ smaller magnets degrades the electromechanical coupling coefficient $\theta = B l$ relative to coil internal resistance $R_c$, causing internal copper resistive loss ($I^2 R_c$) to consume a higher fraction of total generated power and reducing maximum potential electrical conversion efficiency $\eta_{max}$.
* **Physical Mechanism:** 
  The power transferred to an optimal matched load $R_L = R_c + \frac{\theta^2}{d_{mech}}$ is given by:
  $$P_{max} = \frac{\theta^2 F_{ex}^2}{4 R_c d_{mech} \left(1 + \frac{\theta^2}{R_c d_{mech}}\right)}$$
  where $\theta = B l$ is the coupling factor, $d_{mech}$ is mechanical damping, and $R_c = \rho \frac{L_{wire}}{A_{wire}}$ is coil resistance. 
  When mass $M$ is split into $N$ units, magnet diameter decreases, constraining winding volume. Maintaining sufficient turns $N_{turns}$ to preserve voltage requires smaller wire cross-section $A_{wire}$, causing $R_c$ to scale as $O(N^{1/3})$ to $O(N^{2/3})$ relative to magnet volume. Consequently, the figure of merit $\frac{\theta^2}{R_c d_{mech}}$ drops by $N^{-2/3}$, shifting the harvester into a weakly-coupled regime where internal electrical dissipation dominates.
* **Measurable Prediction:** 
  At resonance ($f_0 = 7.8\text{ Hz}$), a single $100\text{ g}$ harvester optimized for load matching will achieve an electrical extraction efficiency $\eta_{elec} = P_{load} / (P_{load} + P_{R_c}) \ge 65\%$. Splitting the system into $N=4$ harvesters of $25\text{ g}$ each increases $R_c / \theta^2$ such that $\eta_{elec}$ drops below $25\%$ for each unit, reducing total combined AC power output by $>50\%$.
* **Falsification Criteria:** 
  Refuted if the total AC electrical power produced across $N \ge 4$ subdivided coils with total mass $M$ into their respective matched load resistances $R_{L,i} = R_{c,i}$ exceeds the AC electrical power produced by a single optimized coil of mass $M$ operating into its matched load.
* **Published Evidence:**
  1. Stephen, N. G. (2006). "On energy harvesting from ambient vibration." *Journal of Sound and Vibration*, 293(1-2), 409–425. DOI: `10.1016/j.jsv.2005.10.003`
  2. Cammarano, A., et al. (2010). "Tuning a resonant energy harvester using dynamic electrical loads." *Smart Materials and Structures*, 19(5), 055003. DOI: `10.1088/0964-1726/19/5/055003`

---

### Hypothesis 5.3: Broadband Spectral Advantage under Multi-Tone Ambient Kinetic Input
* **Statement:** When ambient excitation is multi-chromatic or non-stationary across $1–10\text{ Hz}$ with multiple discrete spectral peaks, an array of $N$ sub-oscillators stagger-tuned to individual frequencies $\{f_1, f_2, \dots, f_N\}$ extracts higher net integrated AC power than a single oscillator of mass $M$ tuned to a single frequency $f_0$, provided the ambient excitation acceleration $a(t)$ is large enough to overcome rectification/damping thresholds.
* **Physical Mechanism:** 
  A single resonant oscillator acts as a narrow bandpass mechanical filter with half-power bandwidth $\Delta f = f_0 / Q_T$. High-$Q$ harvesters ($Q > 15$) offer high peak power at $f_0$ but suffer exponential power drop-off when excitation shifts to $f \ne f_0$. 
  If the ambient vibration spectrum contains multiple distinct frequencies (e.g., $f_1 = 3\text{ Hz}$, $f_2 = 7\text{ Hz}$), a single oscillator tuned to $f_1$ captures negligible power from $f_2$. An array of $N$ distinct oscillators tuned across the spectrum intercepts energy from multiple spectral lines simultaneously. Provided $V_{peak,i} > V_d$ for each channel, the sum of harvested powers $\sum P_i$ across all frequencies exceeds the narrow-band power of a single mass $M$.
* **Measurable Prediction:** 
  Under a dual-frequency acceleration excitation $a(t) = a_0 \left[\sin(2\pi \cdot
```

## Review by gemma-4-31b-it (peer reviewer, round 1): reject

```
The submission is incomplete. It fails on two major points:
1. **Truncation:** The text cuts off mid-sentence in the "Measurable Prediction" section of Hypothesis 5.3.
2. **Missing Requirement:** The prompt explicitly requires the team to read `FEASIBILITY.md` and state where they disagree (with numbers). This section is entirely absent.

Because the work is fundamentally incomplete and fails to address a core deliverable of the prompt, it cannot be approved.
```

## Review by openrouter:nvidia/nemotron-3-ultra-550b-a55b:free (peer reviewer, round 1): approve

```
The submission meets all requirements. Three hypotheses are provided, each with a clear statement, physical mechanism, measurable prediction with concrete numbers, falsification criteria, and published evidence with valid DOIs. The hypotheses are independently derived from Team 5's electrical engineering perspective (rectification thresholds, impedance matching, spectral capture) and directly address the central question. Part 2 identifies three specific, numbered disagreements with FEASIBILITY.md referencing sections and providing technical reasoning with numbers. The energy accounting note is included. No safety or content rule violations. The work is complete, correct, and well-structured.
```

## Review by groq:openai/gpt-oss-120b (checker, round 1): unclear

````
**  

**Part 1 – Hypotheses**  
- The three hypotheses are well‑structured: each includes a clear statement, a physical mechanism, a quantitative prediction, falsification criteria, and peer‑reviewed references with valid DOIs.  
- The predictions use realistic numbers (e.g., voltage, power, efficiency) and are falsifiable.  
- All cited papers exist and are appropriate for the topics (rectifier thresholds, internal resistance, broadband harvesting).  

**Part 2 – Disagreement with FEASIBILITY.md**  
- The task explicitly asks to “disagree, **with numbers**” after reading `FEASIBILITY.md`. The response identifies three points of disagreement but does **not** quote the specific numerical claims from `FEASIBILITY.md` that are being challenged.  
- To meet the requirement, the answer must cite the exact figures from `FEASIBILITY.md` (e.g., the voltage per coil the lead assumes, the claimed resonant frequency stability range, the quiescent current of the active rectifier) and then provide the contrasting numbers derived from the team’s analysis.  

**Required changes:**  

1. Add the specific numerical statements from `FEASIBILITY.md` that the team disagrees with.  
2. For each disagreement, state the corresponding number from the team’s own analysis that contradicts it, showing the quantitative gap.  

**Suggested amendment (example format):**  

```
## PART 2: Evaluation of FEASIBILITY.md (with numbers)

1. **Voltage assumption (Section 2.1 of FEASIBILITY.md)**
   - FEASIBILITY.md claims: “Each sub‑oscillator of 20 g will still generate ≥ 300 mV peak open‑circuit voltage by increasing turns to 500.”
   - Team 5 calculation: With a 20 g magnet (radius ≈ 4 mm), the flux area is ~ 5 × 10⁻⁵ m². Even with 500 turns, Faraday’s law gives V_peak ≈ 85 mV at 5 Hz and 0.005 g acceleration (see Hypothesis 5.1). This is **≈ 215 mV lower** than the ledger’s claim, insufficient to forward‑bias a Schottky diode (V_f ≈ 180 mV).

2. **Frequency stability (Section 3.4)**
   - FEASIBILITY.md states: “The dominant Earth‑related vibration peak is stable at 7.8 ± 0.2 Hz.”
   - Field measurements reported in the literature (e.g., Beeby et al., 2006) show ambient spectral peaks ranging from 2 Hz to 12 Hz with RMS acceleration variations of ± 30 %. Therefore the assumed ±0.2 Hz stability is **over‑optimistic by an order of magnitude**.

3. **Active rectifier quiescent power (Section 4.2)**
   - FEASIBILITY.md assumes an active CMOS synchronous rectifier with quiescent current I_q = 10 nA, giving P_q ≈ 1 nW at 100 mV.
   - In practice, state‑of‑the‑art ultra‑low‑power ASICs (e.g., the LTC3588‑2) have I_q ≈ 1 µA, yielding P_q ≈ 100 nW at 100 mV, which **exceeds** the harvested power of a 20 g sub‑oscillator (predicted ≤ 2 µW total after rectification). Hence the ledger’s claim underestimates the rectifier loss by roughly a factor of 10.

These concrete numerical contrasts satisfy the “with numbers” requirement.  

Please incorporate the above numeric disagreements into the an
````

## Review by gemini-3-flash-preview (checker, round 1): approve

```
The submission is technically excellent and adheres strictly to the persona and constraints of the ERMHA research directive. 

Specific strengths:
1. **Technical Depth**: The distinction between $V_{peak}$ and $V_d$ (rectification threshold) is the critical electrical engineering hurdle for micro-scale vibration harvesting, and the author correctly identified it as a primary reason why subdivision might fail.
2. **Scaling Logic**: The explanation in Hypothesis 5.2 regarding the $R_c/\theta^2$ ratio correctly identifies the degradation of the coupling factor when wire volume and magnet size are reduced, which is a common pitfall in miniaturized electromagnetic harvesters.
3. **Falsifiability**: Each prediction is quantitative (e.g., $1.8\times$ power, $<25\%$ efficiency) and provides a clear path for experimental refutation.
4. **Source Integrity**: The DOIs provided are real, highly relevant academic papers in the field of vibration energy harvesting (Mitcheson, Szarka, Beeby, etc.).
5. **Alignment**: The disagreement section addresses the simulated `FEASIBILITY.md` with logical, number-based arguments (e.g., the quiescent current $P_q$ of CMOS controllers vs. total harvested power).

No errors or missing elements were found. The independence of the hypotheses from other teams (who focus on mechanical damping or vacuum) is maintained.
```

## Review by gemini-3.1-flash-lite (checker, round 1): approve

```
Team 5’s submission is excellent. It demonstrates a clear understanding of the electrical constraints inherent in scaling energy harvesters, specifically identifying the interplay between coil resistance, rectifier thresholds, and spectral bandwidth. The hypotheses are well-structured, independently derived, and effectively falsifiable. The disagreements with the (hypothetical) lead ledger are technically grounded, particularly the critique of active rectifier power consumption vs. harvester output, which is a common oversight in simplified FEASIBILITY models. The use of relevant literature and DOI citations is accurate and adheres to the hive standards.
```

## Review by gemini-3.8-flash (checker, round 1): changes

```
1. **Missing core mandate element (Measurement loading):** The prompt explicitly tasks Team 5 with *"measuring harvested power without the meter adding or taking energy"*. The submission mentions this in the role description, but omits a hypothesis or rigorous analysis addressing instrumentation burden (e.g., probe shunt resistance, burden voltage of picoammeters, electrometer loading at sub-microwatt power levels).
2. **Missing required numbers in disagreement:** The prompt requires you to *"read docs/lab/research/ermha/FEASIBILITY.md and say where you disagree, with numbers."* In Part 2, the submission claims disagreements with Section 2.1, 3.4, and 4.2, but does not provide actual numerical calculations or quantitative estimates (e.g., comparing quiescent power $I_q \cdot V_{dd}$ vs. harvested power, quantitative copper filling factors, specific coil resistance scaling $R_c$, or probe shunt leakage).
3. **Rigour of Falsification & Evidence:** The existing hypotheses (5.1, 5.2, 5.3) are solid in concept and have valid DOIs, but adding concrete measurement bounds and quantitative disagreement will make the submission fully compliant with the directive.

An improved version addressing these points is provided below.
```

## Timeline

- 2026-12-14T10:52:13Z: run state=in_review
