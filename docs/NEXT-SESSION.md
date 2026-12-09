# Handoff for the next session (written 2026-12-09)

Read first: `specs/01`, `specs/02`, `specs/03`, `docs/roadmap.md`, `docs/decisions.md`, `docs/storage/expansion-plan.md`.

## State
- Built and tested (52 tests): registry (478 entries), storage subsystem incl. GitHub branch backend (live PASSED),
  persistent shared memory (Phase 4, local embedding model), dev swarm `hive/` (think tank -> competing builds ->
  headless-Chromium QA -> repair -> review -> release candidate), free providers by default.
- Free local AI: Qwen3-Coder-30B-A3B via `python -m hive.local_server` (needs ~13 GB RAM; do not run the test
  suite at the same time), Qwen3-Embedding-0.6B for memory search. Models in `models/` beside the repo
  (setup script downloads them).
- Environment "You-eye": the creator added `GEMINI_API_KEY` as an environment variable. Host
  generativelanguage.googleapis.com is allowed. Network access may be Full (creator's choice, for autonomous
  discovery).

## Creator's priorities and rules (from the conversation)
- Free first, never push paid services. The creator expects Claude to use the free AI ecosystem, not ask for money.
- Storage and memory first: get as much legitimate free space as possible; use free AIs as memory
  (Gemini Files = short-term 20 GB/48 h; Gemini File Search = long-term; Hugging Face 100 GB).
- Claude cannot create accounts itself (no inbox/phone, CAPTCHAs, provider terms); minimise the creator's part
  (one Google login, assisted sign-up on their computer, automation after sign-in).
- Never put keys in chat, files or the repo. The current Gemini key appeared in a screenshot: remind the creator
  to rotate it once things work.
- Be concise with the creator; they use a phone.

## Next steps, in order
1. Verify Gemini: `python -m hive.gemini_check` does not exist yet; write a GeminiProvider (google-genai SDK,
   installed via `pip install google-genai`; the creator's AI Studio sample uses `client.interactions.create`
   with model `models/gemini-4-hydrogen`), make one live call, record PASSED in the registry.
2. Gemini as memory: Files API short-term tier and File Search long-term tier as storage/memory back ends,
   with canonical copies kept locally and on GitHub. Live tests.
3. First real game run with free agents (Gemini + local Qwen), then Hugging Face / MEGA / Drive connections.
4. Dashboard (phone-friendly) incl. a page to add more API keys.
