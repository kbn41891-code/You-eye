# ERMHA: Earth-Resonant Multi-stage Magnetic Harvesting Array

The creator's research directive, word for word, is in `DIRECTIVE.md`. The question it asks: can several magnets,
each tuned to a different Earth-related frequency, together harvest more energy than one optimised magnet oscillator?

| File | What it holds |
|---|---|
| `DIRECTIVE.md` | The directive, verbatim |
| `decision-ledger.md` | Every decision, and the lead's hypotheses E-H1 … E-H11, written before any calculation |
| `FEASIBILITY.md` | The first-pass report: all 15 deliverables at first-pass depth, and each hypothesis graded |
| `results/first-pass.json` | Raw numbers from every study |
| `lab/ermha/model.py` | The models: oscillator arrays with energy balance, magnet forces, coils, air, friction |
| `lab/ermha/__main__.py` | `python -m lab.ermha` reruns everything (under 10 s) and rewrites the JSON |
| `tests/test_ermha.py` | Energy conservation, the ceiling, and the textbook limits the models must meet |

## Status (13 December 2026)

**First pass done.** Short answer: no. With the same moving mass and the same input, several fixed oscillators never
beat one oscillator tuned to the real vibration. The Earth-related frequencies give 1e-13 W or less.

The useful part of the idea is adjustable tuning: about 20 times a fixed device when the frequency is not known in
advance. The biggest practical risk is new: the magnet rubs on its tube, a consequence of Earnshaw's theorem, and that
friction can stop it moving.

**Next.**
1. The ten think-tank teams (hive tasks `ermha-team-1` … `ermha-team-10`) write independent hypotheses and criticism.
2. Team 10 tries to break the first pass.
3. Only the configurations that survive get finite-element or time-domain simulation.

A bench prototype is recommended in the report, for the creator's approval only. Nothing is bought or built without it.
