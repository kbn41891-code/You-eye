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

## GPT-OSS-120B's proposal (added 2026-12-20, after the foundation was built)

GPT-OSS-120B's independent proposal (`gpt-oss-120b-proposal.md`) arrived late. Its Groq allowance
had been used up by the paused You-eye workflows. It is compared here against what was built.

| Its proposal | Decision |
|---|---|
| IDs: UUID v5 derived from a canonical name | **Agrees in effect** with stable IDs: both are fixed by the name and never change. Name-based IDs are kept because people can read them. |
| Independence: sources with the same content hash count once | **Rejected.** Copies rarely match byte for byte (rounding, other editions), so hashes would count a copy as a new source. The build traces each value to its roots (experiment, compiler, copy-of), which catches copies with different digits, such as Wikidata's older CODATA values. |
| Status: 0 sources = Hypothesis | **Superseded.** Since the 2026-12-20 review, "no counting source" is **Unknown** (spec X). Hypothesis is only for proposals. |
| Compositions as hyper-edges with a **role** for each part and **constraints** | **Adopted for Layer 1:** each `made_of` link will carry the part's role (for example "valence quark") in its conditions. The constraints are the neighbour-check rules. |
| Checks triggered by any change near an entity | **Agrees with Qwen's change events (already adopted).** At today's size the whole check suite re-runs on every build, which is the strict version of this. Event-driven re-checking comes with distributed expansion. |
| A Disputed part makes the composite only Partly verified | **Rejected.** The two statuses measure different things: a composite's own facts keep their own source count. Instead, the composite's check reports that it depends on a disputed fact. Nothing is silently downgraded or upgraded. |
| Composite jobs generated automatically from their parts' jobs | **Adopted in part:** additive quantum numbers (charge, baryon number, lepton numbers) get one general "sum of parts" rule once their sources are in. A rule is never generated without a cited physics source (the rule added after decision 4). |
| Example rules: nuclear mass = sum of nucleon masses − binding energy; water bond angle about 104.5° | **Accepted as Layer 2 and 3 checks**, with citations (AME atomic mass evaluation; NIST CCCBDB). Unlike Qwen's proton rule, the mass rule correctly applies to nuclei. |
| Kafka event log, Merkle DAG, Cassandra, Kubernetes | **Deferred.** Spec XXI says to build a small, working section first. SQLite with an append-only, hash-chained history meets the same requirements (append-only, versioned, auditable) at this size. To be revisited at distributed expansion (step 60). |
| Unknowns as their own records, never merged into facts, with conversion only when an independent source appears | **Agrees** with what was built (unknowns table; hypotheses stay hypotheses). |
