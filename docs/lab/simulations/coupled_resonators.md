# Experiment: One resonator or two coupled resonators for harvesting

> **SIMULATION ONLY - not physically validated.** Predictions below come from established models under the listed assumptions. They become evidence only when compared with a real measurement (see Verification).

**Question:** Does adding a second, coupled resonator turn more of the input into electricity, or does it only widen the band of frequencies that can be harvested? (Research project: docs/lab/research/resonant-energy-recovery.md)

## Inputs

| Input | Value | Std. unc. | Unit | Source |
|---|---|---|---|---|
| mass | 10 | 0.1 | g | illustrative proof mass |
| stiffness | 987 | 5 | N/m | chosen for a 50 Hz natural frequency (k = m (2 pi 50)^2) |
| mechanical_damping | 0.02 | 0.004 | N*s/m | illustrative, Q about 160 without harvesting |
| electrical_damping | 0.02 | 0.004 | N*s/m | matched to the mechanical damping (Williams & Yates 1996 optimum) |
| drive_force | 0.01 | 0.001 | N | illustrative |
| frequency | 50 | 0.1 | Hz | driving frequency |
| second_mass | 10 | 0.1 | g | identical second resonator |
| second_stiffness | 987 | 5 | N/m | identical second resonator |
| coupling_stiffness | 50 | 5 | N/m | illustrative magnetic coupling, about 5 % of the spring |

## Models (competing hypotheses are all kept)

### One resonator with a harvesting damper

- Equation: `m x'' + (c_m + c_e) x' + k x = F cos(w t);  P_h = c_e w^2 |X|^2 / 2;  efficiency = c_e / (c_m + c_e)`
- Source: C. B. Williams, R. B. Yates, Sensors and Actuators A 52, 8-11 (1996): maximum power when electrical damping equals mechanical damping; Thomson & Dahleh, Theory of Vibration with Applications, 5th ed., ch. 3 (forced damped vibration)
- Assumptions: linear springs and viscous damping; harvesting transducer modelled as a viscous damper (electromagnetic with a resistive load); sinusoidal force on the first resonator; steady state

| Output | Prediction | Std. unc. (linear / Monte Carlo) | 95 % interval | Unit |
|---|---|---|---|---|
| harvested_power | 0.000625 | 0.0001768 / 0.0002115 (non-linear) | 0.0001211 to 0.0008914 | W |
| input_power | 0.00125 | 0.0003062 / 0.0004166 (non-linear) | 0.0002722 to 0.00181 | W |
| efficiency | 0.5 | 0.07071 / 0.07904 (non-linear) | 0.3334 to 0.6389 | 1 |
| amplitude | 0.0007958 | 0.0001378 / 0.0001856 (non-linear) | 0.0003726 to 0.001098 | m |
| mode_frequency_1 | 50 | 0.2803 / 0.2732 | 49.49 to 50.56 | Hz |

Checks:
- [PASS] (conservation) energy conserved (work in = harvested + mechanical loss + stored change): relative residual 2.3e-10
- [PASS] (numerical) steady state matches integration of the equations of motion: harvested power differs by 1.6e-09, motion after 5 cycles by 1.4e-08 of the amplitude
- [PASS] (conservation) below the source's available power F^2/(8c): 0.000625 W vs at most 0.000625 W
- [NOT CHECKABLE] (assumption) linear springs (no magnetic nonlinearity, so no internal resonance): not checkable from inputs: magnet-coupled resonators are nonlinear; 1:1 and 2:1 internal resonance (Sensors 22, 7657, 2022) needs a nonlinear model, not built yet

Sensitivity (harvested_power): share of variance - mechanical_damping 50 %, drive_force 50 %

### Two coupled resonators, each with a harvesting damper **(preferred)**

- Equation: `M x'' + C x' + K x = F;  K = [[k1 + kc, -kc], [-kc, k2 + kc]];  P_h = c_e w^2 (|X1|^2 + |X2|^2) / 2`
- Source: Thomson & Dahleh, Theory of Vibration with Applications, 5th ed., ch. 5 (two degrees of freedom); C. B. Williams, R. B. Yates, Sensors and Actuators A 52, 8-11 (1996): maximum power when electrical damping equals mechanical damping
- Assumptions: linear springs and viscous damping; harvesting transducer modelled as a viscous damper (electromagnetic with a resistive load); sinusoidal force on the first resonator; steady state; same mechanical and electrical damping on both resonators

| Output | Prediction | Std. unc. (linear / Monte Carlo) | 95 % interval | Unit |
|---|---|---|---|---|
| harvested_power | 0.0003174 | 0.0001013 / 9.883e-05 | 0.0001027 to 0.0004603 | W |
| input_power | 0.0006347 | 0.0001816 / 0.0002004 (non-linear) | 0.0002071 to 0.0009649 | W |
| efficiency | 0.5 | 0.07071 / 0.07361 | 0.3397 to 0.6358 | 1 |
| amplitude | 0.0004071 | 9.657e-05 / 9.971e-05 | 0.0001957 to 0.0005615 | m |
| mode_frequency_1 | 50 | 0.1982 / 0.2045 | 49.61 to 50.36 | Hz |
| amplitude_2 | 0.0003948 | 7.687e-05 / 8.411e-05 | 0.0002076 to 0.0005335 | m |
| mode_frequency_2 | 52.47 | 0.3162 / 0.3133 | 51.93 to 53.15 | Hz |

Checks:
- [PASS] (conservation) energy conserved (work in = harvested + mechanical loss + stored change): relative residual 2.2e-10
- [PASS] (numerical) steady state matches integration of the equations of motion: harvested power differs by 1.5e-09, motion after 5 cycles by 1.5e-08 of the amplitude
- [NOT CHECKABLE] (assumption) linear springs (no magnetic nonlinearity, so no internal resonance): not checkable from inputs: magnet-coupled resonators are nonlinear; 1:1 and 2:1 internal resonance (Sensors 22, 7657, 2022) needs a nonlinear model, not built yet

Sensitivity (harvested_power): share of variance - drive_force 39 %, mechanical_damping 38 %, mass 9 %, second_mass 9 %, stiffness 2 %, second_stiffness 2 %

## Model disagreement

- amplitude: resonator_single_harvest 0.0007958, resonators_coupled_harvest 0.0004071; spread 48.85 % - within input uncertainty
- efficiency: resonator_single_harvest 0.5, resonators_coupled_harvest 0.5; spread 0.00 % - within input uncertainty
- harvested_power: resonator_single_harvest 0.000625, resonators_coupled_harvest 0.0003174; spread 49.22 % - within input uncertainty
- input_power: resonator_single_harvest 0.00125, resonators_coupled_harvest 0.0006347; spread 49.22 % - within input uncertainty
- mode_frequency_1: resonator_single_harvest 50, resonators_coupled_harvest 50; spread 0.00 % - within input uncertainty

## Alternative configurations

| frequency | harvested_power | efficiency | input_power | valid |
|---|---|---|---|---|
| 46 | 2.465e-06 | 0.5 | 4.931e-06 | True |
| 47 | 4.211e-06 | 0.5 | 8.422e-06 | True |
| 48 | 8.855e-06 | 0.5 | 1.771e-05 | True |
| 49 | 3.066e-05 | 0.5 | 6.131e-05 | True |
| 50 | 0.0003174 | 0.5 | 0.0006347 | True |
| 51 | 4.285e-05 | 0.5 | 8.57e-05 | True |
| 52 | 0.0001051 | 0.5 | 0.0002103 | True |
| 53 | 8.757e-05 | 0.5 | 0.0001751 | True |
| 54 | 1.548e-05 | 0.5 | 3.095e-05 | True |
| 55 | 6.489e-06 | 0.5 | 1.298e-05 | True |
| 56 | 3.667e-06 | 0.5 | 7.335e-06 | True |

## Missing experimental variables

- linear springs (no magnetic nonlinearity, so no internal resonance) (resonator_single_harvest): not checkable from inputs: magnet-coupled resonators are nonlinear; 1:1 and 2:1 internal resonance (Sensors 22, 7657, 2022) needs a nonlinear model, not built yet
- linear springs (no magnetic nonlinearity, so no internal resonance) (resonators_coupled_harvest): not checkable from inputs: magnet-coupled resonators are nonlinear; 1:1 and 2:1 internal resonance (Sensors 22, 7657, 2022) needs a nonlinear model, not built yet
- anything outside the listed assumptions (e.g. wind, spin, temperature drift) is not modelled

## Verification procedure

1. Measure every input in the table with a stated uncertainty; replace handbook values with measured ones.
2. Repeat the measurement of the predicted output at least 5 times; report mean and standard error.
3. Record the result with `python -m lab validate <experiment> --measured name=value+-unc unit`.
4. |z| < 2: consistent; 2-3: tension (re-check inputs); > 3: the model or the setup is wrong for this case.
