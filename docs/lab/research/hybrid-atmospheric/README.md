# Hybrid atmospheric collector + resonant (Tesla-style) transmitter

The creator's request, word for word, is in `REQUEST.md`. The pre-registered hypotheses HA-H1 … HA-H5 and every
decision are in `decision-ledger.md`. This page is the first-pass physics (13 December 2026).

| What | Where |
|---|---|
| Models | `lab/hybrid_atmos/model.py`: a linear circuit solver with energy accounting, collector, coupling, storage and radio-link formulas |
| Rerun everything | `python -m lab.hybrid_atmos` (about a second) |
| Raw numbers | `results/first-pass.json` |
| Tests | `tests/test_hybrid_atmos.py` |

**Nothing here was measured; everything is a calculation.** Nothing is to be built, bought or put outdoors without
the creator's explicit approval. An elevated conductor attracts lightning; see Safety below.

Labels: [verified] = checked this session against the named source; [unverified] = a textbook value not checked;
[derived] = calculated from the verified values.

## The answer in plain words

- **The air does carry free electricity, but very little.**

  | Collector | Power at best |
  |---|---|
  | A 1 m metal ball on a 30 m mast | about 0.7 µW (millionths of a watt) |
  | The same ball on a 100 m mast | about 7.5 µW |
  | A 100 m wire strung 10 m up | about 0.4 µW |

  A solar panel on the same patch of ground gets hundreds of millions of times more. Thunderstorms give thousands
  of times more than fair weather, but in dangerous bursts.
- **A resonant (Tesla) circuit raises the voltage; it does not add energy.** In the simulation a 1 V generator puts
  210 V on the terminal. Every joule stored was put in by the generator, which the simulation checks to within a few
  parts per million.
- **The receiver gets the transmitter's energy, and it falls off fast with distance.**

  | Distance | Share of the transmitter's input received |
  |---|---|
  | Within a couple of metres | 50–70 % |
  | 10 m | 0.7 % |
  | 100 m | about a millionth of a percent |

  Beyond about 200 m, radio rules take over: small terminals radiate almost nothing. In all cases tested, the receiver
  never gets more than the transmitter supplied plus what its own collector takes from the air.
- **The two sources can be told apart cleanly.** Atmospheric energy is direct current; the transmitter's is
  high-frequency alternating current. In a linear circuit they simply add: the four-state test (both off, either on,
  both on) separates them exactly.

  There is one real trap: corona at high voltage can turn some of the transmitter's energy into direct current that
  looks like atmospheric harvest. The test is designed to catch it.

## 1. The atmosphere's budget (collector + ground electrode)

**Fair-weather values.**

| Quantity | Value | Label |
|---|---|---|
| Field at ground | 120 V/m | [verified] Wikipedia "Global atmospheric electrical circuit" |
| Current density | about 2 pA per m² | [verified] same article |
| Air conductivity σ = J/E | 1.7e-14 S/m | [derived] |
| Relaxation time ε0/σ | 530 s, about 9 minutes | [derived]: how long the air takes to recharge anything it touches |

**Collector as a source.** An elevated conductor floats at the air's potential, V_oc = E h. A conductor's resistance
to a weakly conducting medium and its capacitance obey R C = ε0/σ: the same geometry factor appears in both. So:
- the internal resistance of any collector is R_int = ε0 / (σ C), with C its self-capacitance;
- the matched power is P_max = (E h)² σ C / (4 ε0).

For a sphere of radius a this becomes π σ a (E h)². This is the textbook resistance 1/(4πσa) of a ball in a
conducting medium; test `test_sphere_collector_matches_the_sphere_in_a_conducting_medium`.

| Collector | Height | Open-circuit V | R_int (Ω) | Matched power | Air volume it must drain |
|---|---|---|---|---|---|
| Sphere, 0.1 m radius | 2 m | 240 V | 4.8e13 | 0.30 nW | 1.6 m³ |
| Sphere, 1 m | 10 m | 1.2 kV | 4.8e12 | 75 nW | 78 m³ |
| Sphere, 1 m | 30 m | 3.6 kV | 4.8e12 | 0.68 µW | 235 m³ |
| Sphere, 1 m | 100 m | 12 kV | 4.8e12 | 7.5 µW | 784 m³ |
| Wire, 100 m long, 2 mm thick | 10 m | 1.2 kV | 9.5e11 | 0.38 µW | 396 m³ |
| Wire, 100 m long, 2 mm thick | 100 m | 12 kV | 1.2e12 | 31 µW | 3,200 m³ |

- **"Air volume it must drain"** is the volume whose natural ion production would sustain the current. It uses about
  10 ion pairs per cm³ per second [unverified]. Without wind, the current falls until such a volume can feed it.
- **The whole Earth.** The global fair-weather current is about 1 kA [derived: 2 pA/m² over 5.1e14 m²]. At an
  ionosphere potential of about 250 kV [unverified], the whole circuit dissipates about 250 MW: **about 0.5 µW per m²
  of ground**. Any field of collectors, averaged over the land it covers, cannot beat that.
- **Storms** raise the field to kilovolts per metre near the ground. Trees and points then go into corona; currents
  and power can be thousands of times larger, in bursts. Storms are not modelled, and nothing would be built for them
  without approval.

## 2. The resonant transmitter and the tuned receiver (simulation)

This is a bench-sized version for simulation only, at 205 kHz:

| Part | Values |
|---|---|
| Primary | 20 µH, tuned |
| Secondary | 20 mH with 40 Ω of wire loss; a 30 pF top terminal (a 0.1 m ball, 2 m up) |
| Coupling | k = 0.15 |
| Ground | Each electrode 30 Ω to the far earth; 5 Ω of earth between them |
| Atmospheric branch | A 100 nF blocking capacitor at each coil's base, with the atmospheric (DC) load across it |
| Generator | 1 V amplitude |

The receiver is a copy of the secondary with its own pickup coil and load. The two terminals couple through their
mutual capacitance above the conducting ground. The air's current source and resistance sit on both terminals, from
§1.

- **The coil shorts DC to ground.** The atmosphere's current cannot reach a load through a resonant coil. A hybrid
  needs a separate DC path: here a blocking capacitor at the coil's base, with the DC load across it, lets the terminal
  sit at the atmospheric potential while the high frequency passes.
- **Ring-up (time-domain check, `ring_up`).** From rest, the stored energy builds over about 50 cycles to 0.65 µJ.
  - The terminal reaches 208.7 V peak, against 209.5 V in the steady-state solution.
  - Energy in = energy lost + energy stored, to 5 parts per million at every cycle.
  - The secondary's Q, including the ground resistance, is 369.
  - The voltage gain comes from storing energy over many cycles, not from creating it.
- **Distance.**

  | Distance | 0.5 m | 1 m | 2 m | 3 m | 5 m | 10 m | 30 m | 100 m |
  |---|---|---|---|---|---|---|---|---|
  | Link efficiency | 71 % | 54 % | 68 % | 50 % | 17 % | 0.72 % | 1.2e-5 | 8.9e-9 |

  - Within a few metres this is strongly coupled resonant transfer, like modern resonant wireless chargers. Below 3 m
    it is over-coupled: the resonance splits, so driving at the single-coil frequency is not optimal and the curve is
    not smooth.
  - Beyond the terminal heights, the ground's image charges turn the coupling into a dipole field. It falls as 1/d³ in
    capacitance and 1/d⁶ in power (test `test_coupling_falls_as_inverse_cube_beyond_the_heights`).
- **Far field** (`radiation_link`). Two short monopoles over a perfect ground (the best case) radiate according to
  their radiation resistance, 160π²(h/λ)².

  | Antennas | Radiation efficiency each | Transfer over 10 km |
  |---|---|---|
  | 2 m terminals at 205 kHz | 7e-5 | 7e-12 |
  | Hypothetical 50 m masts at 150 kHz, 5 Ω loss | 16 % | 6e-5 (6e-7 at 100 km) |

  Real ground adds more loss. This is ordinary low-frequency radio. Nothing in the physics gives a long-distance
  wireless power link through the earth that beats it. That claim about Tesla's design is outside this first pass to
  prove or disprove historically; physically, the receiver is getting the transmitter's radio energy.

## 3. Telling the two sources apart (measurement design)

The four states, all with the receiver and its loads in place:

| State | Transmitter | Atmospheric DC loads | What it measures |
|---|---|---|---|
| a | off | connected | Atmosphere only |
| b | on | connected | Both |
| c | on | open | Transmitter only (the air cannot be switched off: opening the DC loads is what a real test can do) |
| d | off | open | Noise floor |

- **In the model, the outputs add exactly:** b − (a + c) = 4e-17 W, against 10 µW received. They do so because the
  two sources are at different frequencies (DC and 205 kHz) in a linear circuit, and every state's energy balance
  closes.
- **In a real test,** a gap between b and a + c beyond the measurement uncertainty means something nonlinear is
  mixing them. The first suspect is **corona**: at high AC voltage, sharp edges spray ions, and positive and negative
  corona start at different voltages. That rectifies part of the transmitter's power into a DC current, which would
  look like extra "atmospheric harvest" but is the transmitter's energy. Checks:
  - the atmospheric DC must not change with transmitter power (it should not scale with the generator voltage
    squared);
  - it must track the measured air field squared (P ∝ E²h²), logged at the same time with a field mill.
- **Instruments.** The collector is a source of about 1e12–1e13 Ω.
  - An ordinary 10 MΩ multimeter would short it and read about a millionth of the true voltage. The DC branch needs
    an electrometer (input above 1e14 Ω) or a calibrated high-voltage divider of matching impedance.
  - The transmitter's input must be metered at its supply with a true-power meter, not inferred.
- **Repeats and conditions.** Repeat across weather, and log humidity: §4 shows humidity can decide the result. Keep
  every raw file.

## 4. High-voltage storage

The collector charges a capacitor that is emptied into the load each time it reaches half of its steady voltage,
which is the most power a charge-and-dump cycle can give. The collector is a 1 m ball at 30 m (3.6 kV open circuit,
0.68 µW matched).

| Storage | Leakage resistance | Share of the collector's matched power delivered |
|---|---|---|
| Ideal capacitor, no leakage | — | 72 % (= 1/(2 ln 2), the dump cycle's own limit) |
| 10 nF polypropylene film (self-discharge time 1e5 s [unverified, typical]) | 1e13 Ω | 49 % |
| The same, on dry PTFE standoffs (1e14 Ω [unverified]) | 9e12 Ω | 47 % |
| 1 nF high-voltage ceramic (1e3 s [unverified]) | 1e12 Ω | 12.5 % |
| 10 nF film, insulators wet or dirty (1e11 Ω surface [unverified]) | 1e11 Ω | **1.5 %** |

Each 10 nF dump holds 16 mJ and takes about 6 hours to charge. Leakage through damp insulator surfaces, not the
capacitor, is the likely killer outdoors.

## Hypotheses: what the first pass showed

| | Pre-registered | Result |
|---|---|---|
| HA-H1 | Collector power at most about J·A·(E h); below 1 µW per m² of collector for structures under 100 m | **Partly refuted.** The J·A·E·h bound is 10–1,000 times too low for an isolated conductor: it concentrates the field and drains ions from a large volume around it. The right formula is (E h)² σ C/(4ε0). Below about 60 m the "under 1 µW per m²" statement holds (1 m ball at 30 m: 0.2 µW/m² of cross-section); at 100 m it gives 2.4 µW/m². The area-averaged global cap, about 0.5 µW per m² of ground, still stands (ionosphere potential unverified) |
| HA-H2 | A resonant circuit stores; it does not create | **Confirmed**: ring-up balance to 5 ppm; the steady state matches the phasor solution; every state's balance closes |
| HA-H3 | The receiver gets the transmitter's energy; atmosphere below a millionth with watts in | **Confirmed in principle, number corrected.** The output never exceeded the transmitter's input plus the atmosphere. The atmosphere's share depends on distance: 3e-5 at 10 m with this 1.3 mW bench transmitter, 4e-8 if it put in 1 W. At 100 m the receiver's own collector (0.3 nW) gives more than the transmitter (0.01 nW). Both are negligible there |
| HA-H4 | Four states: b = a + c; a is of order HA-H1 | **Confirmed in the model** (gap 4e-17 W). In real hardware, corona can break it, so the test design includes corona checks and an electrometer |
| HA-H5 | Leakage comparable to or larger than the input | **Confirmed for typical parts and damp insulators** (1.5–12.5 % kept). A clean, dry, low-leakage build keeps about half, against 72 % ideal |

## Safety (before any hardware)

- **Lightning.** An elevated conductor connected to ground is a lightning rod. Any outdoor mast or wire needs proper
  lightning protection, designed and installed by a qualified person. That needs the creator's explicit approval, and
  probably local permission.
- **High voltage.** Even in fair weather, a 30 m collector floats at about 3.6 kV. Storage capacitors at kilovolts
  can give dangerous shocks: discharge them before touching, with a grounded discharge stick.
- **Radio interference.** A transmitter at 100–300 kHz, connected to an elevated terminal, is a radio transmitter.
  Operating one may need a licence; check local rules before anything is switched on.
- **Allowed work.** The bench simulation's 1 V input and 210 V terminal is a simulation figure, not a recommendation.
  Physical work, if approved, starts at well under 50 V, indoors, with no elevated terminal.

## Next

1. A hive team critique, task `hybrid-atmos-critique`: try to break this first pass, and check the [unverified]
   numbers.
2. If the creator wants hardware: an indoor, low-voltage resonant-coupling bench (two small coils, a signal
   generator, a true-power meter). It would test the energy accounting and the four-state method without any elevated
   terminal.
3. Optional: a field-mill logger to measure the local fair-weather field and its daily cycle. This is a measurement,
   not a harvest.
