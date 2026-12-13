# QER-X: maximum practical energy recovery

Creator's research directive, Stage 2 authorised 12 Dec 2026: *find the most efficient physically realistic
architecture for converting externally supplied mechanical or magnetic excitation into usable electrical energy*,
with complete energy accounting, a properly optimised baseline and independent verification. Physical
construction needs the creator's explicit approval; nothing here buys or builds anything.

- Stage 1 record: [`../resonant-energy-recovery.md`](../resonant-energy-recovery.md), baseline commit `249a7d7`.
- Stage 2 report: [`STAGE-2-REPORT.md`](STAGE-2-REPORT.md) (living document, labelled conclusions).
- Decision ledger (hypotheses, disagreements, evidence, model changes): [`decision-ledger.md`](decision-ledger.md).
- Code: `lab/qerx/` (nonlinear simulator, ceiling, independent verifier, optimisers, studies),
  `lab/library/harvesting.py` (circuit and coupled-piezoelectric models). Tests: `tests/test_qerx.py`,
  `tests/test_harvesting_models.py`. Rerun everything: `python -m lab.qerx run`.

## Conclusion labels (directive Section 14)

Every conclusion carries one: **[published]** experimentally demonstrated in published research ·
**[reproduced]** independently reproduced computationally · **[new-sim]** newly simulated by this hive ·
**[theory]** theoretically supported but unverified · **[speculative]** · **[needs-measurement]**.

## Status by directive section

| § | Topic | Status |
|---|---|---|
| 1 | Preserve Stage 1 | Done: baseline commit `249a7d7`, experiments unchanged, all tests pass. A git tag was refused by this environment's push rules, so the commit id is the version record |
| 2 | Independent divisions | Divisions A-H each have an independent-hypotheses task in the hive queue (`qerx-div-*`); the Claude session's computational hypotheses were pre-registered in the ledger before any run |
| 3 | 20 configurations | Simulated: 1, 2, 3, 4, 5, 7 (inside 5), 8, 13, 20 (ideal limit); the circuits of 12 separately (piezoelectric and electromagnetic as harvesting damping). Not yet: 6, 9, 10-11 (magnet geometry), 14-19 |
| 4 | Nonlinear internal resonance (priority) | Questions A, B, G, H, J answered for 2:1 internal resonance against an optimised single resonator (report Sections 12-14): no gain at a steady frequency (the optimiser switched it off); under drift +13-19 % at the design vibration strength after a 3x longer, wider search, lost or reversed at half or double strength; the only robust passive gain is +6 % (nonlinear coupling, ±25 % drift). C-F, I open |
| 5 | Adaptive control | Ideal limit: 2.6-5.1x the best passive design found. Break-even control power 123 uW (±10 % drift) and 160 uW (±25 %) for the 10 g reference device. Real sensor/actuator power is hive task `qerx-control-power` (now priority 9: it decides the project); rule-based vs model-based control and machine learning not yet |
| 6 | Electrical extraction | Plain rectifier, SSHI, SECE at fixed amplitude and with the vibration allowed to drop (reproduces three published studies). Adaptive and multi-resonator coordinated extraction not yet |
| 7 | Returned energy and losses | Every run separates net input, energy returned to the source, mechanical loss and harvested energy (`results/stage2-energy-flow.json`): returned energy ~0 at resonance, 10-12 % of the source's work under ±25 % drift. Hysteresis (magnetic, material) and switching losses not yet modelled |
| 8 | Materials incl. quartz | Creator's question (mercury, ferrofluid, liquid metals, nitinol, mixtures) answered in report Appendix A: only density matters for a realistic liquid fill; solid tungsten beats a mercury fill (2.5x vs 1.5x steel) with no hazard; nitinol tuning by heat costs 100-1000x the break-even. Finding 7 (nested resonators, loss model) from it. Quartz and the materials division's own view: hive task `qerx-materials` |
| 9 | Simulation requirements | Nonlinear coupled equations, electromechanical coupling, switching circuits, transient and steady state, sweeps, step-halving and solver cross-checks, sensitivity to vibration level, loss and 1 % build tolerance: done. Magnetic force laws (only polynomial approximations so far), hysteresis, thermal effects, random vibration: not yet |
| 10 | Fair comparison | Same mass, excitation, loss rule and travel limit for every configuration; harvesting optimised for every one; two loss rules reported |
| 11 | Optimisation | Differential evolution and random search on equal budgets, then a 3x longer search over widened ranges for the nonlinear designs. Bayesian, particle swarm, gradient and ML methods not yet |
| 12 | Adversarial verification | Best design of every configuration: halved step and longer run, an independent solver, both sweep directions under drift, the ceiling check, sensitivity. Five findings (ledger); hive task `qerx-h-review-stage2` asks the hive's own adversarial division to attack the results |
| 13 | Prototype | Not recommended yet: passive designs beat the optimised baseline by too little; the adaptive case waits on real control power. Construction needs the creator's approval |
| 14 | Report | [`STAGE-2-REPORT.md`](STAGE-2-REPORT.md): all 17 deliverables, every conclusion labelled |
| 15 | Monitoring | 12 permanent creator topics in the scout; decision ledger; new hive models start as reviewed contributors (none can change the lab's code or models) |

## Results so far

Full report: [`STAGE-2-REPORT.md`](STAGE-2-REPORT.md). In short:

- At a steady frequency one tuned resonator with matched harvesting is the best possible design; nothing passive
  beats it (proved, and confirmed on every design tried). **[theory] [new-sim]**
- When the frequency drifts, nonlinear designs (two coupled resonators, 2:1 internal resonance) beat an optimised
  single resonator by 13-19 % at the vibration strength they are designed for, but at half or double that strength
  the gain shrinks or reverses; the only robust gain found is +6 %. Most of the gain over a conventional harvester
  comes from harvesting harder, which widens the resonance. **[new-sim]**
- A self-tuning resonator would be 2.6-5x better than any passive design found, if its tuning draws under ~120-160 uW
  (10 g device). That number now decides the project and needs real data. **[theory] [needs-measurement]**
- Materials (creator's question): with a realistic liquid only density matters; solid tungsten beats a mercury fill
  with no hazard, and mercury is not recommended. A nested "mass inside a mass" layout beats one resonator only
  if its inner spring loses unusually little energy (finding 7, needs a measurement). **[new-sim] [published]**
- Plain-words explanation of the whole project: [`EXPLAINED.md`](EXPLAINED.md).
- No energy is created anywhere; every run closes its energy books. **[new-sim]**
