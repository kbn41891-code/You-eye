# Picture finder
Home builder runs inside claude.ai, where a page can ask Claude to search but cannot open a web page or load a picture from one. So it asks a cloud Claude, which has a browser.
1. The app writes a request in the person's own private data (`data/users/<id>/lists/finds/<item>`), then runs the task whose id is in `lists/finds/setup`.
2. The task starts a Claude session with `prompt.md` as its instructions. It finds the item's own pages, keeps pictures of it from every side with `find.cjs`, checks them by eye, and writes them back beside the request.
3. The app is listening. It draws from those pictures.
The task carries a copy of `prompt.md`, and reads `find.cjs` from `lists/finds/script` in the same private data, checking its sha256 first. After changing `find.cjs`, write it there again and put the new sha256 in the task.

The page needs the `mcp` capability with `Claude Code Remote`: `fire_trigger`. Claude asks the person once to allow it. Without it, items are looked up as before. A run takes about 3 to 5 minutes, and is on the person's own plan, outside the ring in the app.

The task has no schedule: it runs only when the app asks. Stores that turn automated visits away are left alone.
