# HIVE Experimental Intelligence System: what is built (2026-12-12)

Spec: `specs/05-hive-experimental-intelligence.md`. Status words as everywhere in this repo: **Passed** (tests or a
live run show it), **Unverified** (built, not yet shown live), **Not started**.

It builds on the What-If engine (`hive/whatif.py`), which already parses plain language, screens for harm, runs
deterministic solvers, asks the council, finds sources and writes a reproducible report. This work adds rigor
underneath it and autonomous research beside it.

| # | Subsystem | What exists | Status |
|---|---|---|---|
| 1 | Experiment Parser | What-If parse (free model -> solver + SI parameters); `lab` experiment files (YAML: inputs with units, uncertainty and source; materials and constants by name); unit conversion with dimension checks | Passed (tests) |
| 2 | Knowledge Engine | CODATA 2018 constants; handbook material properties with deliberately wide uncertainty and the note "not your sample"; van der Waals data; scholarly search (arXiv, OpenAlex, Crossref, Europe PMC, Semantic Scholar) and PubChem as research tools | Passed (live: arXiv, OpenAlex, Crossref, PubChem answered; Semantic Scholar rate-limited keyless) |
| 3 | Modeling Engine | Linear (GUM) and Monte Carlo (GUM-S1) uncertainty, compared every run (non-linearity flagged); sensitivity shares per input; assumption checks evaluated on the actual numbers | Passed (tests vs analytic results) |
| 4 | Multiphysics | 50 models answering 26 questions (`python -m lab models`): pendulums, projectiles with drag, settling, pipe flow (Hagen-Poiseuille vs Darcy-Weisbach/Colebrook), flotation, RC circuits, solenoids, cooling with and without radiation, walls with and without surface films, ideal vs van der Waals gas, Arrhenius kinetics, beams (Euler-Bernoulli vs Timoshenko), oscillators (undamped vs damped), circular orbits, column buckling (Euler vs Johnson), counterflow heat exchangers (effectiveness-NTU vs arithmetic-mean temperature difference), Joule-heated wires (constant vs temperature-dependent resistance, with thermal runaway), energy harvesting (piezoelectric extraction circuits: plain rectifier vs SECE vs SSHI, at fixed amplitude and when harvesting slows the vibration; one vs two coupled resonators, with the source-power and band-total limits). Heat-engine efficiency (Carnot vs Curzon-Ahlborn maximum power), reflectance of a surface (normal-incidence formula vs full Fresnel with total internal reflection), LC vs series RLC ringing. Speed of sound (Newton isothermal vs Laplace adiabatic), wind turbine power (Betz limit vs actuator disc), radioactive decay (parent only vs Bateman parent-daughter chain). New models go in `lab/library/` (rules: `lab/library/CONTRIBUTING.md`); a daily scheduled session adds more | Passed (each model tested against a published value) |
| 5 | Combination Discovery | Configuration sweeps and golden-section optimisation of any output over any input (e.g. best throwing angle with drag: about 38-40 deg, not 45) | Passed (tests) |
| 6 | Simulation Engine | RK4 with automatic step halving and Richardson error estimate; event detection; energy-conservation residual on every run; Monte Carlo sample count chosen by the precision needed (fewer for costly numerical models) | Passed (tests) |
| 7 | Multi-AI Research | Council review in What-If (existing); scout screens each paper with two models from different providers, independently, plus a skeptic pass | Passed live with Groq + Gemini (OpenRouter was at its daily quota) |
| 8 | Predictive Intelligence | Every competing model's prediction with 95 % interval, failed assumptions, model disagreement vs input uncertainty, missing variables listed | Passed (tests) |
| 9 | Validation Engine | `python -m lab validate ... range=41.2+-0.8:m`: z-scores, verdict (consistent / tension / contradiction), append-only ledger with spec hash and code commit; per-model track record | Passed (tests); no real measurements recorded yet |
| 10 | Innovation Engine | Scout: reads arXiv, Europe PMC and, through OpenAlex, chemistry and engineering journals (ACS, RSC, Wiley, Springer Nature, IOP, IEEE, MDPI ...) and preprints (ChemRxiv, TechRxiv, engrXiv), and physics, astronomy, earth and planetary science journals (APS, AAS/IOP, A&A, MNRAS, AGU ...); journal articles marked peer reviewed, preprints not; at most 10 new papers per topic per pass, sources taking turns; reviews, guidelines and retractions flagged or skipped; only papers from the last 120 days). A self-growing research agenda (`hive/scout_topics.py`). Once a day a free model proposes new topics from the most promising recent papers and from gaps in the list; each must pass a harm screen, a duplicate check and an arXiv activity check before joining (max 3 a day, 60 active). Productive topics are visited more often; unproductive grown topics rest and get another chance after 60 days; the creator's own topics are permanent. Table: `docs/lab/scout-topics.md`; every change logged in `registry/scout/topic_log.jsonl` | Passed live here (Groq proposed 5, 2 passed the checks); runner: first scout pass passed live with Groq + Gemini |

## Research projects

- **Multi-resonant energy recovery** (creator, 2026-12-12): `docs/lab/research/resonant-energy-recovery.md`.
  Stages 1 and 2 of 6 done: sources checked, harvesting models with physical-limit checks (stage 2: harvesting
  allowed to slow the vibration), three experiments, seven permanent scout topics, four hive tasks. Simulation only.
- **QER-X, maximum practical energy recovery** (creator's research directive, Stage 2, 2026-12-12; continues the
  project above): `docs/lab/research/qer-x/` (report, decision ledger, raw results). Nonlinear simulator with an
  energy ledger on every run (`lab/qerx/`), a proved power ceiling, an independent solver, two optimisers, five
  configurations x five scenarios, energy flows and sensitivity. Result: no passive design beats an optimised single
  resonator by more than 13-19 %, and only at one vibration strength (robustly: ~6 %); a self-tuning resonator would be 2.6-5x better if its tuning used under ~120-160 uW.
  Twelve permanent creator scout topics; eleven hive tasks. Simulation only; nothing built.

## Discovery alerts 🔭

- 🔭 interesting, 🔭‼️ potentially major. Own ntfy topic (`<paired notify topic>-disc`), own Android channel
  "Discoveries 🔭" with a telescope icon. Records: `registry/discoveries/`, readable pages: `docs/lab/discoveries/`.
- Gate (`hive/discovery.py`): literature needs every screener >= 7/10; "major" needs two different providers
  >= 9, a skeptic who found no disqualifying explanation, and no retraction. Lab anomalies need a valid model,
  a sourced measurement and |z| >= 3 ("major": |z| >= 5, replicated). Never the same finding twice; at most 3 a day.
- Every alert says UNVERIFIED and what kind of evidence stands behind it.

## Honest limits

- The scout reads arXiv (physics, computing, maths, materials), Europe PMC (medicine, biology, health: PubMed
  journals and bioRxiv/medRxiv/Research Square preprints) and OpenAlex (chemistry, chemical engineering,
  engineering, materials, energy and environmental journals; ChemRxiv, TechRxiv and engrXiv preprints; physics,
  astronomy, earth and planetary science journals).
  Gaps: OpenAlex carries no abstracts for most Elsevier journals, so those papers cannot be screened and are skipped;
  ChemRxiv's own API refuses automated clients, so its preprints arrive through OpenAlex, usually a day or more late.
  Journal quality varies: the screeners judge the abstract, not the venue.

- The models cover a small slice of physics. "Simulating reality" grows one validated model at a time, and only
  real measurements in the ledger show how well it matches the world.
- AI screening scores are opinions. A high score means "a specialist would want to read this", not "it is true".
- The Android change needs a build and the virtual-phone test, which run when it reaches the runner branch.
