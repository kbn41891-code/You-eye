# New in 3.0: everything in one Menu

The app had grown a row of buttons longer than the screen, so newer things (Web page, 3D room, Home builder) were out of sight.

- **☰ Menu** is always at the top left, in the House too. It lists everything, grouped, with pictures: real web pages, characters, actions, places, music and friends.
- After an update it opens once by itself. The version number is at the top.
- The phone's Back button closes it. Anything that opens by voice or a shared page closes it too.
- The top row now starts with Whole body, Web page, 3D room and House. Nothing was removed.
- Actions chosen in the menu step back from the close-up first, so you see them.

How: `play/menu.js`, added by `play/mkplay.py`, which reads the version from `AndroidManifest.xml`.
