# Creator directives for building Betterment

Concept originator: Kory Newman. Recorded 2026-12-19 from the creator's own instructions.
These directives sit beside `01-betterment-master-reference.md` (edition 1.21, which includes the
1.2 addendum). Where they say how the project is **built**, they apply to the build team.
Where they say how the system **works**, they are requirements of the system itself.

## D1. Fresh start, its own project

Betterment is built from scratch. On 2026-12-19 the repository that held the You-eye game
platform was cleared and repurposed for Betterment (the old work remains in git history).
Betterment is not layered on top of the You-eye platform or the hive. Code from elsewhere may be copied in later only once
the entity foundation is solid, and only after the team reviews it like new work.

Reason given by the creator: the number of entities is endless (an animal decomposed down
to molecules means inserting every one of those entities), and it must be customizable to
any combination. A foundation designed for something else would confuse it.

## D2. Build from the foundation of reality upward

Construction starts at the most fundamental known building blocks and works upward:

| Layer | Building blocks |
|---|---|
| 0 | Fundamental particles (Standard Model: 6 quarks, 6 leptons, 5 bosons, and antiparticles) |
| 1 | Composite particles (proton, neutron, other hadrons) |
| 2 | Elements and isotopes |
| 3 | Molecules |
| 4+ | Proteins, cells, tissues, organs, organisms, and beyond |

Each layer is filled with every **known** block before the system attempts the **unknown**.
Above the molecule level, known entities are also brought in from their own authoritative
catalogues and linked down to their parts, because higher levels cannot yet be computed
purely by assembly.

After the known blocks are filled, the system tries to fill the unknown (for example,
predicted isotopes never observed, elements not yet made, molecules that should be stable
but appear in no database). Proposed unknowns are always marked **hypothesis** and kept
apart from known facts until real evidence confirms them.

The concept's own foundation comes first too: entity identity, recursive decomposition,
relationships and compositions (implementation order step 1 in the master reference)
before anything built on them.

## D3. Every fact checked by three sources

No fact is trusted from any AI's own knowledge or memory. A fact is **Verified** only when
three independent sources agree. Copies of the same original count once; where possible,
independent sources are independent experiments or measurements.

| Agreeing independent sources | Status |
|---|---|
| 3 or more | Verified |
| 2 | Partly verified |
| 1 | Single source |
| Sources disagree | Disputed (all values kept, nothing averaged away) |
| None (AI proposal only) | Hypothesis |

## D4. Every block checks its neighbours and knows its job

Each entity has a defined job (what it is, what it is made of, what it is part of, which
rules it must satisfy) and checks the entities connected to it, for example: quark charges
must sum to the particle's charge; every isotope of an element has that element's proton
count; an atom's mass is less than the sum of its parts by its binding energy. These checks
are code, re-run from scratch, so nothing depends on anyone remembering details.

## D5. The build team

The system is built by a team of AI agents, not one.

- Every member knows every part of the Betterment plan. This is proven, not assumed: each
  member independently turns the specification into a numbered requirement checklist; the
  lists are compared and anything any member missed is added. The creator approves the
  master checklist, and members re-read it before every section.
- For every section: members propose designs independently; one member builds (the builder
  rotates); the others review it independently against every checklist item that section
  covers; problems go back and fixes are re-checked.
- A section is done only when every member signs off. Unresolved disagreement is written
  down and brought to the creator, who decides.
- Every proposal, review, disagreement and sign-off is saved in the repository.

Members as of 2026-12-19 (free tiers, chosen by a planted-error review test, all 9/9):

| Member | Role | Service |
|---|---|---|
| Claude | Lead builder (rotates with others) | Claude Code (paid) |
| GPT-OSS-120B | Reviewer | Groq free tier |
| Nemotron-3-Ultra 550B | Reviewer | OpenRouter free tier |
| Qwen3.8-27B | Backup reviewer | Groq free tier |
| Manus | Joins as a full member when its plan renews | Manus |

Added 2026-12-20 at the creator's request ("set up the Kaggle reviewers and any others that would be
useful ... to speed it up"). All are free; none can charge money:

| Member | Role | Service |
|---|---|---|
| GPT-OSS-20B | Reviewer (its own daily quota, separate from GPT-OSS-120B) | Groq free tier |
| Nemotron-3.5-Super | Reviewer (stands in while Nemotron-3-Ultra is down at its provider) | OpenRouter free tier |
| GLM-5.3, Gemma-4-31B | Reviewers when their free providers are not rate-limited | OpenRouter free tier |
| Phi-4-reasoning | Batch reviewer on Kaggle's GPU (`team/kaggle.py`) | Kaggle free GPU, about 30 h a week |
| Mistral-Small-3.1-24B | Batch reviewer on Kaggle's GPU | Kaggle free GPU |

Kaggle jobs are refused automatically if Kaggle's paid "pay to scale" option is ever on, or if the
week's free GPU hours are short. The OpenRouter key has a $0 limit, so it cannot spend.
Mistral's and Hugging Face's own APIs are locked (they need a subscription or new credits).

## D6. Credits go to Betterment

Other projects that use the same AI services are on hold so their free allowances are
available for Betterment. On 2026-12-19 the You-eye workflows `hive-runner`, `hive-evals`
and `hive-teachers` were disabled (not deleted); the You-eye scheduled tasks were already off.
