# U&I 3.3: one picture, real players

The app that was called Face to face is now **U&I**. It installs over the old one and keeps your saved people.

## TV night
- The show is the whole backdrop. In front of it there is only the couch and the people. The controls come up when you tap the couch, and go away by themselves.
- **No made-up people.** You walk in alone. Everybody else on the couch is a friend, on their own phone. If a friend is already watching something, TV night says so first: tap **Sit with them**.
- A character never starts talking by itself. It says what its player says. (Friends → My AI has a switch for "may talk for me when I'm not talking"; it is off.)
- Three buttons are always there:
  - 🎙️ the microphone.
  - 👉 the pointer: touch the screen, and your character gets up, walks over and points at that spot.
  - ✏️ the marker: draw on the screen with your finger. Everybody in the room sees it; your character stays where it is. 🧽 wipes it, and it fades by itself after 12 seconds. Works while you talk.
- Netflix, Disney+ and other apps play in their own app, with the couch in front. Android asks once to let U&I show on top of other apps. Without that it is a split screen, as before.

## Web pages
Taps, scrolling and typing now go to the page itself. The bar and the characters stay on top. Buying is still only for the game's house.

## People
Everybody over 40, or who looks it, is gone: 367 of 590. 223 are left. A saved character who used one of them carries on with somebody else of the same sex.

## Needed
The friends server must be put online again (SETUP.md): pointing, drawing and "a friend is watching" go through it.

## Checks
`play/tv.test.cjs` (one phone, upright and sideways), `play/tv2.test.cjs` (two phones, real server), `play/web.test.cjs`, `play/play.test.cjs`, `play/shop.test.cjs`, `server/test`, `social/two.js`.
Not tested: real Netflix, Disney+ or other paid accounts.

## 3.3.1: item pictures

When the home builder hands a question to your own Claude app, the pictures of the item now go with it. "Use this one" keeps up to five full-size pictures from the store page. The question also carries the page address. Before, only the words were copied.
