# Architecture: one coordination core, two separated swarms

Status: **proposed design, not yet implemented** (except the read-only storage handle, see below).
Requirement source: `specs/01-master-concept.md`, final section, "Design requirement for future development".

> The development swarm and the in-game swarm should share a common coordination architecture
> but have separate permissions, resource controls and execution environments.

## The design

**One coordination core, run as two separate domains.** Both swarms use the same code for the agent registry, task scheduling, messaging, the capability model, memory access and budget tracking. Each domain runs its own separate copy of that core.

| | Development domain | In-game domain |
|---|---|---|
| Agents | Researchers, designers, builders, testers | NPCs, enemies, factions, world systems |
| Tools allowed | Code repository, build tools, test runners, AI model APIs | Game-state reads and actions within that game's rules only |
| Credentials | Its own keys | Separate keys with tighter limits, or local models only |
| Resource limits | Per-project cost limit | Per-game-session limits on time, memory, compute and cost |
| Where it runs | Build sandboxes | The game's own runtime process or container |
| Storage | Project memory and git history | The game's save and world state |

## The bridge between them

The two domains are connected only by a narrow, logged bridge:

- **Development to game:** only through finished releases or configuration that has passed the QA gate. Development agents can control a game only in a separate test copy, never in a live game.
- **Game to development:** one-way data only: telemetry, behavior logs, and crash and bug reports. Development agents can read it, and the game side cannot reach back.

## Enforcement is in the infrastructure, not in instructions

Permissions come from separate credentials, network rules and limits on which tools each agent can call, not from telling a model "don't do that." Even a misbehaving agent cannot cross over.

## The separation is tested like any feature

The QA gate includes isolation tests, such as "an in-game agent tries to call a build tool and is denied," reported as Passed, Unresolved or Unverified.

## Related requirements from the storage spec

`specs/02-storage-memory-local-first.md` adds:
- **Priority order:** gameplay (rendering, input, physics, essential NPCs, required streaming) always outranks the development swarm, think tank, indexing and backups (section 11).
- **Local intelligence:** NPCs must keep working with no internet or AI provider (section 12).

## What exists today

`storage/store.py` provides permission-checked handles. `tests/test_storage.py::test_permission_enforcement` shows an `in-game-swarm` handle reading but being denied writes and deletes, with the denials logged. That is the first enforced piece of this design. The rest (separate processes, credentials, network rules and the bridge) is not built yet.
