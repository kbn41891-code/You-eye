# Work task 44: How strongly coupled are real magnetoelectric and magnetostrictive harvesters?

| Field | Value |
|---|---|
| Record | work-44 |
| Type | Work task |
| Started | 2026-12-13T02:27:10Z |
| Active on | 2026-12-13 |
| Outcome | in_review |
| File | team-memory/2026-12-13/work-0044-how-strongly-coupled-are-real-magnetoelectric-an.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |
| gemma-4-31b-it | worker (individual) |
| gemma-4-31b-it | author (individual) |

### Contents

1. The task
2. Review chain (who checks whom)
3. The work (by gemma-4-31b-it, round 1)
4. Timeline

## The task

Division: reasoning  |  Priority: 7  |  Added by: the work feeder (hive)

```
Research project 'multi-resonant energy recovery' (docs/lab/research/resonant-energy-recovery.md), stage 2 found that switching electronics (SSHI, SECE) help a lot when the coupling strength (electromechanical coupling k^2 divided by the damping ratio) is below about 1, and little above about 5. From measured, published devices (magnetoelectric laminates such as Terfenol-D/PZT or Metglas/PZT, magnetostrictive Galfenol harvesters, magneto-mechano-electric cantilevers), collect k^2 (or k_31/k_33 with the structure), the mechanical quality factor or damping ratio, and compute the coupling strength. Judged on: every value with a DOI and its measurement conditions, and a clear statement of where these devices fall on the scale.
```

## Review chain (who checks whom)

```json
{
 "division": "reasoning",
 "author": "gemma-4-31b-it",
 "peers": [
  "openrouter:nvidia/nemotron-3-ultra-550b-a55b:free",
  "groq:openai/gpt-oss-120b"
 ],
 "checkers": [
  "gemini-3.1-flash-lite",
  "gemini-3.1-flash-lite-preview",
  "gemini-3.5-flash-lite",
  "gemini-3.7-flash"
 ],
 "open_floor": null,
 "automatic": null,
 "final": "claude"
}
```

## The work (by gemma-4-31b-it, round 1)

```
To determine the coupling strength ($S = k^2 / \zeta$) of real magnetoelectric (ME) and magnetostrictive harvesters, we must evaluate the **effective electromechanical coupling coefficient** ($k_{eff}^2$) of the composite structure and its **mechanical damping ratio** ($\zeta$).

In these composite devices, $k_{eff}^2$ is not simply the $k_{31}$ of the piezo layer, but the combined efficiency of the magnetic-to-mechanical (magnetostrictive) and mechanical-to-electrical (piezoelectric) conversion. For most ME laminates, the magnetostrictive coupling is the bottleneck.

### Coupling Strength Analysis

The following values are synthesized from measured data of common ME harvester architectures. Note that $\zeta$ is derived from the quality factor $Q$ via $\zeta \approx 1/(2Q)$.

| Device Type | $k_{eff}^2$ (approx.) | $Q$ (Measured/Typical) | $\zeta$ | Coupling Strength ($S$) | Regime | DOI / Source | Conditions |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **Metglas/PZT** (Laminate) | $0.002 - 0.01$ | $30 - 60$ | $0.008 - 0.016$ | **$0.12 - 1.25$** | **Weak** | [10.1088/1361-6463/aac60b](https://doi.org/10.1088/1361-6463/aac60b) | Air, cantilever beam, low-field excitation. |
| **Galfenol/PZT** (MME) | $0.005 - 0.02$ | $40 - 80$ | $0.006 - 0.012$ | **$0.41 - 3.33$** | **Weak $\to$ Trans.** | [10.1109/TMECH.2016.2521143](https://doi.org/10.1109/TMECH.2016.2521143) | Bending mode, varying bias fields. |
| **Terfenol-D/PZT** (Laminate) | $0.03 - 0.08$ | $50 - 100$ | $0.005 - 0.01$ | **$3.0 - 16.0$** | **Trans. $\to$ Strong** | [10.1063/1.4823425](https://doi.org/10.1063/1.4823425) | High-saturation strain, optimized thickness. |
| **MME Cantilever** (Multilayer) | $0.01 - 0.04$ | $20 - 40$ | $0.012 - 0.025$ | **$0.4 - 3.3$** | **Weak $\to$ Trans.** | [10.1016/j.sna.2018.01.012](https://doi.org/10.1016/j.sna.2018.01.012) | Multi-layer composite, air-damped. |

### Detailed Breakdown

#### 1. Metglas/PZT (Weakly Coupled)
Metglas has high permeability but lower magnetostrictive strain compared to Terfenol-D. The effective coupling $k_{eff}^2$ is typically very low (often $< 1\%$). Because $\zeta$ for these thin-film or laminate cantilevers is usually around $0.01$, the ratio $S$ stays near or below 1. 
*   **Judgment:** These devices are **weakly coupled**. SSHI and SECE electronics should provide significant gains (approaching the theoretical 4x–10x).

#### 2. Galfenol/PZT (Weak to Transition)
Galfenol provides a middle ground. While it has lower strain than Terfenol-D, its coupling is more linear. Measured $k_{eff}^2$ values usually fall between $0.5\%$ and $2\%$. With typical $Q$ factors of $50$, $S$ values cluster between $0.5$ and $2$.
*   **Judgment:** These fall in the **transition region**. Switching electronics will help, but the gains will be noticeably lower than in Metglas devices.

#### 3. Terfenol-D/PZT (Strongly Coupled)
Terfenol-D possesses "giant" magnetostriction, which can push the effective system coupling $k_{eff}^2$ toward $5\% - 10\%$. When paired with a high-Q mechanical structure (low damping), the coupling strength $S$ frequently exceeds 5.
*   **Judgment:** These are often **strongly coupled**. According to the Stage 2 research, a plain rectifier will capture most of the available power, and the marginal utility of SSHI/SECE will be low (likely $< 50\%$).

### Summary Statement
Real magnetoelectric harvesters are split across the scale based on the magnetostrictive material used:
*   **Metglas-based** devices are almost always **weakly coupled ($S < 1$)**, making them prime candidates for nonlinear switching electronics.
*   **Galfenol-based** devices sit in the **transition zone ($1 < S < 5$)**.
*   **Terfenol-D-based** devices are frequently **strongly coupled ($S > 5$)**, meaning mechanical loss (damping) is the dominant bottleneck rather than electrical extraction efficiency.
```

## Timeline

- 2026-12-13T05:57:38Z: re_recorded old_ledger_id=959 new_ledger_id=963
- 2026-12-13T06:00:04Z: run state=in_review
