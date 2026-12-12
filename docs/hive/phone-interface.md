# The creator's phone interface: decisions, the hive bar, and the home-screen widget

Asked for by the creator (2026-12-11): approve, deny or send back hive work from the phone, with the
creator's tap final; one always-ready bar for talking to the hive and council; pop-ups as part of it; a
widget on the home screen of a Pixel 9 Pro XL.

| Piece | Where | What it does |
|---|---|---|
| Inbox | `hive/inbox.py` | The runner lists work awaiting approval, seals it (AES-256-GCM, relay secret) into the private Space as `inbox.json`, and posts a short count notice ("2 decisions waiting") to the notify topic. Decisions and notes from the phone are applied at the next run as the creator's (`by="creator"`, actor_type human). |
| Phone app | `apps/hive-chat/index.html` | 🔔 counter and pop-up banner; Decisions sheet with the work, the hive's reviews, a warning when Claude and Manus have not checked it, and Approve / Deny / Send back; ✉ Tell mode sends a sealed note to the hive and Claude. |
| Widget app | `android/` (built by `.github/workflows/android-widget.yml`) | Home-screen widget: "🐝 Hive", decisions waiting, and a "Talk to the hive…" bar. Taps open the hive app. Checks the notify topic about every 30 min and posts a notification when new work arrives. No libraries; signing key in the private HF dataset. |

Limits, honestly:
- Android widgets cannot hold a live text box; the bar opens the hive app, ready to type.
- Decisions take effect at the runner's next run (every 4 hours), not instantly.
- The notice text ("N decisions waiting") travels unencrypted through ntfy.sh; nothing else does.
- The widget code was compiled and signed on GitHub but not tested on a real phone by Claude.
