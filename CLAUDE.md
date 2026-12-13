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
6. **Never edit the runner's own files** (`registry/notices/hive.json`, `registry/health/`): two writers to one file
   lost a whole runner pass on 2026-12-12. Claude sessions write only `registry/notices/notices.json`. Once the app's
   Hive health screen shows the runner has the Kaggle key, `python -m hive.lab step` leaves the lab to the runner.
   If a branch named `hive-runner-unsaved-<run id>` appears, a pass could not save: merge it into the runner branch.
7. **The backlog is the creator's memory — read it first, keep it current** (creator, 2026-12-13: "someone needs
   to be your reminder"). At the START of every session read `docs/BACKLOG.md`; when the creator asks for anything
   new, add it there in the SAME session, before starting, so it can't be dropped; when you finish a backlog item,
   move it to "Recently done" with the date and commit/version. Nothing the creator asked for gets silently dropped.
