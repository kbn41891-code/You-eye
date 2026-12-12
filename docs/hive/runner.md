# Always-on runner (GitHub Actions)

The hive keeps working between Claude sessions: three times a day a free GitHub Actions job runs
`python -m hive.runner once`. It restores the hive's memory from the private Hugging Face backups,
checks resources, runs the work queue with cloud models, backs everything up again (with restore
checks), and commits registry changes to the working branch. Approval still needs Claude and Manus;
the runner leaves finished work `awaiting_approval`.

## Free-only guarantees
- Private repositories get 2,000 free Actions minutes a month. Each run is capped at 20 minutes, and
  the runner stops itself after 1,500 minutes in a month (`registry/runner/usage.json`).
- Hugging Face storage refuses any account that can be billed (`storage/hf_backend.py`).
- Kaggle GPU jobs are not started by the runner. Manus is only asked for its credit balance.

## One writer at a time
The ledger is a hash chain, so two copies written at once would fork it. A lock file in the private
backup dataset (`locks/writer.json`) allows one writer at a time:
- the runner skips its turn while a Claude session holds the lock;
- a session starts with `python -m hive.runner lock` (takes the lock and pulls anything newer the
  runner did) and ends with `python -m hive.resources continuity` then `python -m hive.runner unlock`.
- Locks expire on their own (runner: 25 min; session: 4 h), so a crashed holder cannot block for ever.

## Setup the creator does once (keys never pass through Claude)
GitHub → the You-eye repository → Settings → Secrets and variables → Actions → New repository secret.
Add each key under exactly this name:

| Secret name | Required | Where to get it |
|---|---|---|
| `HF_TOKEN` | yes | huggingface.co → Settings → Access Tokens → a token with **write** access |
| `GEMINI_API_KEY` | yes | aistudio.google.com → Get API key (use the new, rotated key) |
| `GROQ_API_KEY` | yes | console.groq.com → API Keys |
| `OPENROUTER_API_KEY` | yes | openrouter.ai → Keys |
| `MANUS_API_KEY` | optional | Manus settings → API (credit balance only) |
| `KAGGLE_API_TOKEN` | optional | kaggle.com → Settings → API → Create New Token (GPU hours only) |

Scheduled workflows run only from the repository's **default branch** (`main`), so the workflow file
must be on `main`. It then checks out and works on the working branch `ccr-8f4846f1-u3sjcf`.

## Commands
```
python -m hive.runner status     # lock holder, minutes left this month
python -m hive.runner once       # one run (what the workflow does)
python -m hive.runner restore    # fill missing .memory files; replace only if the backup is newer
```
