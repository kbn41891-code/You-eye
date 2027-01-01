# Handing this project over

For a developer picking this up with no earlier contact.

## Where things are

- Branch: `claude/face-to-face-3.1.1`, version 3.10 (code 25). Another branch, `claude/hopeful-archimedes-1xkegq`, holds separate work by others. `main` does not contain `face-to-face/`.
- From GitHub nothing is missing: clone the branch and read on. The ready-built engine for the phone's AI is in `android/engine` (build with `AI=$PWD/engine`), and the finished 3D room that the app build needs is in `gamedev/out/starter/page`.
- If you have this as a zip: run `python3 restore.py` in the top folder first. It fetches the two biggest public AI files, puts back files that exist twice, and checks every file.
- Everything for this app is in `face-to-face/`. The rest of the repository (`hive`, `memory`, `registry`, `storage`, `specs`) is a separate project.
- Start with `README.md` (folders and build), `docs/STATUS.md` (what works, tests, limits), `docs/SETUP.md` (server and phones).

## What each part does

| Part | File |
|---|---|
| The finished page, ready to serve | `page/site/index.html` |
| Page source, joined together by `make2.py` | `page/*.src.js`, `page/page0.html` |
| 3D body | `page/site/body/fig.js`, `body.bin`, `moves.bin` |
| Changing clothes | `page/site/body/dress.js`, `whole.js` |
| Two people together | `page/site/body/duet.js` |
| Jobs and how they are acted out | `page/site/act/work.js` |
| Object pictures | `page/site/act/p/`; made with `act/run.py`, cut out with `act/cut.py` |
| Outfit pictures | `page/site/body/b/`, listed in `body/set.js`; made with `page/figure/outfit.py` |
| House builder | `home/` |
| Android app | `android/`; the AI that lives on the phone: `android/src/com/face/toface/Local.java`, its engine: `android/engine.sh` |
| Brains, menu, play, things and web page mode | `play/` |
| Clothes off and on by hand | `page/site/body/dress.js` (`garment`), `whole.js` (`wardrobe`), cloth drawing in `fig.js` |
| Friends and rooms | `social/`, `server/` |

To look at the page: `cd page/site && python3 -m http.server`, then open the address it prints. Without a connection to an AI the character still moves and acts, but cannot hold a conversation.

## What you need that is not here

- **The signing key and its password.** Without them you can build the app, but not an update to the one already installed. The owner has to pass these on separately.
- **Android SDK, JDK, Python 3, Node 18+ and Playwright** (for the browser tests).
- An AI account of your own for conversation in the app, and a free Cloudflare account for friends and rooms.

## Loose ends

- What each version added is in `docs/NEW-*.md`. `docs/STATUS.md` was written around 2.1, so read the newer notes with it.
- The newest app has not been tried on a real phone. The on-phone AI ran on an Android emulator with a tiny stand-in model; Hermes 3 itself ran only on a computer.
- Cloth can poke through a little at the neck and armpits while it is moving. Hair near the neck can look jagged.
- The phone's AI cannot work out unusual items in 3D; that goes to an online AI, or to the built-in rules.
- After a change to the friends server (`server/`), its owner has to deploy it again.
- Some helper scripts (`page/body-tools/pick.py`, `mkset.py`, `prep.py`, `page/snap-tools/join3.py`, `home/mkhome.py`) contain folder paths from the machine they were written on. Change those before running them.
- Shared rooms still use older movements for two people.
- Hair on a turned head is a simple shape and may not match the photo. A tall and a short person bend a lot to reach each other.
- Not tried on real phones: Bluetooth call sound, two phones in one room, keeping YouTube Music in step.

## Design choices worth knowing

- Every person shown is invented and an adult. Characters are always clothed and private parts are not modelled.
- Snap reads the photo on the phone and picks a lookalike; it never animates the real face.
- Another person's character only joins in after its owner agrees.
- Accounts' secrets, private conversations and AI instructions never go to other people.
- Changes are acted out; nothing simply appears.

## Credits to keep

Body shapes: MakeHuman (CC0). Movement recordings: CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu, created with funding from NSF EIA-0196217.
