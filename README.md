# Universal Autonomous Multi-AI Game Creation Platform

A platform where many AI systems research, design, build, test and improve games from a plain-language description, and coordinate AI agents inside those games.

**Status:** early. Requirements are written down. The AI Capability Registry and the storage foundation are built and tested. The controller, think tank, QA gate and game creation are not built yet. See [`docs/roadmap.md`](docs/roadmap.md).

## Layout

| Path | What it is |
|---|---|
| `specs/01-master-concept.md` | Master concept (creator's requirements) |
| `specs/02-storage-memory-local-first.md` | Storage, AI memory and local-first performance spec |
| `specs/03-free-ai-ecosystem-inventory.md` | Creator's AI ecosystem inventory |
| `docs/roadmap.md` | What is done, what is next, phase status |
| `docs/decisions.md` | Decision log and open questions |
| `docs/architecture/swarm-separation.md` | Development swarm vs in-game swarm design |
| `docs/storage/PHASE-1-2-REPORT.md` | Storage phases 1–2: files, commands, test output, statuses |
| `registry/` | AI Capability Registry: 474 entries, format in `registry/SCHEMA.md` |
| `storage/` | Storage subsystem: back ends, central object store, capacity report |
| `tests/` | Test suite |

## Commands

```bash
python3 registry/tools/registry.py validate          # check every registry entry
python3 registry/tools/registry.py summary           # counts by category, access, license, status
python3 registry/tools/registry.py list --feeds 3d   # e.g. knowledge sources that help 3D work
python3 -m pytest tests/                              # run the test suite
python3 -m storage.capacity                           # storage capacity report (advertised vs verified)
```

Requires Python 3.11+ with PyYAML and pytest.

## Rules that apply to everything here

- Nothing is reported as working without test evidence: Passed / Unresolved / Unverified.
- Never fabricate capacity, connections, capabilities or results.
- Keys and passwords never go in this repository.
