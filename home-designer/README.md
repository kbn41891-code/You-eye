# Home designer

A phone-first 3D home designer and construction calculator. Plain HTML and JavaScript, no build step: open `index.html`.

| File | What it does |
|---|---|
| `plan.js` | Styles, room layout, walls, doors, windows, furniture placement, input cleaning, plain-word reader |
| `world.js` | Builds the three.js scene from a design |
| `estimate.js` | Quantities, prices, timeline, feet-and-inches arithmetic, jobsite calculators |
| `app.js` | Screens, undo, saving, plan editor, camera and walking, the Claude helper |
| `test.cjs` | `node test.cjs` checks layouts, roof cover, room access, quantities and calculators |

Published as a claude.ai artifact it can use Claude to design from words or a photo and save homes to the person's account.
Opened on its own it saves in the browser and matches a fixed set of words instead.

Prices are round US planning figures, not quotes. Structural sizes are not calculated.
