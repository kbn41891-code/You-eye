# Storage, Memory and Local-First System: Phase 1 and Phase 2 report

Date: 2026-12-09. Spec: [`specs/02-storage-memory-local-first.md`](../../specs/02-storage-memory-local-first.md).
Statuses follow spec section 20: PASSED, FAILED, UNRESOLVED, UNVERIFIED, BLOCKED, NOT APPLICABLE.

## Phase 1: inspection of the existing platform

What existed before this phase:

| Area | State before Phase 1 |
|---|---|
| Repository | None. Work lives in a temporary cloud container at `/home/user/game-platform`, not yet committed to any repository. **Risk: everything is lost when the container is reclaimed.** |
| Storage | None. No providers, no object store. |
| Memory | Only the AI Capability Registry (`registry/`): YAML files plus a validator. No database, no search beyond field filters. |
| Game execution | None. No game, engine or runtime has been built yet. |
| Performance architecture | None. |
| Machine | 4 CPUs, 15 GB RAM, about 64 GB free disk, no GPU. Python 3.13, SQLite 3.53, pytest 9.1. |

Nothing existed that this work could replace, so no existing system was changed, except the registry, which was extended without removing anything.

## Phase 2: storage abstraction, local storage manager, provider registry

### Files added or changed

| File | Purpose |
|---|---|
| `specs/02-storage-memory-local-first.md` | The spec, stored verbatim as a canonical requirement |
| `storage/backends.py` | Common back-end interface; `LocalBackend` (disk, atomic writes, cleans up interrupted transfers); `SimulatedBackend` (tests and failure drills only, never counted as capacity) |
| `storage/store.py` | `ObjectStore`: content-addressed storage with deduplication, integrity checks, replication across back ends, version history, soft delete and restore, provenance, audit log, scrub and repair, migration, manifest backup and recovery, permission-checked handles |
| `storage/capacity.py` | Spec section 16 capacity report (advertised vs verified, kept separate by type) |
| `storage/__init__.py` | Package exports |
| `tests/test_storage.py` | 19 tests covering the storage tests in spec section 19 |
| `conftest.py` | Lets pytest import the package from the project root |
| `registry/entries/14-storage-providers.yaml` | 37 storage and database providers with researched free tiers and source links |
| `registry/tools/registry.py` | New `storage` and `database` categories, plus validation of each provider's storage details |

### How it works

- **One interface for every provider.** Local disk today. MEGA, R2, B2 and others in Phase 3, most likely through rclone, which supports 70+ providers.
- **Content addressing.** Each file is stored under its SHA-256 hash, so identical content is stored once, and every read is checked against the hash.
- **Replication.** Each object is copied to `replicas` back ends, local disk first (local-first). If a copy is missing or corrupt, it is replaced from a healthy copy.
- **Nothing is silently lost.** Deletes are soft and can be restored. Only objects no record refers to can be purged. If every back end is full or down, the write fails loudly rather than pretending to succeed.
- **Provenance.** Every record keeps its project, source, creation time, version and a free-form provenance object (spec section 6).
- **Permissions.** Each agent or swarm gets a handle with read, write and delete rights. The in-game swarm can be given read-only access, which matches the dev/in-game separation requirement. Denied attempts are logged.
- **Manifest recovery.** The SQLite manifest can be backed up to every back end, and rebuilt from the newest backup if the local copy is lost.

### Commands executed and actual output

```
$ python3 registry/tools/registry.py validate
474 entries, 0 errors

$ python3 -m pytest tests/ -v
19 passed in 0.41s

$ python3 -m storage.capacity     (excerpt)
  Advertised total ...............     118 GB  (16 providers)
  Advertised AND agent-usable ....     105 GB
  VERIFIED provisioned ...........       0 GB  (only tested connections count)
```

Mutation check: with the hash comparison in `read_object` disabled, `test_integrity_verification_repairs_corrupt_copy` failed (1 failed, 18 passed). With the code restored, all 19 passed. So the integrity test does detect a broken check.

### Spec section 19 storage tests

| Test | Status | Evidence / note |
|---|---|---|
| Upload | PASSED | `test_upload_and_download` |
| Download | PASSED | `test_upload_and_download` |
| Search | PASSED | `test_search` (by name, source and provenance text, filtered by project; semantic search is Phase 4) |
| Update | PASSED | `test_update_keeps_version_history` |
| Delete | PASSED | `test_delete_and_restore` |
| Restore | PASSED | `test_delete_and_restore`, `test_restore_after_losing_local_disk` |
| Provider failure | PASSED (simulated) | `test_provider_failure_falls_back`, `test_writes_continue_when_a_provider_is_down`. Real provider outages are UNVERIFIED until Phase 3. |
| Quota exhaustion | PASSED (simulated) | `test_quota_exhaustion_spills_to_next_provider`, `test_all_providers_full_is_an_error_not_silent_loss` |
| Migration | PASSED (simulated) | `test_migration` |
| Duplicate detection | PASSED | `test_duplicate_detection` |
| Integrity verification | PASSED | `test_integrity_verification_repairs_corrupt_copy`, plus the mutation check above |
| Backup recovery | PASSED | `test_backup_recovery_of_manifest` |
| Interrupted transfer | PASSED (local) | `test_interrupted_transfer_leaves_no_partial_object`. Resuming interrupted remote transfers is UNVERIFIED (Phase 3). |
| Permission enforcement | PASSED | `test_permission_enforcement` |

### Spec section 20 acceptance criteria (whole subsystem)

| # | Criterion | Status |
|---|---|---|
| 1 | Multiple authorized providers genuinely connected | BLOCKED: accounts must be created and authorized by the creator |
| 2 | Files stored and retrieved across them | UNVERIFIED for real providers; PASSED for local and simulated back ends |
| 3 | Combined capacity accurately calculated | UNRESOLVED: the report works and shows 0 GB verified, but advertised figures are unconfirmed and 5 providers have unknown sizes |
| 4 | Canonical persistent storage for project information | BLOCKED: the project is not in any repository and no remote copy exists |
| 5 | Agents can search and retrieve shared memory | UNRESOLVED: text search works; semantic search and agent integration are Phase 4 |
| 6 | Original sources and provenance preserved | PASSED at the storage layer |
| 7 | Backups independently restorable | PASSED (simulated remote); UNVERIFIED on real providers |
| 8 | New providers discovered and integrated | UNRESOLVED: discovery so far is a manual research pass; discovery agents are Phase 10 |
| 9 | Games run without cloud dependence | NOT APPLICABLE yet: no game exists (Phases 7 to 9) |
| 10 | Background AI cannot override game priorities | UNVERIFIED (Phase 8) |
| 11 | Offline operation and sync recovery demonstrated | UNVERIFIED (Phase 9) |
| 12 | All advertised functionality verified by tests | UNRESOLVED: the subsystem is in progress |

### Unresolved problems and known limits

1. **No canonical copy exists outside this container.** This is the most urgent issue. A GitHub repository fixes it for code and specs.
2. Objects are handled as whole byte strings in memory. Multi-GB assets need chunked streaming (Phase 6/7).
3. The manifest is a single local SQLite file between backups. Backups are manual calls for now; scheduling comes with Phase 6.
4. Advertised free tiers come from secondary sources that often conflict (see `report:` and `sources:` on each registry entry). They need checking against each provider's official page before Phase 3.
5. Not researched yet: AI services as memory sources (spec section 4), and free-tier sizes for Firebase, Appwrite, ImageKit, UploadThing, Oracle, Qdrant Cloud and Firestore.
6. Encryption at rest is not implemented yet. Remote copies should be encrypted client-side before upload (restic or rclone crypt are candidates).

### Next steps (Phase 3: needs the creator)

1. Choose a GitHub repository so the project has a canonical home.
2. Choose 2 or 3 first providers. Recommended: **Cloudflare R2 (10 GB) or Backblaze B2 (10 GB)** for object storage with a proper API, plus **MEGA (20 GB)** or **Google Drive (15 GB)** for the largest free file space. All have official APIs and rclone support.
3. The creator creates those accounts. Each key is supplied through the environment's secure credential store, never in chat or files.
4. Then: an rclone-backed `RemoteBackend`, a live connection test per provider (upload, download, verify, delete), and a move from advertised to verified capacity only when those tests pass.
