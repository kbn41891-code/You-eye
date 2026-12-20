# Round 2: foundation design, comparison and decisions

Members so far: Claude (`claude-proposal.md`), Qwen3.8-27B (`qwen3.8-27b-proposal.md`), written
independently. GPT-OSS-120B is out of free requests until 2026-12-20; its independent proposal
will be added then and can reopen any decision below. Nemotron-3-Ultra: provider down today.

## Agreed by both (adopted)

- Facts are stored per source with an independence root; copies of one root count once.
- Status is computed from distinct agreeing roots: 3+ Verified, 2 Partly verified, 1 Single
  source, disagreement Disputed with every value kept, no source Hypothesis.
- Relationships are explicit records in a many-to-many graph; an entity can sit in many
  compositions at once; compositions are explicit nodes.
- Checks are pure functions re-run from raw facts every time; no cached or remembered results.
- Unknowns are first-class records and never silently become facts.
- Append-only history; change notifications go only to connected compositions.
- The entity's intelligence is identity, job and data; models run on demand, not per entity.

## Adopted from Qwen's proposal

- Each unknown records **what evidence would resolve it**, plus any hypotheses proposed for it.
- **Change events**: when a fact changes, the compositions that depend on it re-run their checks.
- **Hard-coded status transitions**: a Hypothesis can only rise when an external source is linked.
- Higher layers use their constituents through a **stable interface** (properties + provenance).

## Disagreements and decisions

| # | Question | Claude | Qwen | Decision |
|---|---|---|---|---|
| 1 | Identity | Stable namespaced IDs (`bt:particle/electron`) that never change | Content hash of the entity's defining properties | **Stable IDs.** A hash of defining properties changes when a measured value is corrected, which would split one entity into two. A content hash is kept as an integrity checksum on each version instead. Qwen's view recorded as the minority opinion. |
| 2 | Is "Carbon-12" an individual? | No: it is a type; individuals are particular atoms (spec III-5) | Called `Up_Quark` and `Carbon-12` individuals | **Types.** Spec III-5/III-6: two carbon atoms share a type but are distinct individuals. |
| 3 | Graph shape | General graph; `made_of` must be acyclic | Whole graph a DAG | **General graph**, with `made_of` checked for cycles. Relationships like `interacts_with` are naturally two-way. |
| 4 | Proton mass check | (not proposed) | "Proton mass < sum of its 3 quark masses" | **Rejected as physically wrong.** The proton (938.272 MeV, PDG 2026) is about 100 times heavier than its valence quarks' current masses (about 9 MeV); most of its mass comes from strong-interaction energy. The correct rule (mass below sum of parts) applies to nuclei and atoms, not hadrons. Caught by cross-review; this is why every check rule must cite its physics. |
| 5 | Do higher layers know how lower ones were built? | Yes: the card carries constituents' summaries and the build history | No: only outputs and provenance through an interface | **Both.** The interface gives outputs and provenance; the build history is attached so each new layer knows the steps that made its parts (creator directive). |

## Rule added because of decision 4

Every neighbour-check rule carries a citation for the physics it encodes and the range where it
applies. A rule without one cannot be added.
