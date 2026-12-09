# Roadmap

Status as of 2026-12-09. Nothing counts as done until tests show it works.

## Done

| Item | Evidence |
|---|---|
| AI Capability Registry: 474 entries (models, agents, tools, knowledge sources, engines, storage and database providers) with validator and filters | `python3 registry/tools/registry.py validate` → 0 errors |
| Web research pass for models released through December 2026 | `registry/entries/13-research-2026.yaml`, with sources on every entry |
| Storage spec Phase 1 (inspection) and Phase 2 (storage abstraction, local storage manager, provider registry) | `docs/storage/PHASE-1-2-REPORT.md`; `python3 -m pytest tests/` → 19 passed |
| Requirement documents saved | `specs/01`, `specs/02`, `specs/03` |
| **First working version of the development swarm** (`hive/`): provider-agnostic model layer with hard cost limits, think tank (independent proposals → cross-critique → synthesis with recorded minority opinions and acceptance tests), competing parallel builds with failure/stall reassignment, automated QA in headless Chromium, selection, repair by a non-author with a full-suite regression guard, adversarial review verified by the reviewer, git history per agent, permanent project record on `storage/`, release report awaiting creator approval | `python3 -m pytest tests/` → 33 passed; `python3 -m hive drill` → release candidate (scripted agents) |
| Free local AI running here: Qwen3-Coder-30B-A3B (coding) and Qwen3-Embedding-0.6B (memory search), no account, no cost | `docs/storage/PHASE-4-REPORT.md` |
| **Not yet verified with real AI models** | Needs an API key: `python3 -m hive create "…"` has never run against a live model |

## First build: one thin path through the whole platform (steps 1–5 built; 6 not started)

Rather than half-building every division, build one complete path from request to tested game:

1. **Controller core:** a task graph with dependencies, a provider-agnostic model adapter (Claude plus at least one other provider, swappable), and limits on tokens and cost per task and per project.
2. **Think tank, first version:** N agents write proposals independently, then review each other's, then merge. Every proposal and critique, including minority views, is stored permanently.
3. **Independent builds:** each agent builds its version in its own directory (`builds/<agent>/`, every change committed under the agent's name), and the controller compares them.
4. **QA gate:** the build runs in a headless browser with Playwright and scripted gameplay tests. A bug goes back to a different agent to fix, then a third agent re-checks the fix. The release report uses Passed / Unresolved / Unverified.
5. **Project record:** decisions, bugs, fixes and test results in one versioned store (built on `storage/`).
6. **Dashboard:** describe a game, watch the agents work, compare builds, approve or reject.

**First target:** small 2D browser games (single-file HTML5 canvas now; Phaser or a Godot web export later), because they are the easiest to build, run and test fully automatically. Other engines, asset generation, the in-game swarm and adapters for existing games come later, each plugged in through the same adapter layer.

The in-game swarm's first proof: a small game with a few local NPCs, plus isolation tests (see `docs/architecture/swarm-separation.md`).

## Storage spec phases (from `specs/02`, section 21)

| Phase | Status |
|---|---|
| 1. Inspect and document | Done |
| 2. Storage abstraction, local manager, provider registry | Done (19 tests passing) |
| 3. First verified free providers, canonical project storage | Canonical code and specs storage done (GitHub `kbn41891-code/You-eye`). First remote replica PASSED: GitHub branch storage (no new account). Others need sign-ins; plan in `docs/storage/expansion-plan.md` |
| 4. SQL memory, documents, semantic search, unified retrieval | Done: local and free (`docs/storage/PHASE-4-REPORT.md`, 12 tests); remote replicas blocked on accounts |
| 5. Additional AI and knowledge sources | Not started (research for spec section 4 not done) |
| 6. Replication schedule, backups, compression, dedup, migration | Partly built in Phase 2 (dedup, replication, migration); scheduling, compression and encryption not started |
| 7. Local SSD cache and predictive asset streaming | Not started |
| 8. Resource monitoring and background prioritization | Not started |
| 9. Offline-first operation and sync recovery | Not started |
| 10. Storage dashboard and discovery agents | Not started |
| 11. Full audits | Not started |
| 12. Ongoing expansion | Not started |

## Next steps, in order

1. **First live run** with a real model (needs an API key; about $1–4 per game at Opus 5.5 prices, hard-capped by `--budget`). Record what the agents actually produce and fix what breaks.
2. **Second provider** (OpenAI-compatible adapter exists; e.g. a free OpenRouter, Groq or Gemini key, or a local Ollama model) so the think tank has genuinely different models, not only different personas.
3. **Dashboard:** describe a game, watch progress from the record, compare builds side by side, approve or reject.
4. **Iteration loop:** the creator's feedback on a release candidate becomes a new request against the same project.
5. **Gameplay-feel QA:** scripted bot play (does a simple bot survive, can the game be won, difficulty curve measured).
