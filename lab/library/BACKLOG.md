# Model library backlog

Grown by a daily scheduled session (rules: `CONTRIBUTING.md`). Competing pairs preferred.

## Done
- 2026-12-12 (base): pendulums, projectiles, settling, pipe flow, flotation, RC, solenoids, cooling, walls, gases,
  Arrhenius, cantilevers, oscillators, orbits (24 models).
- 2026-12-12 (run 1): column buckling (Euler vs Johnson; AISC C_c = 126.1), counterflow heat exchanger
  (effectiveness-NTU vs arithmetic-mean dT; Incropera Table 11.3), Joule-heated wire (constant R vs linear R(T)
  with runaway; CRC copper resistivity 300/400 K).
- 2026-12-13 (run 2): heat-engine efficiency (Carnot vs Curzon-Ahlborn; their 1975 Table I power plants),
  reflectance (normal incidence vs full Fresnel; 4 % air-glass, Brewster, critical angle), LC vs series RLC
  (f0 = 5.033 kHz for 1 mH / 1 uF; energy balance by RK4).
- 2026-12-18 (run 3): speed of sound (Newton vs Laplace; Cramer 1993: 331.29 m/s at 0 degC), wind turbine power
  (Betz limit vs actuator disc; Cp 16/27, Ct 8/9, Glauert breakdown at a > 0.4), radioactive decay (parent only vs
  Bateman chain; Mo-99/Tc-99m peak ~23 h and ratio ~0.96, Ra-226/Rn-222 ingrowth).

- 2026-12-12 (research project "multi-resonant energy recovery"): piezoelectric extraction circuits (plain
  rectifier vs SECE vs parallel SSHI; Guyomar 2005, Lefeuvre 2006; cycle-by-cycle circuit simulation, weak-coupling
  and source-limit checks), one vs two coupled resonators with a harvesting damper (Williams & Yates 1996 limit,
  normal modes, energy ledger, band-total limit).

- 2026-12-12 (research project, stage 2): strongly coupled piezoelectric harvester for the plain rectifier, SSHI
  and SECE (first-harmonic balance, Shu & Lien 2006, Shu, Lien & Wu 2007, Tang & Yang 2011), checked against a
  full time-domain simulation of structure and circuit; reduces to the fixed-amplitude models at weak coupling.

## Next for the research project (docs/lab/research/resonant-energy-recovery.md), before the list below
- Two magnet-coupled resonators with quadratic coupling (2:1 internal resonance); compare with Sensors 22, 7657
  (2022); competing linear model already exists (`resonators_coupled_harvest`)
- Magnetostrictive transducer with hysteresis loss per cycle (energy lost as heat, not recoverable)

## Next (roughly in order)
- Bernoulli / orifice flow with discharge coefficient (ISO 5167-2 Reader-Harris/Gallagher; needs the standard's
  equation checked against its worked example before use)
- Thermal expansion and constrained thermal stress
- Acoustic Doppler
- Optics: thin lens vs thick lens (lensmaker)
- Otto / Diesel / Rankine cycle efficiency vs real estimates
- Battery discharge: ideal capacity vs Peukert
- Photovoltaic output
- Rocket equation: Tsiolkovsky vs with gravity loss
- Incline friction (static vs kinetic), cyclist drag
- Evaporative cooling (wet-bulb), Henderson-Hasselbalch, colligative properties, coupled oscillators
