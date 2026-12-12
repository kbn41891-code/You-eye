# Universal Autonomous Multi-AI Game Creation Platform

A platform where many AI systems research, design, build, test and improve games from a plain-language description, and coordinate AI agents inside those games.

**Status:** early. Requirements are written down. The AI Capability Registry, the storage foundation and the first working version of the development swarm (think tank → competing builds → automated QA → repair → review → release candidate) are built and tested with scripted agents. It has not yet run against a live AI model (no API key yet). See [`docs/roadmap.md`](docs/roadmap.md).

## Layout

| Path | What it is |
|---|---|
| `specs/01-master-concept.md` | Master concept (creator's requirements) |
| `specs/02-storage-memory-local-first.md` | Storage, AI memory and local-first performance spec |
| `specs/03-free-ai-ecosystem-inventory.md` | Creator's AI ecosystem inventory |
| `specs/05-hive-experimental-intelligence.md` | HIVE Experimental Intelligence System (creator's requirements) |
| `docs/lab/EXPERIMENTAL-INTELLIGENCE.md` | What is built for spec 05, subsystem by subsystem, with evidence |
| `docs/roadmap.md` | What is done, what is next, phase status |
| `docs/decisions.md` | Decision log and open questions |
| `docs/architecture/swarm-separation.md` | Development swarm vs in-game swarm design |
| `docs/storage/PHASE-1-2-REPORT.md` | Storage phases 1–2: files, commands, test output, statuses |
| `registry/` | AI Capability Registry: 474 entries, format in `registry/SCHEMA.md` |
| `hive/` | Development swarm: controller, think tank, builds, QA (`qa_runner.cjs`, headless Chromium), repair, review, project record |
| `memory/` | Shared AI memory: versioned originals, keyword + semantic search (local model), conflicts, domains |
| `storage/` | Storage subsystem: back ends, central object store, capacity report |
| `lab/` | Experimental intelligence core: models with checked assumptions, uncertainty and sensitivity, solvers with convergence checks, validation ledger (`python -m lab`) |
| `tests/` | Test suite |

## Commands

```bash
python3 registry/tools/registry.py validate          # check every registry entry
python3 registry/tools/registry.py summary           # counts by category, access, license, status
python3 registry/tools/registry.py list --feeds 3d   # e.g. knowledge sources that help 3D work
python3 -m pytest tests/                              # run the test suite
python3 -m storage.capacity                           # storage capacity report (advertised vs verified)
python3 -m lab run lab/experiments/tennis_ball.yaml   # simulated experiment: full report with uncertainty
python3 -m hive.scout 120                             # one scout pass: new papers screened, 🔭 alerts
python3 -m hive drill                                 # offline pipeline drill (scripted agents, no cost)
python3 -m hive create "a lunar lander with fuel pickups" --budget 3   # real run; needs ANTHROPIC_API_KEY
```

Talk to the hive: `python -m hive.council "question"` gives one merged answer from several free models.

AI modules: `python -m hive.pool check` tests every reachable free AI live; `--providers auto` uses them all.

Requires Python 3.11+ with PyYAML, pytest, `google-genai` (Gemini, the free default) and `anthropic`; Node 18+ with Playwright (Chromium) for QA.
Generated projects go to `projects/` (ignored here; each is its own git repository).

## Rules that apply to everything here

- Nothing is reported as working without test evidence: Passed / Unresolved / Unverified.
- Never fabricate capacity, connections, capabilities or results.
- Keys and passwords never go in this repository.
