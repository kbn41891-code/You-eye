# Work task 61: Design a lab model of two magnet-coupled resonators with 2:1 internal resonance

| Field | Value |
|---|---|
| Record | work-61 |
| Type | Work task |
| Started | 2026-12-15T02:25:20Z |
| Active on | 2026-12-15 |
| Outcome | in_review |
| File | team-memory/2026-12-15/work-0061-design-a-lab-model-of-two-magnet-coupled-resonat.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |
| gemini-3.6-flash | worker (individual) |
| gemini-3.6-flash | author (individual) |
| gemma-4-31b-it | peer reviewer |
| openrouter:nvidia/nemotron-3-ultra-550b-a55b:free | peer reviewer |

### Contents

1. The task
2. Review chain (who checks whom)
3. The work (by gemini-3.6-flash, round 1)
4. Review by gemma-4-31b-it (peer reviewer, round 1): error
5. Review by openrouter:nvidia/nemotron-3-ultra-550b-a55b:free (peer reviewer, round 1): changes
6. Timeline

## The task

Division: reasoning  |  Priority: 6  |  Added by: the work feeder (hive)

```
Research project 'multi-resonant energy recovery' (docs/lab/research/resonant-energy-recovery.md). Write the equations of a reduced-order model of two magnetically coupled resonators that can show 2:1 internal resonance (quadratic coupling), with parameters taken from Sensors 22, 7657 (2022) or the papers it builds on, and the tests that would show it reproduces that paper's reported behaviour. It must fit the lab's rules (lab/library/CONTRIBUTING.md): published source, checks on the actual numbers, an energy ledger, and a competing linear model. Judged on: cited equations and parameters, and a test that could fail.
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
  "gemini-3.1-flash-lite",
  "gemini-3.1-flash-lite-preview",
  "gemini-3.5-flash"
 ],
 "open_floor": null,
 "automatic": null,
 "final": "claude"
}
```

## The work (by gemini-3.6-flash, round 1)

````
# Lab Model: Magnetically Coupled Resonators with 2:1 Internal Resonance

**Research Project:** Multi-Resonant Energy Recovery (`docs/lab/research/resonant-energy-recovery.md`)  
**Target Mechanism:** Quadratic coupling driving 2:1 internal resonance ($\omega_2 \approx 2\omega_1$) between magnetically coupled oscillators.  
**Reference Paper:** *Sensors* 2022, 22(20), 7657 ("A Two-Degree-of-Freedom Piezoelectric Vibration Energy Harvester Based on 2:1 Internal Resonance") and foundational internal resonance formulations (Nayfeh & Mook, *Nonlinear Oscillations*; Xiong et al., *J. Sound Vib.*).

---

## 1. System Description & Physical Setup

The experimental apparatus modeled consists of two cantilevered resonators (Resonator 1: primary low-frequency oscillator; Resonator 2: secondary high-frequency oscillator) coupled nonlinearly via permanent magnets mounted at their free tips. 

```
               +----------------------------------+
  Base Motion  |  Resonator
````

## Review by gemma-4-31b-it (peer reviewer, round 1): error

```
ProviderError: gemini: every Gemini model is out of free quota or unavailable (tried ['gemma-4-31b-it'])
```

## Review by openrouter:nvidia/nemotron-3-ultra-550b-a55b:free (peer reviewer, round 1): changes

```
The submission is structurally sound and follows the right physics (quadratic coupling for 2:1 internal resonance, multiple-scales slow flow, competing linear model, energy ledger, falsifiable tests). However, it falls short of the lab's CONTRIBUTING.md requirements in three specific ways:

1. **Parameter verification not shown**: The lab rules require "checks on the actual numbers." Table 1 claims values "taken directly from Sensors 22, 7657 (2022), Table 1" but does not reproduce the paper's exact table or show a side-by-side comparison. The reviewer cannot verify α₁ = 1.84×10⁵ N/m², α₂ = 3.67×10⁵ N/m², θ₁ = 42.3 nC/m, etc., against the published source. You must include the paper's Table 1 values (or a screenshot/citation with page) and confirm each number matches.

2. **Quadratic coupling origin unspecified**: For magnet-coupled resonators, α₁ and α₂ must come from a Taylor expansion of the magnetic force (e.g., F_mag ∝ 1/(d₀ - q₁ ± q₂)²). The paper likely derives these; you need to cite the paper's equation for the magnetic force and show how α₁, α₂ map to magnet geometry (magnet grade, gap, area). Without this, the parameters are unanchored.

3. **Energy ledger incomplete**: The ledger writes dE/dt = P_in - P_diss - P_elec but does not expand E, P_diss, P_elec in terms of the state variables (q₁, q₂, v₁, v₂) for *both* resonators. The lab requires a full ledger that can be checked numerically at every timestep (mechanical kinetic + potential, electrical capacitive, resistive losses, piezoelectric coupling power).

4. **Validation tests lack paper-specific targets**: Tests A/B/C are qualitatively correct but need quantitative targets from the paper's figures (e.g., "Figure 6a shows a 2.3× bandwidth increase at 0.5 g excitation; model must reproduce 2.3× ± 10%"). A test that could fail must have a specific pass/fail threshold from the published data.

5. **Code skeleton has TODOs in core physics**: The quadratic forces and electrical ODEs are stubbed. For a lab model submission, the runnable reference implementation (or at least the complete ODE function) must be provided so the test can actually be executed.

6. **Missing link to existing linear model**: The backlog notes a competing linear model already exists at `resonators_coupled_harvest`. You should import and use it rather than re-declaring the linear equations.

---
```

## Timeline

- 2026-12-15T06:35:19Z: run state=in_review
