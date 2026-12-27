# Home builder

A phone app for building a house from the ground up in 3D while it counts every material and its cost. Plain HTML and JavaScript, no build step: open `index.html`. three.js and the font load from a CDN.

## Two screens

- **Builder** (opens first): place foundations, basements, concrete walls, floor frames, beams, walls, openings, roofs, single boards and fittings. Pull the round handles to stretch them or type exact lengths. The Cost tab has the buy list, a cut list for the board lengths you choose, prices, labour, tax and spare.
- **Design** (button at the top): pick a style and room layout for a whole home, see it finished, and use the construction calculators.

**Ask** takes written instructions. Claude turns them into steps, and the app plays them one at a time with the reason for each and the button to press to do it yourself. Any piece can be moved or stretched between steps, and the remaining steps adapt. Five built-in lessons (12 × 24 house, shed, small house, basement, in-ground house) work without Claude.

**Walls** lifts the roof off and looks down into the building being worked on, with the studs showing. Drag from any stud to pull out a wall: 2×4 studs every 16 inches, snapping square, straight, to 45° and onto other walls. Other angles go in steps of 5°.

**TV mounts:** a TV can stand on the floor, bolt flat to a wall, tilt, ride a swing arm or hang from the ceiling. It slides along the wall and skips doors and windows, and the mount follows it. The mount is its own item with a price, and can be swapped for a real one from a store.

**Full screen** (the corners button) drops the tabs and tools to one slim bar. Pull the bar up or tap it to get them back. Pulling down on the tabs does the same.

**Controller:** only the A button picks up or moves things. The right stick only turns or slides the view, and anything the Xbox browser sends by itself for a stick is ignored.

**Picking things inside:** with the roof off, a tap picks the item, wall or room under your finger, and an item can be dragged straight away. The building itself only moves from the Sheds tab.

**Frame**, tapped a second time, makes the walls see-through. Taps, drags and zooming go past them to whatever is behind, even with the roof on. Tap it again, tap Covered, or open the Walls tab to bring them back.

**Roof off** hides the roof on any tab so walls and items inside are easy to reach. The Walls tab turns it on, the Roof tab turns it off, and nothing is deleted.

**Rotate** and **Delete** show on the picture for whatever is selected. Rotate turns pieces, fixtures and whole buildings 45° a tap. In a room it turns the fixtures, a window goes on its side, and a door swaps its hinges. A tilted building is straightened while it is changed and then set back, so resizing, rooms and joining work at any angle.

**Skylights** go in gable, hip and shed roofs. Rafters in the way are cut and carried by doubled headers and an extra rafter on each side. Trusses are never cut: skylights are kept narrow enough to fit between them.

**Highlight** marks pieces, doors, windows, rooms or whole buildings by tapping or circling them, then takes an instruction about them. Claude gets the marked pieces and a picture of the view, and its changes are made at once as one undo step.

**Sheds** (the tab that opens first) places a finished shed, studio, garage or cabin as one piece, or rebuilds one from a photo with Claude's help. A building can be dragged, stretched, turned, recoloured and copied to any side with the green + buttons, rotated a quarter turn alone or as a joined house, set to a common size, or copied into a row, L, T, U or square with doorways already open. Buildings snap together, and one button opens a doorway through both walls. Tapping a building selects all of it; tapping again selects one part.

**Shopping** (tap any fitting or buy list item): opens the store's site in a new tab, reads a screenshot of the product with Claude, and uses its price, size and color. Prices carry the store, link and date. Stores cannot be read automatically from the page. **For a client** (Cost tab) adds labor lines and a contractor fee and saves a stand-alone estimate file with a 3D picture.

**Save**, next to the build's name, names the build or saves it as a separate copy. Everything also keeps saving by itself.

On Medium and High, the picture sharpens while nothing moves: the view is drawn 32 or 72 times with the sun and sky light moved a little each time, and averaged (`light.js`). It stops on a device that is too slow for it.

**Settings** (top left of the 3D picture, or Menu on a controller) has the tutorial, 3D quality, which way the right stick turns, the narrator, and messages between phone and Xbox. The version number is at the bottom.

**Phone to Xbox:** text or a link sent from Settings on the phone pops up on the other screens signed in to the same account, and can be looked up, given to Claude, or put in the box being typed in. The last 12 are kept in the account (`notes` document).

**Tutorial:** 16 sections with a recorded voice, about 11 minutes in all. It works the real app on a practice lot, with nothing saved and nothing looked up, and puts the person's own build back afterwards.

**Look first, dig later:** picking an item only finds the exact one (up to three different searches, then it asks for the store link or a picture) and draws it. Tapping Take it apart starts the deep work: one search for manuals, exploded diagrams and schematics, one for teardowns, repair guides and videos, and then every section and part, with how each goes on, comes off and is fixed.

**A picture is the item:** when the person gives a picture (a screenshot or a photo), it is kept with the item and the item is drawn from it. Nothing has to be found on the web first. If no page names the item, Take it apart works from the pictures and lists only what they show. With no page and no picture, it is drawn from its own name and size, and marked as that. Claude cannot open store links from inside the app, only search, so a link gives the words in it.

**Exact items only:** before anything is drawn or broken down, Claude has to show a real page that names the exact brand and model. `exact.js` checks that. If it does not match, the lookup stops, says why, and offers other names to pick from. A part with no source is left out. A section nothing is published for is named, not guessed. A section with no published order says so. Lookups saved by older versions that were not about the exact item are no longer shown.

**Narrator:** reads out what the app tells you: search results, what is being looked up, how an item works, any part you tap, each step, lessons, and Claude's replies. Settings can cut it back to steps only, or mute it. There are three voices: Claude's (`tts`), a natural one that runs on the device (`voice/talk`, about 80 MB, fetched once and kept), and the device's own. A voice that does not start is swapped for the next.

## Take apart

The Take apart button spreads the selected part, building or appliance. Zooming in spreads it further. Tap a part for its name and part number. Switching the button off puts it back in assembly order, one step at a time. "Take apart anything" (Parts tab) has Claude search the web for the parts list of any model and lay the parts out from it. Picking a product only looks up and draws how it looks from the outside, using the store photo. Its parts are looked up the first time Take apart is tapped on it. Any part of an item can be looked up and taken apart further.

## Android test app
`android/` wraps the same files as a phone app that works with no signal. It opens a store inside the app, and **Use this one** reads the product on screen (`grab.js`) and hands it to the builder. Store pages can never call the app. `ANDROID_HOME=... android/build.sh <folder outside the project>` makes `HomeBuilderTest.apk`. `android/test-signing.jks` is a throwaway key for test installs only (password `testing`). It is kept so a new test version installs over the old one without losing builds. A store release needs its own private key and app name.
Tests: `node android/grab.test.cjs`. The features that ask Claude are left out of this app.

## Files

| File | What it does |
|---|---|
| `yard.js` | Porches, decks, patios, pools, fences, retaining walls, plants and outdoor furniture: their boards, drawings, prices and building order |
| `tv.js` | TV and controller: game pad control with its own pointer and keyboard, big letters, one screen following another through the account, and the phone's cast menu in the Android app |
| `narrate.js` | Reads what the app says out loud, with the voice settings |
| `meter.js` | The Claude use ring. Claude gives apps no real number, so it starts from what the person matches it to and climbs with each answer |
| `help.js` | Settings, phone to Xbox messages, the right stick card |
| `tourtext.js`, `tour.js` | The tutorial: its words and actions, and the player |
| `voice/` | The tutorial's recorded lines and how to make them again |
| `lumber.js` | Pieces, the boards inside each piece, board cutting, prices, checks for unsupported pieces |
| `openings.js` | Kinds of windows, doors, garage doors and skylights: how each looks, common sizes, planning prices, header table, safety glass and escape checks |
| `rooms.js` | Rooms, clear space around fixtures, automatic layout, moving shared walls, turning walls, slanted walls that cut a corner off |
| `blocks.js` | Whole buildings: ready-made list, placing, copying, turning, joining |
| `shop.js` | Store links, checking what was read from a screenshot, the client estimate |
| `explode.js` | Take apart: the house's own parts, and any product. Nothing about products is stored in the app: Claude looks up the plan of one, then every part of each section, and the result is kept with the build that uses it. `explode.test.cjs` checks looked-up answers |
| `exact.js` | The exact-item rule: a lookup must prove its sources name the brand and model that was asked for, or it stops |
| `crew.js` | The finders and the checker, what the checker is asked, and putting its corrections in |
| `things.js` | Furniture, appliances and fixtures, drawn with soft and curved shapes |
| `light.js` | Sky, lawn, daylight, and the picture that sharpens itself while nothing moves |
| `builder.js` | Builder screen: 3D view, touch, editing, lessons, the Claude helper |
| `plan.js` | Styles, room layout, input cleaning, plain-word reader |
| `detail.js` | Surfaces, rounded edges, nails, hinges, laps and lettering, and how fine to draw from how far away |
| `world.js` | Materials, textures and the finished home in three.js |
| `estimate.js` | Whole-home quantities, prices, timeline, calculators |
| `app.js` | Design screen |

Tests: `node lumber.test.cjs`, `node openings.test.cjs`, `node skylight.test.cjs`, `node tilt.test.cjs`, `node rooms.test.cjs`, `node nestle.test.cjs`, `node corners.test.cjs`, `node blocks.test.cjs`, `node shop.test.cjs`, `node yard.test.cjs`, `node tv.test.cjs`, `node explode.test.cjs`, `node crew.test.cjs`, `node names.test.cjs`, `node voice.test.cjs` and `node test.cjs`.

## Limits

Prices are round US planning figures, not quotes. The app counts boards; it does not check strength or building code. Joists, beams and foundations need span tables or an engineer. Headers over windows and doors in stud walls are picked from the 2018 IRC tables (R602.7) for common No. 2 lumber, by width, roof, floors above and snow; that is a starting point for the building department to check, and openings past the tables need an engineered beam. Joined buildings need flashing between roofs and one foundation that carries them all. Basement walls and earth-covered roofs need an engineer. Room layouts follow common clearances, not your local code. Floor frames do not yet leave a hole for stairs.

Claude, account storage and file saving need the claude.ai artifact runtime. Elsewhere, builds are kept in the browser and Ask offers only the lessons.
- Looked-up items use simple shapes placed by Claude from the published parts list and what is known about the item. They are not the maker's CAD. Each part says whether it was on a published list.
- The lookup needs Claude, so it does not work in the offline Android test app. There, take apart covers the house, plus any item already looked up in the Claude version and copied over with its build.
- One item is looked up at a time, by three finders that each take a section and one checker (`crew.js`). The checker compares each finished section with the sources and sends back what does not match, once; only the wrong parts are done again. A gun has two halves, so two finders. Claude runs only a few questions at once for one person and the rest wait their turn; if it is busy the crew gets smaller by itself.
- Research from another helper, such as Manus, can be pasted in under Take apart anything. The page cannot call Manus itself. The research is treated as data and checked against sources. A section takes 1 to 3 minutes. Each is saved as it arrives, and an unfinished item can be finished later.
- Guns can be picked from any maker, or typed in. Claude looks up the price, size, outside look and the pieces an owner takes off to clean it. When Take apart is tapped it finds the replacement parts inside from the maker's parts list: trigger, springs, pins, extractor and so on. Standard parts only, with no machining sizes and nothing that changes how a gun fires.
- Accessories and upgrades are found for the exact gun, priced, and drawn on it. Swapped pieces come off and finishes change the color.
- Anything can be added by name (Find any item, by name or link, whichever store has it) and is drawn from what Claude finds, then checked by Claude against a picture of its own drawing and any pictures the person adds. Its breakdown waits for Take apart, and any part or accessory can be opened again to see what is inside it.
- What was picked last is looked up first. Only the build on screen looks things up. A drawing cut off when the app closed goes on by itself behind anything new. A parts lookup goes on when Take apart is tapped again.
- Nothing half done is shown. An empty frame stands where the item will go until Claude has checked its own drawing (up to three times). Take apart opens when every part is in and Claude has checked where each one goes and the order.
- The Yard tab adds porches, patios, pools and landscaping. Pool walls, retaining walls over 4 feet and high decks need an engineer or a permit. Yard items found online go through the same lookup as anything else.
- A web page cannot start screen mirroring, so only the Android app has a button for it. On an Xbox, open the page in Edge. Edge can move its own pointer with the stick: the page notices and leaves that part to it.
- The narrator has not been tried on a real phone or Xbox. The built-in voice made a sentence in under half its own length on the test computer; a slow phone drops to fewer passes by itself.
- The same build open on two screens stays in step through the account. The newest change wins.
- Zoom goes down to about 2 inches from an item, and moves toward the fingers.
- Every lookup has a second pass that adds small things to each piece and part: buttons, screws, vents, seams, names. It takes longer and uses more Claude usage. Items looked up before version 0.19 have an Add finer detail button.
- Detail is Low, Medium or High (in Settings). Medium is the start on an Xbox and weaker devices, High elsewhere. If it runs slowly and nobody has chosen, it goes down one by itself.
- On a controller the right stick only turns the view, the triggers only zoom, and spreading parts is on the D-pad. Scrolls, arrow keys and fingers the browser makes up from a stick are ignored.
- `names.test.cjs` checks that no two page scripts define the same name.
- Real pictures of an item, gathered from its own pages (`finder/`), are kept in the person's private data under `lists/finds`. An item with pictures waiting shows Draw it from its real pictures. All of them go to Claude, the first ones whole and the rest on sheets.
- More pictures never start a drawing over. They are compared with it piece by piece, and what is missing is added. It is only started again when it turns out to be of the wrong thing.
- Simple shapes (`STANDINS`) are free stand-ins for laying out a room. They never call Claude.
- An item that is let go of somewhere it cannot work goes to the closest spot that does (`nestle` in `rooms.js`): clear of walls, doorways and other things, on the same side of the wall, with room to use it. It is turned round only when that is what makes it work close by. Zoomed right in, small gaps to a wall are left alone.
