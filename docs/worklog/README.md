# Claude's work log: how and why the work was done

The creator (2026-12-10) asked Claude to explain its work in plain text and save it where every member of the
hive can read it, so the hive can learn how the work is done, not only what was done. The knowledge base
(`memory/knowledge.py`) syncs `docs/**` every hour, so the hive's LOOKUP tool, the phone app and the Gemini
store all see these files.

These notes are for READING. Like all Claude, Manus and Gemini output they are labelled `training:read-only`:
the hive may look them up, quote them and follow their reasoning, but they are not used as training data
(Anthropic's terms; decided with the creator).

Each entry says: the goal, what was built, the reasoning behind each choice, what went wrong and how it was
found, and what to check next time. One file per working day: `YYYY-MM-DD-<topic>.md`.
