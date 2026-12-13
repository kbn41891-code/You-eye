# Hybrid atmospheric / resonant-transmitter project: decision ledger

Append-only record of hypotheses, evidence and conclusions. Newest last. The creator's request is kept verbatim in
`REQUEST.md`.

## 2026-12-13 — Request received; project opened

The creator asked the hive to investigate a hybrid system with six parts:

1. an atmospheric electrostatic collector;
2. an Earth-ground electrode;
3. a high-Q resonant electrical circuit;
4. a high-voltage energy-storage stage;
5. a tuned receiver;
6. a measurement system that tells environmental energy apart from energy the transmitter supplied.

The request also describes Tesla's Wardenclyffe design: a generator, a primary coil, a resonant secondary coil, an
elevated terminal, a grounding system and a tuned receiving station.

Standing rules apply: no construction and no purchases without the creator's explicit approval. High voltage and
lightning make this the most dangerous project the hive has. Only simulation, paper design and low-voltage bench
models until the creator approves more.

## 2026-12-13 — Pre-registered hypotheses (Claude session), written BEFORE any calculation

- **HA-H1 (the atmosphere's budget).** In fair weather the air carries a downward current of about 1-4 pA per square
  metre, driven by an electric field of about 100-150 V/m at the ground. The whole Earth's fair-weather circuit carries
  about 1 kA at about 250 kV. A collector at height h over area A can take at most about J * A * (E * h). Prediction:
  below 1 µW per square metre of collecting area for any structure under 100 m in fair weather. Under thunderclouds
  the field and the point-discharge currents are thousands of times larger, but they come in bursts and are dangerous.
- **HA-H2 (a resonant circuit stores, it does not create).** A high-Q circuit raises the voltage for a given energy and
  lowers the losses. Every joule it holds was put in by a source: the generator or the atmosphere. Prediction: in every
  simulation, the energy stored plus the energy lost equals the energy supplied, to the solver's accuracy.
- **HA-H3 (Tesla's receiver gets the transmitter's energy).** In the Wardenclyffe arrangement, the receiving station
  takes energy that the transmitter put into the ground and the air. The atmosphere adds the HA-H1 amount at most.
  Prediction: with a transmitter of any useful power (watts or more), the atmosphere's share of what the receiver gets
  is below one part in a million. The received power is always below the transmitter's input power.
- **HA-H4 (telling the sources apart).** Measure four states: (a) transmitter off, collector connected; (b) transmitter
  on, collector connected; (c) transmitter on, collector disconnected; (d) both off (noise floor). The atmospheric
  share is about (a) minus (d), and the transmitter's share is about (c) minus (d). If (b) exceeds (a) plus (c) beyond
  the measurement uncertainty, the model is missing something: look for an error first. The transmitter's input must be
  metered at its supply. Prediction: (b) equals (a) plus (c) within the uncertainty, and (a) is of the order of HA-H1.
- **HA-H5 (storage).** Storing the collector's energy at high voltage in a capacitor loses it through leakage and
  corona. For nanowatt-to-microwatt inputs, a low-leakage capacitor fed through a low-power converter keeps more of it.
  Prediction: at fair-weather currents, leakage of a typical high-voltage capacitor is comparable to or larger than the
  input.

Confidence: HA-H2 and HA-H3 high (energy conservation); HA-H1 high for fair weather (well-measured atmospheric
electricity); HA-H4 and HA-H5 medium.

## 2026-12-13 — First pass run; hypotheses graded (lead)

Models in `lab/hybrid_atmos/`, results in `results/first-pass.json`, report in `README.md`.

**Grades.**
- **HA-H1 partly refuted.** The J·A·E·h bound is 10–1,000 times too low for an isolated conductor. The right matched
  power is (E h)² σ C/(4ε0), from R_int = ε0/(σC). The per-area prediction holds below about 60 m and fails at 100 m
  (2.4 µW per m² of cross-section for a 1 m ball). The area-averaged global cap of about 0.5 µW per m² of ground
  stands; the ionosphere potential in it is unverified.
- **HA-H2 confirmed.** Ring-up balance to 5 ppm; the steady state matches the phasor solution within 0.4 %.
- **HA-H3 confirmed in principle, number corrected.** The receiver's output never exceeded transmitter input plus
  atmosphere. The atmospheric share depends on distance, because the link efficiency falls from 50–70 % within
  2–3 m to 9e-9 at 100 m. At long range the ground images give 1/d⁶ in power, and short monopoles radiate almost
  nothing (2 m terminals at 205 kHz: 7e-5 radiation efficiency).
- **HA-H4 confirmed in the model.** b = a + c to 4e-17 W. Real risk: corona rectification moves transmitter energy into
  the DC branch, so the test design includes corona checks and an electrometer (the collector is a 1e12–1e13 Ω source).
- **HA-H5 confirmed for typical parts and damp insulators** (1.5–12.5 % kept). A clean, dry, low-leakage build keeps
  about half, against the 72 % dump-cycle ideal.

**Design facts found.**
- A resonant coil shorts DC to ground. A hybrid needs a blocking capacitor at the coil's base, with the DC load across
  it.
- "Collector off" in a real test means opening the DC loads, because the air cannot be switched off.

**Decisions.**
- No hardware, no outdoor work and no elevated terminal without the creator's approval; lightning and radio-licence
  checks come first.
- Critique queued as hive task `hybrid-atmos-critique`.
