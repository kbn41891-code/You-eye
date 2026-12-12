# Security task force: test results (2026-12-12)

Model: Qwen2.5-Coder-7B-Instruct Q4_K_M (GGUF, 4.7 GB) via llama-cpp-python 0.3.38.
Run on a 4-core CPU in a cloud container (no GPU). **The Colab T4 path has not been run yet** (Unverified):
the notebook's cells were dry-run here with a stand-in model, and the CUDA engine build it installs
(llama-cpp-python 0.3.37, cu124) was confirmed downloadable, but not run on a GPU.

| Run | Code | Result | Time (CPU) |
|---|---|---|---|
| 1 | `samples/vulnerable_app.py` (5 planted flaws) | 4/5 found, missed hardcoded key; 4 duplicate rows all marked CONFIRMED | 10.3 min |
| 2 | same, prompts tightened | 4/5, no duplicates; still missed the key | 6.7 min |
| 3 | same, + pattern-check hints | **5/5 found, all correct**; 3 repeat rows (now removed automatically by `dedupe_table`) | 9.6 min |
| 4 | `storage/git_backend.py` (real code, 141 lines) | **2 wrong "CONFIRMED High" findings**, 6 vague UNVERIFIED ones, missed the one real subtle issue | 13.7 min |

Expected on a T4 GPU: roughly 10–20× faster (about 1 minute per run). Not measured.

## Run 4 checked by hand
| AI finding | AI verdict | Hand verdict |
|---|---|---|
| F1 command injection, lines 48/56 | CONFIRMED High | **False positive**: git runs with an argument list, no shell |
| F2 path traversal via `cache_dir` | CONFIRMED High | **False positive**: `cache_dir` comes from the program's config, not users |
| F3–F8 "validate inputs", race, errors | UNVERIFIED | Vague; F4 is partly answered by the RLock + retry-on-reject |
| (missed) key with a newline at line 92 | — | Real but low: a key containing `\n` could add extra index entries in `--index-info`. Keys are internal today. |
| (missed) `remote_url` beginning with `-` read as a git option (lines 56, 95) | — | Low: the URL is set by the program, not users |

## What this means
- Good at the obvious textbook flaws (injection, pickle, path traversal, keys) when given pattern hints.
- On careful real code it over-reports, and its Auditor does not reliably catch false positives.
  Use it as a first pass; check every CONFIRMED item by hand (or with a stronger model) before acting.
