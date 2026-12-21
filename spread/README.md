# SPREAD: build for Daniel

An original 2.5D horror physics puzzle-platformer. A parasite hive spreads through faceless lab workers.
Plain HTML, CSS and JavaScript, drawn and voiced entirely in code. No libraries, no image or sound files, and no install.

## Play it
1. Unzip.
2. Open `dist/index.html` in a browser (Chrome or Edge is best).
3. Controls: an Xbox controller works over Bluetooth or USB; keyboard is arrows/WASD, Space jump, Shift sprint, X/E use, B/Q leave a host, R/J strike, V/Tab switch body, C dash, F use gear; controller RB strikes, LB dashes; on a phone use Settings > Controls > Touch.

Saves (checkpoints, Create settings, your creations) live in the browser on that device.
Sharing creations with everyone only works when the game runs as a Claude artifact. Opened as a local file, the game keeps them on the device.

## What's here
- `dist/`: the playable build. Read the scripts in load order: core, world, actors, game, items, props, exposure, creatures, gen, render, render2, main, editor.
- `NOTES.md`: everything that was built and changed, with test results per update.
- `tests/`: automated checks. They need Node 18+; the browser checks also need Playwright with Chromium.
  - `node tests/playthrough.cjs` runs the Story bot.
  - `node tests/fuzz.cjs` builds 60 random facilities.
  - `node tests/outbreak.cjs` runs the Outbreak bot.
  - `node tests/intro-random.cjs` plays the random opening on 60 runs and counts the ways in.
  - `node tests/controls-new.cjs`, `animals.cjs`, `zoom.cjs`, `padmap.cjs`, `plan.cjs`, `intro-reach.cjs`, `stragglers.cjs`, `squad.cjs`, `formation.cjs`, `rupture.cjs`, `fixes.cjs`, `jobsweep.cjs`, `monkey.cjs`, `audit.cjs`, `item-audit.cjs`, `newrooms.cjs`, `ladder.cjs`, `injury.cjs`, `forces.cjs`, `world2.cjs` and `shot-fly.cjs` cover the button names, host cycling, double-tap run, rat droppings, the cat and stamping, zoom control, learning a scrambled controller layout (as Edge on Xbox can report), pause-and-plan jobs (every kind of order), the Xbox key mapping, random button mashing, the full item/device audit, the security and containment rooms, ladders and the catwalk, injuries, soldiers and containment teams, notes, jars, vans and rare rooms, the fly and the bench climb.
  - `node tests/moves.cjs`, `creator.cjs`, `editor.cjs`, `shot-intro.cjs`, `shots-look.cjs` and `perf2.cjs` cover moves, Create, the editor, screenshots and render cost.
- `shots/`: current look (screenshot tests write here too), the Create screen, and Outbreak rooms.
- `earlier/0.0.2-animation-patch/`: the first movement and animation patch on your v0.0.2, with the unified patch, changed files, findings and handoff. The switch, grinder and new-game findings are logged separately in REVIEW-FINDINGS.md; the grinder behaviour still needs your design call.
- `earlier/0.0.3-side-build/`: the side build that followed.

## Modes
- **Story:** one handcrafted facility, from the petri dish to the city.
- **Outbreak:** a random facility every run. It mixes physics devices, enemies, experiments, mutations and gear with friendly fire.
- **Create:** difficulty presets and sliders, hive stats, movesets (air jumps, dash, glide, slam), mutations, look, hand-built stages, rule toggles. Creations can be saved and played by others.

## Known limits
- Not yet tested on real Xbox hardware or a real phone, only emulated.
- The Outbreak bot reaches LEVEL -2 on about half of random facilities. Its losses are mostly its own timing, not dead ends or crashes.
- Bloom and colour grading add render cost and switch off automatically on slow devices.

## Ground rules (from the original handoff)
All art and audio are original and generated in code. Limbo and Inside are tone references only.
No credentials, tokens or personal data are in this archive. Hosting config was left out.
Please review before merging. Nothing here has been made public.

## Giving this to ChatGPT
Upload the zip and ask it to read README.md and NOTES.md first. It can read and edit the code and run the Node tests in its code tool. It cannot play the game itself, so open `dist/index.html` yourself to try changes.
