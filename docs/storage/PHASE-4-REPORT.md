# Storage spec Phase 4: persistent memory, document storage, semantic indexing, unified retrieval

Date: 2026-12-09. Statuses follow `specs/02` §20.

## What was built

| File | Purpose |
|---|---|
| `memory/memory.py` | Shared AI memory: originals in the ObjectStore (versioned, hashed, provenance), SQLite records, FTS5 keyword index, vector index, link graph, access log, domain-separated handles, index rebuild |
| `memory/embed.py` | Local embedding model (Qwen3-Embedding-0.6B, GGUF, via llama.cpp): free, offline, no data leaves the machine |
| `memory/__main__.py` | `python -m memory ingest / search / stats / rebuild` |
| `hive/local_server.py` | Runs a free local model as an OpenAI-compatible server with weight repacking off (otherwise it runs out of memory on 16 GB) |
| `tests/test_memory.py` | 12 memory tests |

Design decisions: originals are never replaced by indexes or summaries (§6); search returns current versions by default and history on request; contradictions are stored as `contradicts` links and attached to every hit they touch (§6 contradictory-evidence preservation); development and in-game memories are separate domains (swarm separation requirement).

## Commands run and results

- `pip install "llama-cpp-python[server]"` (built from source, CPU) → installed 0.3.38.
- Downloaded from Hugging Face: `Qwen3-Embedding-0.6B-Q8_0.gguf` (639 MB), `Qwen3-Coder-30B-A3B-Instruct-UD-Q2_K_XL.gguf` (11.8 GB) into `/home/user/models` (outside the repository).
- `python3 -m memory ingest` → 24 files, 272 chunks, 272 vectors in 154 s (CPU embedding, about 0.6 s per chunk).
- `python3 -m memory search "what happens if a game agent tries to change development files"` → top semantic hit: the domain-separation table in `docs/architecture/swarm-separation.md`.
- `python3 -m pytest` → 48 passed (19 storage, 17 swarm, 12 memory).
- Local coding model through `hive.local_server`: correct answers to two coding prompts at 5.8 and 7.8 tokens/s; about 13 GB RAM used.

## Status against §19 memory tests

| Test | Status | Evidence |
|---|---|---|
| Save and retrieve records | PASSED | `test_save_and_retrieve_original`, `test_memory_survives_restart` |
| Semantic retrieval | PASSED | `test_real_semantic_retrieval` (real local model; matches meaning without shared words) |
| Cross-agent retrieval | PASSED | `test_cross_agent_retrieval_and_permissions` |
| Source attribution | PASSED | `test_source_attribution` |
| Conflict preservation | PASSED | `test_conflicts_are_preserved_and_surfaced` |
| Version recovery | PASSED | `test_version_recovery_and_history` |
| Index rebuilding | PASSED | `test_index_rebuild_from_originals` |
| Large knowledge-base search | PASSED at 3,000 documents | 13 ms hybrid search (test-double embedder); real-model scale not yet measured |
| Domain isolation (dev vs in-game) | PASSED | `test_game_domain_is_isolated_from_development` |

## Unresolved / unverified

- UNRESOLVED: automatic conflict *detection* (finding contradictions without an agent flagging them) needs an AI judge; only explicit flagging exists.
- UNVERIFIED: knowledge extraction and structured summaries of long AI conversations (needs an AI model in the loop; the local model now makes this possible).
- UNVERIFIED: PDF and other binary text extraction (only text, Markdown, code, JSON, YAML and HTML).
- BLOCKED: remote replicas of memory (Turso, Neon, Supabase, Qdrant Cloud, etc.) need the creator's accounts.
- Embedding is slow on this CPU (about 0.6 s per chunk); batching not yet optimized.
- Swarm runs (`hive`) do not yet write into this shared memory; next step.
