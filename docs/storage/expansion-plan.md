# Storage and memory expansion plan

Date: 2026-12-09. Figures are advertised and unverified unless marked PASSED.

## Memory tiers (the creator's "free AIs as memory" idea)

| Tier | What | Where | Free size (advertised) | Status |
|---|---|---|---|---|
| Working | Active data | RAM, local SSD | machine | PASSED (Phase 2/4) |
| Short-term AI memory | Files a free AI can read directly; auto-expire | Gemini Files API | 20 GB per project, 48 h | PASSED (live, `memory/gemini_tiers.py`) |
| Long-term AI memory | Searchable indexed memory a free AI answers from | Gemini File Search stores | storage reported free; caps unconfirmed | PASSED (live; 27 project docs indexed) |
| Long-term AI platform storage | Private datasets of project memory | Hugging Face Hub | 100 GB private (official docs; one source says 1 TB) | needs account |
| Canonical originals and backups | Every record, versioned and hashed | Local + replicated copies | — | PASSED locally |
| Remote replica already connected | Backup branch | GitHub `youeye-storage` branch | about 1 GB recommended | PASSED (live round trip) |
| Bulk remote replicas | Object and drive storage | MEGA 20, Google Drive 15, Box 10, Koofr 10, Filen 10, Icedrive 10, R2 10, B2 10, OneDrive 5, Tigris 5, Dropbox 2, pCloud 2, Supabase 1 | about 219 GB advertised in total (`python3 -m storage.capacity`) | needs accounts |
| Semantic memory replicas | Vector and SQL copies of the memory index | Turso 5, D1 5, Pinecone 2, Neon, Supabase DB, MongoDB Atlas, Upstash, Qdrant | database units, counted separately | needs accounts |

AI services are never the only copy (spec 02 §4): every memory sent to an AI tier also exists in canonical storage.

## Accounts: what the platform can and cannot do

The platform cannot create accounts itself: it has no email inbox or phone number to verify, sign-up pages use CAPTCHAs, and most providers' terms forbid automated sign-ups. Accounts made that way get suspended, taking the stored data with them. Spec 02 §3 also requires the creator's involvement.

What reduces the creator's part to the minimum:

1. **One existing login, many services.** The creator's existing Google account already covers Google Drive (15 GB), Gemini Files (20 GB short-term), Gemini File Search (long-term AI memory) and Gemini's free models. One sign-in and one API key; the platform then works unattended (OAuth refresh tokens, API keys in the secure store).
2. **"Sign in with Google/GitHub" providers.** Several providers accept an existing Google or GitHub login instead of a new account; which ones is to be checked per provider before asking.
3. **Assisted sign-up on the creator's own computer.** With the Claude desktop app attached to this session, Claude can open each sign-up page in the creator's browser and fill it in; the creator only solves CAPTCHAs, enters verification codes and approves. The platform records every account created and its terms.
4. **Connection automation.** After sign-in, the platform does the rest: rclone or official SDK setup, a live round-trip test, capacity measurement, and only then counts the space as verified.

## Order

1. GitHub replica (done).
2. Google: Gemini key (short- and long-term AI memory, free models): done 2026-12-09. Drive still to connect.
3. Hugging Face (100 GB) and MEGA (20 GB).
4. Object storage (B2, R2, Tigris) and the remaining drives through rclone.
5. Database and vector replicas of the memory index.

## Gemini memory tiers in use (2026-12-09)

- `python -m hive.gemini_check`: live check of generate, Files API and File Search.
- `python -m memory gemini sync`: indexes every current document of a domain in its File Search store
  (`youeye-development`, `youeye-game`); only changed documents are sent and the superseded version's
  document is removed.
- `python -m memory gemini ask "..."`: grounded answer from long-term memory, with source names and versions.
  `--files a.md b.md` instead stages those documents in the Files API (48 h) and has Gemini read them whole.
- `python -m memory gemini reconcile`: rebuilds the local state from what Gemini lists (new machine).
- Text is extracted from the canonical original before upload; the original stays in the ObjectStore.

## Optimization: compression (measured 2026-12-09)

Baseline vs experiment on the same 65 project files (529,695 bytes): uncompressed 100%, zlib-9 31.2%
(LZMA was no smaller and 10x slower). The ObjectStore now compresses objects that shrink by at least 5%;
hashes stay over the original bytes, so dedup and integrity checks are unchanged. Effective capacity of
every back end for text-like data is therefore about 3.2x its raw size (GitHub branch: ~1 GB raw quota).
