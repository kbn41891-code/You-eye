# HIVE Experimental Intelligence System: what is built (2026-12-12)

Spec: `specs/05-hive-experimental-intelligence.md`. Status words as everywhere in this repo: **Passed** (tests or a
live run show it), **Unverified** (built, not yet shown live), **Not started**.

It builds on the What-If engine (`hive/whatif.py`), which already parses plain language, screens for harm, runs
deterministic solvers, asks the council, finds sources and writes a reproducible report. This work adds rigor
underneath it and autonomous research beside it.

| # | Subsystem | What exists | Status |
|---|---|---|---|
| 1 | Experiment Parser | What-If parse (free model -> solver + SI parameters); `lab` experiment files (YAML: inputs with units, uncertainty and source; materials and constants by name); unit conversion with dimension checks | Passed (tests) |
| 2 | Knowledge Engine | CODATA 2018 constants; handbook material properties with deliberately wide uncertainty and the note "not your sample"; van der Waals data; scholarly search (arXiv, OpenAlex, Crossref, Semantic Scholar) and PubChem as research tools | Passed (live: arXiv, OpenAlex, Crossref, PubChem answered; Semantic Scholar rate-limited keyless) |
| 3 | Modeling Engine | Linear (GUM) and Monte Carlo (GUM-S1) uncertainty, compared every run (non-linearity flagged); sensitivity shares per input; assumption checks evaluated on the actual numbers | Passed (tests vs analytic results) |
| 4 | Multiphysics | 24 models answering 14 questions (`python -m lab models`): pendulums, projectiles with drag, settling, pipe flow (Hagen-Poiseuille vs Darcy-Weisbach/Colebrook), flotation, RC circuits, solenoids, cooling with and without radiation, walls with and without surface films, ideal vs van der Waals gas, Arrhenius kinetics, beams (Euler-Bernoulli vs Timoshenko), oscillators (undamped vs damped), circular orbits. New models go in `lab/library/` (rules: `lab/library/CONTRIBUTING.md`); a daily scheduled session adds more | Passed (each model tested against a published value) |
| 5 | Combination Discovery | Configuration sweeps and golden-section optimisation of any output over any input (e.g. best throwing angle with drag: about 38-40 deg, not 45) | Passed (tests) |
| 6 | Simulation Engine | RK4 with automatic step halving and Richardson error estimate; event detection; energy-conservation residual on every run; Monte Carlo sample count chosen by the precision needed (fewer for costly numerical models) | Passed (tests) |
| 7 | Multi-AI Research | Council review in What-If (existing); scout screens each paper with two models from different providers, independently, plus a skeptic pass | Passed live with Groq + Gemini (OpenRouter was at its daily quota) |
| 8 | Predictive Intelligence | Every competing model's prediction with 95 % interval, failed assumptions, model disagreement vs input uncertainty, missing variables listed | Passed (tests) |
| 9 | Validation Engine | `python -m lab validate ... range=41.2+-0.8:m`: z-scores, verdict (consistent / tension / contradiction), append-only ledger with spec hash and code commit; per-model track record | Passed (tests); no real measurements recorded yet |
| 10 | Innovation Engine | Scout: autonomous rotation through 20 research topics (editable `registry/scout/topics.json`), new papers screened, candidates gated and alerted with 🔭 | Unverified on the runner (not merged there yet); passed live here |

## Discovery alerts 🔭

- 🔭 interesting, 🔭‼️ potentially major. Own ntfy topic (`<paired notify topic>-disc`), own Android channel
  "Discoveries 🔭" with a telescope icon. Records: `registry/discoveries/`, readable pages: `docs/lab/discoveries/`.
- Gate (`hive/discovery.py`): literature needs every screener >= 7/10; "major" needs two different providers
  >= 9, a skeptic who found no disqualifying explanation, and no retraction. Lab anomalies need a valid model,
  a sourced measurement and |z| >= 3 ("major": |z| >= 5, replicated). Never the same finding twice; at most 3 a day.
- Every alert says UNVERIFIED and what kind of evidence stands behind it.

## Honest limits

- The models cover a small slice of physics. "Simulating reality" grows one validated model at a time, and only
  real measurements in the ledger show how well it matches the world.
- AI screening scores are opinions. A high score means "a specialist would want to read this", not "it is true".
- The Android change needs a build and the virtual-phone test, which run when it reaches the runner branch.
