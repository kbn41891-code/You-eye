# Autonomy trials: status

All eight trials are **NOT RUN**. This page summarizes what has been designed so far.

## Who designed the criteria

The frozen criteria are in `registry/trials/criteria-v1.json` (sha256 `cdd885f7…c8`, recorded in the ledger). To view them, run `python -m hive.trials show 1`.

Council members were picked at random by `hive/trials.py`. Claude is excluded by code.

| Member | Draft | Sign-off |
|---|---|---|
| gemini/gemini-3.8-flash (chair, merged the drafts) | yes | ACCEPT on all 8 |
| openrouter:nvidia/nemotron-3.5-super-vl:free | yes | ACCEPT on all 8 |
| manus | yes, but saw only part of the material (see defect 1) | none: its daily credit share was used up |
| groq:openai/gpt-oss-120b | none: the request was too large for Groq's free limit | none |

This meets the directive's minimum: two non-Claude providers, and Manus is not the only reviewer. It is thinner than intended. The empty "objections" field means nobody objected. It does not mean all four agreed.

## Defects found in this design round

1. **Manus received truncated material.** `hive/manus.py` cuts prompts at 15,000 characters, and the baseline was about 44 KB. Manus said so itself ("the attachment ends mid-B8"). This is the same fault as in upgrade #2's review. It must be fixed before Manus grades anything.
2. **Groq's free limit is 8,000 tokens per minute.** It cannot read the full baseline in one request. Either give Groq a summary, or use a Groq model with a larger limit.
3. **Some criteria are pinned to today's numbers.** For example, Trial 2 requires "212/212 tests". The suite already has more tests than that. A grader should read this as "the full suite at the frozen commit". Claude may not reinterpret it; the council must issue a v2.
4. **Manus found a runner budget risk.** Running every 4 hours with a 20-minute timeout allows up to 3,600 minutes a month, against a stated budget of 1,500. Actual use has not been measured.

## Rules (from the directive and the council)

- Claude builds the trial machinery only. Claude does not run Trial 1, does not write hidden answers or seed defects (Trial 5), does not supply Trial 4's mission, and grades nothing.
- Manus does not grade Trial 3.
- Every trial runs on disposable copies. Production locks, signing keys and publishing are out of reach.
- Every PASS IF condition is mandatory. A missing prerequisite means BLOCKED, not PASS. Criteria cannot be relaxed after results are seen.
- The creator keeps authority over permissions, spending, publishing and irreversible actions.

Claude's own plan for deliverables C–I is in `claude-proposals-C-to-I.md`. It was written before the council's findings were read.
