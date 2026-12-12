# Experiment: Tennis ball throw

> **SIMULATION ONLY - not physically validated.** Predictions below come from established models under the listed assumptions. They become evidence only when compared with a real measurement (see Verification).

**Question:** How far does a thrown tennis ball land, which launch angle throws it farthest, and does air drag matter?

## Inputs

| Input | Value | Std. unc. | Unit | Source |
|---|---|---|---|---|
| speed | 30 | 1 | m/s | estimate for a strong overhand throw; measure with a radar or video |
| angle | 45 | 2 | deg | estimate |
| height | 1.8 | 0.1 | m | release height, estimate |
| g | 9.807 | 0 | m/s^2 | standard acceleration of gravity, exact by definition (CGPM 1901) |
| mass | 57.7 | 0.5 | g | ITF rules: 56.0-59.4 g |
| radius | 3.35 | 0.05 | cm | ITF rules: diameter 6.54-6.86 cm |
| fluid_density | 1.204 | 0.02 | kg/m^3 | air density: typical handbook value at ~20 degC, 1 atm (CRC Handbook / NIST WebBook); not a measurement of your sample |
| fluid_viscosity | 1.81e-05 | 3e-07 | Pa*s | air viscosity: typical handbook value at ~20 degC, 1 atm (CRC Handbook / NIST WebBook); not a measurement of your sample |
| drag_coefficient | 0.55 | 0.06 |  | new tennis balls ~0.5-0.6 (fuzz raises it above a smooth sphere); Mehta & Pallis, Sports Engineering 4, 177 (2001) |

- Note: fluid_density: handbook value, not a measurement of the actual sample
- Note: fluid_viscosity: handbook value, not a measurement of the actual sample

## Models (competing hypotheses are all kept)

### Projectile without air resistance

- Equation: `x(t) = v cos(a) t;  y(t) = h + v sin(a) t - g t^2 / 2`
- Source: Halliday, Resnick & Walker, Fundamentals of Physics, ch. 4
- Assumptions: no air resistance; uniform gravity; flat ground; no spin or lift

| Output | Prediction | Std. unc. (linear / Monte Carlo) | 95 % interval | Unit |
|---|---|---|---|---|
| range | 93.54 | 6.122 / 6.068 | 81.94 to 105.8 | m |
| flight_time | 4.41 | 0.205 / 0.2059 | 4.018 to 4.819 | s |
| max_height | 24.74 | 2.217 / 2.23 | 20.71 to 29.34 | m |
| impact_speed | 30.58 | 0.9815 / 0.9741 | 28.69 to 32.51 | m/s |

Checks:
- [FAIL] (assumption) drag negligible: with drag the range is 42.24 m; ignoring drag overstates it by 121.4 %

Sensitivity (range): share of variance - speed 100 %

### Projectile with quadratic air drag (sphere) **(preferred)**

- Equation: `m dv/dt = -m g y_hat - (1/2) rho Cd A |v| v;  solved with RK4 + step halving`
- Source: drag equation: Batchelor, An Introduction to Fluid Dynamics (1967); smooth-sphere Cd ~0.47: Hoerner, Fluid-Dynamic Drag (1965)
- Assumptions: sphere, no spin (no Magnus lift); constant Cd (quadratic regime); still air; uniform gravity; flat ground

| Output | Prediction | Std. unc. (linear / Monte Carlo) | 95 % interval | Unit |
|---|---|---|---|---|
| range | 42.24 | 2.782 / 2.956 | 36.9 to 48.72 | m |
| flight_time | 3.485 | 0.1383 / 0.1335 | 3.227 to 3.721 | s |
| max_height | 15.83 | 1.186 / 1.142 | 13.73 to 17.96 | m |
| impact_speed | 16.3 | 0.6396 / 0.675 | 15 to 17.52 | m/s |

Checks:
- [PASS] (assumption) quadratic drag regime (1e3 < Re < 2e5, constant Cd): Reynolds number at launch 1.34e+05; Cd falls sharply above ~2e5 (drag crisis) and the drag becomes linear below ~1
- [PASS] (conservation) energy conserved (KE + PE + drag work): relative residual 3.53e-08
- [PASS] (numerical) integration converged: step-halving error estimate 3.13e-07
- [PASS] (numerical) projectile landed: ground reached within the simulated time

Sensitivity (range): share of variance - drag_coefficient 65 %, speed 25 %, radius 5 %, angle 3 %, fluid_density 2 %

## Model disagreement

- flight_time: projectile_vacuum 4.41, projectile_quadratic_drag 3.485; spread 20.97 % - **larger than the input uncertainty: the choice of model matters here**
- impact_speed: projectile_vacuum 30.58, projectile_quadratic_drag 16.3; spread 46.71 % - **larger than the input uncertainty: the choice of model matters here**
- max_height: projectile_vacuum 24.74, projectile_quadratic_drag 15.83; spread 36.03 % - **larger than the input uncertainty: the choice of model matters here**
- range: projectile_vacuum 93.54, projectile_quadratic_drag 42.24; spread 54.84 % - **larger than the input uncertainty: the choice of model matters here**

## Alternative configurations

| angle | range | flight_time | valid |
|---|---|---|---|
| 20 | 37.17 | 1.991 | True |
| 25 | 40.11 | 2.327 | True |
| 30 | 42.04 | 2.645 | True |
| 35 | 43.01 | 2.944 | True |
| 40 | 43.06 | 3.225 | True |
| 45 | 42.24 | 3.485 | True |
| 50 | 40.57 | 3.724 | True |
| 55 | 38.07 | 3.942 | True |
| 60 | 34.76 | 4.136 | True |

## Optimisation

- max range: angle = 37.82 deg gives 43.15 (model projectile_quadratic_drag; golden-section search)

## Missing experimental variables

- none identified by the models' checks
- anything outside the listed assumptions (e.g. wind, spin, temperature drift) is not modelled

## Verification procedure

1. Measure every input in the table with a stated uncertainty; replace handbook values with measured ones.
2. Repeat the measurement of the predicted output at least 5 times; report mean and standard error.
3. Record the result with `python -m lab validate <experiment> --measured name=value+-unc unit`.
4. |z| < 2: consistent; 2-3: tension (re-check inputs); > 3: the model or the setup is wrong for this case.
