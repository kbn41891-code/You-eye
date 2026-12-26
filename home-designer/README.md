# Home builder

A phone app for building a house from the ground up in 3D while it counts every material and its cost. Plain HTML and JavaScript, no build step: open `index.html`. three.js and the font load from a CDN.

## Two screens

- **Builder** (opens first): place foundations, basements, concrete walls, floor frames, beams, walls, openings, roofs, single boards and fittings. Pull the round handles to stretch them or type exact lengths. The Cost tab has the buy list, a cut list for the board lengths you choose, prices, labour, tax and spare.
- **Design** (button at the top): pick a style and room layout for a whole home, see it finished, and use the construction calculators.

**Ask** takes written instructions. Claude turns them into steps, and the app plays them one at a time with the reason for each and the button to press to do it yourself. Any piece can be moved or stretched between steps, and the remaining steps adapt. Five built-in lessons (12 × 24 house, shed, small house, basement, in-ground house) work without Claude.

**Sheds** (the tab that opens first) places a finished shed, studio, garage or cabin as one piece, or rebuilds one from a photo with Claude's help. A building can be dragged, stretched, turned, recoloured and copied to any side with the green + buttons, rotated a quarter turn alone or as a joined house, set to a common size, or copied into a row, L, T, U or square with doorways already open. Buildings snap together, and one button opens a doorway through both walls. Tapping a building selects all of it; tapping again selects one part.

## Files

| File | What it does |
|---|---|
| `lumber.js` | Pieces, the boards inside each piece, board cutting, prices, checks for unsupported pieces |
| `rooms.js` | Rooms, clear space around fixtures, automatic layout, moving shared walls |
| `blocks.js` | Whole buildings: ready-made list, placing, copying, turning, joining |
| `builder.js` | Builder screen: 3D view, touch, editing, lessons, the Claude helper |
| `plan.js` | Styles, room layout, input cleaning, plain-word reader |
| `world.js` | Materials, textures and the finished home in three.js |
| `estimate.js` | Whole-home quantities, prices, timeline, calculators |
| `app.js` | Design screen |

Tests: `node lumber.test.cjs`, `node rooms.test.cjs`, `node blocks.test.cjs` and `node test.cjs`.

## Limits

Prices are round US planning figures, not quotes. The app counts boards; it does not check strength or building code. Joists, beams, headers and foundations need span tables or an engineer. Joined buildings need flashing between roofs and one foundation that carries them all. Basement walls and earth-covered roofs need an engineer. Room layouts follow common clearances, not your local code. Floor frames do not yet leave a hole for stairs.

Claude, account storage and file saving need the claude.ai artifact runtime. Elsewhere, builds are kept in the browser and Ask offers only the lessons.
