# Picture finder
Home builder runs inside claude.ai, where a page can ask Claude to search but cannot open a web page or load a picture from one. So it asks a cloud Claude, which has a browser.
1. The app writes a request in the person's own private data (`data/users/<id>/lists/finds/<item>`), then runs the task whose id is in `lists/finds/setup`.
2. The task starts a Claude session with `prompt.md` as its instructions. It finds the item's own pages, keeps pictures of it from every side with `find.cjs`, checks them by eye, and writes them back beside the request.
3. The app is listening. It draws from those pictures.
The task has no schedule: it runs only when the app asks. Stores that turn automated visits away are left alone.
