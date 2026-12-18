# Open promises — the living backlog (do not let this go stale)

This is the creator's memory, not just one session's. **Every session reads this file at the start and
updates it at the end** (CLAUDE.md rule 7). When you finish something here, move it to "Recently done" with
the date and the commit/version. When the creator asks for something new, add it here in the same session —
before you start, so it can't be dropped. Plain words; this is for the creator.

_Last updated: 2026-12-18 by Claude._

## THE HIVE DESIGN — the creator's spec, 2026-12-13 (build ALL of this; it outranks the list below)

The creator spelled this out over the morning of 13 Dec after finding that much of it was not built or not working.
Full spec: `docs/hive/HIVE-DESIGN.md`. Each line is a promise; tick it only when it works AND is tested AND Manus
checked it.

- **D1. Accuracy is the only goal.** "A year is fine if it's 100% accurate." Speed and cost never trump being right.
- **D2. Tiers are earned.** Council = Claude, who runs the show (creator, 13 Dec afternoon); Manus = auditor of all
  Claude's work twice a day, with its opinion (decision 53). A model can earn a council place by a blind senior test. Seats =
  every agent that passed its activation test. Observers = every newly acquired agent starts here.
- **D3. Question pipeline.** Seats debate (point out flaws, agree/disagree) until STAGNANT (no new points or
  conclusions) -> observers' moment: each gives input; a genuinely useful new detail REOPENS the debate -> if that
  detail lands in the final draft, the seats DISCUSS how valuable it was and VOTE on whether it earns that observer
  a full seat -> when stagnant with nothing useful left, the final draft + all findings go to the COUNCIL (Claude +
  Manus), which deliberates -> split council escalates to the creator -> all findings passed on, nothing left out.
  STATUS (13 Dec, afternoon): BUILT in code and tested with scripted models (council.py staged mode,
  council_cases.py, tests/test_pipeline.py); the phone's questions use it; Claude's council turn runs in Claude
  sessions (CLAUDE.md rule 8). Waiting for Manus review #4 before it is pushed. Not yet run on a live question.
- **D4. Drop-down before every question.** Every agent listed with its PROVEN specialty (reasoning, coding,
  writing, vision, image, song/sound, speech) and an honest capacity % (true balance where the provider exposes
  one, else % of a daily budget the hive sets and counts; never faked). Select/deselect any, incl. Claude and Manus.
  STATUS: the picker now lists Claude and Manus as the council (Manus: % of today's free credits; Claude: no
  number, its usage is not visible), cloud minds as seats, and each member's proven / not-yet-proven skills.
  Still missing: a counted daily budget for Gemini/OpenRouter (they report no balance).
- **D5. Observers learn and grow.** Everything watched and every input given is retained; growth is measured; no
  observer sits unchanged for months. STATUS: retention module built; Manus reviews #1-#3 found problems, all
  fixed; review #4 pending.
- **D6. Ground rules for every trainable AI (observers and the apprentice).** The hive may NEVER rewrite its own
  underlying training system without independent testing, version control and rollback. The three approaches are
  the guidelines: (A) train from random initialisation on large datasets; (B) a hybrid intelligence — smaller
  network + reasoning engines + memory + experiments + specialised learning modules; (C) an evolving multi-AI
  learning ecosystem where models learn, compete, collaborate, experiment and develop better learning methods.
- **D7. The apprentice watches EVERYTHING.** Every hive member's work — Claude's and Manus's included — every lesson,
  failure, outcome and tested scenario, and learns from all of it. STATUS: stalled — scores identical to its
  untrained base (70.2 = 70.2); no lesson has ever been taught.
- **D8. What-If = a real simulator.** Produce as real a simulation as possible of what would physically result from
  any What-If; it is broad, so it must expand and keep learning as it grows.
- **D9. Autonomous and self-monitoring.** Everything monitored; anything running low is addressed automatically;
  the hive expands without the creator. Only MAJOR changes go to the creator.
- **D10. One-touch approvals.** Anything the hive needs to expand — ANYTHING — becomes one plain, readable "Agree"
  button that says exactly what is being approved. If it needs further setup, it is a one-touch FINGERPRINT scan
  so the hive knows it is the creator authorising agents to do it.
- **D11. Work like a hive.** As many autonomous agents as possible working at once with internet access: scanning
  for issues, fixing them, expanding, answering questions.
- **D12. Manus checks Claude's work, always** — now as two full audits a day with fixes and its opinion, not change
  by change (decisions 52-53; `hive/claude_audit.py`).
- **D13. Teams for everything, always working.** Standing teams of free models with internet access, including a
  team whose job is finding ways past the hive's current limits (always-on compute, more free GPU, more model
  capacity), and training new models all the time. Every APPROVED research finding must automatically become a
  next step (a build task, or a one-touch approval) — tasks #2, #3, #11, #12 were approved on 12 Dec and nothing
  was done with them. Honest limit: the free supply is large but not endless (OpenRouter and Gemini already hit
  daily caps mid-task), so teams must be capacity-aware.
- **D14. Visible growth, or an alarm.** WHY NOTHING GROWS (13 Dec): 0.326 GB of 100 GB used on Hugging Face; the
  apprentice was trained on 7 examples; the ledger holds 516 entries in 5 days, mostly bookkeeping; the runner
  works ~20 min every 4 h; no GPU (Kaggle key missing). Build a Growth card in the app with numbers that must climb
  (models, training examples, lessons, trained versions, storage used, best score) — flat for a day = a yellow
  problem notice. Harvest every work task, debate and verified outcome into the apprentice's training set on HF.

## Open — in rough priority order

W3. **What If as three separate systems, every result traceable (creator, 2026-12-13, after W2).** Asked:
   "The system is taking into consideration all known properties of said materials or organisms right"; "everything's
   being backed up to hugging face ... so no progress is lost"; "one person can log in claiming to be that element ...
   knowing every fact about it and every reaction it has in combination with any other organism or material and then
   it posts up and is tested to be complete and factual"; and the pasted architecture: (1) an **intelligence
   network** (entities, human and AI teams, collaboration; it does not hold all science), (2) an **experiment
   repository** (proposed, untested experiments: hypotheses, simulation set-ups, predicted outcomes, versions,
   reasoning), (3) **independent knowledge repositories** (the science itself, changed ONLY when experimental results
   arrive). Flow: team proposes -> saved in the experiment repository -> AI simulation, labelled "simulated" -> a human
   does it physically -> measurements, photos, observations, conditions submitted -> knowledge repositories evaluated
   and updated -> the network gets the update. A permanent link joins proposal, simulation, physical results,
   independent replications, the knowledge changes, and the people and AI teams responsible. "A proposed experiment
   isn't a scientific fact, and a simulation isn't a physical observation." Honest answer owed on "all known
   properties": today an entity holds only what is in its record (a handful of facts), not every known property; a
   person playing an element must have each claimed fact checked before it is added (W2's proof gate).
   **Status 2026-12-18: the three systems are built** (`hive/whatif_knowledge.py`, `hive/entities.py`; decision 55,
   tests). Knowledge lives apart from the entities and changes only through a checked proof; experiments keep
   versions, SIMULATED results and screened physical results; every fact keeps its permanent links.
   "All known properties": every property and checked reaction report PubChem (US National Library of Medicine)
   publishes is now imported word for word with its source and a check link (`hive/whatif_reference.py`): Water
   44 + 5 handbook values, Copper 50 + 9, Iron 40, Oxygen 65 + 1, Hydrogen 68. Unchecked ("User Reported") reaction
   reports are left out. Mud, Rock, Heat, Electricity, Magnetism, Cells, Plants and Organisms have no compound record:
   still none. NEXT: sources for mixtures, minerals and living things; "be the element" sign-in where a person's
   claimed facts each go through the gate; reactions between two entities computed from both records.
   Fixed the same day: the entity world was never saved (its folder was excluded from saving, so every runner pass
   started from nothing); it is now saved and copied to Hugging Face with the hive's backup.

W2. **What If public page, and NOTHING added without proof (creator, 2026-12-13).** "Yes I would like you to set up
   the address for the public on its own Hugging Face thing but I would also like all of its work to have to be
   proven before they can even possibly add anything ... I need this thing to be tight." Its own public Hugging Face
   page (the private hive app untouched). Every entity fact, every published proposal and every public submission
   passes a proof gate first: an entity's knowledge only grows from computed results (validated solvers), independent
   replication, or the creator's approval; everything else stays a labelled, unproven claim. Proposals are shown only
   after independent review, labelled "proposed, not proven". Public submissions wait in quarantine (safety, personal
   details, spam, nonsense checks) and count as evidence only when replicated. The deploy refuses to publish anything
   unproven, any key, or any personal detail.
   **Status 2026-12-18: gate and page built and tested; page published** (`hive/whatif_public.py`; Space `what-if`,
   public, free account checked). Proposals reviewed by two exam-proven reviewers of different makers; the runner
   reviews one waiting proposal and republishes the page whenever it changes. NEXT: public submissions (planned via
   the Space's Community tab, pulled into quarantine by the runner); until then the page says submissions are not open.

W1. **What If becomes an open ecosystem of entity AIs (creator, 2026-12-13; full text: `specs/06-whatif-entity-ecosystem.md`).**
   Queued after the council-seat work (rule 9). Independent, persistent entity AIs (Water, Mud, Rock, Copper, Iron,
   Oxygen, Hydrogen, Electricity, Magnetism, Heat, Plants, Cells, organisms), each with identity, knowledge,
   capabilities, limitations, relationships, memory, hypotheses, experiments and evolution; they talk to each other
   and must NOT simply agree; they set their own research priorities. Two publishing systems: AI Potential Physical
   Experiments (with reasoning, expected and alternative outcomes, materials, measurements, cost, risks) and Human
   Potential Real-Life Experiments (anyone submits ideas, measurements, photos, replications). Evidence feeds back
   into the entities; new composite entities are born from combinations (Water + Dirt = Mud). Three areas: Entity
   World, Experiment Exchange, Discovery Network. Public, free to use, no subscription. Non-negotiable: an entity's
   identity, provenance and safety limits can never be rewritten by itself; only its knowledge evolves, audited.
   Builds on the existing What-If engine (`hive/whatif.py`: safety screen, exact physics solvers, confidence tiers).
   **Status 2026-12-13: first piece built (`hive/entities.py`, 11 tests).** 13 entities seeded with sealed identities
   (fingerprint; only the creator can change identity; a tampered record is frozen); knowledge grows only with a
   source; entity-to-entity talks where a turn that only agrees is sent back; complete AI experiment proposals with
   every field, safety-screened, with a visible priority score (novelty, testability, low cost, completeness); human
   experiments, replications and evidence; evidence teaches the entities (source cited); composite entities with
   parents; entities pick their own unexplored pairings. First real talk (Water and Mud, free Gemini model) produced
   experiment #1 (heated clay-water cracking, home or school lab). Next: runner step for daily entity research,
   the app's Entity World / Experiment Exchange / Discovery Network screens, human submissions from the app, and
   where the public version is hosted (the creator's decision: a free host).

0b. **Fill the second council seat, fairly (creator, 2026-12-13).** "That empty council seat needs filled ... I don't
   think having you pick would be non-biased ... I want someone comparable in intelligence to you [ChatGPT's free
   signed-in tier level, not a dumbed-down one] going over the work each time the hive sends you a council case."
   Plan: a machine-graded council exam (answers with known right answers: reviewing work with planted errors,
   reasoning, maths, code with tests, facts with sources) run blind on EVERY free model the hive can reach; no
   Claude grading (the current senior test uses Claude's grade: remove that bias); a public leaderboard as an
   independent second opinion; the top scorer above the bar takes the seat, Manus audits the result, the creator
   sees the scores before it starts.
   **Status 2026-12-13: exam built (`hive/seat_exam.py`, 21 tests) and running** on all 23 verified free text models
   plus Gemini 4 Hydrogen (free, 20 requests a day: finishes over two days on the same questions). 40 questions per
   model, 9 categories counted equally (approve/reject flawed work, find the wrong step, 7-runner logic, code reading,
   counting, routes, calendar, the hive's reasoning set, writing/fixing code); every answer computed or test-run.
   Independent check: Artificial Analysis Intelligence Index v5 (13 Dec) ranks Gemini 4 Hydrogen 30th of 187; none of
   the other free candidates is in its top 60. Not available free: Gemini 4 Neon/Carbon, Gemini Pro, Mistral; Cerebras
   needs the creator's free key.
   **Status 2026-12-18: first round finished** (registry/seat-exam/latest.json): Muse Ember 100% (39/40, but no longer
   free: 404), Gemini 4 Hydrogen 99%, gpt-oss-120b 93%, Qwen 3.8 27B 93%, Gemma 4 31B 89%; 13 models not ranked (could
   not be reached enough). Final round (harder, seed 44421707, 20 questions each) started 08:50 UTC; Gemini 4 Hydrogen's
   20-a-day limit means it finishes about 20 Dec. A reminder at 08:31 UTC each day continues it and then sends the card.
   What If's reviewers now come from this ranking.

0a. **Manus audits ALL of Claude's work twice a day (creator, 2026-12-13).** "A daily two audits from Manus checking
   all your work, fixing any work you didn't, and sending back to you an audit of your work and its addresses, and
   then you document that." Twice a day: everything Claude did that day (commits, diffs, notices, backlog changes)
   plus everything the creator asked that day goes to Manus (free credits only); Manus checks it, says what is wrong
   or was left out, and writes the fixes; Claude applies them (Manus has no write access to the repo), runs the
   tests, and documents the audit and what was done about each point in `docs/audits/`, with a notice in the app.
   **Status 2026-12-13: built (`hive/claude_audit.py`) and scheduled** — a fresh Claude session at 12:47 and 20:47
   Central every day runs it end to end (start/collect, apply fixes, full suite, push, `answer`, council cases).
   Uses the creator's Claude plan for those two sessions and Manus credits for the audits. Review #4 (done by hand
   before the schedule existed) and every point's answer: `docs/audits/2026-12-13-review4-manus.md`.

0. **Redo every notice / decision screen in the app (creator, 2026-12-13).** "Every one of the colored notification
   tabs when you click on them, that interface is very confusing and messy ... it's not even clear every time what
   I'm approving, and I'm not just talking the decisions-for-me section ... the whole thing looks like a 70s startup
   website." Every yellow/blue card and every approval must open to ONE clean screen that says in plain words: what
   this is, what happens if you tap Agree, what happens if you don't, and one obvious button. Modern, calm design;
   same layout for every kind of card. Verify with screenshots on a phone-sized screen before shipping.

1. **Always-awake foundation — NOW URGENT (18 Dec).** GitHub's free minutes for this private repository (2,000 a
   month) were 1,543 used by 18 Dec; the hive is now rationed to about one runner pass a day until 1 Jan (decision 56,
   `hive/actions_budget.py`). A free always-on host for the hive's heartbeat (a free Hugging Face Space is the obvious
   one: the creator already has the account) brings back passes all day. Notice asks the creator for the go-ahead.
   Previous text: **Always-awake foundation.** The app goes dark the moment a cloud session ends, because only a running
   session serves the relay. Creator chose "a small paid floor" but then asked what it does; Claude explained
   and offered to set up the **free ($0) always-awake path first** (Oracle Always-Free VM, or similar) and
   only pay if that's not enough. _Awaiting creator's go-ahead on which host._ This is the #1 structural gap.
2. **Full app revamp + MySpace customization.** ChatGPT-clean feel, less lag, and let the creator pick a skin
   AND paste their own image/GIF/video link as a background. Prototype exists at `apps/hive-revamp/`; the
   customization CSS was started then reverted (kept clean) pending the foundation decision. NOT in the live app.
3. **Redundancy / watchdog that checks Claude's work.** A real second-model review of diffs + a shared
   mistake log that informs the hive — not just the test suite. Promised ("deploy some kind of redundancy").
   The test suite already caught one overwrite this session, but that's a partial net (Manus's point).
4. **More recruiters — capable units.** Coding, image-generation, and sound/music-generation, prioritised.
   This was the task that opened the 2026-12-13 session and got pivoted away from. Sub-items:
   - **Sound / music generation**: real gap — only text-to-speech (Kokoro/piper/whisper) exists, no music/SFX
     generator (e.g. MusicGen, Stable Audio Open) — verify they're real + free before queueing.
   - **Image generation, free route**: the 9 image models are paid/benched; the free Pollinations route is
     untested. Get at least one free image model actually working.
5. **Brain inside the skull (icon + symbol).** Creator asked for "a real looking brain inside the skull, if not
   too ugly." Current app icon is the plain honeycomb-skull (shipped 2026-12-13). Needs a free image route
   (see 4) to generate the brain-in-skull version, then swap the icon if the creator likes it.
6. **What-If accuracy validation.** The physics solvers are exact, but the broader "matches reality" claim is
   unproven. Manus's spec: a one-page backtest of **20–50 known outcomes, predicted vs actual, a hit rate and a
   confidence-calibration number**. Until that exists, call it a scenario generator, not a validated predictor.

10. **Billing honesty (Manus audit D).** Replace the yes/no "no money" claim with a **per-provider ledger**: key
    present, payment method on file, plan, free quota, usage this period, overage rule. Add a **default-deny for
    unpriced models** (a model with no known free status is never called), and report GitHub Actions minutes used
    and repo visibility. Honest sentence until then: "no paid key is configured in the path we checked."

11. **Readiness-panel refinements (Manus audit E).** The panel ships, but: show a toggle's **effect before asking**
    ("adds it; costs ~X quota"); **disable** toggles for members that can't answer the chosen question type;
    **warn on low quorum** when council seats are switched off. The headline % is now participant-based (fixed
    2026-12-13), but these make the picker's promises match what actually happens.
7. **In-app logo swap.** The empty "Your hive is ready" screen still shows the 🐝 emoji, not the skull.
8. **Widget readout.** Show the combined readiness % / "who's in" on the Android home-screen widget.
   NOTE: touching `android/` triggers a build+publish — needs the app test gate (CLAUDE.md rule 4).
9. **Roster "by department" screen** in the app (coding / image / sound / reasoning / vision). The new
   "Who's in" picker partly covers this; a grouped view is still owed.
10. **Hybrid atmospheric / Tesla follow-up.** First pass done (see below). Next: hive task `hybrid-atmos-critique`
   checks the unverified numbers and tries to break it. Any hardware (even an indoor low-voltage coupling bench)
   waits for the creator; outdoor masts need lightning protection and a radio-licence check first.
11. **ERMHA follow-up.** First pass done (see below). Next: the ten hive teams (`ermha-team-1` ... `-10`) write
   independent hypotheses; Team 10 tries to break the first pass; only surviving designs get finite-element runs.
   The bench prototype waits for the creator's yes (notice `N6197ea6d`).

## Creator actions (only the creator can do these — surfaced as app notices)

- **Add `KAGGLE_API_TOKEN`** to GitHub Actions secrets — unblocks automated recruiting/training (idles ~28/30
  free GPU hours a week). Notice `Hc51195e5`.
- **Confirm nothing can bill the card** — GitHub $0 spend cap, no provider trial with a card, Manus is
  card-linked. Notice `Nb91bd5ea`.
- **Rotate the Gemini key** once things are stable (it appeared in an old screenshot). From `NEXT-SESSION.md`.
- **ERMHA bench prototype: yes, no or later.** One small magnet test device, parts roughly 85-140 (unchecked).
  Nothing is bought or built without the creator's go-ahead. Notice `N6197ea6d`.

## Recently done (keep short; prune older than ~2 weeks)

- 2026-12-18 — **Model library grows daily: now 50 checked physics models (26 questions).** Added since
  12 Dec: column buckling, heat exchangers, current-heated wires, power-plant efficiency, light reflection, ringing
  circuits, speed of sound, wind turbines, radioactive decay chains. Each is tested against a published value and
  warns when used outside its range. List of what is next: `lab/library/BACKLOG.md`.
- 2026-12-18 — **Hive passes no longer waste their time.** Reloading memory from the Hugging Face backup took
  3-9 of each pass's 20 minutes (it downloaded all ~245 old backup indexes); now 6-12 seconds, so What If, the
  scout and Manus get their turn again. A free model that has used its daily allowance is now skipped at once
  instead of waited on (What If's entity talks: stuck for 4 minutes, now 24 seconds). The What If privacy check
  no longer mistakes big numbers or book ISBNs for phone numbers.
- 2026-12-13 — **Readiness % honesty fix (Manus audit E).** The home number now measures only the members that
  actually answer the question (was a 23-agent roster average that read ~100% while 5 debated; now ~80% and it
  drops when a picked member is down). Formula shown on tap. `hive/liveness.combined`; new tests.
- 2026-12-13 — **Hybrid atmospheric + Tesla-style system, first pass.** Fair-weather air gives microwatts at most
  (1 m ball on a 30 m mast: about 0.7 µW); a resonant coil raises voltage but adds no energy; the receiver gets the
  transmitter's energy (50-70 % within 2 m, under 1 % at 10 m); a four-state test separates the two sources.
  Report `docs/lab/research/hybrid-atmospheric/README.md`.
- 2026-12-13 — **ERMHA first pass** (magnet-array directive): one tuned magnet beats every fixed multi-frequency
  array of the same weight; Earth signals give 1e-13 W or less; adjustable tuning gives about 20x; new friction
  risk (Earnshaw). Report `docs/lab/research/ermha/FEASIBILITY.md`; ten hive teams queued.
- 2026-12-13 — **Permanent memory + internet for the hive.** Every phone chat is archived into the permanent
  ledger; the hive and the app search everything ever recorded; non-quick questions look things up on the
  internet (Wikipedia, OpenAlex, Gemini search) and the lookups are remembered. Deployed `6d1c4e177e15-df4af00`;
  `docs/hive/permanent-memory.md`. Runner passes no longer time out on long reviews (decision 44).
- 2026-12-13 — **Gallium** added to the QER-X materials appendix (A.8).
- 2026-12-13 — **App icon = honeycomb-skull** (home screen, favicon, apple-touch). Deployed `3f46169f505d-fd4f48a`.
- 2026-12-13 — **App: "who's awake before you ask" + picker + What-If mode.** Readiness bar (combined % +
  "N of M members in the next debate"), "Who's in" picker (deselect anyone, pull benched seats in, per-member
  real free capacity), and a 🧪 What-If mode. Backend `hive/liveness.py` + relay `liveness`/`include`.
  Deployed `f41c9c26eb5f-9fad6bb`; full suite 435 passed.
- 2026-12-13 — **Manus now independently verifies every audit** (creator rule), on free credits only.
- 2026-12-12 — What-If engine (`hive/whatif.py`): parse, safety screen, exact physics solvers, council, reports.
