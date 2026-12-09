# Universal Autonomous Storage, AI Memory, and Local-First Game Performance System

**Complete implementation specification.** Provided by the creator on 2026-12-09. Stored verbatim as a canonical requirement; do not edit. Record changes as new versions.

## 1. Primary objective

Build a unified, autonomous, continuously expandable storage and memory infrastructure for the Universal Autonomous Multi-AI Game Creation Platform. The system must acquire and maximize legitimately available free storage, connect as many useful free storage providers and AI knowledge services as possible, preserve all important information, provide persistent searchable memory to every authorized AI agent, and allow games to run smoothly from local high-speed storage without depending on cloud availability or internet speed.

The architecture must combine distributed cloud storage, object storage, databases, vector databases, graph databases, AI conversation histories, API-accessible knowledge repositories, local AI models, local SSD storage, RAM, and GPU memory into one coordinated system.

Do not impose an arbitrary provider count or fixed storage ceiling. Continuously discover legitimate expansion opportunities. Never misrepresent temporary, restricted, inaccessible, or promotional capacity as permanent usable storage.

## 2. Central storage and memory controller

Build one central controller responsible for discovering, connecting, organizing, monitoring, optimizing, securing, expanding, and recovering all storage and memory resources.

Required responsibilities:

- Discover new free and low-cost storage providers.
- Discover free AI services and permitted AI conversation-storage opportunities.
- Discover free databases, vector databases, object storage, and developer resources.
- Research free API quotas, qualifying grants, educational allowances, research programs, and open-source project programs.
- Verify current availability, eligibility, restrictions, licensing, privacy, commercial-use permissions, and API access.
- Connect providers through authorized APIs, MCP integrations, SDKs, and other supported interfaces.
- Allocate information to the most appropriate storage destination.
- Monitor actual usable capacity, consumption, quotas, expiration, inactivity, transfer limits, and provider availability.
- Detect failing, discontinued, restricted, or changed services.
- Migrate information to alternative providers when necessary.
- Maintain a unified storage inventory and search interface.
- Provide complete usage, cost, performance, reliability, and backup reports.

## 3. Storage provider discovery and integration

Research and evaluate as many legitimate providers as possible, including but not limited to: MEGA, Google Drive, Microsoft OneDrive, Dropbox, Box, Proton Drive, Filen, Koofr, pCloud, Icedrive, Sync.com, Internxt, iCloud Drive, Cloudflare R2, Cloudflare D1, Backblaze B2, Tigris, Google Cloud Storage, Supabase Storage, Firebase Storage, Appwrite, Cloudinary, ImageKit, UploadThing, and other newly discovered providers.

These are research candidates, not a guarantee of current free eligibility or API compatibility.

For each provider, record its exact free allowance, account requirements, API availability, supported operations, upload/download limits, rate limits, inactivity rules, expiration conditions, geographic restrictions, licensing, commercial-use restrictions, privacy practices, security features, and whether automated integration is possible.

Distinguish permanent free storage from temporary trials, promotional credits, restricted research access, educational benefits, paid services, and unknown eligibility.

Never create fake accounts, bypass restrictions, abuse quotas, or violate provider terms. Account registration, identity verification, authorization, and any paid activation require the user's involvement and approval.

## 4. AI services as knowledge and memory sources

Research all relevant AI providers and services that could legitimately retain, retrieve, or process project knowledge.

Investigate: Claude, ChatGPT, Gemini, Grok, DeepSeek, Mistral, Qwen, Microsoft Copilot, other free hosted AI services, and their APIs, connectors, permitted conversation-history access, file attachments, and knowledge repositories.

Determine whether each service permits automated storage and retrieval. Do not assume that conversation history is accessible through an API or permanently retained.

AI context windows are working memory, not guaranteed persistent storage. AI conversation histories must never be the sole authoritative copy of important project information.

Use AI services as additional knowledge contributors and retrieval tools wherever supported, while maintaining independent canonical memory.

## 5. Persistent AI memory system

Build a permanent, searchable memory infrastructure shared by authorized development agents, research agents, innovation agents, testing agents, and other platform subsystems.

Store: project specifications; requirements and acceptance criteria; research and source documents; AI conversations and agent debates; original proposals and competing hypotheses; decisions and reasons for decisions; code architecture and implementation history; task history and agent assignments; generated assets and their provenance; bugs, fixes, tests, and test results; game design concepts and prototypes; player behavior and game-development research; provider documentation and integration knowledge; model versions, tool versions, and compatibility information; lessons learned and unresolved questions.

Use a combination of: SQL databases for structured project records; document databases for flexible records; vector databases for semantic retrieval; graph databases or graph structures for relationships; object storage for large original files; local storage for active and frequently used information.

Evaluate Neon, Turso, Supabase, Cloudflare D1, MongoDB Atlas, Qdrant, Pinecone, Upstash, Firestore, and other suitable services. Verify actual free-tier limits and restrictions before integration.

## 6. Memory processing and optimization

Implement: semantic indexing and retrieval; text extraction from documents; knowledge extraction from long AI conversations; structured summaries linked to original source records; deduplication; compression; version history; source and timestamp preservation; conflict detection; contradictory-evidence preservation; relationship mapping; relevance ranking; memory expiration rules for genuinely temporary information; configurable retention for important records; rebuilding of lost or corrupted search indexes.

Never discard original source information merely because a summary or embedding has been generated.

Every significant memory record must retain its source, creation time, project association, version, and provenance.

## 7. Distributed storage allocation

Create intelligent storage allocation rules. Store:

- Source code in version-controlled repositories.
- Large generated assets in object storage.
- Specifications and documents in document storage.
- Structured project history in SQL databases.
- Semantic representations in vector databases.
- Relationships in graph storage.
- Large backups across independent providers.
- Active gameplay content on local SSDs.
- Frequently accessed knowledge in local memory caches.
- Temporary information in appropriately limited temporary storage.

Avoid storing unnecessary duplicates. Maintain multiple independent copies of irreplaceable information and critical project files.

Support automatic migration when providers reach capacity, become unavailable, change terms, or discontinue services.

## 8. Local-first high-performance game runtime

This is a mandatory architectural requirement.

Games must run from local high-speed storage rather than relying on remote cloud storage for real-time gameplay.

Use the local SSD for: game executables; runtime dependencies; active world and level data; frequently used game assets; character models, textures, animations, and audio; physics and gameplay data; shader caches and compiled resources; active save data; frequently accessed NPC behavior and memory; required offline resources.

Use RAM for active working data and GPU VRAM for appropriate rendering and graphics resources.

Never make frame rendering, player input, physics, or essential gameplay wait for cloud API responses, remote databases, or internet downloads.

## 9. Local intelligent cache

Build a persistent local cache manager. Capabilities:

- Cache frequently used files and assets.
- Predict upcoming asset requirements.
- Prefetch likely-needed assets.
- Prioritize active and nearby game content.
- Load assets asynchronously.
- Verify downloads and file integrity.
- Evict low-priority cached data when necessary.
- Maintain configurable cache size limits.
- Detect duplicates.
- Recover interrupted downloads.
- Track cache hit rates, misses, loading times, and storage usage.
- Maintain local copies of essential offline information.

The cache must distinguish between authoritative stored files and replaceable cached copies.

## 10. Predictive game asset streaming

Predict future content needs based on: player location; movement and direction; level transitions; known gameplay events; nearby world regions; mission progression; NPC activity; expected environment and asset requirements.

Check whether needed content exists locally. If not, download, verify, and cache it in the background before it is required whenever practical.

Use engine-supported asynchronous resource loading and asset delivery systems. Evaluate Godot, Unity Addressables, Unreal Engine asset streaming, and other suitable technologies.

Never assume all engines or platforms support identical streaming capabilities.

## 11. Background resource management

Implement a resource-priority scheduler.

Monitor: CPU utilization; GPU utilization; RAM usage; GPU VRAM usage; SSD throughput and latency; network bandwidth; storage availability; game frame times; background agent resource consumption.

Priority order:

1. Real-time game rendering.
2. Player input and responsiveness.
3. Physics and essential gameplay.
4. Essential NPC behavior.
5. Required asset streaming.
6. Nonessential local AI.
7. Development swarm operations.
8. AI research and Think Tank activity.
9. Memory indexing and synchronization.
10. Compression, backup, and maintenance.

Throttle, pause, defer, or reschedule background tasks when they threaten gameplay performance.

Never allow autonomous AI research, asset generation, indexing, synchronization, or backups to consume resources needed for smooth gameplay.

## 12. Local AI and NPC intelligence

Keep real-time game intelligence local wherever practical.

Use: behavior trees; state machines; utility-based decision systems; pathfinding; local memory; deterministic fallback behavior; small local AI models when appropriate; larger AI models selectively when resources permit.

Do not require every NPC to contact a remote AI service to make decisions.

NPCs must continue functioning if internet access or an external AI provider becomes unavailable.

## 13. Offline-first operation

The game and essential platform functions must remain usable during internet outages wherever technically possible.

Maintain: local game executables; required local assets; essential NPC intelligence; local saves; local project records; searchable cached knowledge; pending synchronization queues.

When connectivity returns: synchronize changes; resolve version conflicts; verify transferred data; resume interrupted uploads and downloads; update remote backups; reconcile distributed records.

Cloud outages must not interrupt already-loaded gameplay.

## 14. Security and privacy

Implement: secure credential management; encrypted connections; encryption at rest where supported; least-privilege permissions; provider-specific access controls; sandboxed generated code; network restrictions; audit logs; data provenance; configurable retention; secure deletion where supported; provider privacy and training-policy tracking.

Never store API keys or passwords in public repositories, ordinary project documents, or unprotected agent conversations.

Never transmit private project information to external AI providers without appropriate authorization and awareness of their data policies.

## 15. Cost control

The default strategy is free-first.

Implement: per-provider budgets; per-project budgets; per-agent budgets; daily and monthly spending limits; transfer and operation monitoring; API usage tracking; GPU and compute cost monitoring; trial expiration monitoring; automatic paid-service blocking unless explicitly authorized.

Never silently upgrade, subscribe, purchase credits, or incur charges.

## 16. Storage expansion targets

- Initial engineering target: 100 GB of legitimately available distributed storage.
- Expanded target: 250 GB.
- Advanced target: 500 GB.
- Stretch target: 1 TB or more.

These are goals, not guaranteed free entitlements. Continuously search for additional capacity and opportunities.

Report separately: total advertised capacity; verified provisioned capacity; actually accessible capacity; available capacity; occupied capacity; duplicated capacity; temporary capacity; restricted capacity; capacity requiring payment; capacity unavailable to automated agents.

Do not count RAM, VRAM, context windows, temporary AI histories, and physical file storage as equivalent units.

## 17. Storage management dashboard

Create a responsive, phone-friendly interface showing: all connected providers; actual usable capacity; remaining capacity; storage distribution; local SSD usage; local cache usage; database usage; AI memory volume; backup health; synchronization status; provider errors; API limits; free-tier expiration and inactivity warnings; cost exposure; recent storage activity; newly discovered services; pending integration opportunities.

Allow authorized manual uploads, downloads, migration, deletion, restoration, and permission management.

## 18. Autonomous storage research agents

Create specialized agents responsible for: discovering new providers; verifying free storage opportunities; evaluating API accessibility; testing integrations; auditing terms and licensing; optimizing memory; improving compression; improving search and retrieval; testing backups; detecting provider failures; discovering alternative architectures.

Require independent review before adding new providers to production.

Keep a record of failed integrations and reasons for rejection.

## 19. Mandatory testing

Test the actual system, not just the existence of its components.

Storage tests: upload; download; search; update; delete; restore; provider failure; quota exhaustion; migration; duplicate detection; integrity verification; backup recovery; interrupted transfer; permission enforcement.

Memory tests: save and retrieve records; semantic retrieval; cross-agent retrieval; source attribution; conflict preservation; version recovery; index rebuilding; large knowledge-base searches.

Performance tests: launch games from local SSD; play while cloud synchronization is active; play during background AI activity; simulate slow internet; disconnect internet; exhaust cache; stream upcoming assets; perform repeated world transitions; measure frame-time consistency and stuttering.

Record actual results, including failures and unresolved issues.

## 20. Acceptance criteria

The subsystem is not complete until:

1. Multiple authorized providers are genuinely connected.
2. Files can be stored and retrieved across them.
3. Combined capacity is accurately calculated.
4. Important project information has canonical persistent storage.
5. Authorized agents can search and retrieve shared memory.
6. Original source material and provenance are preserved.
7. Backups can be independently restored.
8. New eligible providers can be discovered and integrated.
9. Local games operate without depending on cloud availability.
10. Background AI work cannot override real-time game priorities.
11. Offline operation and synchronization recovery are demonstrated.
12. All advertised functionality is verified by actual tests.

Use the statuses PASSED, FAILED, UNRESOLVED, UNVERIFIED, BLOCKED, and NOT APPLICABLE.

Never mark an untested feature as complete. Never fabricate storage capacity, successful connections, performance improvements, API capabilities, or test results.

## 21. Implementation order

- Phase 1: Inspect the existing platform and repository. Document current storage, memory, game execution, and performance architecture.
- Phase 2: Build the central storage abstraction, local storage manager, and provider registry.
- Phase 3: Integrate the first verified free storage providers and establish canonical project storage.
- Phase 4: Implement persistent SQL memory, document storage, semantic indexing, and unified retrieval.
- Phase 5: Integrate additional authorized AI and knowledge sources.
- Phase 6: Implement replication, backups, compression, deduplication, and migration.
- Phase 7: Implement local SSD cache management and predictive asset streaming.
- Phase 8: Implement CPU/GPU/RAM/SSD/network monitoring and background workload prioritization.
- Phase 9: Implement offline-first operation and synchronization recovery.
- Phase 10: Build the storage dashboard and autonomous discovery agents.
- Phase 11: Conduct full functionality, security, recovery, and gameplay-performance audits.
- Phase 12: Continue discovering and integrating legitimate expansion opportunities.

For every phase, identify exact files changed, implementation details, commands executed, actual test output, unresolved problems, and next steps.

Preserve existing project work. Do not replace functioning systems without justification. Work in small, verifiable milestones. Do not claim that any provider, subsystem, or integration is complete until it has actually been implemented and tested.
