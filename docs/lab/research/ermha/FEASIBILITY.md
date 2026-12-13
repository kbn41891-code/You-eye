# ERMHA first-pass feasibility report

13 December 2026. Lead: a Claude session. This is the first pass: simplified models, chosen so the directive's rule
"avoid expensive high-fidelity simulations until simplified models establish which configurations deserve them" is
kept. The models are in `lab/ermha/model.py`. `python -m lab.ermha` reruns everything in under 10 seconds and writes
the raw numbers to `results/first-pass.json`. Tests are in `tests/test_ermha.py`. The hypotheses were pre-registered in
`decision-ledger.md` before any of this was written; each is graded below against what the numbers showed.

**Nothing here was measured.** Every number is a calculation. The directive says: "Do not claim successful energy
harvesting based solely on simulated voltage or current." Nothing is bought or built without the creator's approval.

## The answer in plain words

The central question was: can several magnets, each tuned to a different Earth-related frequency, together harvest
more energy than one well-designed magnet oscillator of the same total weight? In every case tested, **no.**

- **One steady vibration.** Splitting the magnet into N oscillators gives about 1/N of the power. Only the
  oscillator tuned to the vibration does any work.
- **Several vibrations at once.** All the weight on the single best frequency always wins.
- **Broad, random shaking.** Every split gives the same power. The weight matters; how it is divided does not.
- **Vibration at an unknown frequency.** On average every split gives the same power. A screw-adjustable single
  oscillator, retuned to each site, gives about **20 times** more.
- **The Earth-related frequencies are not usable power sources:**

  | Source | Best case |
  |---|---|
  | Schumann resonance | 1e-17 W, with a 10,000-turn cored coil |
  | Earth's hum | 1e-20 W, for 1 kg |
  | Earth tide | 4e-13 W, for 1 kg |

  A phone charger delivers about 1e1 W.

The part of the idea that does pay off is **adjustable tuning (experiment H)**: one oscillator whose magnetic spring
can be retuned to wherever the real vibration is. The best configuration is one oscillator holding all the moving
mass, tuned to the strongest real vibration at the site. It needs a matched coil load, a vented tube (no vacuum), and
guidance that does not rub.

Two findings were not expected:

1. **Rubbing.** A magnet held between repelling magnets is always pushed sideways into its tube (Earnshaw's theorem).
   With ordinary sliding friction this can stop it moving altogether. The guidance matters more than the number of
   oscillators.
2. **The screw adjuster.** The directive's two-magnet end assembly has its like poles facing, with the gap set by a
   screw. Closing that pair changes the frequency by only 13–24 %, while the screw has to hold up to 26 N. Moving the
   end magnet itself tunes from 8.6 to 80 Hz.

## Settings (equivalent input: directive Section 9)

Every compared configuration gets the same input and the same moving mass:

| Setting | Value |
|---|---|
| Total moving mass | 30 g |
| Mechanical quality factor | Q = 50 for every oscillator (air, vented tube) |
| Travel limit | ±5 mm |
| Excitation | The same base acceleration for all |

For the tone sources, electrical loads are chosen per configuration to maximise total power within the travel, so each
configuration gets its own best case, not a handicap. For the random source, every oscillator has the matched load
(c_e = c_m), which is the best linear load when the travel allows.

| Source | What it is |
|---|---|
| S1 | One tone: 50 Hz at 1 m/s² |
| S2 | Three tones: 14 Hz at 0.3, 30 Hz at 0.5 and 50 Hz at 1.0 m/s² |
| S3 | Flat random spectrum from 1 to 60 Hz, 1 m/s² rms |
| U | One tone at an unknown frequency, equally likely anywhere from 5 to 50 Hz, 1 m/s² |

Reference magnet for the magnetic and coil studies: an N52 NdFeB disc, 10 mm × 5 mm.

- Remanence Br = 1.43 T. This is a typical N52 value; no datasheet was checked.
- Mass 2.95 g; magnetic moment 0.447 A m².

## Deliverable 2: the mathematical model

- **Oscillators.** Each oscillator i has mass m_i, stiffness k_i (from its tuning), mechanical damping c_m,i = m_i ω_i / Q
  and electrical damping c_e,i (the coil load). Neighbouring oscillators in one tube are coupled through the magnetic
  force between them: a coupling stiffness k_c on a nearest-neighbour chain. The base acceleration A e^{iωt} drives every
  mass. The steady state solves (K − ω²M + iωC) Z = −m A exactly (`Array.response`).
- **Power and energy balance.** For each solution the model returns P_in = ½ Re(F̄·V), the work done by the base on the
  masses. It also returns each loss and the residual P_in − P_elec − P_mech − P_air.
  - Several incommensurate tones: the averages add.
  - Random input: the power is integrated over the spectrum, on a grid refined around each mode.
- **Ceiling (E-H1).** P_elec ≤ Σ_i Σ_j (m_i A_j)² / (8 c_m,i). The model computes this for every run.
- **Magnet forces.** Each magnet is a rigidly magnetised cylinder, replaced by 294 point dipoles. Forces are exact
  dipole–dipole sums, and fields add by superposition. This follows the directive's instruction: "Do not model
  permanent magnets as becoming intrinsically weaker when opposing magnets approach." NdFeB's relative permeability is
  about 1.05, so superposition is accurate. Irreversible demagnetisation, the one way a magnet really does lose
  strength, is checked separately below.
- **Coil.**
  - The coupling factor G(z) is computed from the flux of the dipole sum through every turn of a uniformly filled
    winding.
  - The damping one coil can apply is c_e,max = (Bl)²/R = fill · G² / (ρ_Cu · S).
  - Power into a resistive load includes the coil's own resistance.
- **Air** (`air_damping`).
  - Vented tube: quadratic drag converted to an equivalent linear damping.
  - Sealed close-fitting tube: squeeze-film damping 6πμLR³/g³, with a rarefaction correction 1/(1 + 9.638 Kn^1.159)
    taken from the squeeze-film literature (Veijola's fit; not re-checked here).
  - Sealed tube air spring: 2γpA²/V.
- **Guide friction** (`earnshaw_friction`). Radial stiffness = −k_axial/2, so the side force at clearance δ is
  N = (k/2)δ and the friction is F = μN. Coulomb-friction energy balance at resonance gives the amplitude factor
  1 − 4F/(πmA). Its square is the power factor; at or below zero, the magnet does not move.

## Deliverable 3: magnetic field and force simulations

**Tuning by gap (the moving magnet centred between two end magnets, centre-to-centre gap g each side).**

| g (mm) | 12 | 15 | 20 | 25 | 30 | 40 | 50 | 60 | 80 |
|---|---|---|---|---|---|---|---|---|---|
| Frequency, dipole sum (Hz) | 123.4 | 80.0 | 43.5 | 26.3 | 17.2 | 8.6 | 5.0 | 3.2 | 1.6 |
| Frequency, single point dipole (Hz) | 182 | 104 | 50.8 | 29.1 | 18.4 | 9.0 | 5.1 | 3.3 | 1.6 |
| Axial stiffness (N/m) | 1771 | 745 | 220 | 80 | 34 | 8.7 | 2.9 | 1.2 | 0.29 |
| Sideways stiffness (N/m) | −886 | −373 | −110 | −40 | −17 | −4.3 | −1.5 | −0.6 | −0.14 |
| Stiffening at 2 mm (%) | 7.7 | 5.8 | 3.9 | 2.7 | 2.0 | 1.2 | 0.8 | 0.5 | 0.3 |

- The single-dipole estimate (used in the pre-registration) overestimates the frequency at small gaps. The
  finite-size magnets agree with it beyond about 40 mm (test: within 2 % at 80 mm).
- The spring is close to linear over ±2 mm (under 8 % stiffening).

**The directive's two-magnet end assembly (experiment H).** Each end holds an inner magnet that repels the moving
magnet, and behind it an outer magnet with like poles facing the inner one, at a screw-set separation s. The outer
magnet is then parallel to the moving magnet and attracts it, softening the spring.

| Inner gap | s = 200 mm | s = 20 mm | s = 10 mm | s = 6 mm (faces 1 mm apart) | Screw load at s = 6 mm |
|---|---|---|---|---|---|
| 15 mm | 80.1 Hz | 79.2 | 75.6 | 69.9 Hz | 25.8 N |
| 20 mm | 43.5 Hz | 42.7 | 40.0 | 36.3 Hz | 25.8 N |
| 30 mm | 17.2 Hz | 16.4 | 14.9 | 13.1 Hz | 25.8 N |

- The pair adjustment is a fine-tuning knob: at most 13–24 % downward, and the screw must hold up to 26 N, the force
  between the facing pair. Moving the inner magnet, the plain gap, is the strong knob: 15 to 40 mm covers 80 to
  8.6 Hz with no large holding force.
- **Demagnetisation check.** The opposing field at the face of a 10 × 5 mm N52 disc is about 0.51 T at contact and
  0.41 T at a 1 mm face gap (on-axis formula). Add the disc's own demagnetising field and the edges of a pressed pair
  may lose some magnetisation, more when warm. That would be a real, permanent loss, unlike the "weakening" the
  directive warns against. Unchecked against a datasheet: for end magnets that may be screwed close together, a
  high-coercivity grade (an "SH" grade) is the safe choice.

**Sideways instability (Earnshaw) and friction: a new finding.** For fixed magnetisation the three stiffnesses sum to
zero. The moving magnet is therefore always pushed against its tube wall, with a sideways force of (k/2) × clearance.
The table gives the share of the friction-free power left, for a 2.95 g magnet driven at its resonance at 1 m/s².

| Gap (frequency) | Clearance 0.05 mm, μ 0.05 | 0.05 mm, μ 0.2 | 0.2 mm, μ 0.05 | 0.2 mm, μ 0.2 |
|---|---|---|---|---|
| 20 mm (43.5 Hz) | 0.78 | 0.27 | 0.27 | **0 (does not move)** |
| 30 mm (17.2 Hz) | 0.96 | 0.86 | 0.86 | 0.49 |
| 40 mm (8.6 Hz) | 0.99 | 0.96 | 0.96 | 0.86 |

The stiffer the magnetic spring (higher frequency), the worse the friction. A magnet sliding in a plain tube can lose
most of its output, or all of it. The design needs guidance that does not rub: flexures (thin spring blades that also
add stiffness), a low-friction coated guide with a very small clearance, or a moving magnet carried on a beam. A
magnetic spring alone cannot hold a magnet stably in all directions (Earnshaw); something mechanical has to.

**Gravity.** A vertical spring sags by g/ω²:

| Frequency | 1 Hz | 3 Hz | 10 Hz | 30 Hz | 50 Hz |
|---|---|---|---|---|---|
| Sag (mm) | 248 | 28 | 2.5 | 0.28 | 0.10 |

Targets below about 5 Hz need a horizontal layout, which also loads the guide with the magnet's weight.

## Deliverable 4: individual oscillator frequency response

A 10 g oscillator with Q 50 and ±5 mm travel, at the directive's target frequencies. Power is at resonance; "travel
needed" is the amplitude that the Q-limited power would require.

| f (Hz) | 0.1 | 0.5 | 1 | 2 | 5 | 7.83 | 10 | 14 | 20 | 30 | 50 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| At 0.1 m/s²: power (µW) | 1.57 | 7.78 | 15.1 | 26.5 | 19.9 | 12.7 | 9.95 | 7.11 | 4.97 | 3.32 | 1.99 |
| At 0.1 m/s²: travel needed (mm) | 6,333 | 253 | 63 | 15.8 | 2.5 | 1.0 | 0.63 | 0.32 | 0.16 | 0.07 | 0.03 |
| At 1 m/s²: power (µW) | 15.7 | 78.5 | 156 | 309 | 708 | 932 | 951 | 711 | 497 | 332 | 199 |

- Below 2 Hz (and below about 11 Hz at 1 m/s²) the travel, not the losses, sets the power (E-H8 confirmed).
- The Q-limited power m A² Q / (8ω) is highest at low frequency, so with travel limits the best tuning for a known
  acceleration is the lowest frequency that still fits the travel.
- Frequency-response curves for any configuration come from `Array.tone` in a loop; `results/first-pass.json` holds
  the single-oscillator average over 5–50 Hz for every fixed tuning from 5 to 50 Hz.

## Deliverable 5: multi-oscillator comparison (experiments A, C, D, E, F, G and 2 and 20 oscillators)

Total 30 g in every row. Electrical power in µW, and the ratio to A.

| Configuration | S1: one tone | S2: three tones | S3: flat random |
|---|---|---|---|
| A: one oscillator at the best frequency (50 / 50 / 30 Hz) | **596.8** (1.00) | **597.1** (1.00) | **62.6** (1.00) |
| 2 oscillators, 20 + 50 Hz | 312.5 (0.52) | 322.2 (0.54) | 61.7 (0.99) |
| C: 3 oscillators, 7.83 + 20 + 50 Hz | 216.5 (0.36) | 227.8 (0.38) | 62.2 (0.99) |
| C*: 3 oscillators tuned to S2's own tones (14 + 30 + 50 Hz) | 219.7 (0.37) | 346.6 (0.58) | 62.1 (0.99) |
| D: 5 oscillators, 5–50 Hz | 142.1 (0.24) | 194.6 (0.33) | 62.5 (1.00)† |
| E: 10 oscillators, 0.5–50 Hz | 83.2 (0.14) | 131.8 (0.22) | 53.7 (0.86)† |
| G: 11 oscillators at every directive target, 0.1–50 Hz | 77.2 (0.13) | 122.8 (0.21) | 48.9 (0.78)† |
| 20 oscillators, 2.5–50 Hz | 76.5 (0.13) | 102.3 (0.17) | 62.5 (1.00)† |
| F: 5 identical oscillators at the best frequency | 596.8 (1.00) | 597.1 (1.00) | 62.6 (1.00) |

† The low-frequency oscillators exceed ±5 mm (3 × rms) under S3. They would hit their end stops, so these rows are
optimistic.

- The ceiling is never exceeded.
- The energy-balance residual is below 3e-19 W in every row (machine precision).
- In S3, rows E and G lose because their 0.1–1 Hz oscillators sit at or outside the band edge.

**Unknown frequency (U, for E-H4).** Average power over a tone equally likely anywhere from 5 to 50 Hz. The share
column counts the frequencies at which the device gets at least 10 % of what a correctly tuned one would.

| Configuration | Average (µW) | vs A | Share ≥ 10 % of tuned | Worst frequency (µW) |
|---|---|---|---|---|
| A: one fixed oscillator, best fixed tuning (6 Hz, over-damped for travel) | 66.2 | 1.00 | 0.05 | 0.71 |
| One fixed oscillator, any tuning from 12 to 45 Hz (matched) | 38–41 | 0.6 | — | — |
| C: 3 spread (10, 25, 40 Hz) | 43.6 | 0.66 | 0.11 | 1.1 |
| D: 5 spread (8–40 Hz) | 44.8 | 0.68 | 0.12 | 1.9 |
| E: 10 spread (5–50 Hz) | 39.7 | 0.60 | 0.05 | 8.2 |
| G: 11 directive targets | 40.5 | 0.61 | 0.02 | 6.0 |
| One fixed at 27 Hz, load c_e = 8 × c_m (over-damped) | 68.3 | 1.03 | 0.19 | 0.5 |
| D: 5 spread, c_e = 8 × c_m | 67.7 | 1.02 | 0.01 | 10.5 |
| **H/J: one oscillator retuned to each site** | **1,362** | **20.6** | 1.00 | 597 |

The number that explains this table is a property of any linear oscillator with a matched load. The area under its
power-versus-frequency curve is π m A² / 8 (per rad/s), whatever its tuning and whatever its Q. A higher Q gives a
taller, narrower peak with the same area. Averaged over an unknown frequency, every fixed tuning and every split of
the mass therefore gives the same average, m A² / 16 per hertz of range: 41.7 µW here (test:
`test_unknown_tone_average_does_not_depend_on_tuning_or_splitting`).

Two levers do change the average:
- **The load.** A heavier load, c_e > c_m, widens the band. The area becomes π m A² c_e / (4 (c_e + c_m)), so at most
  twice as much. (The best fixed single above uses this through its travel-forced over-damping.)
- **Retuning,** which moves the peak to wherever the vibration is: 20 times.

## Deliverable 6: vacuum versus atmosphere (experiment I)

A 10 × 5 mm magnet at 50 Hz and 1 m/s² moves ±0.25 mm. The mechanical damping at Q 50 is c_m = 0.0185 N s/m.

| Pressure | Vented tube: air damping as a share of c_m | Sealed tube, 0.1 mm gap: damping / c_m | Sealed tube: air spring (N/m) | Knudsen number (0.1 mm gap) |
|---|---|---|---|---|
| 1013 mbar (air) | 0.02 % | 11.5 | 1,750 | 0.0007 |
| 100 mbar | 0.002 % | 11.2 | 173 | 0.007 |
| 10 mbar | — | 8.0 | 17 | 0.07 |
| 1 mbar | — | 1.6 | 1.7 | 0.7 |
| 0.001 mbar | — | 0.0006 | 0.002 | 690 |

- **Vented tube.** Air takes 0.02 % of the loss, so a perfect vacuum would raise the power by 0.02 %.
- **Sealed close-fitting tube** (the magnet working as a piston). Air damping is 11 times the mechanical loss. The
  trapped air (1 cm³ assumed) also acts as a spring of 1,750 N/m, eight times the 220 N/m magnetic spring at a 20 mm
  gap, so it would set the frequency. Pumping down helps only below about 1 mbar, because a partial vacuum barely
  changes viscous damping until the gas's mean free path approaches the gap.

Venting the tube (slots, holes, or a clearance path from one face to the other) removes the problem at no cost.
Vacuum also removes the coil's air cooling. Confirmed: E-H9.

## Deliverable 7: coil optimisation (experiment B)

**Wire gauge does not matter.** For the same winding space, 0.1, 0.2 and 0.4 mm wire give 3,361, 840 and 210 turns,
428, 26.7 and 1.67 Ω, and 8.3, 2.1 and 0.52 V per m/s. All three give the same maximum damping, 0.1594 N s/m (test
`test_coil_damping_does_not_depend_on_wire_gauge`). Gauge changes the voltage, which matters for rectifier diodes, and
not the power.

**Best single coil for the 10 × 5 mm magnet.** Inner radius 6.5 mm, outer 12 mm, 10 mm long, centred 6 mm from the
magnet's rest position: c_e,max = 0.171 N s/m. Two coils on opposite sides (wired so their voltages add):
0.342 N s/m.

| f (Hz) | c_m (Q 50) | One coil's reach / c_m | One coil (µW) | Two coils (µW) | Ceiling without travel limit (µW) |
|---|---|---|---|---|---|
| 5 | 0.0019 | 92 | 188 | 198 | 586 (travel-limited) |
| 10 | 0.0037 | 46 | 271 | 275 | 293 |
| 20 | 0.0074 | 23 | 140 | 143 | 146 |
| 50 | 0.0185 | 9.2 | 52.9 | 55.6 | 58.6 |
| 100 | 0.0370 | 4.6 | 24.1 | 26.4 | 29.3 |

One coil already reaches far past the matched load. A second coil adds 2–10 % by sharing the coil's own resistive
loss, and more coils would only over-damp. Confirmed: E-H10.

## Deliverable 8: magnetic interference (Section 8)

Magnets in one tube push on their neighbours. Point-dipole coupling stiffness between two 10 × 5 mm magnets:

| Spacing | 30 mm | 50 mm | 80 mm |
|---|---|---|---|
| Coupling stiffness (N/m) | 19.7 | 1.5 | 0.15 |

At a 30 mm spacing this is comparable to the springs themselves (34 N/m at a 30 mm gap). The oscillators are then
not independent: they form shared modes.

| Coupling (N/m) | 0 | 1.5 | 15 | 150 |
|---|---|---|---|---|
| D (5 different frequencies), S1 (µW) | 142.1 | 141.2 | 113.7 | 80.6 |
| F (5 identical), S1 (µW) | 596.8 | 596.8 | 596.8 | 596.8 |

Coupling never raised the power. It lowered it by up to 43 % for different frequencies, because it pulls the
oscillator at the tone off resonance. Identical oscillators move together in their in-phase mode, which coupling does
not change. Recommendation: isolate the oscillators (spacing over about 5 magnet lengths, or separate tubes). Do not
couple them for gain. Confirmed: E-H5.

Not yet computed: mutual inductance between neighbouring coils, phase locking, and collisions at large amplitude.
These are listed under Deliverable 13.

## Deliverable 9: energy balance and efficiency

Every simulated case reports P_in, the work done on the device by the vibrating base, and its split into electrical
output, mechanical loss and air loss.

- **Residual.** Below 3e-19 W in every row: energy is conserved to machine precision. In coupled arrays, energy moves
  between oscillators; none is created (test `test_coupled_arrays_conserve_energy_and_stay_under_the_ceiling`).
- **Storage.** No case stores energy over a cycle, because the models are steady state. The magnetic field energy of
  the spring goes back and forth twice per cycle and is never counted as output.
- **Efficiency.** The directive's objective is useful electrical energy divided by energy supplied. At resonance the
  mechanical-to-electrical efficiency is c_e / (c_e + c_m):

  | Load | Efficiency | Power, relative to the best |
  |---|---|---|
  | Matched, c_e = c_m (maximum power) | 50 % | 100 % |
  | c_e = 4 × c_m | 80 % | 64 % |
  | c_e = 8 × c_m | 89 % | 40 % |

  The coil's own resistance then keeps about 82–96 % of the electrical power for the load (10–100 Hz) (table above).
- **Which objective counts.** Maximum efficiency and maximum power are different designs. For harvesting ambient
  vibration, where the supply is free and limited, maximum power is what matters. For bench tests, where the shaker's
  energy costs something, efficiency is what is measured. Both should be reported.
- **The Earth-related sources** (Section 4) give at most 4e-13 W (Earth tide, 1 kg, 5 mm travel). That is not enough
  to measure against the noise of any practical meter.

**Sources (Section 4).** Labels: [verified] = checked this session against the named source; [quoted] = copied from
the named source and not re-checked.

| Category | Source | Level | Best case | Label |
|---|---|---|---|---|
| A: electromagnetic | Schumann resonance, 7.83 Hz | about 1 pT | 1.1e-21 W (10,000-turn, 10 cm air coil); 1.1e-17 W with a µ_eff 100 core; torque on a 1 A m² magnet 1e-12 N m | [verified] Wikipedia "Schumann resonances" |
| B: Earth's motion | Background free oscillations ("hum"), 2–7 mHz | about 1e-11 m/s² | 2.5e-20 W (1 kg) | [verified] Tanimoto et al., GRL 1998, doi:10.1029/98GL01223 |
| B: Earth's motion | Earth tide M2, 12.42 h | about 1.15e-6 m/s² | 4.0e-13 W (1 kg, 5 mm travel) | [verified] Wikipedia "Earth tide" |
| C: machines | Car engine compartment, 200 Hz, 12 m/s² | — | 7.2 mW (10 g) | [quoted] Roundy, Wright & Rabaey 2003, Table 1 |
| C: machines | Machine-tool base, 70 Hz, 10 m/s² | — | 14 mW (10 g) | [quoted] same |
| C: machines | Car instrument panel, 13 Hz, 3 m/s² | — | 4.8 mW (10 g) | [quoted] same |
| C: buildings | Clothes dryer, 121 Hz, 3.5 m/s² | — | 1.0 mW (10 g) | [quoted] same |
| C: buildings | Window by a busy road, 100 Hz, 0.7 m/s² | — | 49 µW (10 g) | [quoted] same |
| C: buildings | Office HVAC vent, 60 Hz, 0.2 m/s² | — | 6.6 µW (10 g) | [quoted] same |
| C: buildings | Office floor, 100 Hz, 0.2 m/s² | — | 4.0 µW (10 g) | [quoted] same |

Ordinary machine vibration (Category C) is 10 to 20 orders of magnitude more useful than the Earth-related sources. A
mechanical oscillator tuned to 7.83 Hz gains nothing from the Schumann resonance: it only harvests whatever mechanical
vibration happens to be at 7.83 Hz.

## Hypotheses: what the numbers showed

| | Pre-registered | Result |
|---|---|---|
| E-H1 | Nothing exceeds Σ (m_i A_j)² / (8 c_i) | **Confirmed**: every run, coupled or not. The bound is loose for arrays, because detuned oscillators cannot reach their share of it |
| E-H2 | Splitting gives about 1/N at one tone; identical oscillators at most equal | **Confirmed**: 0.52, 0.36, 0.24, 0.14 and 0.13 for 2, 3, 5, 10 and 20 oscillators; F = A exactly |
| E-H3 | All mass at the best frequency wins; flat spectrum: every split equal; π m S0 / 2 | **Confirmed**: S2, best array 0.58; S3, all splits 0.99–1.00 in band. Refinement: π m S0 / 2 is the matched-load value. A heavier load approaches π m S0 (all the power the base puts in) only if the travel allows. Power stays linear in mass, so the conclusion stands |
| E-H4 | An array helps when the frequency is unknown, by less than ideal tracking | **Partly refuted.** On average a fixed array does *not* beat one fixed oscillator: same area under the curve, so the same average. It only reshapes the odds: some splits raise the worst case (8.2 µW against 0.7 µW) or the share of usable sites (0.12 against 0.05). Retuning gives 20.6 times, more than QER-X's 2.6–5.1 because this range is a 10:1 span of frequency |
| E-H5 | Magnetic coupling shifts modes but gives no gain | **Confirmed**: up to 43 % loss for different frequencies, no change for identical ones |
| E-H6 | Schumann resonances: below 1e-12 W | **Confirmed**: 1e-21 to 1e-17 W |
| E-H7 | Earth's free oscillations and tides: below 1 nW | **Confirmed**: hum 2.5e-20 W, tide 4e-13 W, both for 1 kg |
| E-H8 | 0.1–2 Hz limited by travel; disc springs tune about 5–60 Hz | **Confirmed, range corrected**: the gap tunes from 123 Hz (12 mm) to 1.6 Hz (80 mm). Below about 5 Hz the sag (28 mm at 3 Hz) and the guide friction from the magnet's weight need a horizontal layout and a different suspension |
| E-H9 | Vacuum gains under 25 % in a vented tube; a sealed piston is air-dominated; venting fixes it | **Confirmed**: 0.02 % gain vented; sealed piston 11.5 × c_m, plus an air spring that would set the frequency |
| E-H10 | Gauge does not matter; one well-placed coil is enough | **Confirmed**: identical c_e,max for every gauge; a second coil adds 2–10 % |
| E-H11 | Bench outputs stay below shaker input; controls separate pickup from harvesting | Not testable until a bench exists; the procedure is below |

**Not predicted:**
- The Earnshaw friction finding.
- The weakness of the pair adjuster.
- The equal-area result, which turns E-H4 from "an array helps" into "an array only reshapes the odds".

## Deliverable 10: recommended laboratory prototype (experiment J)

For approval only: nothing is bought or built without the creator's go-ahead.

**J: one oscillator, all the moving mass, adjustable tuning, matched coil, vented tube, rub-free guidance.**

1. **Moving magnet.** A 10 × 5 mm N52 disc, for the first bench test. Every result scales linearly with mass, so a
   heavier version can follow.
2. **Spring.** Two fixed end magnets, 10 × 5 mm, on threaded carriers. The gap is adjustable from 15 to 40 mm, giving
   80 to 8.6 Hz.
   - Optional: the directive's second magnet per end, for fine tuning only (−13 to −24 %), held by a screw rated well
     above 26 N.
   - SH-grade magnets for anything adjusted close to contact.
3. **Guidance.** Two thin flexure blades (beryllium copper or spring steel; their stiffness adds to the magnetic one),
   or a coated guide with under 0.05 mm clearance. This must be measured first: it decides whether the device works.
4. **Coil.** One coil, inner radius 6.5 mm, outer 12 mm, 10 mm long, centred 6 mm from the rest position, wound with
   0.1–0.2 mm enamelled copper. Optionally a second coil on the other side, wired in series.
5. **Tube.** Non-metallic (eddy currents in a metal tube would add damping), vented at both ends. No vacuum.
6. **Load.** A resistance decade box, to find the matched load by sweeping. A rectifier only after the resistive tests.

**Expected on a shaker at 1 m/s².** These are simulations, to be checked by measurement:

| Tuning | Guidance | Expected power |
|---|---|---|
| 20 Hz | Flexure | about 140 µW |
| 50 Hz | Flexure | about 53 µW |
| 43 Hz | Sliding guide, 0.2 mm clearance | **zero** (the friction warning) |

## Deliverable 11: bill of materials and estimated cost

These are estimates. Prices were not checked this session, and nothing has been ordered.

| Item | Quantity | Estimate |
|---|---|---|
| N52 discs 10 × 5 mm (moving + ends + spares) | 6 | about 5–10 |
| SH-grade 10 × 5 mm discs for close adjustment | 2 | about 5 |
| Enamelled copper wire, 0.15 mm, 100 g | 1 | about 10 |
| Acrylic or PETG tube and printed carriers, M6 threaded rod and nuts | — | about 10 |
| Flexure blade stock (spring steel shim) | — | about 5 |
| Resistance decade box (or a set of resistors) | 1 | about 15–30 |
| Small shaker: a loudspeaker driver with an audio amplifier and a signal generator app | — | about 20–40 |
| Accelerometer (MEMS breakout board) and a USB data logger or a sound-card oscilloscope | — | about 15–30 |
| **Total** | | **about 85–140 (local currency, rough)** |

## Deliverable 12: construction and measurement procedure

1. **Characterise the spring with no coil.**
   - Measure the frequency against the gap (tap test, or a slow shaker sweep). Compare with the Deliverable 3 table.
   - Measure Q from the ring-down with the coil open.
   - Measure Q again with the guide only (no magnets), to separate friction from other losses.
2. **Characterise the coil.**
   - Measure open-circuit voltage against magnet velocity to get Bl.
   - Compare with 8.3 V per m/s for 0.1 mm wire. G is the same for any gauge.
3. **Calibrate the shaker.**
   - Fix a reference accelerometer on the shaker table and log acceleration at each test frequency.
   - Measure the input mechanical power from the table's force and velocity. The shaker's electrical input is an upper
     bound only.
4. **Power runs.**
   - For each tuning, sweep the load resistance and record V_rms across it: P = V²/R.
   - Repeat at least five times, give uncertainties, and keep all raw files.
5. **Controls.** Each control is run with the shaker on:
   - device locked (the magnet clamped);
   - coil open;
   - coil shorted;
   - device detuned by 20 %.

   Any output with the magnet locked is pickup, not harvesting. Mains hum at 50/60 Hz and its harmonics is the expected
   false signal, so also run with the shaker off and the leads in place.
6. **Environmental tests last.** Mount the device on a real source (a fridge compressor, a washing machine, a car
   dashboard). Log its spectrum with the accelerometer first, then retune to the strongest peak. Report harvested
   power against the measured acceleration. Never report the shaker's energy as environmental energy.
7. **Earth-related signals.** There is no harvesting experiment for these: the predictions are 1e-13 W and below. At
   most, a check that a 7.83 Hz tuned device gives the same output as a 7.83 Hz device with the magnet locked.

## Deliverable 13: unresolved scientific questions

1. Real guide friction and its variation (flexure fatigue, coating wear); the friction model here is the crudest part.
2. Mutual inductance between neighbouring coils, and whether induced currents couple phases (not computed).
3. Large-amplitude behaviour: the spring stiffens 4–8 % at ±2 mm; collisions with the end magnets at large
   excitation; whether nonlinearity widens the band usefully (QER-X found nonlinear springs widen bandwidth but do not
   lift the ceiling).
4. Mechanisms the linear model leaves out that could change the ranking:
   - frequency up-conversion by impact (a slow mass plucking fast oscillators);
   - bistable (snap-through) springs;
   - non-stationary spectra.
   Team 10 is asked to test these.
5. Finite-element confirmation of the dipole-sum forces, and of coil flux near the magnet faces (the dipole sum
   should be within a few % beyond one radius; unverified).
6. Demagnetisation of facing end magnets at near contact and with heat (a datasheet check is needed).
7. Temperature: NdFeB loses some remanence as it warms (a typical fraction of a percent per 10 °C; unverified here),
   shifting the frequency.
8. Whether the energy cost of retuning (a motor, or a person's time) is worth paying for a given site; see QER-X's
   control-power study (`qerx-control-power` in the hive's backlog).

## Deliverable 14: independent AI criticism

- **The ten think-tank teams.** They are queued in the hive as `ermha-team-1` … `ermha-team-10`. Each writes its own
  hypotheses before reading this report, then states its disagreements with numbers. Team 10, Independent scientific
  criticism, is asked to break this report: equations, unfair comparisons, missing mechanisms, and places where the
  creator's idea is dismissed without examining its evidence.
- **The lead's own list of weak points.** These should be checked first:
  - A single Q for every frequency. Real loss is not purely viscous: friction is Coulomb, and it hurts small
    amplitudes most.
  - The tone ceiling is loose for arrays.
  - The random-input travel check uses 3 × rms rather than a peak distribution.
  - The load optimiser is a coordinate search, which may miss a better joint optimum. Each array result is therefore
    a lower bound on that array's best, and arrays could do slightly better than shown. The conclusions rest on the
    analytic results (1/N, mass-linearity, equal area), which do not depend on the optimiser.
  - Roundy's table is quoted and not re-checked.
  - The air model's rarefaction fit and coefficients are taken from memory of the squeeze-film literature and not
    re-checked.

## Deliverable 15: final recommendation

**The central hypothesis is not supported.** With equal moving mass and equal input, several fixed oscillators at
Earth-related frequencies never harvested more than one oscillator tuned to the best frequency of the real vibration:

| Situation | Arrays compared with one tuned oscillator |
|---|---|
| One tone | 1/N |
| Several tones | A mass-weighted average, so lower |
| A flat spectrum | Equal |
| An unknown frequency | Equal on average |

The Earth-related phenomena are 10 to 20 orders of magnitude too weak to power anything.

**What to build instead, if the creator approves:**
- one oscillator holding all the moving mass;
- an adjustable magnetic gap, the useful part of the original design (about 20 times over a fixed device when the
  frequency is not known in advance);
- one matched coil;
- a vented tube, no vacuum;
- flexure or other rub-free guidance.

It should be aimed at ordinary machine vibration (a compressor, a motor, a vehicle), where microwatts to milliwatts
are available. The first measurement should be the guide friction, because it can decide the outcome on its own.
