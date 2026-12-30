# New in 3.2: TV night

Menu → **TV night**. The show fills most of the screen; your characters are on the couch along the bottom.

## Picking something
- YouTube, YouTube Music, Netflix, Disney+, Hulu, Prime Video, HBO Max, Peacock, Paramount+, Apple TV, Crunchyroll, ESPN, Tubi, Pluto TV, Twitch, Spotify, or any web address.
- You sign in yourself, with your own subscription. The app never sees or keeps the password.
- YouTube and web videos play inside the app. Netflix, Disney+ and similar open in their own app, side by side with this one (Android's split screen). "Watch in here instead" is there to try, but those services may refuse it.

## The remote
Anyone on the couch, or any friend in the room, can pause, play, rewind, fast forward, zoom, slow down, skip, or look up something else. Tap a button, or say it: "Maya, rewind 20 seconds", "zoom in", "slow motion", "play cat fails". The person asked picks up the remote and does it.
- Zoom only works on videos playing inside the app.
- For Netflix and other apps, Android has to allow the remote once (TV night → More → Allow the remote). Speed depends on that app.

## Talking over the show
The show gets quieter while someone talks and comes back after. Styles: mostly quiet, couch talk, or clip show (a host, more jokes, replays in slow motion).
Without an AI connected they use set lines.

## Friends
In a room, tap **Watch TV**. Friends get "Watch too". Each phone plays from its own account; only the title, address and position are shared, never sign-ins or the video itself. Pausing, skipping, speed, zoom and changing the video reach everyone.
The friends server must be put online again with this version (see SETUP.md), and everyone needs 3.2.

## Checks
`play/tv.test.cjs` (one phone, upright and sideways), `play/tv2.test.cjs` (two phones through the real server), `server/test`.
Not tested: real Netflix, Disney+ or other paid accounts.
