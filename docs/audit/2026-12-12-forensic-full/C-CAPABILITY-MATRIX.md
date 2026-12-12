# C. Capability matrix (HIVE-AUDIT-2026-12-12-F2)

Inspected 2026-12-12 06:45–07:30 UTC. Statuses use the directive's labels. A **change since F1** is marked with Δ. Evidence refers to `evidence/` and ledger entries (#).

| # | Capability | Status | What works | What doesn't | Supporting resources | To improve | Evidence |
|---|---|---|---|---|---|---|---|
| 1 | Research and investigation | PARTIALLY OPERATIONAL | Work tasks answered by members: tonight #9 legal training data, #12 free hardware, #15 storage (all awaiting approval). | No source fetching by members themselves; facts unverified; approval backlog. | Groq gpt-oss-120b, Gemini, Qwen local | Source citations checked by code; a verified checker in review chains | E04, #509–#513 |
| 2 | Reasoning and problem-solving | VERIFIED OPERATIONAL (measured) | Fresh code-graded items: hive reasoning 78.1 (25/32). | Small samples per member (3 items). | Cloud and local members | Bigger samples | registry/evals/reports/2026-12-11-evening.md |
| 3 | Software development | PARTIALLY OPERATIONAL | BADE builds pass contract tests; coding 87.5 (14/16). | 0 of 4 hive upgrades merged; no hive code in production. | BADE, Qwen3-Coder (Kaggle) | Merge path with checker review | E04 upgrades |
| 4 | Game development | PARTIALLY OPERATIONAL | Burst slingshot core passed 25/25 sealed tests (#413, #471). | No complete game made by the hive. | BADE | A full game task | E04 bade #4 |
| 5 | Image generation | PARTIALLY OPERATIONAL | FLUX.2-klein and Z-Image-Turbo on Kaggle (3/3 CLIP-recognised). | Slow (351 s per image); Kaggle-only; the runner has no Kaggle key (Δ found tonight). | Kaggle GPU | Kaggle secret for the runner | E06 queue results |
| 6 | Image analysis | PARTIALLY OPERATIONAL | Gemini multimodal members. | Local VL observers 2/3 on game screens. | Gemini, Qwen-VL | Better VL model or prompts | E06 |
| 7 | Video generation | UNAVAILABLE | – | No model. | – | Free video model search | E06, E07 |
| 8 | Video analysis | UNAVAILABLE | – | No model or pipeline. | – | Frame sampling plus a VL model | – |
| 9 | Audio generation | INSTALLED BUT UNTESTED (music); PARTIAL (speech) | Speech via piper/Kokoro (activation tests). | No music model. | Local CPU (session only) | – | E06 |
| 10 | Speech recognition | PARTIALLY OPERATIONAL | faster-whisper activation passed. | Session-only; not wired into the phone (no microphone permission, by the creator's rule). | Local CPU | – | E06 |
| 11 | Voice generation | PARTIALLY OPERATIONAL | Kokoro, piper, Gemini TTS (2 pass). | Not used in any flow. | – | – | E06, E07 |
| 12 | 3D modelling | UNAVAILABLE | – | No model. | – | – | – |
| 13 | Animation | UNAVAILABLE | – | – | – | – | – |
| 14 | Texture generation | UNKNOWN / UNVERIFIED | Image models could make textures. | Never tested for tiling or texture use. | Kaggle | A texture test | – |
| 15 | Simulation | PARTIALLY OPERATIONAL | Burst physics core tested. | No general simulation work. | BADE | – | #471 |
| 16 | Scientific research | PLANNED ONLY | – | No literature access or experiment loop beyond the lab. | – | – | – |
| 17 | Mathematical reasoning | PARTIALLY OPERATIONAL | Multistep generator items are graded. | Not separately scored. | evalbank | Separate math score | registry/evals |
| 18 | Data analysis | PARTIALLY OPERATIONAL | Scoreboard and dispatch reviews computed by code. | Members do not run analyses themselves. | Python | – | – |
| 19 | Autonomous task execution | PARTIALLY OPERATIONAL (Δ from FAILED) | 2 unattended runner passes did 10 tasks. | Late starts; approval needed; Kaggle and Manus blocked on GitHub. | GitHub Actions | Secrets; checker families | E05, #481, #515 |
| 20 | Web research | PARTIALLY OPERATIONAL | Research observers (Gemini search) in the council. | Not in work chains; unmeasured. | Gemini | Measure source quality | – |
| 21 | Knowledge acquisition | PARTIALLY OPERATIONAL | The feeder turns problems into tasks; semantic memory exists. | Memory not written for 14 h. | memory.sqlite | Write approved results to memory | E11 |
| 22 | Memory management | PARTIALLY OPERATIONAL (Δ improved) | Backups every pass with restore checks; the fork was repaired by grafting. | No compression or expiry; retrieval unmeasured; the lock is not enforced. | Ledger, HF | Enforce the lock in code; retrieval test | E03, E11 |
| 23 | Model training | PARTIALLY OPERATIONAL | Apprentice v3 trained (QLoRA SFT plus DPO). | No measurable gain; tiny data. | Kaggle T4 | Generator data, v4 | E04 |
| 24 | Model evaluation | VERIFIED OPERATIONAL (Δ scheduled) | 3-a-day tests; the first scheduled run succeeded. | 12 items per small model is too few to separate models. | GitHub Actions, evalbank | Larger samples for the apprentice | E02, E13 |
| 25 | Self-testing | VERIFIED OPERATIONAL | 303 tests pass; the runner restore-checks backups. | 9 modules without a named test. | pytest | – | E10, E01 |
| 26 | Self-repair | PARTIALLY OPERATIONAL | The feeder creates fix tasks (#18, #19); fallbacks between providers. | No fix has been merged by the hive. | Upgrades | Checker-reviewed merges | E04 |
| 27 | Code review | PARTIALLY OPERATIONAL (Δ) | 2 verified checkers (0 flawed approvals on 24 cases each). | Not yet used on a real review; no canary run yet. | Groq | Third family; canaries in use | E13 |
| 28 | Security analysis | PARTIALLY OPERATIONAL | Upgrade guard rails (protected paths, key detection); redaction for Manus. | No hive member does security review. | Code | Security checker role | tests/test_upgrades.py |
| 29 | Creative invention | PARTIALLY OPERATIONAL | Creativity panel scores 50.9 (blind). | Small panel; no creative product shipped. | Council | – | evening report |
| 30 | Independent experimentation | DEVELOPMENT IN PROGRESS | The lab designs merges and trials; Kaggle jobs. | lab-001 broken; lab-002 uncollected (Kaggle 401 on the runner). | Kaggle | Kaggle secret; collect s1 | E09, #515 |

**Totals:**

| Status | Capabilities |
|---|---|
| VERIFIED OPERATIONAL | 3 |
| PARTIALLY OPERATIONAL | 20 |
| UNAVAILABLE | 4 |
| DEVELOPMENT IN PROGRESS | 1 |
| PLANNED ONLY | 1 |
| UNKNOWN | 1 |

Audio (row 9) is counted once, under PARTIALLY OPERATIONAL for its speech part; its music part is INSTALLED BUT UNTESTED.
