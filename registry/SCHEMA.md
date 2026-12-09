# AI Capability Registry — entry format

The registry is the controller's inventory of every AI system the platform might use.
One YAML file per category in `entries/`. Each file holds a list of entries.

Entries record **what has been reported** about a system. They do not prove that it works.
Nothing gets `verification.status: passed` until the platform has connected to it, run a
test task and stored the evidence. Licenses, limits and free access change frequently, so treat
every reported field as needing re-checking.

## Fields

| Field | Required | Values / meaning |
|---|---|---|
| `id` | yes | Unique lowercase slug, e.g. `qwen-coder` |
| `name` | yes | Display name |
| `kind` | yes | `model_family`, `model`, `agent` (uses a model to do work), `tool` (software/workflow), `service` (hosted provider), `dataset`, `knowledge_base`, `documentation` |
| `category` | yes | `text`, `code`, `image`, `audio`, `video`, `3d`, `simulation`, `testing`, `automation`, `provider`, `knowledge`, `retrieval`, `vision`, `engine`, `design` |
| `feeds` | no | Categories this source improves (mainly for knowledge sources), e.g. `[image, 3d]` |
| `capabilities` | yes | List of capability tags from `CAPABILITIES` in `tools/registry.py` |
| `platform_roles` | no | Roles it could fill: `think_tank`, `innovation`, `development`, `research`, `testing`, `assets`, `in_game` |
| `access` | yes | List of ways to obtain it (see below) |
| `hardware` | yes | `hosted`, `none` (data only), `cpu`, `consumer_gpu` (≈8–16 GB VRAM), `high_vram_gpu` (≈24 GB+), `multi_gpu`, `varies_by_size`, `unknown` |
| `license` | yes | `{reported: <text>, commercial_use: yes / no / conditional / unknown}` |
| `limitations` | no | Free text |
| `verification` | no (defaults to unverified) | `{status: unverified / passed / unresolved, last_checked: <date or null>, evidence: <path/link or null>}` |
| `notes` | no | Free text |

### `access` items

| `type` | Meaning |
|---|---|
| `hosted_free` | Someone else's servers, free tier, usually rate-limited |
| `hosted_paid` | Someone else's servers, paid per use |
| `open_weight` | Downloadable weights; you supply the hardware |
| `free_software` | Free tool or infrastructure that runs models or does the work |
| `paid_software` | Software you buy once or license |
| `open_data` | Downloadable dataset or reference material |
| `trial` | Temporary credits. **Never counted as permanently free** |

Each access item has `connection`: `api`, `local_runtime`, `library`, `cli`, `gui`, `ide_extension`, `download`, `website`.

## Compact form

Entries may be written on one line. The loader expands them:

```yaml
- {id: kokoro, name: Kokoro, kind: model, category: audio, capabilities: [tts], roles: [in_game],
   access: [open_weight/local_runtime], hardware: cpu, license: ["Apache 2.0", yes]}
```

- `access` items may be `"type/connection"` strings.
- `license` may be `[reported, commercial_use]`.
- `roles` is short for `platform_roles`.
- `verification` may be omitted; it defaults to `unverified`.

## Knowledge sources

Category `knowledge` holds reference data that gives agents understanding, not finished assets:
anatomy, real material values, species behavior, historical reference, terrain, game-design
writing, API docs. Research agents retrieve from these and pass the facts to generators as
detailed specs and prompts. `feeds` records which kinds of work each source improves.
Reading a source for facts is different from copying its content into a game: `commercial_use`
describes copying.

## Status rules (same as the QA gate)

- `unverified`: not enough evidence. **Every new entry starts here.**
- `passed`: connected and completed a test task. Evidence must be stored.
- `unresolved`: tested and a known problem remains (e.g. rate limit too low, broken API).

An agent cannot set `passed` on its own integration. An independent test run must produce the evidence.
