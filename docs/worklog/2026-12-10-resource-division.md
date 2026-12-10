# 2026-12-10: Resource division and continuity (for the hive to read)

**Asked by the creator:** a permanent division that finds, measures and uses every legitimate free resource,
never loses work when a temporary resource ends, and integrates only what evidence supports.

## What was built and why
- `hive/resources.py` keeps `registry/resources/resources.json`. Each entry records capacity, renewal,
  expiry, backup destination, replacement, status and measured benefit. Unknown values are written as
  "unknown"; nobody guesses them. A value is only trusted if it was measured (with `measured_at`) or comes
  from a cited source.
- `probe` measures what can be measured live: container CPU/RAM/disk, Kaggle GPU hours and reset time,
  Manus credits, and which cloud models are resting after limits. A failed probe is itself recorded.
- `warnings` flags resets and expiries within 48 h, low quota, temporary resources with no backup or
  replacement, and **use-it-or-lose-it** hours (Kaggle's unused weekly GPU hours vanish at the reset).
- `continuity` is what must run before this container ends. It backs up everything git does not hold,
  restore-checks every copy (each one downloaded fresh), repairs memory originals that lack a second copy,
  and lists anything still at risk. It never deletes anything.
- `plan KIND` picks the first available resource for a workload and says what it skipped and why.
- `propose`/`advance`: research candidates move one evidenced step at a time. A candidate that needs a card,
  is a one-time pool, is a trial, or has no source link is refused at entry (decision 21).
- `research FOCUS` queues a research job for the reasoning division through the normal work queue, so its
  output is reviewed like any other work.

## What the first real run found (lessons)
1. **The apprentice's only trained adapter (60 MB) existed only in the container.** A finished training run
   would have been lost at session end. Lesson: anything the hive *makes* outside git needs a backup;
   public weights do not, because they can be downloaded again.
2. **Game project folders (git-ignored) were backed up only as databases**; their HTML and git history
   were not. They are now packed as deterministic `.tar.gz` files (same files → same bytes → no re-upload).
3. **38 memory originals had one copy.** The store's `scrub` repaired them: 337/337 now have two copies.
4. **Self-verification is refused by the ledger.** The continuity report is evidence; the independent
   verification is the backup's own restore check, recorded by a different actor.

## Limits (honest)
- Nothing runs between sessions yet. Continuity runs when a session runs it. An always-on free runner
  (scheduled GitHub Actions or a free HF Space) is waiting on the creator's decision.
- The registry holds only resources actually used. Research has to add candidates, and each must pass the
  pipeline before it counts.
