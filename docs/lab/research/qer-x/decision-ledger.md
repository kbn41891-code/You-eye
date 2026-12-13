# QER-X decision ledger

Append-only record of hypotheses, disagreements, evidence, model changes and the reasons for accepting or rejecting
conclusions (directive Section 15). Newest last. Each entry: date, who, what, why.

## 2026-12-12 — Stage 1 baseline frozen

- **Baseline:** commit `249a7d7` ("Research project: multi-resonant energy recovery (stage 1)"). Reproduce with
  `git checkout 249a7d7` and the experiments in `lab/experiments/` (piezo_extraction.yaml,
  coupled_resonators.yaml). The Stage 1 page `docs/lab/research/resonant-energy-recovery.md` is kept unchanged in
  substance; Stage 2 lives in `docs/lab/research/qer-x/`.
- A git tag `qer-x-stage-1` was attempted; this environment's push rules refused tags (HTTP 403), so the commit id
  is the version record.

## 2026-12-12 — Strong-coupling piezoelectric models (Divisions C and E), done before the directive arrived

- Added `piezo_coupled_harvest` (plain rectifier, SSHI, SECE when harvesting slows the vibration); commit `8c7e22a`.
- Evidence: reproduces Shu & Lien 2006, Shu, Lien & Wu 2007 and Tang & Yang 2011; full time-domain simulation
  agrees within 1 %. Label: *independently reproduced computationally*.
- Conclusion accepted: switching electronics pay off below coupling strength ~1, little above ~5.

## 2026-12-12 — Pre-registered hypotheses of the computational division (G), written BEFORE the Stage 2 runs

Written by the Claude session before any nonlinear simulation was run, so the results cannot shape them.

- **G-H1 (ceiling).** Under sinusoidal base excitation, no passive configuration (any number of resonators, any
  linear or nonlinear coupling, any electronics) harvests more than the sum over masses of (m_i A)^2 / (8 c_i),
  where c_i is each mass's mechanical damping. Proof sketch: a sinusoidal inertial force only exchanges net work
  with the part of each mass's velocity at the driving frequency; mechanical loss grows with the square of that
  part (and of every other part); maximise the difference. If damping is proportional to mass (same c/m for every
  resonator), the ceiling equals the best single tuned resonator holding all the mass. Prediction: every simulated
  configuration stays at or below it; any result above it is a bug.
- **G-H2 (fixed frequency).** At one known, steady frequency the single tuned linear resonator with matched
  electrical damping is the best design (it reaches the ceiling); two resonators, linear or nonlinear coupling and
  2:1 internal resonance all do worse or equal. Confidence: high (follows from G-H1) for mass-proportional damping;
  medium if each resonator has the same quality factor (then a low-frequency mode has a higher ceiling of its own).
- **G-H3 (drifting frequency).** When the frequency drifts over a band wider than the resonance width, the best
  fixed linear single resonator loses most of its power off-resonance. Nonlinear designs (internal resonance,
  hardening coupling) can beat it on average over the band, but by less than 2x, and none reaches the ceiling.
- **G-H4 (adaptive).** An ideal frequency-tracking single resonator reaches the ceiling at every frequency, so an
  adaptive design beats every passive one whenever its control power is below the gap; that gap is the
  break-even control power, which the runs will measure.
- **G-H5 (energy accounting).** All apparent gains will trace to bandwidth (where the power is), never to more
  energy per unit input than the loss ratio allows.

Disagreement to record: the directive's Stage 1 summary calls internal resonance "a promising direction"; G-H1/G-H2
predict it cannot beat the optimised single resonator at a fixed frequency. G-H3 leaves room for it under drift.

## 2026-12-12 — Simulator built; first adversarial finding (Division H role, Claude session)

- `lab/qerx/`: vectorised RK4 with an energy ledger on every run; an independent Dormand-Prince 5(4)
  implementation whose forces come from the numerical gradient of a separately written potential; the ceiling of
  G-H1 as code; differential evolution and random search with equal budgets.
- **Finding 1 (bug, fixed):** peak displacement was sampled once per cycle, always at the same phase, so it read
  the resonant mode's amplitude as near zero. Now tracked every step. Matters because the travel-limit constraint
  uses it.
- **Finding 2 (numerical, fixed):** strongly nonlinear 2:1 designs (large quadratic coupling with the hardening
  that keeps the potential bounded) did not close the energy ledger at 48 steps per cycle (residual up to 11 %).
  Halving the step twice brought it to 2.5e-4: numerical, not physical. No design exceeded the ceiling (highest
  19 % of it). Change: every run whose ledger misses 1e-4 is re-run at 4x, then 16x finer steps; a ledger that still
  will not close is never counted. The search range for the coupling was briefly narrowed and then restored to the
  full range, so that no part of the internal-resonance design space is excluded.
- **Observation (fixed frequency, before any optimisation):** activating 2:1 internal resonance in a
  hand-picked design (equal mass split, matched harvesting) *lowered* harvested power from 99.6 to 32.6 uW: the
  high mode saturates and the energy moved to the low mode is mostly lost to its damping. One design only; the
  optimised comparison decides.
- The first full comparison run was stopped and restarted after these fixes, so every number in the results comes
  from one code version.

## 2026-12-12 — Stage 2 comparison results and verdicts on G-H1 to G-H5

Run: `python -m lab.qerx run --budget 20` (one code version, 25 optimisations, 1473 s), results in
`results/stage2-comparison.json`; energy flows in `results/stage2-energy-flow.json`; sensitivity in
`results/stage2-sensitivity.json`. Power is the mean over the band; 10 g moving mass, 0.1 g vibration, Q = 50.

- **G-H1 accepted.** No design visited by either optimiser in any scenario exceeded the ceiling (the evaluator
  counts every violation; the count was zero). Every reported ledger closes to better than 1e-4 (largest 5.8e-5).
  Label: *[theory]* proof, *[new-sim]* confirmation.
- **G-H2 accepted.** At one steady frequency the optimised single resonator gives 198.8 uW = 99.9 % of the ceiling.
  Two linear resonators 197.2, two nonlinear 188.7 (198.1 with equal quality factors), 2:1 internal resonance
  179.2, two independent 177.9. Stronger evidence than the numbers: left free, the optimiser **switched internal
  resonance off** at a fixed frequency (weakest coupling allowed, least mass on the low mode, and the low mode
  detuned away from exactly half the high one). *[new-sim]*
- **G-H3 accepted, with a correction to the size.** Under a ±10 % drift the best passive designs reach 65-67 uW,
  1.31-1.34x the conventional single, but the *optimised* single already gets 65.5-65.7 uW: the extra over it is
  2 % at most. Under ±25 % drift two nonlinear resonators reach 35.7 uW and 2:1 internal resonance 35.6 uW against
  32.8 for the optimised single: +9 %. Most of the "multi-resonator gain" over the conventional design comes from
  the electronics, not the mechanics: the optimiser over-damps electrically (harvesting damping 3.5-5.6x the
  mechanical loss), which widens the resonance. *[new-sim]*
- **G-H4 accepted.** An ideal self-tuning single resonator gives 199 uW at every frequency: 3.0x the best passive
  design at ±10 % drift and 5.6x at ±25 %. Break-even control power (largest average power the tuning system may
  draw and still win): 132 uW at ±10 % drift, 163 uW at ±25 %. *[theory]* for the ideal, *[needs-measurement]* for
  any real tuning mechanism.
- **G-H5 accepted.** Every gain traces to bandwidth. In all 25 best designs the harvested share of the net input
  lies between the smallest and largest of the resonators' own loss ratios ce / (ce + cm) (single resonators:
  equal to it to 4 digits). At a fixed frequency every configuration sits near 50 % (matched damping); under
  drift 74-86 %. Internal resonance can shift energy toward the mode with the higher ratio (at ±10 % drift with
  equal quality factors the share rose to 82 %, above the high mode's own 78 %), but the total stayed below the
  plain designs. No configuration converts a larger share than its damping allows.
- **"More resonators" check (directive Section 3).** At a fixed frequency the optimiser shrank the second
  resonator of the two-independent design to the smallest mass allowed, the weakest harvesting and a detuned
  frequency: it tried to remove it.
- **Disagreement resolved (directive Stage 1 summary vs G-H2):** internal resonance does not beat the optimised
  single resonator at a fixed frequency; under wide drift it ties the best nonlinear design. The published
  +100 % power (Sensors 22, 7657, 2022) is measured against the same device *away from* internal resonance, not
  against an optimised single resonator of the same mass; both results can be true. *[published]* vs *[new-sim]*.

### Division H findings on these results (adversarial review by the Claude session)

- **Finding 3 (search budget and box):** several optimisations were still improving at the last generation
  (2:1 internal resonance +10 % over its last 5 generations at ±25 % drift, +6 % at ±10 % drift) and several best
  designs sat on the edge of the search box (mass share 0.1, harvesting damping 10^1.5, hardening margin 10^1).
  So the standard run is a lower bound for these configurations. Action: an extended search (`--wide 1`,
  3x the budget, every range widened) for 2:1 internal resonance, nonlinear coupling and the optimised single,
  ±10 % and ±25 % drift: `results/stage2-extended.json`.
  **Outcome (13 Dec):** confirmed. The extended search raised the best nonlinear designs by 10-20 % (2:1 internal
  resonance 76.8 µW at ±10 %, 38.9 µW at ±25 %; nonlinear coupling 74.1 and 34.9 µW; the optimised single did not
  move). The gains over the optimised single (+13 % to +19 %) are narrow: a slow sweep puts the ±10 % 2:1 design on
  a lower branch (67.7-70.6 µW), and at half or double vibration the 2:1 designs and the ±10 % coupling design fall
  to or below the single (`results/stage2-extended-sensitivity.json`). Only nonlinear coupling at ±25 % drift
  (+6 %) is robust to every check. G-H3's verdict stands with this refinement: nonlinear gains are real but
  belong to one vibration strength. New flag: the ±25 % 2:1 design differs from the independent solver by 2.8 %
  (main solver lower) and one frequency point did not settle. Against these designs the adaptive ideal is 2.6x
  (±10 %) and 5.1x (±25 %) the best passive design, and the break-even control power 123 uW and 160 uW.
- **Finding 4 (sensitivity):** linear designs scale exactly with the square of the vibration amplitude (checked:
  1.000). The nonlinear designs do not: 2:1 internal resonance loses 21 % per unit amplitude squared at half the
  design amplitude and 9 % at double; two nonlinear resonators gain 6.5 % at half and lose 5 % at double. The tie
  at ±25 % drift therefore holds only near the amplitude the design was optimised for: at half amplitude the 2:1
  design would harvest less than the optimised single. 1 % spring tolerance costs every optimised design under
  2.5 % (worst of 16 builds); the conventional single loses up to 10 % at ±25 % drift.
- **Finding 5 (numerical rejection):** with the wide ranges, some very stiff nonlinear designs make the fixed-step
  solver blow up; they are rejected, not refined, so the search is slightly biased against them. Measured on 96
  random designs per configuration over the wide ranges at ±25 % drift: 4 of 96 internal-resonance designs (0 of 96
  nonlinear-coupling designs) were rejected this way; all 4 run cleanly at 16x finer steps, and the best of them
  harvests 20.7 uW, well below the optimised single resonator (32.8 uW). Conclusion: the bias exists but did not
  hide a winner in this sample. Not changed in Stage 2, so every result comes from one code version; Stage 3
  should refine blown-up runs before rejecting them.

## 2026-12-12 — Materials question from the creator; hypotheses G-H6 to G-H9 pre-registered BEFORE any materials run

Creator: *"investigate if adding mercury or ferrofluid would affect results or combination of both or other
materials that might be more reactive ... also look into nitinol nanoparticles to create potentially more useful
fluid by combining with other fluids potentially even mercury ... not limiting by the parameters I've set."*

Written before the simulator was extended or any materials run was made:

- **G-H6 (fluid-filled mass).** At a fixed device size, filling the moving mass with a liquid helps only through
  density (more mass in the same space). If the liquid can slosh, it becomes a second, internal resonator; with
  sloshing damping no lower than the structure's own, no filled design beats the same total mass held rigidly
  (prediction: the optimiser makes the liquid move with the mass at a steady frequency, and gains at most a few
  percent under drift, as two-resonator designs did). Ranking by density: tungsten > steel shell filled with
  mercury > solid steel > galinstan fill > ferrofluid or water fill.
- **G-H7 (liquid as transducer).** Using a conductive or magnetic liquid as a second harvester (its sloshing
  through a magnetic field or a coil) moves where the energy is collected, not how much is available; it cannot
  lift a design above the rigid-mass ceiling when the liquid's own losses are counted.
- **G-H8 (nitinol).** Nitinol's useful property here is a spring whose stiffness changes with temperature
  (a tuning element), not a fluid additive: it is not magnetic, and published work shows its transformation weakens
  in very small grains. Holding it warm to keep a device tuned costs far more power than the break-even control
  power (~0.13-0.16 mW for the 10 g device), unless the heat is free.
- **G-H9 (mixtures).** Mercury does not mix with oil- or water-based ferrofluid, and nitinol particles float on
  mercury; neither mixture gives a property the separate materials lack. The safe analogue of "magnetic mercury"
  is gallium alloy with iron particles, which exists in the literature.

## 2026-12-13 — Materials, first run: designs above the "rigid ceiling" (finding 6)

The first materials run (`results/materials-free-run1.json`, liquid loss allowed down to zeta 0.002 and sloshing up
to 100 Hz) found filled designs above the ceiling of the same mass moving rigidly: mercury 447.6 µW against a rigid
ceiling of 299.7 µW (steady, same-Q). **Not an energy violation:** the energy books closed, and the ceiling that
applies to a sloshing liquid counts the liquid's own loss as a second channel,
(M A)²/(8 c0) + (m_slosh A)²/(8 c_slosh) (the same argument as `limits.py`, applied to the relative motion). The
best design sits under it.

**Cause:** the optimiser pushed the liquid's loss to the lowest value allowed (Q 250, five times less lossy than the
structure) and its sloshing frequency to the top of its range (100 Hz). The liquid became a second, low-loss
resonator inside the mass, used as its own harvester. That is the "less loss" lever, which a solid mass on a
low-loss spring would give just as well; it is not a property of mercury. It also isn't physical for a liquid in a
small cavity: the first sloshing mode of a 5-10 mm cavity is about 10-25 Hz (gravity plus surface tension), and
small-tank sloshing loses more than the structure, not less.

**Changes:** every evaluated design is now checked against the full ceiling (`materials.full_ceiling`); three
variants are run: "free" (as before), "fair-loss" (liquid at least as lossy as the structure, the condition G-H6
was written for) and "realistic" (fair-loss, sloshing at most 25 Hz). G-H6 is judged on "fair-loss" and
"realistic". Tests: `test_sloshing_liquid_beats_rigid_ceiling_only_through_its_own_low_loss`,
`test_variants_limit_the_liquid`.

## 2026-12-13 — Finding 7: nested resonators and the loss model

The fair-loss materials run (liquid at least as lossy as the structure) still put a mercury-filled mass 27 % above
the rigid ceiling (379.5 vs 299.7 µW, steady, same-Q), never above the full ceiling (0 of about 800 designs per
study). So the gain was not only low liquid loss: it comes from the **nested layout** (a mass on a spring inside a
frame on a spring, with the inner loss on the relative motion). Stage 2 never included that layout: its
two-resonator designs hang each mass from the base, with loss relative to the base.

Direct test (`python -m lab.qerx nested`, `results/nested-check.json`), solid steel, 10 g, steady 50 Hz:

| Loss model | Best nested design | vs one tuned resonator (198.9 µW) |
|---|---|---|
| "viscous": each stage loses like Q = 50 at its own frequency (the model of the liquid study and of Stage 2) | 290.5 µW (98 % of the mass inside, outer 60 Hz, inner 89 Hz) | **1.46x** |
| "loss-factor": each spring loses 2 % of its energy per radian at the drive frequency, so a stiffer spring loses more (the usual model of spring-material loss) | 193.5 µW | **0.97x** |

**Verdict:** the nested gain is real in the viscous model (energy books close, full ceiling respected) but it
comes from letting a stiff inner spring lose less than a spring material does. With the standard loss-factor model
there is no gain, and Stage 2's headline (one tuned resonator is the best passive design at a steady frequency)
stands. Which model fits a real device is **[needs-measurement]**: the loss of a stiff inner stage (a flexure, a
membrane, or a liquid) relative to its stored energy. Published "dynamic magnifier" harvesters (an extra
mass-spring stage between the base and the harvester) report large gains, but against the harvester alone, not
against one tuned resonator of the same total mass; not yet checked here. Hive task added: `qerx-nested-loss`.
Test: `test_nested_gain_depends_on_the_loss_law`.

## 2026-12-13 — Verdicts on G-H6 to G-H9 (materials)

Runs: `results/materials-realistic.json` (liquid at least as lossy as the structure, sloshing at most 25 Hz),
`materials-fair-loss.json` (same, sloshing up to 100 Hz), `materials-free.json` (liquid loss down to zeta 0.002;
it reproduced `materials-free-run1.json` exactly). Every evaluated design checked against the full ceiling: 0 of
232,676 above it.

- **G-H6: confirmed for a realistic liquid.** Every fill at or under the rigid ceiling; ranking as predicted
  (steady, same-Q: tungsten 488.9 > mercury fill 295.4 > steel 198.9 > water 190.1 ≈ galinstan 188.3 ≈ ferrofluid
  187.8 µW; same order under drift). Rejected in the idealised model (fair-loss: mercury 379.5 µW, 27 % over the
  rigid ceiling), traced in finding 7 to the nested layout and the loss model, not the liquid.
- **G-H7: confirmed for a realistic liquid**; in the idealised model a transducing liquid lifts the design above
  the rigid ceiling through the nested effect, never above the full ceiling.
- **G-H8: confirmed** (literature; heating 12-118 mW against a 0.12-0.16 mW break-even).
- **G-H9: confirmed** (literature; no simulation).
- Disagreement recorded: none from other divisions yet (the materials division task `qerx-materials` has not run).
