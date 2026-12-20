# How closely the build follows the Betterment specification

Written 2026-12-20, when the creator asked whether Betterment is being built exactly as the
master reference states. (The file is named 1.21; its text is edition 1.1 followed by the edition 1.2
addendum. The second file is the same text without section XIX's feasibility percentages.) Each part of the specification is
listed with what exists now. "Not started" means a later step, in the order section XXI gives.
"Differs" marks the places where the build departs from the text, with the reason. The team
reviewers check this map, and the creator decides on every "Differs" row.

## Where the build is in the specification's own order (XXI)

| Step | Spec | State |
|---|---|---|
| 55 | Foundation prototype: identities, decomposition, constituent relationships, composition | Identities and constituent links built. **Differs in order:** composition is built in the code and tested on a made-up example. It first meets real data in Layer 1 (the proton is the first real composition), because the creator's bottom-up rule (D2) puts every fundamental particle first |
| 56 | Intelligence prototype: each entity has its own instructions, knowledge, responsibility | Built for Layer 0: every particle has an intelligence card and a job |
| 57 | Verification prototype: reciprocal challenges, evidence, disagreement, correction | Partly built: three-source status, preserved disputes, neighbour checks |
| 58 | Scientific prototype in a real domain | Particle physics, Layer 0 (30 fundamental particles) |
| 59–61 | Discovery, expansion to other domains, interoperability | Not started |

The creator's order (D2) adds that the layers go bottom-up from fundamental particles. That fits
step 58 and extends it.

## Section by section

| Section | What the spec asks | State |
|---|---|---|
| II Decomposition | Anything can be broken down, with no depth limit; not only physical things | Physical layers only so far, by the creator's bottom-up order. Non-physical entities (concepts, processes, software) are not started |
| III Identity | Persistent ID; type, individual and representation kept apart; record with properties, structure, constituents, relations, history, evidence, uncertainty, versions | Built: permanent IDs and the three kinds. **Missing: "State"** (an individual's current condition) and "connected compositions" (none exist until Layer 1) |
| IV Entity intelligence (items 14–25) | Each entity keeps its own knowledge and responsibility | Items 14–24 are on every card. **Learning added 2026-12-20, from the creator's description** ("its job is to know everything ... through keyword searches anytime its name comes up"): each entity watches the literature (INSPIRE-HEP) for papers that name it. A shared model reads each new abstract as that entity and notes values, limits and relationships, each quoted and checked word for word. The notes are leads, never facts (addendum §2); see `betterment/watch.py` and the card section "What you have been reading". **Item 25, communication with connected intelligences, is only partly there:** neighbour checks run as rules over the whole store, and entities do not yet send each other messages |
| V Composition intelligence | Every composition gets its own intelligence and retrieves its constituents' knowledge | Not started. Layer 1 is the first test. The rule that a composite's charge is the sum of its parts is ready |
| VI Relationships | Each relation records its kind, direction, strength, conditions, duration, effects, evidence, uncertainty | **Partly built:** relations record kind, quantity, conditions and source. Missing: direction of influence, strength, duration, effects, competing explanations. Interactions (for example, the photon carries the electromagnetic force) are not yet recorded |
| VII Emergence | Higher levels understand emergent properties | Not started; needs compositions |
| VIII Reciprocal verification | Independent sources, checks in both directions, disagreement kept, "I can't verify this" allowed | Partly built: the three-source rule, all values kept when they disagree, and "Single source" or "Hypothesis" when a fact can't be confirmed. Checks in both directions exist only as a few neighbour rules (antiparticle pairs, quark charges, composite charge sums) |
| IX Memory | Distributed, persistent, structured, versioned, with provenance | Persistent, versioned (git plus an append-only, hash-chained history) and fully sourced. **Differs: the memory is one database file, not spread across the network.** Each entity's knowledge is separated logically (its card), which is enough at this size. Spreading it out is planned for when a single file stops being practical |
| X Evidence classification | Every claim keeps its classification: Established, Observed, Inferred, Hypothesis, Simulated, Predicted, Disputed, Unknown | **Added 2026-12-20, after a team check found it missing.** Every fact now shows this classification next to its D3 status. Inferred, Simulated and Predicted are given once sources are labelled that way. Lattice-QCD results, for example, would be Simulated |
| X–XI Discovery and experiments | Find overlooked relations, make testable predictions | Not started (step 59). Open questions are recorded already, as "What is not known" on each card |
| XII AI integration; principle 77 | No single AI provider owns the truth | Built: a team of models from different companies. AI answers are leads only and are never stored as facts |
| XIII Resources | No separate heavy model per entity; light identities on shared models | Built exactly that way: each entity is a card, and shared models reason as it (`consult`) |
| XIV–XVI Orchestration, self-improvement, real-world use | — | Not started |
| XVII.17 Ontology | Classification that can change | Categories can change and are not fixed in code |
| XVII.18 Boundaries and identity resolution | Deciding when two records are the same thing | Partly: permanent IDs; matching against Wikidata and other sources |
| XVII.19 Time and causality | State over time, change, cause | **Missing** beyond retrieval dates and the change history |
| XVII.20 Measurement | Uncertainty, conditions, method | Built: every value keeps its uncertainty, conditions, experiment and paper |
| XVII.21 Unknowns | Stated explicitly | Built: each card lists them, with what would settle each one |
| XVII.22 Scale | — | Covered by the resource forecast (docs/resource-forecast.md) |
| XVII.23 Security and governance | Permissions, protection | Partly: history can't be rewritten, and AI can't enter facts. No permission system yet |
| XVII.24 Interoperability | Shared standards for outside groups | Not started (step 61) |
| XVII.25 Measuring the system | Validation of the whole | Automated tests only |

| XVIII Operating cycle (37–46) | Identify, decompose, create intelligence, compose, connect, verify, investigate, experiment, update, improve | Layer 0 has gone through identify, decompose, create intelligence, connect and verify. Compose starts in Layer 1. Investigate is underway (open questions and research tasks). Experiment, update-with-notification and improve are not started |
| XXII Principles 62–81 | Non-negotiable | Kept so far: 64, 66, 71, 73, 74, 77, 78, 80. Partly: 69–70 (neighbour checks are few), 79 (checked against published measurements only). Not reached yet: 62–63 (non-physical things, depth), 65, 67 (compositions), 68 (memory in one file, see IX), 72, 75, 76, 81 |

## Version 1.2 addendum: qualified review

| Addendum | State |
|---|---|
| §2 Entities monitor what concerns them; hypotheses never silently promoted | Monitoring is built: the literature watch. Built: AI answers never become facts, and hypotheses are stored apart from observations |
| §3 Human domain experts review new claims | **Not set up.** No qualified human reviewers yet. Nothing new is being claimed so far: everything comes from published measurements and reference tables. The addendum says repeating checks against established reference data does not need a human gate every time. Human review becomes necessary at the discovery step (59) |
| §4 Review outcomes (approved within scope, with limitations, more evidence needed, disputed, rejected, superseded) | **Differs:** the build uses evidence statuses (Verified, Partly verified, Single source, Disputed, Hypothesis, Bound only). These describe the evidence, not a human review decision. The six review outcomes are to be added beside them when human review starts |
| §5 Kinds of evidence kept apart | Partly: experiments, compilations (PDG, CODATA) and copies are told apart. Simulations and computed results are not yet present |
| §6–7 Reviewer independence, permanent review record | AI team reviews are saved in the repository. The human version is not set up |

## The creator's own build rules

| Directive | State |
|---|---|
| D2 Bottom-up, fill every known block first | Followed |
| D3 Every fact from 3 independent sources, never AI memory | Rule built and enforced. **Not yet met for most of Layer 0:** charge and spin have one source for 29 of 30 particles. Cards say so openly, and finding more sources is the next research task |
| D4 Each entity knows its job and checks its neighbours | Built for Layer 0 |
| D7 Molecules and up built when needed | Decided 2026-12-20. Applies from Layer 3 |
| D8 The system proposes on its own | Decided 2026-12-20. The literature watch already turns up leads unprompted. Full self-proposal comes at step 59 |
| D5 Team: every member proves they know the whole plan; the creator approves the master checklist **before** building | **Not followed in order.** Members wrote independent checklists, but the master checklist was not merged or approved before Layer 0 was built. It is being finished now, using this map. Layer 1 does not start until the creator approves it |

## Team check of this map

Nemotron-3.5-Super checked this map against the full specification
(team/round-04-spec-coverage/). Accepted and fixed: the missing section X classification, the
missing operating cycle and principles rows, "Built" overstated for section VIII, and composition
order in step 55. Not accepted: "edition 1.21 does not exist". The file name says 1.21; the text
inside is 1.1 plus the 1.2 addendum, as noted at the top.
