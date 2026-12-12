# Experiment: Extraction circuits when harvesting slows the vibration

> **SIMULATION ONLY - not physically validated.** Predictions below come from established models under the listed assumptions. They become evidence only when compared with a real measurement (see Verification).

**Question:** Stage 2 of the research project (docs/lab/research/resonant-energy-recovery.md): the same piezoelectric element as in piezo_extraction.yaml, now on a resonator whose vibration is allowed to drop when energy is taken out. How much of the textbook gain of SECE and SSHI over a plain rectifier is left?

## Inputs

| Input | Value | Std. unc. | Unit | Source |
|---|---|---|---|---|
| mass | 10 | 0.1 | g | illustrative effective mass of a small cantilever |
| stiffness | 987 | 5 | N/m | chosen for a 50 Hz short-circuit resonance |
| mechanical_damping | 0.05 | 0.01 | N*s/m | illustrative; quality factor about 60 |
| drive_force | 7.85 | 0.5 | mN | gives 0.5 mm amplitude at resonance without harvesting, as in stage 1 |
| frequency | 50 | 0.1 | Hz | driving frequency |
| force_factor | 1 | 0.2 | mN/V | same illustrative element as stage 1 |
| clamped_capacitance | 50 | 5 | nF | same illustrative element as stage 1 |
| load_resistance | 100 | 1 | kohm | the plain rectifier's best load at fixed amplitude |
| inversion_factor | 0.8 | 0.05 |  | assumed, as in stage 1 |

## Models (competing hypotheses are all kept)

### Coupled piezoelectric harvester, plain rectifier (harvesting may slow the vibration)

- Equation: `M u'' + c u' + K u + alpha V = F cos(wt);  rectifier -> added stiffness k_e and damping c_e from the first harmonic of V;  u0 = F / |K + k_e - M w^2 + i w (c + c_e)|;  P = V_DC^2 / R`
- Source: Y. C. Shu, I. C. Lien, Smart Mater. Struct. 15, 1499-1512 (2006) doi:10.1088/0964-1726/15/6/001 (plain rectifier); Y. C. Shu, I. C. Lien, W. J. Wu, Smart Mater. Struct. 16, 2253 (2007) doi:10.1088/0964-1726/16/6/028 (SSHI); L. Tang, Y. Yang, Smart Mater. Struct. 20, 085022 (2011) doi:10.1088/0964-1726/20/8/085022 (SECE)
- Assumptions: one vibration mode (single degree of freedom); sinusoidal driving force; first-harmonic balance (motion close to sinusoidal); linear piezoelectric element; ideal diodes and switches; DC side smoothed (large storage capacitor); steady state

| Output | Prediction | Std. unc. (linear / Monte Carlo) | 95 % interval | Unit |
|---|---|---|---|---|
| power | 0.0001049 | 5.126e-05 / 3.833e-05 (non-linear) | 3.351e-05 to 0.0001781 | W |
| displacement_amplitude | 0.0003239 | 9.476e-05 / 7.623e-05 (non-linear) | 0.0001858 to 0.0004767 | m |
| input_power | 0.0003638 | 0.000175 / 0.0001139 (non-linear) | 0.0001465 to 0.000561 | W |
| efficiency | 0.2884 | 0.09405 / 0.09969 | 0.1185 to 0.49 | 1 |
| coupling_strength | 2.546 | 1.167 / 1.423 (non-linear) | 0.848 to 6.098 | 1 |
| source_limit | 0.0001541 | 3.653e-05 / 3.975e-05 | 0.0001024 to 0.0002482 | W |
| dc_voltage | 3.239 | 0.7913 / 0.6364 (non-linear) | 1.823 to 4.18 | V |

Checks:
- [PASS] (numerical) first-harmonic approximation holds (full time-domain simulation agrees within 3 %): simulated 0.0001043 W vs 0.0001049 W (0.64 %) after 77 cycles; fails when the motion is far from sinusoidal (heavy damping, strong coupling off resonance)
- [PASS] (conservation) energy conserved (work in = mechanical loss + harvested + switching loss + stored change): relative residual 2.4e-03 (the rectifier clamp is booked once per time step, so a residual near 1e-3 is expected)
- [PASS] (conservation) below the source's available power F^2/(8c): 0.0001049 W vs at most 0.0001541 W
- [NOT CHECKABLE] (assumption) ideal diodes and switches: not checkable from inputs: real diodes drop 0.2-0.7 V and real switches lose energy, which matters most at low voltage

Sensitivity (power): share of variance - mass 47 %, mechanical_damping 23 %, stiffness 12 %, frequency 7 %, drive_force 7 %, force_factor 2 %, clamped_capacitance 1 %

### Coupled piezoelectric harvester, synchronous electric charge extraction (SECE)

- Equation: `k_e = alpha^2 / C0;  c_e = 4 alpha^2 / (pi C0 w);  u0 = F / |K + k_e - M w^2 + i w (c + c_e)|;  P = c_e w^2 u0^2 / 2`
- Source: Y. C. Shu, I. C. Lien, Smart Mater. Struct. 15, 1499-1512 (2006) doi:10.1088/0964-1726/15/6/001 (plain rectifier); Y. C. Shu, I. C. Lien, W. J. Wu, Smart Mater. Struct. 16, 2253 (2007) doi:10.1088/0964-1726/16/6/028 (SSHI); L. Tang, Y. Yang, Smart Mater. Struct. 20, 085022 (2011) doi:10.1088/0964-1726/20/8/085022 (SECE)
- Assumptions: one vibration mode (single degree of freedom); sinusoidal driving force; first-harmonic balance (motion close to sinusoidal); linear piezoelectric element; ideal diodes and switches; DC side smoothed (large storage capacitor); steady state; extraction converter lossless

| Output | Prediction | Std. unc. (linear / Monte Carlo) | 95 % interval | Unit |
|---|---|---|---|---|
| power | 0.0001176 | 3.844e-05 / 3.486e-05 | 5.666e-05 to 0.0001984 | W |
| displacement_amplitude | 0.0001715 | 5.468e-05 / 5.988e-05 | 8.996e-05 to 0.0003321 | m |
| input_power | 0.0001902 | 7.802e-05 / 8.286e-05 | 8.729e-05 to 0.0003978 | W |
| efficiency | 0.6185 | 0.1081 / 0.114 | 0.3375 to 0.7708 | 1 |
| coupling_strength | 2.546 | 1.167 / 1.405 (non-linear) | 0.8031 to 5.242 | 1 |
| source_limit | 0.0001541 | 3.653e-05 / 5.576e-05 (non-linear) | 0.0001096 to 0.000244 | W |
| peak_voltage | 6.86 | 1.131 / 1.016 (non-linear) | 4.771 to 8.776 | V |

Checks:
- [PASS] (numerical) first-harmonic approximation holds (full time-domain simulation agrees within 3 %): simulated 0.0001175 W vs 0.0001176 W (0.16 %) after 27 cycles; fails when the motion is far from sinusoidal (heavy damping, strong coupling off resonance)
- [PASS] (conservation) energy conserved (work in = mechanical loss + harvested + switching loss + stored change): relative residual 5.9e-06 (the rectifier clamp is booked once per time step, so a residual near 1e-3 is expected)
- [PASS] (conservation) below the source's available power F^2/(8c): 0.0001176 W vs at most 0.0001541 W
- [NOT CHECKABLE] (assumption) ideal diodes and switches: not checkable from inputs: real diodes drop 0.2-0.7 V and real switches lose energy, which matters most at low voltage

Sensitivity (power): share of variance - mass 33 %, force_factor 22 %, drive_force 15 %, mechanical_damping 14 %, stiffness 9 %, frequency 5 %, clamped_capacitance 1 %

### Coupled piezoelectric harvester, parallel SSHI **(preferred)**

- Equation: `as the plain rectifier, with the voltage inverted (V -> -gamma V) at each displacement extreme`
- Source: Y. C. Shu, I. C. Lien, Smart Mater. Struct. 15, 1499-1512 (2006) doi:10.1088/0964-1726/15/6/001 (plain rectifier); Y. C. Shu, I. C. Lien, W. J. Wu, Smart Mater. Struct. 16, 2253 (2007) doi:10.1088/0964-1726/16/6/028 (SSHI); L. Tang, Y. Yang, Smart Mater. Struct. 20, 085022 (2011) doi:10.1088/0964-1726/20/8/085022 (SECE)
- Assumptions: one vibration mode (single degree of freedom); sinusoidal driving force; first-harmonic balance (motion close to sinusoidal); linear piezoelectric element; ideal diodes and switches; DC side smoothed (large storage capacitor); steady state

| Output | Prediction | Std. unc. (linear / Monte Carlo) | 95 % interval | Unit |
|---|---|---|---|---|
| power | 0.0001363 | 3.008e-05 / 3.238e-05 | 6.817e-05 to 0.0001961 | W |
| displacement_amplitude | 0.0002031 | 5.273e-05 / 5.206e-05 | 0.0001255 to 0.000334 | m |
| input_power | 0.0002503 | 7.071e-05 / 6.872e-05 | 0.0001306 to 0.0004092 | W |
| efficiency | 0.5445 | 0.1005 / 0.09839 | 0.3367 to 0.6883 | 1 |
| coupling_strength | 2.546 | 1.167 / 1.141 | 0.9114 to 5.241 | 1 |
| source_limit | 0.0001541 | 3.653e-05 / 3.935e-05 | 0.000101 to 0.0002412 | W |
| dc_voltage | 3.692 | 0.4076 / 0.4583 (non-linear) | 2.616 to 4.441 | V |

Checks:
- [PASS] (numerical) first-harmonic approximation holds (full time-domain simulation agrees within 3 %): simulated 0.0001354 W vs 0.0001363 W (0.69 %) after 77 cycles; fails when the motion is far from sinusoidal (heavy damping, strong coupling off resonance)
- [PASS] (conservation) energy conserved (work in = mechanical loss + harvested + switching loss + stored change): relative residual 2.6e-03 (the rectifier clamp is booked once per time step, so a residual near 1e-3 is expected)
- [PASS] (conservation) below the source's available power F^2/(8c): 0.0001363 W vs at most 0.0001541 W
- [NOT CHECKABLE] (assumption) ideal diodes and switches: not checkable from inputs: real diodes drop 0.2-0.7 V and real switches lose energy, which matters most at low voltage

Sensitivity (power): share of variance - mechanical_damping 54 %, drive_force 33 %, force_factor 12 %

## Model disagreement

- coupling_strength: piezo_coupled_standard 2.546, piezo_coupled_sece 2.546, piezo_coupled_sshi_parallel 2.546; spread 0.00 % - within input uncertainty
- displacement_amplitude: piezo_coupled_standard 0.0003239, piezo_coupled_sece 0.0001715, piezo_coupled_sshi_parallel 0.0002031; spread 47.06 % - within input uncertainty
- efficiency: piezo_coupled_standard 0.2884, piezo_coupled_sece 0.6185, piezo_coupled_sshi_parallel 0.5445; spread 53.37 % - within input uncertainty
- input_power: piezo_coupled_standard 0.0003638, piezo_coupled_sece 0.0001902, piezo_coupled_sshi_parallel 0.0002503; spread 47.72 % - within input uncertainty
- power: piezo_coupled_standard 0.0001049, piezo_coupled_sece 0.0001176, piezo_coupled_sshi_parallel 0.0001363; spread 23.02 % - within input uncertainty
- source_limit: piezo_coupled_standard 0.0001541, piezo_coupled_sece 0.0001541, piezo_coupled_sshi_parallel 0.0001541; spread 0.00 % - within input uncertainty

## Alternative configurations

| frequency | power | displacement_amplitude | efficiency | valid |
|---|---|---|---|---|
| 46 | 7.14e-06 | 5.015e-05 | 0.5499 | True |
| 47 | 1.236e-05 | 6.47e-05 | 0.5486 | True |
| 48 | 2.52e-05 | 9.062e-05 | 0.5472 | True |
| 49 | 6.47e-05 | 0.0001425 | 0.5459 | True |
| 50 | 0.0001363 | 0.0002031 | 0.5445 | True |
| 51 | 6.885e-05 | 0.0001417 | 0.5432 | True |
| 52 | 2.754e-05 | 8.809e-05 | 0.5419 | True |
| 53 | 1.388e-05 | 6.147e-05 | 0.5406 | True |
| 54 | 8.255e-06 | 4.661e-05 | 0.5392 | True |
| 55 | 5.462e-06 | 3.729e-05 | 0.5379 | True |
| 56 | 3.885e-06 | 3.094e-05 | 0.5366 | True |

## Optimisation

- max power: load_resistance = 58.95 kohm gives 0.0001458 (model piezo_coupled_sshi_parallel; golden-section search)

## Missing experimental variables

- ideal diodes and switches (piezo_coupled_standard): not checkable from inputs: real diodes drop 0.2-0.7 V and real switches lose energy, which matters most at low voltage
- ideal diodes and switches (piezo_coupled_sece): not checkable from inputs: real diodes drop 0.2-0.7 V and real switches lose energy, which matters most at low voltage
- ideal diodes and switches (piezo_coupled_sshi_parallel): not checkable from inputs: real diodes drop 0.2-0.7 V and real switches lose energy, which matters most at low voltage
- anything outside the listed assumptions (e.g. wind, spin, temperature drift) is not modelled

## Verification procedure

1. Measure every input in the table with a stated uncertainty; replace handbook values with measured ones.
2. Repeat the measurement of the predicted output at least 5 times; report mean and standard error.
3. Record the result with `python -m lab validate <experiment> --measured name=value+-unc unit`.
4. |z| < 2: consistent; 2-3: tension (re-check inputs); > 3: the model or the setup is wrong for this case.
