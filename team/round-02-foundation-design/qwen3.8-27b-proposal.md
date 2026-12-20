<!-- qwen3.8-27b (qwen/qwen3.8-27b): independent proposal -->
### Betterment Foundation Design

**1. Identity, Types, and Representations**
Entities are identified by **Content-Addressed Hashes (CAHs)**. A CAH is a cryptographic hash of the entity’s canonical definition (type, immutable properties, and structural signature). This ensures permanent, collision-resistant identity without central allocation.
*   **Separation:** The system uses a strict triad:
    *   **Type:** Abstract schema (e.g., `Quark`, `Isotope`). Stored as immutable code definitions.
    *   **Individual:** Concrete instance (e.g., `Up_Quark`, `Carbon-12`). Identified by CAH.
    *   **Representation:** The specific data payload (JSON/Graph node) for an Individual.
    *   *Rule:* Types define constraints; Individuals hold state; Representations are serializable views. Changing a Type requires a new Type version; changing an Individual’s state creates a new Representation version, but the Individual’s CAH remains stable if its *identity-defining* properties (e.g., proton count) don’t change. If identity-defining properties change, it is a new Individual.

**2. Facts, Sources, and Status Computation**
Facts are stored as **Triples**: `(Subject_CAHash, Predicate, Object_Value)`.
*   **Source Independence:** Each fact entry includes a `Source_ID`. A `Source_Provenance` table maps `Source_ID` to `Root_Origin` (e.g., "Particle Data Group 2022", "NIST WebBook"). Two sources are independent if their `Root_Origin` differs. Copies of the same original share the same `Root_Origin` and count as one.
*   **Status Computation:** A background job scans all facts for a given `(Subject, Predicate)`:
    *   **Verified:** $\ge 3$ distinct `Root_Origin` values agree on `Object_Value`.
    *   **Partly Verified:** Exactly 2 distinct `Root_Origin` values agree.
    *   **Single Source:** Exactly 1 `Root_Origin`.
    *   **Disputed:** $\ge 2$ distinct `Root_Origin` values disagree on `Object_Value`. *All values are stored in a `Dispute_Log` list; no averaging occurs.*
    *   **Hypothesis:** 0 external sources; only AI-generated proposals.

**3. Relationships and Compositions**
The graph is a **Directed Acyclic Graph (DAG)** with edge types, not a tree.
*   **Edges:** `IS_PART_OF`, `HAS_PROPERTY`, `INTERACTS_WITH`, `DERIVES_FROM`.
*   **Compositions:** A Composition is a special node type `Composition_ID` that references a set of `Constituent_CAHashes` and a `Composition_Rule` (e.g., "Covalent Bond", "Nuclear Binding").
*   **Non-Tree Structure:** An entity can be a constituent in multiple compositions simultaneously (e.g., an electron in a hydrogen atom and in a water molecule). Edges are sparse; only explicit relationships are stored.

**4. Entity Jobs and Neighbour Checks**
Each entity has a **Job Definition** (code module) specifying:
*   **Invariants:** Rules it must satisfy (e.g., `Charge_Sum_Rule`).
*   **Neighbour Checks:** Functions that query connected entities.
*   **Example (Composite Particle - Proton):**
    *   *Job:* Verify internal consistency.
    *   *Check 1:* Sum of constituent quark charges ($2/3 + 2/3 - 1/3$) equals Proton charge ($+1$).
    *   *Check 2:* Mass of Proton < Sum of masses of 3 quarks (Binding Energy check).
*   **Example (Fundamental Particle - Electron):**
    *   *Job:* Verify fundamental constants.
    *   *Check 1:* Spin is $1/2$.
    *   *Check 2:* Charge is $-1e$.
    *   *Neighbour Check:* If part of an Atom, verify total atomic charge matches electron count + proton count.
*   **Execution:** Checks are pure functions re-run from scratch on demand. No memory of previous check results is trusted.

**5. Recording Unknowns**
Unknowns are first-class citizens.
*   **Structure:** `Unknown_Record` linked to an Entity.
*   **Fields:** `Question` (e.g., "What is the mass of the Higgs boson?"), `Status` (Open/Resolved), `Hypothesis_List` (AI proposals), `Evidence_Threshold` (what would resolve it).
*   **Rule:** An unknown never silently becomes a fact. It must be explicitly closed by a `Verified` or `Disputed` fact entry.

**6. Entity Intelligence and Layer Learning**
*   **Intelligence Definition:** An entity’s "intelligence" is its **Contextual Reasoning Module (CRM)**. It is not a separate AI model but a lightweight, stateless function that:
    1.  Retrieves its own facts and neighbour facts via structured queries.
    2.  Runs its Job Definition (checks).
    3.  Generates `Insights` (e.g., "This isotope is unstable because N/Z ratio is high").
*   **Layer Learning:** Higher layers do not "learn" how lower layers were built by reading code. Instead, they consume **Interface Contracts**.
    *   Layer 1 (Composite) queries Layer 0 (Fundamental) via standard APIs: `get_properties(quark_id)`.
    *   The *method* of construction (e.g., QCD calculations) is encapsulated in Layer 0’s Job Definition. Layer 1 only cares about the *output* (mass, charge) and its *provenance* (Verified/Disputed).
    *   *V-6 Compliance:* Compositions retrieve, they do not copy.

**7. Scaling and History**
*   **Scaling:**
    *   **Sharding:** Entities are sharded by `CAHash` prefix across distributed nodes.
    *   **On-Demand Decomposition:** Entities are not pre-decomposed. Decomposition triggers only when a user or process requests `decompose(entity_id)`.
    *   **Sparse Storage:** Only explicit edges are stored. No dense matrices.
*   **History:**
    *   **Append-Only Log:** Every fact change, source addition, or status update is written to an immutable event log.
    *   **Versioning:** Each entity representation has a `Version_ID`. The current state is the latest version. Historical states are reconstructable by replaying the log.
    *   **Notification:** When an entity’s fact changes, a `Change_Event` is published to a message queue. Subscribed compositions (neighbours) receive the event and re-run their checks. No indiscriminate copying.

---

### 5 Biggest Risks/Mistakes

1.  **Identity Drift via Mutable Keys:** Using auto-increment IDs or mutable names as primary keys. *Fix:* Strictly use Content-Addressed Hashes for identity; names are just labels.
2.  **Source Collusion Miscounting:** Treating two sources that cite the same original paper as independent. *Fix:* Mandatory `Root_Origin` tracking; independence is defined by origin, not by database entry.
3.  **Tree-Structure Bias:** Forcing entities into a single parent hierarchy. *Fix:* Implement a DAG where an entity can have multiple `IS_PART_OF` edges; compositions are explicit nodes, not implicit parents.
4.  **Memory-Dependent Checks:** Allowing entities to cache check results or rely on previous AI reasoning. *Fix:* All neighbour checks must be pure functions re-executed from raw fact data on every query; no stateful AI memory in the verification loop.
5.  **Silent Unknown Resolution:** Allowing a `Hypothesis` to be promoted to `Verified` without explicit source evidence. *Fix:* Hard-coded status transition rules; `Hypothesis` can only become `Single Source` or higher if a new external source is added and linked.
