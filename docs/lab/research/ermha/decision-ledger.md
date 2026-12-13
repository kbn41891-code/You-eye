# ERMHA decision ledger

Append-only record of hypotheses, disagreements, evidence, model changes and the reasons for accepting or rejecting
conclusions (directive Section 15, final instruction: "preserve all simulations, assumptions, equations, raw results,
and failed experiments"). Newest last. Each entry: date, who, what, why.

## 2026-12-13 — Directive received; project opened

- The creator's directive is kept verbatim in `DIRECTIVE.md`. Its central hypothesis: several independently tuned
  magnetic oscillators, at frequencies linked to Earth's electromagnetic and mechanical environment, collectively
  harvest more useful environmental energy than one optimised oscillator. The directive asks that it be attacked as
  hard as it is defended.
- Relation to QER-X (`../qer-x/`): QER-X already established, for a vibrating base, a ceiling on the power any passive
  set of resonators can take from a sinusoidal input (the sum over moving masses of (m_i A)^2 / (8 c_i); Stage 2
  report, Section 13), and measured how much several resonators gain when the frequency drifts. ERMHA reuses that
  ceiling and simulator rather than repeating them, and adds what QER-X did not cover: magnetic springs with threaded
  adjustment, Earth-related sources, low frequencies, vacuum, coils and magnet-to-magnet interference.
- No construction and no purchases without the creator's explicit approval (standing rule; the directive's Section 13
  asks for a design only).

## 2026-12-13 — Pre-registered hypotheses of the lead (Claude session), written BEFORE any ERMHA calculation

Written before any ERMHA code was written or run, so the results cannot shape them. The ten think-tank teams
(directive Section 11) write their own hypotheses independently, as hive tasks `ermha-team-1` ... `ermha-team-10`,
without reading these first.

- **E-H1 (ceiling).** For any number of oscillators, magnetically coupled or not, driven by the same base motion, the
  total power taken from the vibration cannot exceed the sum over moving masses of (m_i A_j)^2 / (8 c_i) for each
  sinusoidal component j. Every simulated array must stay below it; a result above it is a bug.
- **E-H2 (one steady tone).** At one steady frequency, splitting a fixed total moving mass among N oscillators tuned to
  different frequencies harvests about 1/N of what one oscillator holding all the mass (tuned to that frequency)
  harvests, because only the oscillator at the tone does real work. N oscillators all tuned to the tone, with the same
  total mass, equal the single oscillator at best, and lose a little to extra coil resistance and interference.
  Prediction: configurations C, D, E, G below A; F at most equal to A.
- **E-H3 (several tones, or a broad spectrum).** With a linear oscillator and a fixed quality factor, the power each
  oscillator takes is proportional to its own mass. The total over an array is therefore a weighted sum of the masses,
  so it is largest when all the mass goes to the single best frequency, not when it is split. This holds for discrete
  tones and for a continuous spectrum. For a flat (white) acceleration spectrum, every split gives the same total. The
  harvested power of a linear oscillator with matched electrical damping is then pi * m * S0 / 2, where S0 is the
  two-sided acceleration spectral density per rad/s. That value does not depend on the tuning or on Q.
  Travel limits do not change the conclusion, because the travel-limited power is also proportional to mass.
  Prediction: no array beats the best single oscillator tuned to the best frequency of the actual spectrum, with the
  same total moving mass, by more than 5 %.
- **E-H4 (where an array does help).** An array helps when the best frequency is not known in advance, or changes:
  across sites, over time, or with temperature. It then beats a single oscillator tuned to the wrong frequency, and is
  more robust. It does not beat a single oscillator tuned correctly, or one that tracks the frequency (QER-X: an ideal
  tracking resonator reaches the ceiling). Prediction: an array's advantage is in average power over uncertain
  conditions, and is smaller than the 2.6x-5.1x an ideal tracking design gets in QER-X.
- **E-H5 (magnetic interaction).** Like-pole repulsion between neighbouring magnets in one tube acts as a coupling
  spring. It shifts the frequencies and mixes the oscillators into shared modes, but it cannot lift the total above
  E-H1. At one steady tone, a coupled array does no better than the uncoupled best. Prediction: magnetic isolation, or
  deliberate coupling used only to spread the response (as in QER-X), not as a power gain.
- **E-H6 (Schumann resonances).** The 7.83 Hz Schumann resonance is an electromagnetic wave in the
  Earth-ionosphere cavity, with a magnetic field of the order of a picotesla. A magnet oscillator is driven by
  mechanical vibration, not by this field. The torque on a 1 A m^2 magnet from 1 pT is about 1e-12 N m. A desk-sized
  induction coil picks up far less than a nanowatt (prediction: below 1e-12 W even with a high-permeability core). Not
  a usable source. A mechanical oscillator tuned to 7.83 Hz gains nothing from the Schumann resonance; it only
  harvests whatever mechanical vibration happens to be at 7.83 Hz.
- **E-H7 (Earth's free oscillations).** Earth's normal modes have periods from about 54 minutes (0S2) down to a few
  minutes. Between earthquakes their background level ("hum") is of the order of 1e-11 m/s^2. Even the Earth tides,
  about 1e-6 m/s^2 over 12.4 hours, would give a 1 kg harvester with 1 cm of travel less than a nanowatt. Tuning to
  such periods also needs a suspension as soft as a seismometer's. Not a usable source.
- **E-H8 (frequency array).** For realistic ambient accelerations, the targets from 0.1 to 2 Hz are limited by
  travel, not by losses. Reaching the Q-limited power at 0.1 Hz would need metres of travel. A magnetic spring made
  of centimetre-scale NdFeB discs tunes over roughly 5-60 Hz by changing the gap (point-dipole estimate), so the lowest
  targets need a different spring (or a pendulum). Usable environmental vibration sits mostly between about 10 and
  200 Hz in machines and buildings, plus about 1-3 Hz from human and vehicle motion.
- **E-H9 (vacuum).** For centimetre-scale magnets moving millimetres at up to 50 Hz in a vented tube, air drag is a
  small share of the total loss (prediction: below 20 %), so vacuum raises the power by less than 25 %. In a
  close-fitting tube with no vents (the magnet acting as a piston), air damping can dominate, and venting the tube
  removes most of it without a vacuum. Prediction: vacuum is not worth its cost and complexity in the first prototype.
  Removing air also removes convective cooling of the coil.
- **E-H10 (coils).** For a fixed volume of winding, the electrical damping a coil can apply, (B l)^2 / R, does not
  depend on the wire gauge. Thinner wire gives more turns and more voltage, but the same power. The best output comes
  when electrical damping equals mechanical damping. A second coil on the same oscillator only helps if one coil
  cannot reach that match; beyond it, extra coils over-damp the motion and the power falls. Prediction: one
  well-placed coil (or two in series, for a magnet that moves through both) is enough at 10-50 Hz for a 10 mm NdFeB
  disc.
- **E-H11 (energy accounting).** Under lab excitation, every measured output is below the mechanical power the shaker
  puts into the device's base. Environmental-signal tests need a control with the device held still, or detuned, to
  separate real harvesting from electrical pickup (mains hum at 50/60 Hz and its harmonics is the expected false
  positive).

Confidence: E-H1, E-H3, E-H6, E-H7 high (they follow from physics that QER-X already checked); E-H2 high; E-H5, E-H8,
E-H9, E-H10 medium (numbers depend on geometry); E-H4 medium.

## 2026-12-13 — First pass run; hypotheses graded (lead)

Models in `lab/ermha/`, results in `results/first-pass.json`, report in `FEASIBILITY.md`.

- **Confirmed:** E-H1, E-H2, E-H3, E-H5, E-H6, E-H7, E-H8 (tuning range corrected to 1.6–123 Hz for a gap of
  80–12 mm), E-H9 and E-H10.
- **Partly refuted: E-H4.** A fixed array does not raise the average power over an unknown frequency. A matched linear
  oscillator's power curve has the same area, π m A²/8, whatever its tuning or Q. Splitting only reshapes the odds.
  Retuning gives 20.6 times; a heavier load can at most double the average.
- **E-H3 refinement.** π m S0/2 is the matched-load value. The power is still linear in mass, so the conclusion stands.
- **E-H11:** not testable until a bench exists.

Not predicted:
- Earnshaw guide friction can stop the magnet: at 43.5 Hz with 0.2 mm clearance and μ 0.2, no motion.
- The directive's two-magnet end adjuster tunes only 13–24 % downward, while its screw holds up to 26 N. Moving the end
  magnet is the strong tuning knob.

**Decisions.**
- Recommend configuration J: one oscillator, an adjustable gap, one matched coil, a vented tube, flexure guidance.
- No vacuum in the first prototype.
- Isolate the oscillators rather than couple them.
- Nothing is to be bought or built without the creator's approval.
- The ten think-tank teams are queued as hive tasks. Team 10 is asked to break this pass.
