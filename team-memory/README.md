# Team memory

Everything the hive has worked on, one file per piece of work, sorted by day. Plain Markdown: open a file,
select all, copy, and paste it anywhere.

- **INDEX.md**: every day, newest first. Start here.
- **MEMBERS.md**: every member (seat members, observers, the combined council) and links to all their work.
- **<day>/00-DAILY-AUDIT.md**: that day's audit: totals, who did what, and every record that changed that day.
- **<day>/ALL.md**: the whole day in one file.
- **<day>/<type>-<number>-<name>.md**: one piece of work: the task, each member's full reasoning and code, the
  reviews, and the outcome.

Types: council (a council debate), work (a work-queue task), build (two teams building the same task), upgrade
(a change to the hive's own code), debate (a saved council transcript).

Who made each work is never written here: the archive is anonymous (archive IDs like work-0002 only). The link
from archive IDs to real people is kept only in the owner's private registry (apps/identity-vault), which the hive
cannot open.

This folder is rebuilt after every finished task and every hive run (`python -m hive.team_memory`) from the hive's
permanent records, so it always matches what really happened. Editing it changes nothing in the hive.
