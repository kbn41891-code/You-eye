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
| 4 | Nonlinear internal resonance (priority) | Questions A, B, G, H, J answered for 2:1 internal resonance against an optimised single resonator (see report); C-F, I open |
| 5 | Adaptive control | Ideal limit and break-even control power computed; real sensor/actuator power is hive task `qerx-control-power`; rule-based vs model-based control and machine learning not yet |
| 6 | Electrical extraction | Plain rectifier, SSHI, SECE at fixed amplitude and with the vibration allowed to drop (reproduces three published studies). Adaptive and multi-resonator coordinated extraction not yet |
| 7 | Returned energy and losses | Every run separates net input, energy returned to the source, mechanical loss and harvested energy. Hysteresis (magnetic, material) and switching losses not yet modelled |
| 8 | Materials incl. quartz | Hive task `qerx-materials` |
| 9 | Simulation requirements | Nonlinear coupled equations, electromechanical coupling, switching circuits, transient and steady state, sweeps, step-halving and solver cross-checks: done. Magnetic force laws (only polynomial approximations so far), hysteresis, thermal effects, uncertainty propagation for the nonlinear studies: not yet |
| 10 | Fair comparison | Same mass, excitation, loss rule and travel limit for every configuration; harvesting optimised for every one; two loss rules reported |
| 11 | Optimisation | Differential evolution and random search on equal budgets. Bayesian, particle swarm, gradient and ML methods not yet |
| 12 | Adversarial verification | Best design of every configuration: halved step and longer run, an independent solver, both sweep directions under drift, the ceiling check. Two findings so far, both fixed (ledger) |
| 13 | Prototype | Not started: waits for a configuration that beats the optimised baseline; construction needs approval |
| 14 | Report | `STAGE-2-REPORT.md` |
| 15 | Monitoring | 12 permanent creator topics in the scout; decision ledger; new hive models start as reviewed contributors (none can change the lab's code or models) |

## Results so far

See [`STAGE-2-REPORT.md`](STAGE-2-REPORT.md).
