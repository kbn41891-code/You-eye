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
