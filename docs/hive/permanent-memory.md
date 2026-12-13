# The hive's permanent memory and the internet

Asked for by the creator on 13 December 2026: "establish a system so that the hive can access internet for
information and retain information so that they learn from it, not just in that chat app; needs to have access to a
permanent memory archive of everything that has ever happened since the app was created."

Code: `hive/archive.py` (hive side) and `apps/hive-chat/index.html` (phone side). Decision 43.

## What is kept, and where

There is one permanent record: the **ledger** (`memory/ledger.py`). It is append-only and hash-chained, and the runner
backs it up to the private Hugging Face dataset on every pass, with a restore check. It already held every debate,
every mind's answer, observer notes, decisions, failures, work tasks, approvals and resource use.

What was missing, and is now added:

| What | Before | Now |
|---|---|---|
| Phone chats (answers worked out on the phone) | Only on the phone, last 60 messages per project | Every question and answer, with each mind's own answer, the debate, what it saved and what it looked up, goes to the ledger as a note by `phone-chat` |
| Internet lookups | Observers could search, but nothing was kept | Every lookup is recorded with its sources (evidence by `hive.web`), so a fact found once is remembered and can be traced |
| Research reports, specs, plans (written in Claude sessions) | In the code repository only | Searchable together with the ledger, section by section |

## How a phone chat reaches the record

1. When an answer arrives, the phone gives the turn an id and sends it **sealed** (AES-256-GCM with the pairing
   secret, the same as every other phone request) over the relay as request type `log`. A long turn is compressed and
   cut into parts, each under the relay's 4 KB message limit.
2. The runner applies it at its next pass (every 4 hours; the relay keeps messages 12 hours). Each turn is recorded
   **once**, however often it is sent. Parts may arrive in any order; a turn is recorded when all its parts are in.
3. The hive's sealed inbox lists the turns archived in the last 4 days. Only then does the phone stop sending a turn.
   If a pass missed it, the phone sends it again after 13 hours.
4. The first time the new app opens, it sends every message it still holds, so the archive starts with everything the
   phone kept. Messages cleared from the phone before this existed cannot be recovered. Answers given in the cloud
   were already in the ledger.

Archive messages do not count towards the 20-an-hour limit on questions. The phone sends at most 60 relay messages
at a time, so it stays within the free relay's limits.

## How the hive recalls

`archive.recall(query)` uses a keyword index (SQLite FTS5, BM25 ranking) over every ledger entry and every repository
document section. Titles count five times. The runner's own bookkeeping (backups, its pass reports, relay audits)
is left out. The index (`.memory/archive.sqlite`) follows the ledger by entry id and is rebuilt whenever it does
not match the ledger, so it is never the only copy of anything and is not backed up.

| Who | Gets |
|---|---|
| Cloud council answers (`hive/relay.py`) | PROJECT MEMORY from the whole record, plus FROM THE INTERNET (hive and think-tank modes) |
| Work tasks (`hive/work.py`) | WHAT THE HIVE ALREADY KNOWS and FROM THE INTERNET, looked up once per task and kept with it |
| Observers' LOOKUP tool (`hive/research.py`) | The record first, then the knowledge base of code and docs |
| The phone app | A sealed copy of the record, one file per month plus one for the documents, searched on the phone before every answer |

The phone's copy is written to the private app Space by the runner. A past month is written once it changes. The
current month and the documents are written at most once every 20 hours, because each upload adds to the Space's
history. The phone keeps each file in its cache until the file changes.

## The internet

- **Hive (cloud):** free sources with no key: whole-web search (Tavily's keyless mode), Wikipedia, arXiv, OpenAlex,
  Crossref, Semantic Scholar and Europe PMC, through `hive/research.py`. The hosts that carry the creator's keys are
  never reached.
- **Phone:** Wikipedia and OpenAlex (no key), plus Google Search through the Gemini key the app already uses. Each
  answer lists its sources under "Looked up on the internet". It can be switched off under Projects → "Permanent
  memory and the internet".

Sources are only as good as they are. The minds are told to weigh each source, cite what they use, and say when
sources disagree.

## Limits (plain)

- Recall is by words, not meaning. A memory phrased in different words from the question can be missed. Semantic
  search needs an embedding model; the knowledge base (`memory/knowledge.py`) has one where a local model is present.
- The phone's copy keeps the first 4,000 characters of each chat, and 1,200 of most other entries. The full text is
  always in the ledger and is what the cloud hive searches.
- The runner's copy of the repository has only its last 50 commits, so commit messages are not part of recall.
  The documents themselves are.

## Commands

    python -m hive.archive recall "query"     # what the hive remembers about something
    python -m hive.archive web "query"        # look it up on the internet and remember what was found
    python -m hive.archive status             # turns archived, index, the phone's monthly files
