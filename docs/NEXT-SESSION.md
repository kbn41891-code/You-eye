# Handoff for the next session

> **CURRENT (2026-12-13).** Read `docs/BACKLOG.md` FIRST — it is the creator's living memory of every open
> promise (CLAUDE.md rule 7). Latest standing decisions are 45–48 in `docs/decisions.md` (Manus verifies every
> audit on free credits; the backlog is the creator's memory; name the system's biggest gap at every check-in;
> the hive has no always-on self and the creator approved a capped paid floor for one always-on host — try the
> free path first). Shipped 2026-12-13: the phone app now shows who's awake / who's in the next debate before
> you ask, a "Who's in" picker (deselect anyone, pull benched seats in, per-member free capacity), a What-If
> mode, and the honeycomb-skull app icon (`hive/liveness.py`, relay `liveness`/`include`; app deployed
> `3f46169f505d-fd4f48a`). Biggest gap right now: **always-on autonomy** — the relay only serves while a cloud
> session runs. Everything below this box is older history from 2026-12-09 and may be stale.

# Older handoff (2026-12-09, after steps 1-2)

> **Start every session with `python -m hive.runner lock`** (takes the writer lock and pulls anything the
> scheduled runner did). **End with `python -m hive.resources continuity` then `python -m hive.runner unlock`.**
> See `docs/hive/runner.md`. Work from 2026-12-10 (divisions, work queue, upgrades, final review, readiness,
> resources, runner) is described in `docs/worklog/` and `docs/decisions.md` (21-23).

> **2026-12-11 BADE (two-team development, `docs/hive/bade.md`).** Creator asked: run the council
> reject-and-teach experiment on one of the next few BADE tasks, starting 2026-12-12:
> `python -m hive.bade run <spec.json> --council-redo`. Report the measured before/after to the creator.
> Send Manus the COMPLETE material in final reviews (task 1's was truncated at 30k chars; Manus flagged it).

Read first: `specs/01`, `specs/02`, `specs/03`, `docs/roadmap.md`, `docs/decisions.md`, `docs/storage/expansion-plan.md`.

## State
- Built and tested (52 tests): registry (478 entries), storage subsystem incl. GitHub branch backend (live PASSED),
  persistent shared memory (Phase 4, local embedding model), dev swarm `hive/` (think tank -> competing builds ->
  headless-Chromium QA -> repair -> review -> release candidate), free providers by default.
- Free local AI: Qwen3-Embedding-0.6B for memory search (setup script downloads it). The 2-bit Qwen3-Coder-30B copy was
  removed on 2026-12-11 (creator approved; too big for this 16 GB machine, never seated). The model itself runs on
  Kaggle's GPUs at good quality and is in the seat try-out queue.
- Environment "You-eye": the creator added `GEMINI_API_KEY` as an environment variable. Host
  generativelanguage.googleapis.com is allowed. Network access may be Full (creator's choice, for autonomous
  discovery).

## Creator's priorities and rules (from the conversation)
- **Plan before every task or test** (2026-12-11, standing rule): check all resources and each member's exact limits, credits and record, assign accordingly, record the plan, then start. `hive/planner.py`; `python -m hive.planner check ...` for a dry run. Wired into BADE, the trials council and the work queue; anything new must use it too.
- **Disagreement is kept and scored** (2026-12-11, standing rule): positions recorded as given, scored when outcomes arrive, track record steers the planner. `hive/dissent.py`; `python -m hive.dissent record`. New places where members vote or review should record positions there too.
- **Phone app**: the creator's widget design (four coloured pop-ups: red decisions, yellow problems, green done, blue updates; type bar; talk, camera, photo, voice keys) is in 1.11. The app holds no camera or microphone permission; the keys open the phone's own camera, picker and voice typing.
- Never suggest anything that asks for a card to sign up, or whose free use is a one-time credit pool that does
  not renew (decision 21). Cerebras asked for a card: excluded.
- Free first, never push paid services. The creator expects Claude to use the free AI ecosystem, not ask for money.
- Storage and memory first: get as much legitimate free space as possible; use free AIs as memory
  (Gemini Files = short-term 20 GB/48 h; Gemini File Search = long-term; Hugging Face 100 GB).
- Claude cannot create accounts itself (no inbox/phone, CAPTCHAs, provider terms); minimise the creator's part
  (one Google login, assisted sign-up on their computer, automation after sign-in).
- Never put keys in chat, files or the repo. The current Gemini key appeared in a screenshot: remind the creator
  to rotate it once things work.
- Be concise with the creator; they use a phone.

## Done this session
1. Gemini key verified live: `python -m hive.gemini_check` PASSED generate, Files API and File Search.
   `hive/gemini_provider.py` (native google-genai SDK) is now what `--providers gemini` uses; default model
   `gemini-4-hydrogen`. `gemini-2.5-flash` is withdrawn for new users. Registry entries marked passed.
2. Gemini as memory: `memory/gemini_tiers.py` (short-term Files API, long-term File Search, one store per
   domain, state rebuildable from Gemini). CLI: `python -m memory gemini sync|ask|stage|status|reconcile`.
   27 project docs indexed live in store `youeye-development`. Tests: `tests/test_gemini_tiers.py`
   (offline fake + live test with `YOUEYE_LIVE_GEMINI=1`). Full suite: 55 passed.
   Container needs `pip install google-genai anthropic` (not yet in the environment setup script).

## Step 3 status: paused by the creator (2026-12-09)
No game finished yet. Findings so far:
- Free Gemini quotas are per model; gemini-4-hydrogen allows only 20 requests/day. The provider now walks
  a chain of models (hydrogen, 3.5-flash, 3.8-flash, 3.5-flash-lite) and benches one whose daily cap is hit.
  One run uses roughly 15-25 requests, so plan runs around the quota.
- Local Qwen is OOM-killed at --n_ctx 16384 (the session's memory cap counts its memory-mapped weights).
  Stable so far: `--n_ctx 12288 --flash_attn true --type_k 8 --type_v 8 --n_batch 64 --n_ubatch 64`
  (~13.5 GB RSS; prompt reading ~15 tokens/s, writing ~7 tokens/s). Build output may not fit in 12k context.
- The environment setup script never ran before (it checked `you-eye`, the folder is `You-eye`); fixed and
  google-genai added. Unproven until a fresh session.
- Creator's new synopsis is in specs/04 (v2, sections 1-18; 19-28 still to come).

## AI modules and storage (2026-12-09, creator: "put together every available AI module; accumulate and optimize memory and storage")
- `python -m hive.pool check` probes every reachable AI live and writes registry/verification/pool-latest.json.
  Gemini key: 72 models listed; free and passed: 13 text, 3 embedding, 4 text-to-speech. Not free on this key:
  all image (nano-banana), Lyria music, pro/omni, gemini-4-carbon/neon. Groq, OpenRouter, Cerebras, Mistral:
  skipped, no keys. Local Qwen: passes when `hive.local_server` runs.
- `python -m hive create ... --providers auto` uses every verified text model, each agent starting on a
  different model (independent opinions) and falling back along the rest.
- Gemini SDK now uses API v1beta (v1 hid preview, speech and music models).
- Memory search can use Gemini embeddings (768-dim) when no local model is present (`YOUEYE_EMBEDDER`).
  .memory re-indexed: 28 docs, 355 chunks, all embedded; Gemini long-term store has 28 docs.
- ObjectStore compresses objects (zlib-9): project files stored at 31.2% of raw size (measured, 65 files),
  so every back end holds about 3x more. Old uncompressed objects still read.
- Onboarding: `python -m hive.onboard` shows each service's status and next sign-up steps; `python -m hive.onboard connect`
  verifies every newly arrived key live and enables it (keys come through the secure credential form, injected by
  the network proxy; never in env, chat or repo). Account creation itself cannot be automated.
- Connected 2026-12-09 (keys in the environment's secure store, injected by the proxy): Groq (4 models PASSED),
  OpenRouter ($0 credit cap; 8 free models PASSED), Hugging Face (private dataset youeye-storage, 100 GB free;
  live check canPay=false; `python -m memory replicate` copies memory originals there).
- Mistral: key saved and works, but models return HTTP 402 until the creator activates the free Experiment plan.
- Hugging Face AI (checked live 2026-12-09): hosted models (router.huggingface.co, key saved) answer "Purchase
  pre-paid credits": no free allowance on this account, so not used. ZeroGPU Spaces (FLUX.1-schnell image app;
  key saved for its host): anonymous quota exhausted on the cloud IP; with the key in Authorization, and with the
  per-user JWT from /api/spaces/<id>/jwt as x-ip-token, the Space still refused ("Expired ZeroGPU proxy token").
  Not usable from scripts here; dropped. Free image generation still missing (Gemini image models: limit 0).
- Not done, needs the creator: MEGA, Drive. Cerebras excluded (asked for a card). Replicating memory originals to a GitHub storage branch needs permission to push a
  branch other than the session branch.

## Hive council (2026-12-09)
`python -m hive.council "question"` (or no question for a conversation): memory lookup, 4 free minds from
different companies answer independently in parallel, one synthesis step merges them into a single voice
that states uncertainty instead of hiding it; sessions kept; every exchange saved to memory. Default waits
for every mind (creator: do not trade quality for speed before measuring; ~150-170 s per answer now).
Live runs worked: minds gemini-3.8-flash, groq gpt-oss-120b, openrouter nemotron-3-ultra, gemini-3.5-flash.

## Phone app (2026-12-09)
`apps/hive-chat/index.html`: single-file chat app, deployed as a PRIVATE static Hugging Face Space
(`youeye-hive` on the creator's account; free). Runs in the phone's browser: memory lookup (Gemini File Search
store youeye-development), 4 minds in parallel (only a Gemini key needed: Gemini 3.8/3.6/3.5 Flash + Gemma 4 31B;
Groq gpt-oss-120b and OpenRouter nemotron ultra replace two of them when their keys are added),
waits for all, merges into one voice; per-mind answers viewable; history kept on the phone. Keys are entered
in the app and stored only in that browser. Gradio/Docker Spaces need HF PRO (paid): not used.
Tested: core logic live in Node (4 minds, 156 s); UI in headless iPhone viewport with mocked APIs (escaping,
history, no console errors). Redeploy: upload apps/hive-chat to the Space (check canPay false first).

## Next steps, in order
3. First real game run with free agents (Gemini + local Qwen), then Hugging Face / MEGA / Drive connections.
4. Optional: replicate originals to the GitHub backend automatically when memory syncs to Gemini.
5. Dashboard (phone-friendly) incl. a page to add more API keys.

## Hive app v2 (2026-12-09)

`apps/hive-chat/index.html`, deployed to the private Space `Kory9366/youeye-hive`.
- Think-tank mode (the default) runs the first answers, then debate rounds until every mind agrees, no mind changes position, or a cap of 6 rounds. The final take is built from the first answers, the final positions and the debate record.
- 9 minds:
  - Gemini 3.8, 3.6 and 3.5 Flash and Gemma 4, each with its own fallback chain.
  - GPT-OSS 20B through Pollinations (no key, CORS open).
  - Groq: GPT-OSS 120B and Qwen 3.8.
  - OpenRouter: Nemotron Ultra and Meta Muse Ember.
- Groq and OpenRouter keys must be pasted once on the phone: the proxy-held keys cannot be read back.
- Also in the app:
  - Creator rules, injected into every prompt.
  - Projects, with automatic project memory (the REMEMBER line).
  - GAP lines become missions; the Missions screen ranks proposals by score.
  - Minds screen: live test of every mind and usage today.
- Live run (Node, through the proxy): 8 of 9 minds answered (Gemini 3.8 had hit its daily cap) and the verdict came in debate round 1, in 228 s.
- Not possible in a static app: work in the background while the phone page is closed.

## Audit, ledger, backups, recruitment (2026-12-09/10)

- Audit: `docs/audit/2026-12-09-repository-audit.md` (stages 1-6 plan).
- Stage 1, ledger (`memory/ledger.py`, `.memory/ledger.sqlite`):
  - Append-only (enforced by triggers) and hash-chained.
  - Holds the status levels, contributions, the leaderboard and seats.
  - Commands: `python -m memory.ledger list | verify | leaderboard | seats`.
- Stage 2, backups (`memory/backup.py`):
  - Local copy plus a private Hugging Face dataset `youeye-backups`.
  - Each copy gets a fresh-download restore check, recorded in the ledger.
  - Run `python -m memory.backup run` at the end of every session; there is no scheduler yet (finding B-2).
- Recruitment (`hive/recruit.py`):
  - Live scan of 102 model candidates plus 35 infrastructure packages, giving `docs/recruitment/registry.md`.
  - Activation means a GGUF build run in-process with three strict tests:
    - Granite 4.0 H Micro: 3/3. Observer seat.
    - SmolLM3-3B: 3/3. Observer seat.
    - Phi-4-mini: 2/3.
    - OLMo-2 1B: 2/3.
- GPU: Kaggle (about 30 GPU hours a week, no card) is waiting for the creator to sign up and send "Kaggle done". Then ask for the API token with request_credential.
- Not done yet: stage 3 (defects M-1 and C-1), approvals UI, app memory joining the ledger, from-scratch apprentice training.

## Recruitment and integration finished (2026-12-10)

- Report: `docs/recruitment/2026-12-10-final-report.md`. GPU plan: `docs/recruitment/gpu-plan.md`.
- Observers take part in live debates:
  - `hive/council.py` and `hive/seats.py`.
  - At most 2 observers per question, chosen by fair rotation.
  - Every observer outcome is recorded, and promotion checks run after every question.
- Phone to cloud: `hive/relay.py`, plus the app's ☁ Cloud mode.
  - Start the worker each session: `HF_TOKEN=proxy-injected python3 -m hive.relay serve --hours 3`.
  - Without it, Cloud mode gets no answer.
- 9 local observers (8 text models plus speech). No full seats yet: SmolLM3 and Granite-4 each need one more counted contribution.
- Retest when the machine is idle: Ministral-3-14B (probably ran out of memory) and Phi-4 (timed out).
- End of session: `python -m memory.backup run`.

## Hive app v3: phone app with voice, auto-update (2026-12-10)
- Voice: 🎤 button (browser speech recognition) sends what you say; answers to spoken questions are read aloud
  sentence by sentence. Read button kept.
- Installable: manifest.webmanifest, icons, sw.js (network-first; config.js never cached).
- Auto-update: `python apps/hive-chat/deploy.py` uploads the app plus a new version.json and verifies every file
  (refuses if the HF account can pay or the Space is public; config.js untouched). Open apps check version.json
  on open, on return to the app and every 2 min, and reload; mid-answer they wait until the answer is in.
- Install: add https://huggingface.co/spaces/Kory9366/youeye-hive to the home screen. The direct
  *.static.hf.space URL needs a sign-in cookie that lasts 24 h (private Space), so it is not the install target.
  HF's Space frame allows the microphone (checked on a public Space).
- Tested headless (Pixel 7): mic → question sent → answer read aloud; SW + manifest load; new version reloads
  the app and keeps the chat; update during an answer waits for it. Real-phone mic not yet tried.
- Always run deploy.py after changing apps/hive-chat.

## Approved 2026-12-11 (creator): experimental from-scratch model
- Small model trained from random start (about 20-50M parameters) on Kaggle's free GPUs, after the try-outs; observer
  only: no seat, no vote, no say.
- Data: ONLY material the creator wrote, open-licence members' outputs where the licence allows training, and openly
  licensed public code/text. NEVER Claude, Manus or Gemini outputs (their terms forbid training other models on them),
  so most repo code and much of the memory are excluded. Filter every item by author; keep a manifest.
- Creator's condition: "I want to be able to see your code and check your work myself". Put everything in
  lab/scratch_model/: code with plain comments, data manifest (source, author, included or excluded and why), Kaggle
  notebook and logs, loss curve, held-out results and sample outputs good and bad, plain-language README.

## Backup guard (2026-12-11): kbn41891-code/youeye-backup-guard
- Built and running on GitHub (every 6 h); plain-code backup/verify/restore, Qwen2.5-0.5B supervisor via llama.cpp, no
  Claude/Manus. Run 1 exposed a false "OK" (empty path backed up its own folder: snapshot 20261211T075653Z-nocommit,
  kept because the vault is append-only); fixed, run 2 correctly FAILED for lack of the read key.
- NOT complete until the owner: adds SOURCE_READ_TOKEN (read-only, You-eye Contents) and GUARD_NTFY_TOPIC secrets,
  protects branches vault+main (no force push/deletion), removes Claude's GitHub App access to the guard repo; then
  verify: new file copied, old version restored, restore from GitHub alone (dev environment not involved).
