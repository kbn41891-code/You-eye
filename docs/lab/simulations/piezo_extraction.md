# Experiment: Piezoelectric extraction circuits compared

> **SIMULATION ONLY - not physically validated.** Predictions below come from established models under the listed assumptions. They become evidence only when compared with a real measurement (see Verification).

**Question:** For one vibrating piezoelectric element, how much power do a plain rectifier, SECE and parallel SSHI deliver, and do their textbook gains survive once harvesting starts to damp the vibration? (Research project: docs/lab/research/resonant-energy-recovery.md)

## Inputs

| Input | Value | Std. unc. | Unit | Source |
|---|---|---|---|---|
| force_factor | 1 | 0.2 | mN/V | illustrative small PZT cantilever (order of magnitude, not a specific device) |
| clamped_capacitance | 50 | 5 | nF | illustrative, same element |
| displacement_amplitude | 0.5 | 0.05 | mm | illustrative tip amplitude |
| frequency | 50 | 0.5 | Hz | mains-frequency vibration |
| load_resistance | 330 | 3 | kohm | chosen load |
| inversion_factor | 0.8 | 0.05 |  | assumed; set by the switching inductor's quality factor Q_I, gamma = exp(-pi / (2 Q_I)) (Guyomar et al. 2005): 0.8 means Q_I about 7 |
| mechanical_damping | 0.5 | 0.1 | N*s/m | illustrative structural damping |
| drive_force | 0.08 | 0.01 | N | the force that gives this amplitude at resonance without harvesting: F = c w u_M |

## Models (competing hypotheses are all kept)

### Piezoelectric harvester with a plain rectifier **(preferred)**

- Equation: `V_DC = 2 R alpha w u_M / (pi + 2 R C0 w);  P = V_DC^2 / R;  P_max = alpha^2 w u_M^2 / (2 pi C0) at R = pi / (2 C0 w)`
- Source: D. Guyomar, A. Badel, E. Lefeuvre, C. Richard, IEEE Trans. UFFC 52(4), 584-595 (2005) doi:10.1109/TUFFC.2005.1428041; E. Lefeuvre, A. Badel, C. Richard, L. Petit, D. Guyomar, Sensors and Actuators A 126, 405-416 (2006) doi:10.1016/j.sna.2005.10.043
- Assumptions: displacement amplitude fixed (not reduced by harvesting: weak coupling); sinusoidal vibration; ideal diodes and switches (no forward voltage drop); linear piezoelectric element (alpha, C0); steady state; switching exactly at the displacement extremes

| Output | Prediction | Std. unc. (linear / Monte Carlo) | 95 % interval | Unit |
|---|---|---|---|---|
| power | 0.0001785 | 8.44e-05 / 8.551e-05 | 7.115e-05 to 0.0003964 | W |
| dc_voltage | 7.674 | 1.814 / 1.748 | 4.805 to 11.43 | V |
| optimal_load | 1e+05 | 1.005e+04 / 1.028e+04 | 8.587e+04 to 1.196e+05 | ohm |
| max_power | 0.00025 | 0.0001146 / 0.0001144 | 0.0001018 to 0.0005377 | W |
| mechanical_power_drawn | 0.0001785 | 8.44e-05 / 8.551e-05 | 7.115e-05 to 0.0003964 | W |

Checks:
- [PASS] (numerical) closed form matches cycle-by-cycle circuit simulation: simulated 0.0001785 W vs formula 0.0001785 W (0.00 %)
- [PASS] (conservation) energy conserved (mechanical work = harvested + switching loss): work done by the vibration 0.0001785 W, harvested plus inversion loss 0.0001785 W
- [PASS] (assumption) weak coupling: harvesting does not reduce the vibration (added damping < 10 % of the structure's): the electronics add damping 0.0145 N*s/m vs mechanical 0.5 N*s/m; above about 10 % the amplitude drops and the gains over the plain rectifier shrink or reverse
- [PASS] (conservation) below the source's available power F^2/(8c): 0.0001785 W vs at most 0.0016 W from this source at resonance: a result above it means the fixed-amplitude assumption cannot hold

Sensitivity (power): share of variance - force_factor 72 %, displacement_amplitude 18 %, clamped_capacitance 11 %

### Piezoelectric harvester with synchronous electric charge extraction (SECE)

- Equation: `all charge extracted at each displacement extreme;  P = 2 alpha^2 w u_M^2 / (pi C0)  (4 x the plain rectifier's maximum, independent of the load)`
- Source: D. Guyomar, A. Badel, E. Lefeuvre, C. Richard, IEEE Trans. UFFC 52(4), 584-595 (2005) doi:10.1109/TUFFC.2005.1428041; E. Lefeuvre, A. Badel, C. Richard, L. Petit, D. Guyomar, Sensors and Actuators A 126, 405-416 (2006) doi:10.1016/j.sna.2005.10.043
- Assumptions: displacement amplitude fixed (not reduced by harvesting: weak coupling); sinusoidal vibration; ideal diodes and switches (no forward voltage drop); linear piezoelectric element (alpha, C0); steady state; switching exactly at the displacement extremes; extraction converter lossless

| Output | Prediction | Std. unc. (linear / Monte Carlo) | 95 % interval | Unit |
|---|---|---|---|---|
| power | 0.001 | 0.0004584 / 0.0005283 (non-linear) | 0.0003138 to 0.00228 | W |
| peak_voltage | 20 | 4.899 / 5.486 (non-linear) | 10.72 to 31.34 | V |
| max_power | 0.001 | 0.0004584 / 0.0005283 (non-linear) | 0.0003138 to 0.00228 | W |
| mechanical_power_drawn | 0.001 | 0.0004584 / 0.0005283 (non-linear) | 0.0003138 to 0.00228 | W |

Checks:
- [PASS] (numerical) closed form matches cycle-by-cycle circuit simulation: simulated 0.001 W vs formula 0.001 W (0.00 %)
- [PASS] (conservation) energy conserved (mechanical work = harvested + switching loss): work done by the vibration 0.001 W, harvested plus inversion loss 0.001 W
- [FAIL] (assumption) weak coupling: harvesting does not reduce the vibration (added damping < 10 % of the structure's): the electronics add damping 0.0811 N*s/m vs mechanical 0.5 N*s/m; above about 10 % the amplitude drops and the gains over the plain rectifier shrink or reverse
- [PASS] (conservation) below the source's available power F^2/(8c): 0.001 W vs at most 0.0016 W from this source at resonance: a result above it means the fixed-amplitude assumption cannot hold

Sensitivity (power): share of variance - force_factor 76 %, displacement_amplitude 19 %, clamped_capacitance 5 %

### Piezoelectric harvester with parallel synchronized switch harvesting on inductor (SSHI)

- Equation: `voltage inverted (V -> -gamma V) at each displacement extreme;  V_DC = 2 R alpha w u_M / (pi + R C0 w (1 - gamma));  P_max = alpha^2 w u_M^2 / (pi C0 (1 - gamma))  (2 / (1 - gamma) x the plain rectifier's)`
- Source: D. Guyomar, A. Badel, E. Lefeuvre, C. Richard, IEEE Trans. UFFC 52(4), 584-595 (2005) doi:10.1109/TUFFC.2005.1428041; E. Lefeuvre, A. Badel, C. Richard, L. Petit, D. Guyomar, Sensors and Actuators A 126, 405-416 (2006) doi:10.1016/j.sna.2005.10.043
- Assumptions: displacement amplitude fixed (not reduced by harvesting: weak coupling); sinusoidal vibration; ideal diodes and switches (no forward voltage drop); linear piezoelectric element (alpha, C0); steady state; switching exactly at the displacement extremes

| Output | Prediction | Std. unc. (linear / Monte Carlo) | 95 % interval | Unit |
|---|---|---|---|---|
| power | 0.001866 | 0.0008712 / 0.0008333 | 0.0006528 to 0.003785 | W |
| dc_voltage | 24.81 | 5.796 / 5.547 | 14.65 to 35.5 | V |
| optimal_load | 1e+06 | 2.694e+05 / 3.218e+05 (non-linear) | 6.617e+05 to 1.653e+06 | ohm |
| max_power | 0.0025 | 0.001305 / 0.001366 | 0.0008016 to 0.005677 | W |
| mechanical_power_drawn | 0.00242 | 0.001099 / 0.001049 | 0.0008208 to 0.00486 | W |

Checks:
- [PASS] (numerical) closed form matches cycle-by-cycle circuit simulation: simulated 0.001866 W vs formula 0.001866 W (0.00 %)
- [PASS] (conservation) energy conserved (mechanical work = harvested + switching loss): work done by the vibration 0.00242 W, harvested plus inversion loss 0.00242 W
- [FAIL] (assumption) weak coupling: harvesting does not reduce the vibration (added damping < 10 % of the structure's): the electronics add damping 0.196 N*s/m vs mechanical 0.5 N*s/m; above about 10 % the amplitude drops and the gains over the plain rectifier shrink or reverse
- [FAIL] (conservation) below the source's available power F^2/(8c): 0.001866 W vs at most 0.0016 W from this source at resonance: a result above it means the fixed-amplitude assumption cannot hold

Sensitivity (power): share of variance - force_factor 73 %, displacement_amplitude 18 %, inversion_factor 7 %, clamped_capacitance 1 %

## Model disagreement

- max_power: piezo_standard 0.00025, piezo_sece 0.001, piezo_sshi_parallel 0.0025; spread 90.00 % - within input uncertainty
- mechanical_power_drawn: piezo_standard 0.0001785, piezo_sece 0.001, piezo_sshi_parallel 0.00242; spread 92.62 % - within input uncertainty
- power: piezo_standard 0.0001785, piezo_sece 0.001, piezo_sshi_parallel 0.001866; spread 90.43 % - within input uncertainty

## Alternative configurations

| load_resistance | power | dc_voltage | valid |
|---|---|---|---|
| 50 | 0.0002222 | 3.333 | True |
| 300 | 0.0001875 | 7.5 | True |
| 550 | 0.0001302 | 8.462 | True |
| 800 | 9.877e-05 | 8.889 | True |
| 1050 | 7.94e-05 | 9.13 | True |
| 1300 | 6.633e-05 | 9.286 | True |
| 1550 | 5.693e-05 | 9.394 | True |
| 1800 | 4.986e-05 | 9.474 | True |
| 2050 | 4.435e-05 | 9.535 | True |

## Optimisation

- max power: load_resistance = 100 kohm gives 0.00025 (model piezo_standard; golden-section search)

## Missing experimental variables

- none identified by the models' checks
- anything outside the listed assumptions (e.g. wind, spin, temperature drift) is not modelled

## Verification procedure

1. Measure every input in the table with a stated uncertainty; replace handbook values with measured ones.
2. Repeat the measurement of the predicted output at least 5 times; report mean and standard error.
3. Record the result with `python -m lab validate <experiment> --measured name=value+-unc unit`.
4. |z| < 2: consistent; 2-3: tension (re-check inputs); > 3: the model or the setup is wrong for this case.
