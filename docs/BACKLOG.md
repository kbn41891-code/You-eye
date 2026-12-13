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

## Creator actions (only the creator can do these — surfaced as app notices)

- **Add `KAGGLE_API_TOKEN`** to GitHub Actions secrets — unblocks automated recruiting/training (idles ~28/30
  free GPU hours a week). Notice `Hc51195e5`.
- **Confirm nothing can bill the card** — GitHub $0 spend cap, no provider trial with a card, Manus is
  card-linked. Notice `Nb91bd5ea`.
- **Rotate the Gemini key** once things are stable (it appeared in an old screenshot). From `NEXT-SESSION.md`.

## Recently done (keep short; prune older than ~2 weeks)

- 2026-12-13 — **Readiness % honesty fix (Manus audit E).** The home number now measures only the members that
  actually answer the question (was a 23-agent roster average that read ~100% while 5 debated; now ~80% and it
  drops when a picked member is down). Formula shown on tap. `hive/liveness.combined`; new tests.
- 2026-12-13 — **App icon = honeycomb-skull** (home screen, favicon, apple-touch). Deployed `3f46169f505d-fd4f48a`.
- 2026-12-13 — **App: "who's awake before you ask" + picker + What-If mode.** Readiness bar (combined % +
  "N of M members in the next debate"), "Who's in" picker (deselect anyone, pull benched seats in, per-member
  real free capacity), and a 🧪 What-If mode. Backend `hive/liveness.py` + relay `liveness`/`include`.
  Deployed `f41c9c26eb5f-9fad6bb`; full suite 435 passed.
- 2026-12-13 — **Manus now independently verifies every audit** (creator rule), on free credits only.
- 2026-12-12 — What-If engine (`hive/whatif.py`): parse, safety screen, exact physics solvers, council, reports.
