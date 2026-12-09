# Roadmap

Status as of 2026-12-09. Nothing counts as done until tests show it works.

## Done

| Item | Evidence |
|---|---|
| AI Capability Registry: 474 entries (models, agents, tools, knowledge sources, engines, storage and database providers) with validator and filters | `python3 registry/tools/registry.py validate` → 0 errors |
| Web research pass for models released through December 2026 | `registry/entries/13-research-2026.yaml`, with sources on every entry |
| Storage spec Phase 1 (inspection) and Phase 2 (storage abstraction, local storage manager, provider registry) | `docs/storage/PHASE-1-2-REPORT.md`; `python3 -m pytest tests/` → 19 passed |
| Requirement documents saved | `specs/01`, `specs/02`, `specs/03` |

## Recommended first build: one thin path through the whole platform

Rather than half-building every division, build one complete path from request to tested game:

1. **Controller core:** a task graph with dependencies, a provider-agnostic model adapter (Claude plus at least one other provider, swappable), and limits on tokens and cost per task and per project.
2. **Think tank, first version:** N agents write proposals independently, then review each other's, then merge. Every proposal and critique, including minority views, is stored permanently.
3. **Independent builds:** each agent team builds its version on its own git branch, and the controller compares them.
4. **QA gate:** the build runs in a headless browser with Playwright and scripted gameplay tests. A bug goes back to a different agent to fix, then a third agent re-checks the fix. The release report uses Passed / Unresolved / Unverified.
5. **Project record:** decisions, bugs, fixes and test results in one versioned store (built on `storage/`).
6. **Dashboard:** describe a game, watch the agents work, compare builds, approve or reject.

**First target:** small 2D browser games (Phaser, or a Godot web export), because they are the easiest to build, run and test fully automatically. Other engines, asset generation, the in-game swarm and adapters for existing games come later, each plugged in through the same adapter layer.

The in-game swarm's first proof: a small game with a few local NPCs, plus isolation tests (see `docs/architecture/swarm-separation.md`).

## Storage spec phases (from `specs/02`, section 21)

| Phase | Status |
|---|---|
| 1. Inspect and document | Done |
| 2. Storage abstraction, local manager, provider registry | Done (19 tests passing) |
| 3. First verified free providers, canonical project storage | Canonical code and specs storage done (GitHub `kbn41891-code/You-eye`). Remote file storage **blocked** on the creator's provider accounts |
| 4. SQL memory, documents, semantic search, unified retrieval | Not started |
| 5. Additional AI and knowledge sources | Not started (research for spec section 4 not done) |
| 6. Replication schedule, backups, compression, dedup, migration | Partly built in Phase 2 (dedup, replication, migration); scheduling, compression and encryption not started |
| 7. Local SSD cache and predictive asset streaming | Not started |
| 8. Resource monitoring and background prioritization | Not started |
| 9. Offline-first operation and sync recovery | Not started |
| 10. Storage dashboard and discovery agents | Not started |
| 11. Full audits | Not started |
| 12. Ongoing expansion | Not started |
