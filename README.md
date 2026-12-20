# Betterment

Universal Total Decomposition and Universal Compositional Intelligence.
Concept originator: Kory Newman.

A continuously expanding network of independent, interconnected intelligences that
decompose, connect and verify reality, built from the foundation of reality upward:
fundamental particles first, then composite particles, elements and isotopes, molecules,
and on up, filling every known building block before attempting the unknown.

## Status

- **Foundation built** (implementation step 1): permanent entity identities, facts stored per
  source with independence tracking, computed status, relationships and compositions,
  explicit unknowns, tamper-evident history, neighbour checks as code, and an intelligence
  card for every entity.
- **Layer 0 built**: the 17 Standard Model particles and their 13 antiparticles, from PDG 2026,
  NIST CODATA and Wikidata, with every experiment behind each value counted as its own source.
  All checks pass. See [`atlas/layer-0/`](atlas/layer-0/README.md).
- **Every entity learns from the literature**: it watches INSPIRE-HEP for new papers that name
  it, and a shared model reads each abstract as that entity. The notes are quoted, checked word
  for word, and kept as leads to verify, never as facts. Commands: `python3 -m betterment watch`,
  `python3 -m betterment read`.
- **Team review of Layer 0** under way; next: Layer 1 (composite particles).
- How closely the build follows the specification: [`specs/02-spec-coverage.md`](specs/02-spec-coverage.md).
- How far the free resources go: [`docs/resource-forecast.md`](docs/resource-forecast.md); timeline for everything: [`docs/timeline.md`](docs/timeline.md).

## Layout

| Path | What it is |
|---|---|
| `specs/00-creator-directives.md` | How Betterment is built: bottom-up order, three-source rule, neighbour checks, build team |
| `specs/01-betterment-master-reference.md` | Master reference, edition 1.21 (1.1 plus the 1.2 addendum), unedited |
| `specs/originals/` | The original Word documents |
| `betterment/` | The foundation: `store.py`, `status.py`, `rules.py`, `cards.py`, `layer0.py`, source fetchers |
| `data/layer0/raw/` | Source data exactly as fetched (PDG, CODATA, Wikidata); every build starts from here |
| `atlas/layer-0/` | Generated intelligence cards, one per particle, plus a summary table |
| `team/` | The build team: checklists, design proposals, reviews, comparisons and decisions |
| `tests/` | Tests for the foundation and Layer 0 |

## Commands

```bash
python3 -m betterment build                          # rebuild everything from saved source data
python3 -m betterment card bt:particle/top-quark     # print one entity's intelligence card
python3 -m pytest -q tests                           # run the tests
python3 -m betterment.sources.pdg_fetch data/layer0/raw/pdg.json   # refresh PDG data (pip install pdg)
python3 -m betterment.sources.other_fetch data/layer0/raw          # refresh CODATA and Wikidata
```

## Rules that apply to everything here

- No fact is trusted from any AI's memory. An AI is never a source; its answers are leads.
- Verified means three independent roots agree. Copies of one original count once.
- Disagreements are kept, never averaged away. Unknowns stay explicit.
- A section is done only when every team member signs off; disagreements go to the creator.
- Keys and passwords never go in this repository.
