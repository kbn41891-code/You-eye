# QER-X Stage 2 report

12 December 2026. Directive: *find the most efficient physically realistic architecture for converting externally
supplied mechanical or magnetic excitation into usable electrical energy*, with full energy accounting, a properly
optimised baseline and independent checks. Nothing has been bought or built; nothing will be without the
creator's explicit approval.

Every number here can be rerun from the repository (`python -m lab.qerx run --budget 20`, then the extended search
in Section 12). Raw results: `results/stage2-comparison.json`, `results/stage2-extended.json`,
`results/stage2-energy-flow.json`, `results/stage2-sensitivity.json`. Reasons for every accepted or rejected
conclusion: [`decision-ledger.md`](decision-ledger.md).

**Labels:** **[published]** shown by experiment in published research · **[reproduced]** independently reproduced
computationally · **[new-sim]** newly simulated by this hive · **[theory]** theoretically supported, unverified ·
**[speculative]** · **[needs-measurement]**.

## Headline

1. **Nothing passive beats one well-designed resonator by much.** At a steady frequency the single tuned resonator
   with matched harvesting is the best possible design: it reaches a ceiling no passive design can pass
   (proved, then confirmed on every design the optimisers tried). **[theory] [new-sim]** One caveat found later
   (ledger finding 7): a *nested* layout, a mass on a spring inside a frame on a spring, has a higher ceiling,
   and beats the single resonator by 46 % if its stiff inner spring loses as little as a Q = 50 resonator at its own
   frequency; with the usual spring-material loss model it does not (0.97x). Which is true needs a measurement.
   **[new-sim] [needs-measurement]**
2. **When the frequency drifts, passive cleverness helps a little, and only at one vibration strength.** The
   standard search found +2 % (±10 % drift) to +9 % (±25 %) over the optimised single resonator. A 3x longer,
   wider search found nonlinear designs at +13 % to +19 %, but those gains belong to the exact vibration
   strength they were designed for: at half or double that strength they shrink or turn into losses. The only
   gain that held at every strength tested is +6 % (two nonlinearly coupled resonators, ±25 % drift). **[new-sim]**
3. **Most of the gain over a conventional harvester comes from the electronics**: harvesting harder than
   "matched" widens the resonance. That alone gives 1.3x the conventional design under drift. **[new-sim]**
4. **The big prize is a resonator that retunes itself**: 2.6x the best passive design found at ±10 % drift, 5.1x at ±25 %.
   It wins only if the tuning system uses less than about 120-160 microwatts on average for this 10 g device.
   Whether a real tuning mechanism can do that is the open question, and it needs a measurement.
   **[theory] [needs-measurement]**
5. **No energy is created anywhere.** Every run closes its energy books; "returned" energy (pushed back into the
   vibration source) is 10-12 % of the work the source does under wide drift and ~0 at resonance. **[new-sim]**

So the directive's success test (*a reproducible improvement over a properly optimised baseline*) is **met only
weakly for passive designs** (single-digit percent, amplitude-dependent) and **not yet tested for adaptive
designs**, whose case rests on the control power, which is unmeasured.

## 1. Independent team hypotheses

The computational division's hypotheses G-H1 to G-H5 were written into the ledger before any nonlinear run
(verdicts in the ledger; all five accepted, G-H3 with a smaller gain than allowed). The other divisions (A
mechanics, B nonlinear dynamics, C piezoelectric, D electromagnetic, E circuits, F materials, H adversarial) each
have a hive task (`qerx-div-a` ... `qerx-div-h`) that requires them to write their own hypotheses before reading
any other division's. Those have not run yet: the hive models that would do them are still in training.

## 2. Literature findings

| Claim | Source | Status | Baseline it was compared with |
|---|---|---|---|
| 2:1 internal resonance: +300 % bandwidth, +100 % power | Sensors 22, 7657 (2022), doi:10.3390/s22197657 | **[published]** | The same device away from internal resonance, not an optimised single resonator of the same mass |
| Two internal resonances (2:1:2, three oscillators) | Micromachines 16, 23 (2024), doi:10.3390/mi16010023 | **[published]** | Reports a figure of merit, not efficiency |
| Dual resonance: 1.53 mW at 50 Hz from a 0.5 Oe field | Adv. Sci. (2025), doi:10.1002/advs.202508149 | **[published]** | Shows two resonances can work side by side |
| SSHI raises power "above 900 %" | Guyomar et al. 2005, doi:10.1109/TUFFC.2005.1428041 | **[published] [reproduced]** | A plain rectifier at the same vibration amplitude |
| SECE: 4x the plain rectifier at any load | Lefeuvre et al. 2006, doi:10.1016/j.sna.2005.10.043 | **[published] [reproduced]** | Same vibration amplitude |
| SSHI/SECE gains vanish when harvesting slows the vibration | Shu & Lien 2006; Shu, Lien & Wu 2007, doi:10.1088/0964-1726/16/6/028; Tang & Yang 2011 | **[published] [reproduced]** | Optimised loads, strong coupling |
| A source gives at most F²/(8c) | Williams & Yates 1996 | **[reproduced]** | Any load, any electronics |
| Same limit for any circuit and for nonlinear oscillators | Liao & Liang 2018 (SMS 27, 075053); Halvorsen 2013 (PRE 87, 042129) | **[theory]**, confirmed here on every simulated design | - |
| Bandwidth-power trade-off of nonlinear harvesters | Haji Hosseinloo & Turitsyn 2015 (PR Applied 4, 064009) | **[theory]** | Consistent with the results below |

Key point: the published internal-resonance gains are real, but measured against a weaker baseline than this
directive requires. Twelve creator topics stay on permanent watch in the scout (Section 15).

## 3. Mathematical models

- Each resonator: m x'' + (cm + ce) x' + ∂U/∂x = m A cos ωt, where cm is mechanical loss and ce the harvesting
  transducer (an electromagnetic coil into a resistor, or any harvester acting as damping). Power = ce x'².
- One potential U for every coupling, so coupling can move energy but never make it:
  U = Σ(k x²/2 + k3 x⁴/4) + kc (x0−x1)²/2 + κ (x0−x1)⁴/4 + β x0² x1.
  β x0² x1 with the high mode tuned to twice the low one is 2:1 internal resonance; the hardening k3 that keeps
  the potential bounded is built into every such design.
- Ceiling (G-H1): P ≤ Σ (m_i A)² / (8 cm_i). With loss proportional to mass it equals one tuned resonator holding
  all the mass, M A² / (16 ζ ω0) = 198.9 µW here.
- Piezoelectric circuits (plain rectifier, parallel SSHI, SECE) at fixed amplitude and with strong coupling
  (first-harmonic balance, exact closed forms): `lab/library/harvesting.py`.

## 4. Simulation configurations (directive Section 3)

| # | Configuration | Here as | Status |
|---|---|---|---|
| 1 | Single conventional | `single_conventional`: tuned to 50 Hz, matched harvesting | Done |
| 2 | Single, optimised harvesting | `single_opt`: frequency and harvesting optimised | Done |
| 3 | Two independent | `two_independent` | Done |
| 4 | Two linearly coupled | `two_linear` | Done |
| 5, 7 | Two nonlinearly coupled; 1:1 internal resonance | `two_nonlinear` (cubic coupling; 1:1 when the optimiser tunes both together) | Done |
| 8 | 2:1 internal resonance | `ir_2to1` | Done |
| 12 | Piezoelectric + electromagnetic | Both harvest as damping here; circuits compared separately | Partly |
| 13 | Multiple resonators, independent circuits | Every two-resonator design has its own harvesting per resonator | Done |
| 20 | Adaptive | `adaptive_ideal`: free, perfect retuning (upper limit) | Ideal limit only |
| 6, 9, 10, 11, 14-19 | Many resonators, higher-order IR, magnet geometry, synchronised circuits, nonlinear + SSHI/SECE, hybrids | | Not yet |

## 5. Simulation parameters

10 g total moving mass (split as the optimiser chooses), 50 Hz design frequency, base vibration 1 m/s² (0.1 g),
mechanical damping ratio 0.01 (Q = 50), 2 mm travel limit (no design came near it: largest 0.31 mm). Two loss
rules: loss proportional to mass, or the same Q for every resonator. Scenarios: steady 50 Hz; drift over
45-55 Hz (9 frequencies); drift over 37.5-62.5 Hz (11 frequencies); score = mean harvested power over the band.
Solver: fixed-step RK4, 48 steps per cycle, 120 cycles to settle and 40 to measure, any run whose energy books miss
by more than 1e-4 rerun at 4x then 16x finer steps (and dropped if it still misses). Optimisers: differential
evolution and random search on equal budgets (1008 evaluations per study at one frequency, 672 under drift).

## 6. Frequency-response comparisons (µW, best design of each configuration) **[new-sim]**

±10 % drift, same Q for every resonator:

| Hz | conventional | single_opt | two_independent | two_linear | two_nonlinear | ir_2to1 | adaptive ideal |
|---|---|---|---|---|---|---|---|
| 45.00 | 6.9 | 26.8 | 23.7 | 27.5 | 42.5 | 64.4 | 221 |
| 46.25 | 12.3 | 45.4 | 41.4 | 43.1 | 76.6 | 103.8 | 215 |
| 47.50 | 26.2 | 81.4 | 78.2 | 69.4 | 140.9 | 120.5 | 209 |
| 48.75 | 76.4 | 130.3 | 135.0 | 104.9 | 149.3 | 97.7 | 204 |
| 50.00 | 198.9 | 128.3 | 135.3 | 121.3 | 81.0 | 77.1 | 199 |
| 51.25 | 78.8 | 81.3 | 82.6 | 97.8 | 45.3 | 45.9 | 194 |
| 52.50 | 28.6 | 47.9 | 45.9 | 65.6 | 29.5 | 29.9 | 189 |
| 53.75 | 14.1 | 30.0 | 27.7 | 43.2 | 21.4 | 21.1 | 185 |
| 55.00 | 8.4 | 20.3 | 18.3 | 29.3 | 16.7 | 15.6 | 181 |

±25 % drift, loss proportional to mass:

| Hz | conventional | single_opt | two_independent | two_linear | two_nonlinear | ir_2to1 | adaptive ideal |
|---|---|---|---|---|---|---|---|
| 37.50 | 0.9 | 7.7 | 7.3 | 8.3 | 9.8 | 6.3 | 199 |
| 40.00 | 1.6 | 13.6 | 13.0 | 14.0 | 16.4 | 9.7 | 199 |
| 42.50 | 2.9 | 26.9 | 27.1 | 25.5 | 31.3 | 16.5 | 199 |
| 45.00 | 6.9 | 59.6 | 58.2 | 49.2 | 68.2 | 32.3 | 199 |
| 47.50 | 26.2 | 101.6 | 85.3 | 83.5 | 134.8 | 74.8 | 199 |
| 50.00 | 198.9 | 70.1 | 76.2 | 82.1 | 52.9 | 115.1 | 199 |
| 52.50 | 28.6 | 35.1 | 40.8 | 51.0 | 25.8 | 70.8 | 199 |
| 55.00 | 8.4 | 19.5 | 22.2 | 29.6 | 17.2 | 32.5 | 199 |
| 57.50 | 4.0 | 12.3 | 13.6 | 17.8 | 13.6 | 16.6 | 199 |
| 60.00 | 2.3 | 8.4 | 9.2 | 10.8 | 11.7 | 9.8 | 199 |
| 62.50 | 1.6 | 6.2 | 6.6 | 6.1 | 10.6 | 6.8 | 199 |

Every design trades peak for width; the nonlinear ones bend their peak to one side. The self-tuning ideal is the
only flat line.

## 7. Energy flow (µW, band means) **[new-sim]**

Source work → (returned to the source) → net input → mechanical loss (heat) + harvested:

| Scenario | Configuration | Work done by the source | Returned to the source | Net input | Lost as heat | Harvested |
|---|---|---|---|---|---|---|
| steady 50 Hz | single_opt | 393.4 | 0.0 (0 %) | 393.4 | 194.6 | 198.8 (51 % of net) |
| steady 50 Hz | two_linear | 425.0 | 0.0 (0 %) | 425.0 | 227.7 | 197.2 (46 %) |
| steady 50 Hz | two_nonlinear | 388.5 | 0.3 (0 %) | 388.3 | 199.5 | 188.7 (49 %) |
| steady 50 Hz | ir_2to1 | 361.7 | 0.0 (0 %) | 361.7 | 182.5 | 179.2 (50 %) |
| ±25 % drift | single_opt | 43.8 | 5.2 (12 %) | 38.6 | 5.8 | 32.8 (85 %) |
| ±25 % drift | two_linear | 44.8 | 4.7 (10 %) | 40.1 | 5.8 | 34.3 (86 %) |
| ±25 % drift | two_nonlinear | 49.9 | 5.2 (11 %) | 44.6 | 9.0 | 35.7 (80 %) |
| ±25 % drift | ir_2to1 | 49.6 | 5.9 (12 %) | 43.7 | 8.2 | 35.6 (81 %) |

All 25 designs in `results/stage2-energy-flow.json`, per frequency. What it shows:
- Returned energy (the original concept's "reflected energy") is the work the device pushes back into the source
  when it moves out of phase. At resonance it is ~0; under ±25 % drift it is 10-12 % of the source's work. The
  only way found to cut it is to stay in phase, i.e. to stay tuned.
- The nonlinear designs win under drift by **drawing more energy from the source** across the band (net input
  44 vs 39 µW), not by converting it better: they lose more as heat too (8-9 vs 6 µW).

## 8. Electrical output comparisons

Piezoelectric circuits, best load, share of the source limit F²/(8c) at 50 Hz, by coupling strength k²/ζ
(full time-domain check agrees within 1 %): **[reproduced]** (published trends) and **[new-sim]** (this table)

| k²/ζ | plain rectifier | parallel SSHI (γ = 0.8) | SECE |
|---|---|---|---|
| 0.05 | 3 % | 24 % | 12 % |
| 0.2 | 12 % | 57 % | 40 % |
| 0.5 | 27 % | 77 % | 71 % |
| 1 | 46 % | 87 % | 87 % |
| 2 | 66 % | 93 % | 83 % |
| 5 | 86 % | 97 % | 54 % |
| 20 | 96 % | 99 % | 18 % |

Switching electronics pay off for weakly coupled harvesters and stop mattering for strongly coupled ones. In the
resonator comparison every transducer is ideal damping with its value optimised, which is what an ideal circuit
achieves; circuit losses (diode drops, switching) are not yet included, so every absolute number above is an
upper bound for a real device.

## 9. Net efficiency

Harvested ÷ net mechanical input, best designs: 46-54 % at a steady frequency (matched damping), 74-86 % under
drift (harder harvesting). In every design this share lies between the resonators' own damping ratios
ce/(ce+cm), so no configuration converts better than its damping allows. Harvested ÷ the most a 10 g device can
draw from this vibration (the ceiling): 100 % for the tuned single at a steady frequency, 16-18 % for the best
passive designs at ±25 % drift, 100 % for the ideal self-tuner. Real net efficiency also needs the circuit and
control losses, which are not modelled yet. **[new-sim]**

## 10. Uncertainty and sensitivity **[new-sim]**

Best designs held fixed while the world changes (`results/stage2-sensitivity.json`, extended search:
`results/stage2-extended-sensitivity.json`; power per unit vibration
squared, nominal = 1.00):

| Scenario | Configuration | Vibration x0.5 | Vibration x2 | Mechanical loss x0.8 | Loss x1.25 | 1 % spring error, worst of 16 builds |
|---|---|---|---|---|---|---|
| ±10 % drift, same Q | conventional | 1.00 | 1.00 | 1.14 | 0.87 | 0.98 |
| | single_opt | 1.00 | 1.00 | 1.06 | 0.93 | 1.00 |
| | two_nonlinear | 1.02 | 0.97 | 1.07 | 0.92 | 0.99 |
| | ir_2to1 | 0.91 | 0.94 | 1.06 | 0.91 | 0.98 |
| ±25 % drift | conventional | 1.00 | 1.00 | 1.17 | 0.85 | 0.90 |
| | single_opt | 1.00 | 1.00 | 1.04 | 0.96 | 1.00 |
| | two_nonlinear | 1.07 | 0.95 | 1.05 | 0.95 | 1.00 |
| | ir_2to1 | 0.79 | 0.91 | 1.02 | 0.95 | 0.98 |
| Extended search, ±10 % | two_nonlinear | 0.58 | 0.90 | 1.08 | 0.91 | 0.95 |
| | ir_2to1 | 0.84 | 0.71 | 0.97 | 0.93 | 0.92 |
| Extended search, ±25 % | two_nonlinear | 1.02 | 0.98 | 1.03 | 0.96 | 1.00 |
| | ir_2to1 | 0.76 | 0.85 | 1.02 | 0.97 | 0.95 |

Linear designs scale exactly with vibration squared. The nonlinear designs are tuned to one vibration level:
at half the design level the 2:1 internal-resonance design would harvest less than the optimised single
resonator. The optimised (harder-harvesting) designs are also the least sensitive to loss and build errors.

## 11. Adversarial verification

| Check | Result |
|---|---|
| Ceiling (no design above it) | 0 violations across every design both optimisers evaluated |
| Energy books (input = loss + harvested + stored change) | Every counted run < 1e-4; best designs ≤ 5.8e-5 |
| Halved step + longer run | ≤ 0.06 % change |
| Independent solver (Dormand-Prince 5(4), separately written potential, numerical forces) | ≤ 0.42 % (standard search); extended search ≤ 0.01 % except the 2:1 design at ±25 % drift: 2.8 % (main solver lower) |
| Slow sweep up vs down (hysteresis of nonlinear branches) | Agree except 2:1 IR: 35.6 vs 34.4 µW (standard, ±25 %); extended design at ±10 % drift: 76.8 µW from rest, 67.7 / 70.6 µW on slow sweeps |
| Two optimisers, equal budget | Differential evolution won 21 of 25 and tied 1; random search beat it in the 3 drift studies of nonlinear coupling (by up to 5 %), a sign those searches had not converged |
| Findings that changed the code | 1: peak travel sampled at a fixed phase (fixed). 2: ledger did not close for stiff 2:1 designs at 48 steps (automatic step refinement added). 3: search budget and box too small for nonlinear designs (extended search, Section 12). 4: nonlinear gains depend on vibration level (Section 10). 5: stiff designs rejected rather than refined (see Section 13) |

## 12. Ranked configurations

Standard search (budget 20), mean harvested µW, multiple of the conventional single:

| Configuration | steady (mass loss) | steady (same Q) | ±10 % (mass) | ±10 % (same Q) | ±25 % (mass) |
|---|---|---|---|---|---|
| Adaptive ideal (upper limit, zero control power) | 198.9 | 198.9 | 198.9 (3.97x) | 199.8 (3.99x) | 198.9 (7.75x) |
| two_nonlinear | 188.7 (0.95) | 198.1 (1.00) | 66.7 (1.33) | 67.0 (1.34) | 35.7 (1.39) |
| two_linear | 197.2 (0.99) | 194.6 (0.98) | 66.2 (1.32) | 66.9 (1.34) | 34.3 (1.34) |
| single_opt | 198.8 (1.00) | 198.7 (1.00) | 65.5 (1.31) | 65.7 (1.31) | 32.8 (1.28) |
| ir_2to1 | 179.2 (0.90) | 178.3 (0.90) | 59.8 (1.20) | 64.0 (1.28) | 35.6 (1.39) |
| two_independent | 177.9 (0.89) | 174.7 (0.88) | 65.3 (1.30) | 65.3 (1.31) | 32.7 (1.27) |
| single, conventional | 198.9 | 198.9 | 50.1 | 50.1 | 25.7 |

Extended search (`results/stage2-extended.json`): 3x the budget (60 generations), every search range widened,
for the three configurations that were still improving. Mean harvested µW, gain over the optimised single
resonator, and the checks that decide whether the gain is usable:

| Configuration | ±10 % drift (same Q) | slow sweep up / down | at half / double vibration (per A²) | ±25 % drift (mass) | slow sweep up / down | at half / double vibration |
|---|---|---|---|---|---|---|
| ir_2to1 | 76.8 (+17 %) | 67.7 / 70.6 | 0.84 / 0.71 | 38.9 (+19 %) | 38.0 / 37.9 | 0.76 / 0.85 |
| two_nonlinear | 74.1 (+13 %) | 74.1 / 74.1 | 0.58 / 0.90 | 34.9 (+6 %) | 34.9 / 34.9 | 1.02 / 0.98 |
| single_opt | 65.7 | 65.7 / 65.7 | 1.00 / 1.00 | 32.8 | 32.8 / 32.8 | 1.00 / 1.00 |

What it shows **[new-sim]**:

- The standard search was a lower bound (finding 3 confirmed): the longer, wider search raised the best
  nonlinear designs by 10-20 %. The optimised single resonator did not move (it was already at its optimum).
- **The bigger gains are narrower.** The 2:1 internal-resonance design at ±10 % drift reaches 76.8 µW only when
  it starts on its high branch; a slow sweep of the frequency lands it on 67.7-70.6 µW (+3 % to +7 %). At half
  the design vibration it harvests 64 µW and at double 55 µW per unit amplitude squared, both *below* the
  simple design. The nonlinear coupling design at ±10 % drift loses 42 % at half vibration.
- **The one robust gain:** two nonlinearly coupled resonators at ±25 % drift, +6 %, unchanged by sweep direction,
  vibration strength (x0.5, x2), loss (±25 %) and 1 % spring errors.
- Some best designs again sit on the edge of the (wider) search box: in both 2:1 designs the internal-resonance
  partner shrank to the smallest mass allowed (2 %), and one coupling design put its lower resonator at the
  lowest frequency allowed. Higher peaks may exist further out, with the same narrowness expected.
- Less certain than the rest: the 2:1 design at ±25 % drift disagrees with the independent solver by 2.8 % at
  50 Hz (the main solver reads lower) and one of its frequency points did not settle to a steady state.

## 13. Physical limitations identified

- **The ceiling.** A sinusoidal vibration can give a device of mass M with mechanical loss c at most (M A)²/(8c);
  coupling, nonlinearity and electronics redistribute energy, they cannot raise this. **[theory] [new-sim]** For a
  nested layout (a mass moving inside another), the loss of the inner motion adds a second term,
  (m_inner A)²/(8 c_inner): a higher ceiling, reachable only if the inner stage is low-loss (finding 7,
  `results/nested-check.json`). **[theory] [new-sim]**
- **Bandwidth costs peak.** Every passive design that widens its response lowers its peak. **[new-sim]**
- **Returned energy** is unavoidable off resonance (10-12 % of the source's work at ±25 % drift). **[new-sim]**
- **Nonlinear gains are tied to one vibration level** and to the branch the device is on (hysteresis seen
  for 2:1 IR). **[new-sim]**
- **Modelling limits (honest list):** transducers are ideal damping (no diode drops, switching or coil
  resistance losses); magnetic forces only as polynomial approximations; no material hysteresis or temperature;
  the fixed-step solver rejects (rather than refines) runs that blow up, which slightly disfavours very stiff
  nonlinear designs (4 of 96 random internal-resonance designs; all 4 valid at finer steps, best 20.7 µW, so no
  hidden winner in that sample); only sinusoidal vibration (real vibration is often random, where results differ);
  configurations 6, 9-11, 14-19 not built yet.

## 14. Best-performing architecture

- **Steady, known frequency:** one resonator tuned to it, harvesting damping matched to the mechanical loss. It
  reaches the physical ceiling; nothing beats it. **[theory] [new-sim]**
- **Drifting frequency, passive:** one resonator with harder-than-matched harvesting (simplest). Nonlinear
  designs beat it by 13-19 % at the exact vibration strength they were designed for (extended search), but lose
  that gain, or fall below it, at half or double that strength. The only gain robust to vibration strength, sweep
  direction, loss and build errors is +6 % (two nonlinearly coupled resonators, ±25 % drift), at the cost of a
  more complex device. **[new-sim]**
- **Drifting frequency, best possible:** a single resonator that retunes itself, *if* its tuning costs less than
  the break-even control power: 123 µW (±10 % drift) or 160 µW (±25 %) for this 10 g, 0.1 g, Q = 50 device
  (against the best passive designs of the extended search; 132 and 163 µW against the standard search). It
  scales with the device: break-even ≈ (1 − best passive share) × M A² / (16 ζ ω0). **[theory] [needs-measurement]**

Recommendation for the hive: stop spending effort on passive multi-resonator and internal-resonance designs for
power, and put it on the adaptive question: how little power can a real tuning mechanism use?

## 15. Recommended prototype

Not recommended yet. The directive asks for a prototype of a configuration that beats the optimised baseline.
Passive designs beat it by too little to be worth building; the adaptive design's case depends on a number nobody
has measured for this kind of device. The next step is therefore computational: a model of real tuning
mechanisms (task `qerx-control-power`: a magnet moved by a small motor, a piezoelectric stiffness tuner, a
switched capacitor bank) with their own power draw, to see which come in under break-even. If one does, the
prototype would be a single tunable resonator on a shaker table, measured against the same resonator untuned.
**Construction needs the creator's explicit approval.** **[speculative]** until the control-power model runs.

## 16. Estimated construction cost

Not estimated: no prototype is recommended yet, and prices have not been checked. When one is, the hive will
list parts with current prices from free sources for the creator to approve; nothing is bought by the hive.

## 17. Remaining unanswered questions

1. How much power does a real frequency-tuning mechanism use, and how fast must it track? (decides whether
   adaptive wins)
2. Do the results hold under random (broadband) vibration instead of a single drifting tone?
3. Directive Section 4 questions C-F and I: phase-optimal energy transfer, magnetic nonlinearities, combined
   mechanical and electrical nonlinearity (nonlinear coupling with SSHI or SECE), networks of internal resonances.
4. Configurations 6, 9-11, 14-19 (many resonators, higher-order IR, magnet geometry, synchronised and hybrid
   circuits).
5. Material choices including quartz (hive task `qerx-materials`).
6. Bayesian, particle-swarm and gradient optimisers, and an uncertainty study for every nonlinear result.
7. The other divisions' independent hypotheses (hive tasks `qerx-div-a` ... `qerx-div-h`).

## Appendix A. Materials: mercury, ferrofluid, liquid metals, nitinol and mixtures (creator's question)

Asked on 12 December: would mercury, ferrofluid, a mix of both, other more "reactive" materials, or nitinol
nanoparticles in a fluid change the results? Hypotheses G-H6 to G-H9 were written into the ledger and committed
(`95b3c40`) before any materials run. Code: `lab/qerx/materials.py`; rerun: `python -m lab.qerx materials`;
raw results: `results/materials.json`.

**What a material can change, and nothing else** (from the ceiling in Section 13): (1) how much mass fits in the
same space, (2) how much motion is lost as heat, (3) how the energy is collected (a magnetic or conductive liquid
can itself be the transducer), (4) how cheaply the device can be retuned (the adaptive route).

### A.1 Properties (handbook values, rounded)

| Material | Density (g/cm³) | Magnetic | Conducts electricity | Hazard | What it could do here |
|---|---|---|---|---|---|
| Steel (reference) | 7.85 | yes | yes | none | the 10 g reference mass |
| Tungsten | 19.3 | no | yes | dust | densest common safe metal: more mass in the same space |
| Mercury | 13.5 | no | yes (1.0 MS/m) | **high**: toxic vapour, restricted by the Minamata Convention | dense liquid; can slosh; conductive, so it can harvest moving through a magnet |
| Galinstan (gallium-indium-tin) | 6.4 | no | yes (3.5 MS/m) | low (corrodes aluminium) | the safe liquid-metal substitute for mercury |
| Ferrofluid (iron-oxide nanoparticles in oil) | ~1.2 | yes (superparamagnetic) | no | low | light; magnetic, so sloshing changes a coil's flux; also a low-friction magnetic bearing |
| Water | 1.0 | no | no | none | control case |
| Nitinol (nickel-titanium) | 6.45 | no (paramagnetic) | yes | nickel allergy | a spring whose stiffness changes about 2x between cold and warm phases: a tuning element |

### A.2 Published evidence (each source checked 12 December 2026)

| Finding | Source | Status |
|---|---|---|
| Ferrofluid as a lubricant in an electromagnetic harvester: +4.4 % power (493 µW), and power fell 1 % instead of 60 % after 93,600 cycles | Chae et al., Micromachines 8, 288 (2017), doi:10.3390/mi8100288 | **[published]** |
| Ferrofluid lubricant: +8 % voltage (71 µW) | Chae, J. Phys. Conf. Ser. 476, 012013 (2013), doi:10.1088/1742-6596/476/1/012013 | **[published]** |
| Ferrofluid sloshing harvester: power rises with the fluid's magnetisation, but a stronger field lowers it (the fluid thickens) | Rajňák et al., Sci. Rep. (2025), doi:10.1038/s41598-025-12490-w | **[published]** |
| Ferrofluid sloshing harvester at 1 m/s² | Anand & Gould, Fluids 6, 295 (2021), doi:10.3390/fluids6080295 | **[theory]** (numerical) |
| Sloshing liquid-metal mass: 6.5x wider band for a 9.6 % drop in peak power | Jackson & Stam, Sens. Actuators A (2018), doi:10.1016/j.sna.2018.10.010 | **[published]** |
| Ferrofluid-embedded mass | Jackson, Microsyst. Technol. (2020), doi:10.1007/s00542-020-04756-2 | **[published]** |
| Liquid-metal tunable vibration absorber | Guo & Zheng, MSSP (2023), doi:10.1016/j.ymssp.2023.110137 | **[published]** |
| Reverse electrowetting with liquid-metal droplets: up to 10³ W/m² | Krupenkin & Taylor, Nat. Commun. 2, 448 (2011), doi:10.1038/ncomms1454 | **[published]** |
| Magnetic mercury (iron particles in mercury) was made decades ago | OSTI report (1986); J. Electrochem. Soc. (1961), doi:10.1149/1.2427972 | **[published]** |
| Gallium-based magnetic fluid with iron or nickel particles | Int. J. Mod. Phys. B (2005), doi:10.1142/s0217979205030402; J. Korean Phys. Soc. (2015), doi:10.3938/jkps.66.282 | **[published]** |
| Gallium alloys: low toxicity, near-zero vapour pressure | Annu. Rev. Mater. Res. (2021), doi:10.1146/annurev-matsci-080819-125403 | **[published]** |
| Nitinol's shape-memory transformation weakens and shifts in grains of about 50-150 nm | Smart Mater. Struct. 24, 072001 (2015), doi:10.1088/0964-1726/24/7/072001; EPL (2005), doi:10.1209/epl/i2005-10061-y | **[published]** |
| Nitinol tunes a resonance by about 21 % | Discover Mech. Eng. (2026), doi:10.1007/s44245-026-00369-7 | **[published]** |
| Ni-Mn-Ga (magnetic shape-memory) foams: ~10 % strain driven by a magnetic field | Nature Materials 8, 863 (2009), doi:10.1038/nmat2527 | **[published]** |
| Magnetic shape-memory alloy harvesting | J. Phys. D (2019), doi:10.1088/1361-6463/aafe99 | **[published]** |
| Magnetorheological elastomer tunes a harvester's frequency with a magnet | (2014), doi:10.1155/2014/147421 | **[published]** |
| Review of magnetostrictive harvesting | Smart Mater. Struct. (2017), doi:10.1088/1361-665x/aa8347 | **[published]** |

MATERIALS_RESULTS_PLACEHOLDER
