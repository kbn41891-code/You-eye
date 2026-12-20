<!-- claude: written before reading any other member's proposal -->
# Foundation design proposal (Claude)

Scope: implementation step 1 (foundation prototype) plus what Layer 0 needs on day one.

## 1. Entities
- One table of entities. Every entity has a permanent ID that never changes or gets reused,
  readable and namespaced: `bt:particle/electron`, `bt:element/carbon`, `bt:isotope/carbon-14`.
- `kind` separates the three things the spec says must not be confused (III-6):
  `type` (the electron as a kind), `individual` (one particular electron), `representation`
  (a model or description of an entity). Individuals link to their type with `instance_of`.
  Layers 0-2 are types; individuals are created only when a particular one matters (XVII-18).
- `category` is open-ended text, not a fixed list, so classification can change (XVII-3).
- Every change is versioned; nothing is overwritten in place.

## 2. Facts come from sources, never from an AI
- A fact is stored as an **observation**: (entity, property, value, unit, uncertainty, source,
  where in the source, date retrieved). An AI's answer is never an observation.
- Every source records its **independence root**: what it is ultimately derived from
  (Wikidata citing PDG has root PDG). Copies of one root count once (D-15).
- The **status** of a property is computed, not typed in: group observations, compare values
  within their stated uncertainties, count distinct roots that agree:
  3+ Verified, 2 Partly verified, 1 Single source, conflict Disputed (all values kept), none Hypothesis.
- Status is recomputed from scratch every time; it is never cached as truth.

## 3. Relationships
- A relationship is its own record: (subject, predicate, object, quantity, conditions, sources,
  status). Many-to-many, not a tree (VI-1, VI-2).
- Day-one predicates: `made_of` (with count: proton made_of up x2, down x1), `antiparticle_of`,
  `mediates` (boson to interaction), `feels` (particle to interaction), `instance_of`, `isotope_of`.
- Compositions are entities too, with `made_of` links to their constituents; constituents keep
  their own records (V-5); a composition can be a constituent of a larger one (V-7).

## 4. Jobs and neighbour checks (code, not memory)
- Each category has a **job**: the properties an entity of that kind must have and the rules
  it must satisfy. Missing required properties are listed as gaps, not hidden.
- Rules are small functions run over the whole store from scratch. Day one:
  charge of a composite = sum of constituent charges; baryon number likewise;
  antiparticle has opposite charge and equal mass; quark charges are multiples of 1/3;
  isotope proton count = element atomic number (Layer 2).
- A failing rule flags every entity involved; it never silently "fixes" anything.

## 5. Unknowns
- Each entity carries explicit unknown records ("absolute neutrino masses not measured",
  "is there a deeper structure inside quarks?"). Unknowns are never filled by assumption.

## 6. Intelligence card (the entity's own intelligence)
- For every entity, generate an instruction card from the store: who you are, your properties
  with status and sources, what you are made of, what you are part of, the rules you must
  satisfy and their latest results, your unknowns, and the build steps that created you.
- A composite's card includes summaries of its constituents' cards, so each new layer knows
  how the layer beneath it was built (creator: "each next part knows the previous steps").
- The card is identity and responsibility; the model that reasons with it runs only on demand
  (XIII-2, XVII-18). Any model can be plugged in (XII-1).

## 7. Build history
- An append-only log of every step: what was added or changed, by which member or script,
  from which sources, and why. Each entity's history is part of its card.

## 8. Storage
- SQLite (single file, no server, standard library) for now, behind a small interface so it
  can move to a distributed store later without rebuilding (XXII-19).
