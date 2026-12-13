# Open promises — the living backlog (do not let this go stale)

This is the creator's memory, not just one session's. **Every session reads this file at the start and
updates it at the end** (CLAUDE.md rule 7). When you finish something here, move it to "Recently done" with
the date and the commit/version. When the creator asks for something new, add it here in the same session —
before you start, so it can't be dropped. Plain words; this is for the creator.

_Last updated: 2026-12-13 by Claude (Opus 4.8)._

## Open — in rough priority order

1. **Always-awake foundation.** The app goes dark the moment a cloud session ends, because only a running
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
>>>>>>> 062dbc40e64eee7cc941b047269178fb12b174dd
- 2026-12-13 — **App icon = honeycomb-skull** (home screen, favicon, apple-touch). Deployed `3f46169f505d-fd4f48a`.
- 2026-12-13 — **App: "who's awake before you ask" + picker + What-If mode.** Readiness bar (combined % +
  "N of M members in the next debate"), "Who's in" picker (deselect anyone, pull benched seats in, per-member
  real free capacity), and a 🧪 What-If mode. Backend `hive/liveness.py` + relay `liveness`/`include`.
  Deployed `f41c9c26eb5f-9fad6bb`; full suite 435 passed.
- 2026-12-13 — **Manus now independently verifies every audit** (creator rule), on free credits only.
- 2026-12-12 — What-If engine (`hive/whatif.py`): parse, safety screen, exact physics solvers, council, reports.
