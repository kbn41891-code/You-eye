<!-- gpt-oss-120b (openai/gpt-oss-120b): independent proposal -->
**Betterment – FOUNDATION (Layer 0) – Design Blueprint**  
*Prepared as a stand‑alone proposal for the first implementation step. All later layers can be added without rebuilding the core.*

---

## 1. Permanent Identity & Ontological Separation  

| Concept | Data Structure | Key Fields | Rationale |
|---------|----------------|------------|-----------|
| **Global Entity ID (GEID)** | 128‑bit UUID (v5) derived from a **canonical name string** + **namespace hash** (e.g., `particle:quark:up`). | `geid`, `namespace`, `canonical_name`, `creation_timestamp` | UUID v5 guarantees *stable* IDs across replicas; the canonical name is human‑readable and version‑controlled. |
| **Entity Type Record (ETR)** | Immutable “type” object stored in a **content‑addressable store** (CAS) keyed by SHA‑256 of its definition. | `hash`, `name`, `parent_type_hash`, `property_schema`, `decomposition_rule` | Types are *templates* – they never change; a new version creates a new hash, preserving history. |
| **Individual Instance (II)** | Row in the **Entity Table** referencing an ETR. | `geid`, `type_hash`, `state_hash`, `current_version`, `validity_interval` | Separates *type* (what it is) from *instance* (the concrete particle that exists at a given time). |
| **Representation (RP)** | Thin wrapper linking an external source (e.g., PDG, NIST) to an II. | `geid`, `source_id`, `external_id`, `mapping_rules` | Allows many *views* (visual, mathematical, experimental) without contaminating the core identity. |

*All tables are append‑only (event‑sourced). Deleting an entity writes a “tombstone” version; the original record stays for audit.*

---

## 2. Fact Storage, Provenance & Status Computation  

### 2.1 Fact Record (FR)  

```
FR = {
  fact_id: UUIDv5(geid|property|value|timestamp),
  subject_geid,
  predicate,                // e.g., "charge", "mass", "binding_energy"
  object_value,             // primitive or reference to another GEID
  value_type,               // numeric, string, interval, etc.
  sources: [SourceRef],
  confidence: StatusEnum,
  created_at,
  version
}
```

### 2.2 SourceRef  

```
SourceRef = {
  source_id: UUID,          // catalog entry (paper, dataset, experiment)
  citation: string,
  independence_hash: SHA256(source_content),
  copy_of: source_id?       // if this source is a derivative
}
```

*Independence is decided by comparing `independence_hash` values; identical hashes collapse to a single “independent source”.*  

### 2.3 Status Engine  

1. **Collect** all `SourceRef`s for a given `(subject, predicate)`.  
2. **Group** by `independence_hash`. Count distinct groups → **N**.  
3. **Assign** status:  

| N | Status |
|---|--------|
| ≥ 3 | **Verified** |
| 2   | **PartlyVerified** |
| 1   | **SingleSource** |
| 0   | **Hypothesis** (only AI‑generated) |
| ≥ 2 with contradictory values | **Disputed** (store each value with its source) |

The engine runs as a **stateless micro‑service**; every write to FR triggers a recompute of the status for that predicate only, leaving other facts untouched.

---

## 3. Relationships & Compositions (Beyond a Tree)  

We model the universe as a **directed hypergraph** stored in a **Merkle‑DAG** (content‑addressable, immutable nodes).  

*Node* = any entity (type or instance).  
*Hyper‑edge* = a **Composition Record (CR)**:

```
CR = {
  cr_id: SHA256(parent_geid | child_hashes | role_set),
  parent_geid,
  children: [{geid, role}],   // role = "quark", "proton", "bond", "catalyst", …
  composition_type,           // e.g., "bound_state", "molecule", "algorithm"
  constraints: [Constraint],
  created_at,
  version
}
```

- **Multiple parents** are allowed (e.g., a photon participates in many interactions).  
- **Overlapping compositions** are natural: a carbon‑12 nucleus is a child of both the *atom* and the *nuclear reaction* composition.  
- **Constraints** encode conservation laws, stoichiometry, logical axioms, etc., and are evaluated by the neighbour‑check engine (see §4).

All CRs are stored in the same CAS; the hash of a CR becomes its immutable identifier, enabling cheap deduplication and versioning.

---

## 4. “Job” & Neighbour‑Check Engine  

### 4.1 Job Definition (per entity)

```
Job = {
  geid,
  responsibilities: [Responsibility],
  check_rules: [Rule],
  last_checked: timestamp,
  status: JobStatus
}
```

*Responsibility* examples:  

| Entity | Responsibility | Example Rule |
|--------|----------------|--------------|
| Up‑quark | Provide fractional charge +2/3 | `sum(child.charge) == parent.charge` |
| Proton (composite) | Enforce baryon number = 1, charge = +1 | `∑(quark.charge) = +1` |
| Carbon‑12 nucleus | Mass = Σ(protons+neutrons) – binding_energy | `mass = Σ(masses) - binding_energy` |
| Water molecule | 2 H‑atoms + 1 O‑atom, bond angles ≈104.5° | `|bond_angle(H,O,H) - 104.5| < 0.5` |

### 4.2 Execution Model  

1. **Trigger**: any write to a Fact Record or Composition Record that touches the entity’s neighbourhood.  
2. **Stateless worker** loads the entity’s Job, fetches all *direct* neighbours (children, parents, co‑participants) via the hypergraph index.  
3. **Evaluates** each `Rule` (expressed in a tiny DSL that compiles to pure functions).  
4. **Outputs** a `JobResult` stored as a Fact (`job_status = OK/FAIL/INCONSISTENT`) with provenance = the worker’s run‑id.  

Because workers are **ephemeral** and re‑run from scratch, no memory of previous runs is required – satisfying D‑19 and D‑20.

### 4.3 Example – Up‑Quark  

- **Job**: `charge = +2/3`, `color ∈ {red, green, blue}`.  
- **Neighbour check**: none (fundamental). The worker simply verifies that the stored `charge` fact matches the constant `+2/3`.  

### Example – Proton  

- **Job**: `charge = +1`, `baryon_number = 1`.  
- **Neighbour check**: fetch its three constituent quarks via CR.  
- **Rule**: `∑(child.charge) == +1` and `∑(child.baryon_number) == 1`.  
- If any child fact is *Disputed*, the proton’s status becomes **PartlyVerified** until the dispute resolves.

---

## 5. Recording Unknowns  

*Unknown* is a first‑class entity type: **`unknown`** with a dedicated schema:

```
Unknown = {
  geid,
  description: string,
  hypothesized_properties: [PropertyHint],
  supporting_hypotheses: [FR where source = "AI hypothesis"],
  confidence: enum {Hypothesis, Low, Medium, High},
  created_at,
  linked_to: [GEID]   // optional tentative composition
}
```

- Unknowns are **never** merged into verified entities.  
- When a new independent source appears that matches a hypothesis, a *conversion job* creates a new **Verified** entity and retires the `unknown` (writes a tombstone).  
- All hypotheses stay in the immutable event log, guaranteeing traceability (requirement D‑15).

---

## 6. Entity‑Level Intelligence & Cross‑Layer Learning  

### 6.1 Intelligence Stub (IS)  

```
IS = {
  geid,
  interface: { getFact(p), getChildren(), getParents(), getJob() },
  executor_id: UUID,          // points to a lightweight reasoning micro‑service
  activation_policy: enum {OnDemand, Periodic, EventDriven}
}
```

- **No heavyweight model per entity** (XIII‑1). The IS is a *thin contract*; the actual reasoning code lives in a shared pool of stateless workers that receive the `geid` and invoke the interface.  
- **Responsibility**: “understand itself” → the worker can answer *why* a fact has its current status, *what* constraints are violated, and *what* data are missing.

### 6.2 Learning Higher Layers  

When a layer **L+1** (e.g., molecules) is built, its composition CR references lower‑layer entities. The **Layer Builder** queries each child’s IS for:

1. **Decomposition rule** (how the child is built).  
2. **Observed constraints** (e.g., binding energies).  

The builder then **synthesizes** a new `Job` for the composite that *mirrors* the lower‑layer rules (e.g., “sum of constituent charges = total charge”). This *meta‑learning* is automatic: the higher‑layer job is generated from the union of its children’s jobs, guaranteeing consistency without hand‑coding.

---

## 7. Scaling, History & Versioning  

| Mechanism | Implementation |
|-----------|----------------|
| **Append‑only Event Store** | All creations/updates are events (`EntityCreated`, `FactAdded`, `CRAdded`, `JobResult`). Stored in a distributed log (e.g., Apache Kafka + immutable object store). |
| **Merkle‑DAG for Graph** | Nodes = entities/compositions; edges = hyper‑edges. Hash‑based addressing enables **content‑addressable sharding** across a cluster. |
| **Sparse Indexes** | Per‑predicate and per‑type secondary indexes (e.g., “all particles with charge +2/3”). Built on‑demand, cached in a distributed key‑value store (Cassandra, DynamoDB). |
| **Versioned Views** | A *snapshot* is a pointer to a log offset; any query can be run against a historic snapshot, giving full reproducibility. |
| **Garbage Collection** | Unreferenced *hypothesis* entities older than a configurable TTL are archived but never deleted, preserving the audit trail. |
| **Horizontal Scaling** | Workers (fact‑status engine, job checkers, layer builders) are stateless containers auto‑scaled by Kubernetes. The CAS ensures that adding new entities never requires reshuffling existing hashes. |

Because every identifier is content‑derived, **adding a new entity never changes existing IDs** – the network can grow indefinitely (D‑3, D‑7).

---

## 8. Five Biggest Risks / Mistakes  

| # | Risk | Why it breaks the foundation | Mitigation |
|---|------|-----------------------------|------------|
| 1 | **Mutable IDs** – allowing an entity’s GEID to change after creation. | All downstream CRs, facts, and jobs become dangling; provenance is lost. | Enforce *append‑only* creation; any “change” writes a new version with a new hash, preserving the old one. |
| 2 | **Copy‑blind provenance** – treating every citation as independent. | Violates D‑15; a single experiment could be counted as multiple sources, inflating verification. | Compute `independence_hash` from raw data/DOI; reject sources whose hash matches an existing one unless explicitly marked as a new independent measurement. |
| 3 | **Centralised “entity AI”** – loading a full language model per entity. | Breaks X‑13 (no heavyweight per entity) and kills scalability. | Keep IS as a thin contract; share a pool of generic workers that load the model only when needed. |
| 4 | **Monolithic graph storage** – a single relational DB for all entities. | Limits depth, slows neighbour checks, and makes distributed scaling impossible. | Use a content‑addressable Merkle‑DAG + distributed log; relational tables only for metadata (indexes). |
| 5 | **Implicit merging of hypotheses** – promoting a hypothesis to fact without ≥ 3 independent sources. | Leads to “silent” facts, violating D‑9, D‑12, D‑15. | Gate conversion through an automated “hypothesis‑resolution” job that checks the source count before creating a verified FactRecord. |

---

**In summary**, the FOUNDATION consists of immutable, content‑addressable identifiers, a hypergraph of compositions, provenance‑rich fact records, a stateless neighbour‑check engine, and ultra‑lightweight intelligence stubs. All operations are event‑sourced, versioned, and horizontally scalable, providing a solid base on which every higher layer can be recursively constructed without ever rebuilding the core.
