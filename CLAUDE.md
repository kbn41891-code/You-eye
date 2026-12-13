# Standing rules for every Claude session on this repository

These come from the creator. They apply to every session, including scheduled ones.

1. **Every finding goes to the phone app, every time** (creator, 2026-12-12: "anything you find out that needs to be
   updated to the app needs to be updated to the app every time"). Whenever you find something the creator should
   know about, add a notice in the same session:
   - something only the creator can do (a key, a setting, a choice): `python -m hive.notices add action "Title" "What to do, in plain words" [--probe <resource>]`
     (with `--probe kaggle-gpu`, `manus-credits`, etc. it resolves itself when the runner's check passes);
   - something wrong that the hive is handling: `python -m hive.notices add problem "Title" "Summary"`;
   - anything new, changed or finished that matters to the creator: `python -m hive.notices add update "Title" "Summary"`.
   When a problem or action is fixed: `python -m hive.notices resolve <id> "how"`. Commit
   `registry/notices/notices.json` with the work. The runner shows notices in the app (yellow: open actions and
   problems until resolved; blue: updates for 48 h) on its next pass. For anything urgent, start a runner pass:
   `gh api -X POST repos/kbn41891-code/You-eye/actions/workflows/hive-runner.yml/dispatches -f ref=ccr-8f4846f1-u3sjcf`.
   Plain words, no keys, no personal details.
2. Free services only; never anything that can charge a card. Never put keys in chat, files or the repository.
3. Finished work that passes the full test suite (`python3 -m pytest -q tests/`) is merged into the runner branch
   `ccr-8f4846f1-u3sjcf` without asking (decision 32). Never force-push.
4. Never touch `android/` without the app's test gate: a push there builds and publishes the phone app.
5. Never fabricate results; say plainly what is unverified. See `docs/decisions.md` for every standing decision.
6. **Never edit the runner's own files** (`registry/notices/hive.json`, `registry/health/`, and from 2026-12-13 What If's
   entity world `registry/whatif/entities/` and `registry/whatif/experiments/`, which the runner grows every pass): two writers to one file
   lost a whole runner pass on 2026-12-12. Claude sessions write only `registry/notices/notices.json`. Once the app's
   Hive health screen shows the runner has the Kaggle key, `python -m hive.lab step` leaves the lab to the runner.
   If a branch named `hive-runner-unsaved-<run id>` appears, a pass could not save: merge it into the runner branch.
7. **The backlog is the creator's memory — read it first, keep it current** (creator, 2026-12-13: "someone needs
   to be your reminder"). At the START of every session read `docs/BACKLOG.md`; when the creator asks for anything
   new, add it there in the SAME session, before starting, so it can't be dropped; when you finish a backlog item,
   move it to "Recently done" with the date and commit/version. Nothing the creator asked for gets silently dropped.
8. **Claude runs the council — do its work every session** (creator, 2026-12-13, decision 53). Run
   `python -m hive.council_cases` at the start of every session: for each case waiting for Claude, read it
   (`show <id>`), check the seats' draft and every finding, and record your review
   (`review <id> approve|changes|deny --notes "..." [--answer-file final.md]`; when you do not approve, give the
   answer you stand behind). Then `python -m hive.council_cases notify`. What you cannot settle goes to the creator;
   record their decision with `decide <id> "..."`. Manus is not on the council: it audits your work twice a day.
9. **New asks mid-task wait their turn** (creator, 2026-12-13). When the creator sends a new request while you are
   working, write it into `docs/BACKLOG.md` at once, FINISH the current task, then do the new one, unless the
   creator says it comes first. Never let a new message end the task in hand.
10. **Explain every change in the creator's terms, as you make it** (creator, 2026-12-13: "you write it in a way
    that makes it sound like you're taking away a feature ... I say no ... possibly sabotaging the good work").
    For each change say: what it means for the creator and the app, what stays the same, and why. Never describe
    a change only in code terms ("tests never reach the phone"): say "practice runs were sending fake alerts to
    your real phone; real alerts are unchanged".
11. **Manus audits Claude's work twice a day — not change by change** (decisions 52-53). Finished work that passes the
    full test suite merges without waiting for Manus. At the start of every session run
    `python -m hive.claude_audit collect` (and `start` if none is waiting): when an audit is in, apply Manus's
    fixes, run the full suite, and record what was done about EVERY point with
    `python -m hive.claude_audit answer docs/audits/<file>.md "F1: ... F2: ..."` (posts a notice to the app).
