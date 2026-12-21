# SPREAD rebuild (Claude, 2026-12-20)
A from-scratch rebuild of the browser prototype, built from DESIGN.md rather than patched onto 0.0.2. Private test page only. Daniel decides what, if anything, merges into master.

## What is in it
- One seamless facility, 8 connected areas: lab opening (petri dish, contact), corridor, grinder hall, switch room, flooded reservoir, incinerator, containment, exterior with the city reveal and ending.
- Hive: shared movement, cohesion (the hive regroups while walking), B leaves a host behind or takes it back, connection range grows with population, stragglers disconnect and die.
- Infection by contact (X) and by particles: feeding a host to the grinder sprays red matter over a glass partition onto workers behind it.
- Puzzles: release partition from the far side, held pressure plate that keeps a shutter open (it crushes on the way down), a drain valve that needs a host left at the wheel, timed fire vents, armoured guards who shove (3 shoves kill) and retreat when outnumbered, elevator workers released by the alarm, a heavy shutter that needs 3+ hosts to lift.
- Deaths with no health bars: physics ragdolls for every death. Disconnection (tremble, hands to head, knees buckle), drowning (worms emerge from 1/3 of the time limit, collapse at the limit), fire (flailing, charred body, smoke), grinder (lifted in, burst), crushing, guard critical hits, falls. Limping after a second shove or a hard landing.
- NPCs: work routines (typing, mopping, clipboards), suspicion from sprinting, crowds or witnessing an infection, then alert, flee and cower. A closed barrier blocks sight.
- Checkpoints at each milestone (saved on the device); fade and restore when no host remains. New Game no longer erases the save until a new checkpoint is reached.
- Visuals: parallax layers, light map (multiply), volumetric beams, fog, wet-floor reflections, faceless outlined characters with varied height, build, hair, glasses, uniforms; dripping SPREAD title. All drawn in code, no image assets.
- Audio: all synthesised. Ventilation and hum, grinder, water, fire, rain, alarm, heartbeat when one host remains, footsteps per host, muffled underwater.
- Controls: Xbox controller (Gamepad API), phone touch mode (Settings > Controls), keyboard. Adaptive resolution if frames run slow.

## Tests
- tests/playthrough.cjs: a bot plays the whole game with the real rules, from contact to ending. Passes on seeds 1-8.
- Browser checks (headless Chromium): no page errors; simulated Xbox controller drives menus, contact, movement, pause; phone mode shows touch controls on an emulated Pixel 7.
- Not tested on real Xbox hardware or a real phone.

## Outbreak update
- Engine is now data-driven (world.js level format). Story is buildStory(); Outbreak is buildOutbreak(seed) in gen.js.
- New devices: fans, magnets + magnet doors, breakable tanks (gas, slime, acid, bounce gel, gravity serum, specimen), conveyors, presses, steps, launch pads, weigh gates, decon sprayers, searchlight drones.
- 22 experiments (2-3 per run), 4 mutations (Y), 5 gear pickups (Y) with friendly fire. End report lists death causes and the seed.
- Tests: tests/playthrough.cjs (Story, passes seeds 1-8), tests/fuzz.cjs (60 facilities, no errors), tests/outbreak.cjs (bot clears 34/40 seeds), tests/shots-outbreak.cjs.

## Longer levels, controls, Create
- Outbreak rooms are now 2–3 puzzles each (5–7 rooms), so runs are about twice as long (13.7k–22.3k units vs 8–11k).
- Four combined puzzles: high switch (launch pad up to a switch on a ledge), sleeping guards (break a sedative tank over guards who won't move), two-key lock (both switches held), acid spill (catwalks with gaps).
- B (hold) now lets a host go only if the hive is standing closer to it than to a free switch, so two-switch rooms work.
- Controls: grip 15 (was 5.5–8.5), jump buffer 0.13 s, coyote time 0.1 s, short hop when jump is tapped, jump ripple cut to 12 ms per host.
- Create screen (was Editor), tabs: Difficulty (Gentle/Normal/Hard/Brutal presets + toughness, breath, staff, machine speed, extra guards, extra starting hosts, no-checkpoint mode), Hive stats, Moves (air jumps, dash, glide, ground slam, short hop), Mutations (pick one, recovery time, gear), Look (parasite colour, how much it shows, pallor, patient zero), Stage (seed, room counts, hand-built room order, forced experiments), Rules, Creations, Share.
- Creations: `creations/{userId}` holds a person's list (max 12); everyone can read; only that person writes their own; owner/editors can tidy. Rules declared on the artifact.
- Tests: tests/creator.cjs (fake db), tests/moves.cjs (moveset numbers), tests/shots-look.cjs, tests/shots-stations.cjs; editor.cjs updated for tabs.

## Polish: scale, characters, highlights, grade
- Human scale: 51 units = 1 m, a person is ~1.8 m. Benches ~0.92 m (hip height), monitors, glassware, hoods, lockers, doors (2.2 m, EXIT sign), stairs, buttons, valves, elevator, scale dial all resized.
- Characters redrawn: tapered outlined limbs, shaded torso, coat flaps with speed, shoes with foot pitch, hands, smaller natural head. Animation: heel-to-toe foot roll, idle weight shift, head stabilisation, elbow lag.
- Highlighting (game.js focusStep, render.js drawFocus): everything usable within reach gets faint corner brackets; the nearest gets pulsing brackets, a glow and a button badge (blue X use, red B grab) plus a hint. Pickups glint from afar, glow with name and a swap note up close; picking up is always optional (X).
- Post: bloom on lamps/screens/tanks (1/8 res, off when adaptive quality drops), soft-light colour grade, lifted blacks, subtle handheld camera drift.
- Tests after polish: Story playthrough passes; fuzz 60 seeds 0 errors; outbreak bot 25/30; creator, editor, moves pass. tests/perf2.cjs: render ~74 ms/frame vs ~57 without post in software-only headless Chromium (no GPU) — check frame rate on real hardware.

## Xbox controller fix
- Reported: on Xbox the controller moved a mouse cursor, and the character sat shaking in place.
- The page now always asks the Xbox browser for game-controller input (`navigator.gamepadInputEmulation = 'gamepad'`, set first thing in core.js) and hides the cursor while playing.
- Controller choice: prefers a standard-layout pad, follows the one whose buttons were last pressed, and ignores extra non-standard entries.
- Stick rest calibration: an axis that is already off-centre when first read, and hasn't moved since, is treated as its resting value. An offset stick or trigger axis can no longer push the hive into a wall (the shaking). The rest value resets to 0 once the stick passes through the centre.
- Settings shows how many controllers were found and flags a non-standard layout.
- tests/xbox-pad.cjs: offset axis, two pads, normal — idle stays put and the stick moves the host. Not yet confirmed on a real Xbox.

## Xbox browser mode: the cursor is the parasite's will
- Testing on the Xbox found the cause. Edge's default mode keeps the controller for itself:
  - the left stick moves a cursor, and A clicks;
  - B arrives as Escape (it was pausing the game);
  - the D-pad arrives as arrow keys, which is why only the D-pad moved the hive;
  - X never reached the game, which is why contact failed.
- New input layer (core.js): every source becomes a named token. Controller buttons get the same names whether they come from the Gamepad API or from the browser's converted keys (key codes 195–218 and `GamepadA`-style key names). Actions are lists of tokens.
- Xbox defaults:
  - Escape (B) means "leave or take back a host" instead of pause; Menu and View pause.
  - The browser's back (B) is caught and counts as B, so it never leaves the game.
- Cursor as the parasite's will (a playtester's idea), on automatically on Xbox (Settings: "Steer with cursor"):
  - the hive walks toward the cursor;
  - at the dish, the parasite leans toward it, and any click (or A) makes contact;
  - click a host to make it the one the camera and steering follow, or click it again to follow the whole hive;
  - click the highlighted object to use it;
  - click a worker further away to head for them;
  - click anywhere else to jump;
  - from the pause (Start) menu, point at a host and click to choose it. A ring marks the chosen host, and pause is now see-through on the right.
- Contact now accepts A as well as X.
- Settings > Controller setup:
  - a live readout of what each button actually sends, and whether the controller reaches the game directly or through the browser;
  - each action can be reassigned by choosing it and pressing a button; a button taken from another action is removed there;
  - a reset option.
- Tests: tests/xbox-browser.cjs simulates the Xbox browser (no Gamepad API, Xbox key codes, an Xbox user agent, a mouse cursor). Everything passes: start, contact, D-pad, cursor steering both ways, stopping on the hive, click-jump, B not pausing, Menu pausing, choosing a host in pause, the setup screen, rebinding X → RB, and B backing out. All earlier tests still pass. Still needs confirming on the real console.

## Round: exposure, security, creatures, endless descent (ideas from a playtester)
Infection needs an opening. Touching a healthy, alert worker does nothing ("Not exposed yet"). A person is open when they are:
- wounded (a cut from glass, a fall, a bite, a blast, a hard landing);
- knocked out, stunned or blinded;
- busy with their back turned (bent over a bench, typing);
- eating or drinking something tainted.

**The start (reworked: nothing is laid out for you)**
- The parasite starts in the petri dish with nothing beside it. What happens in the lab is different every run: a few events at random times, often far apart, sometimes nothing at all.
- Lucky breaks near the dish: a mug or tea set down, half a sandwich, a fly that lands and wanders, the rat cage parked beside the dish, a scalpel, a tray of slides, a full flask at the edge.
- Things elsewhere in the lab: a drink or snack put down on the far bench, someone cuts a hand, someone takes a shock off an instrument and goes down, a spill on the floor, the researcher at the dish is called away by a phone, or an experiment goes wrong and the fume hood gasses the whole room (everyone is out cold for a while).
- The parasite cannot hurt anyone. It hides, waits, rides a fly, slips into a rat, and sets things going:
  - scalpel: turn the blade up; later the researcher may cut a finger on it, or may notice and put it away;
  - slides: push them off; someone has to kneel and sweep up the glass (bent over, back to the room) and may cut a hand;
  - flask: tip it; the floor is slick and someone may slip and crack their head;
  - food or drink: hide in it and wait for someone to get hungry.
- It can leave the dish: off the bench edge to the floor, across the lab, up a bench leg (slow). It is slow, about 25 units a second. Anyone who sees it move puts it back in the dish; the third time they crush it. On the floor only someone close and facing it will notice. Lying still is safe, even during a glance.
- A way in needs an opening: a cut, out cold, dazed, or someone bent over their work with their back to it (up the trouser leg). The one watching the dish keeps checking it, so never counts as absorbed.
- Text says only what happened ("A mug goes down on the bench."). It no longer tells you what to do. Hovering people and food from the dish shows only names.
- Create > Difficulty > "Infect anyone by touch" still restores instant contact.

**Food and sabotage**
- 14 food and drink devices. Taint one unseen and whoever has it gets sick, then turns.
- Workers get hungry and go to the break room.
- A lunch trolley carries food through a scanner checkpoint, so tainted food gets past it.

**The dead**
- Staff bodies can be reanimated as hosts. Accidents count: slips on spills, glass underfoot, falls.

**Security**
- Walk-through scanner arches flag infected hosts walking in. A wet arch shorts out.
- Ceiling area scanners pulse every few seconds and flag any infected host in range. Smoke, foam, cold gas, chill, water over the head or a small animal body hides you.
- Guards on patrol carry handheld scanners.
- Card readers have red, blue or amber clearance. Infect someone who has it, or find their dropped badge or a keycard.
- Staff with clearance are warier.

**Creatures**
- What a host can do depends on its body. Animals cannot pick up or use gear or weapons.
- A rat's strike gnaws wiring (three bites): lights and scanners die, a fuse box shorts the room dark, a card reader's latch fails open, a chewed live cable in water electrifies it.
- Rats fit through duct grilles, so they can reach a button on the far side of a sealed door. Their bite is a wound.
- Birds fly: jump flaps, hold jump to glide. A bird can poop into an eye (infects) or into food (taints). Fly one into a duct fan and it sprays blood over the room.
- Leaving a host for an animal leaves the old body behind.
- Staff ignore animals, and scanners don't flag them.

**Combat**
- New Strike button: RB, R or J, or touch S. Strikes stun, knock people out and cause wounds.
- Weapons, throwables and consumables give elemental effects: shock scrambles control, plus fire, ice, gas and blinding. Armour gives extra hits instead of a health bar.
- Catalogue: about 188 things to use (90 items, 20 pushable props, 54 devices).

**Endless Outbreak**
- The facility keeps building ahead, layer after layer (LEVEL -1, -2 …), each harder: more wary staff, scanners and guards.
- A stairwell seals behind the hive. Hosts left pinned on a switch or shut behind a door are lost when it seals.
- The way out is at the bottom, somewhere between LEVEL -7 and -11, and each layer gets harder on the way down. It is meant to be rare, but it is not tuned to an exact 1 in 100. Your best depth is saved.
- Checkpoints are off by default (each run starts again from the parasite, on a new random facility). Turn them on with the No checkpoints toggle in Create > Difficulty, or pick Gentle.

**Side rooms**
- Doors along the corridor lead to side rooms: store, canteen, medbay, armory, vivarium, chem store, server room, office.
- A window shows silhouettes of who is inside.

**Physics props**
- Crates, sandbags, barrels, carts, ice and balls. Push them onto plates and scales, stack them to climb, hoist them onto a deck, jam a press with a steel crate.
- Lean on a stack that won't budge and the top comes down. A host can scramble over a low prop.

**Puzzle fairness fixes in this round**
- One button press does the nearest thing. The on-screen prompt and the press now always agree: no more using a reader by the door when the rat is at the button.
- Scale gates count only what will stay on them (pinned hosts and props), so B pins another host instead of releasing one.
- High switches can only be held by a body that is up there (the bird on the deck), not by a host underneath.
- The bird loft is a deck on legs: the hive walks under it while the bird holds the switch.
- Glass partitions crack under strikes and finally give. It's loud and leaves shards, but a lone host is never stuck behind one.
- Searchlight rooms have a fuse box at the door. Cutting it kills the drones, and the gate fails open. Smoke or gas also hides you from the light.
- The two-key room always has a crate heavy enough to stand in for a host.
- Animals slip between the hive's legs instead of being shoved back from a door.
- Climbing over a crate works even on a moving belt.

**Tests (all headless, in tests/)**
- Story playthrough, smoke test of every new thing, gen-new (60 facilities fully grown, 0 errors), fuzz (0 errors), moves, creator, editor, and Xbox pad, menu, browser and cursor: all pass.
- tests/intro-random.cjs: a simple player tries the opening on 60 random runs. 48 got in, 12 were caught and crushed. They got in 12 different ways (mug, tea, sandwich, scalpel trap, slides, flask, fly, rat, a cut, out cold after the gas, a worker's back). Average time in: about 20 seconds of game time when it worked.
- tests/intro-ways.cjs (browser, real key presses): mug, sandwich and slides get in; the scalpel trap is a gamble and the run it was given failed; being caught three times kills.
- Outbreak bot (tests/outbreak.cjs): reached LEVEL -2 on 8 to 11 of 20 random facilities across runs. The rest are mostly the bot's timing (grinder, scales, two keys), not dead ends. One real crash it found (leaning on a prop that had just broken) is fixed.
- Xbox browser tests turn on "Infect anyone by touch", since the start now needs an opening.
- Not tested on a real Xbox or phone.

## Fixes from playtest: controls, jerky staff, the fly, warping
**The fly**
- You can actually fly it now. The stick moves it up, down, left and right. In Xbox cursor mode it flies toward where you point.
- No more coin-flip death on A. You can only go in through an ear, from behind or the side. In front of a face, the prompt says "They would see it. Go round behind."
- Hover in front of someone's face and they see it, raise a hand (with a warning) and swat. You can still dodge. A swat that connects is 50/50: dead, or knocked away still clinging.
- B lets go. You drop with real gravity onto the bench or the floor below. The press that grabs the fly no longer also uses it.

**No more warping**
- Climbing: the worm crawls to an actual bench leg and goes up it, turned upright. It no longer rises through the air mid-bench.
- Dropping or crawling off an edge is a real fall with a small bounce, not a teleport.
- Getting caught: it is picked up and carried back to the dish in an arc. Before, it jumped there instantly.
- Intro camera: one smooth blend between watching the dish and following the worm. Climbing or dropping no longer jolts the view or zoom.

**Controls**
- The worm only moves on your input. It no longer crawls toward whatever the cursor happens to be over. Click a spot (floor or bench) to crawl there; click on the worm, or on what it is next to, to act.
- Stick dead zones on climb and drop, so a diagonal push no longer climbs or drops by accident.
- Pushing the stick up no longer secretly counts as "infect". It used to, so a small nudge infected people while the prompt said X. Up on the keyboard (W / arrow) still uses things.
- Prompts show the right button for your device: X / A / RB / B on a controller; E / Space / R / Q on a keyboard.
- Cycle hosts: right stick click goes to the next host on the right, left stick click to the next on the left (V / Z on a keyboard). Both are rebindable.
- Running: a full stick tilt no longer always runs. Double-tap a direction and keep holding it to run, or hold RT / Shift.

**Staff**
- Scientists turn around smoothly (about half a second) instead of flipping instantly. They glance over their shoulder less often (every 7–15 s).

**The rat**
- Infecting a rat, or a rat biting someone, no longer sprays a fountain of blood. A bite is a small nip at the ankle.
- RB with a rat bites an ankle open, then X goes in through the wound. With nobody to bite, RB leaves droppings in food under its nose, and whoever eats it is taken next.

**New tests**
- tests/controls-new.cjs: rat droppings, no blood on a rat infection, cycling both ways, double-tap run, button names.
- tests/shot-fly.cjs (browser): steers the fly behind an ear and gets in; samples a climb, which goes up the leg smoothly.

**Being an animal is not a free pass** (playtest: an infected rat walked halfway through a level)
- Scanners still read only people. An animal carrying the parasite isn't detected as infected. It's in danger for being an animal.
- People stamp on a rat or a grounded bird running loose near their feet. They notice it, lift a foot and chase it for a few seconds. A stamp misses about half the time, and the rat is faster if it runs. A swat knocks a bird out of the air if it flies in someone's face. None of this raises the infection alarm.
- **Lab cat**: it stalks, sprints and pounces on rats and birds, the hive's own included ("The cat has seen you."). A walking rat gets caught; a running rat (double-tap) usually gets away. Cats can't fit through duct grilles, so a duct is an escape. Cats sit in vivariums, some bird lofts, and past the grille in some duct labs, so the rat route isn't free. You can also take the cat as a host: it's fast, jumps high and nobody stamps on it.
- Handheld scanners now appear from the first floor: about a quarter of staff carry one, more deeper down. Before, there were none until floor 2.
- Test: tests/animals.cjs. The cat catches a still rat 4/5. A running rat escapes 4/5. A worker stamps at a rat 5/5 with no alarm. A bird in a face gets swatted. Scanner alarms on a rat: 0/5.

**Controller layout (Xbox first)**
- The pause screen (Menu) shows the full controller layout, built from the live button bindings, so it always matches what the buttons really do.
- Layout:
  - Left stick / D-pad: move. Up climbs, down drops.
  - A: jump.
  - X: infect / use. Every "do it" prompt, the dish included, names X.
  - B: leave a host / take it back.
  - Y: gear.
  - RB: strike.
  - LB: dash.
  - RT: run.
  - LS / RS click: previous / next host.
  - Menu: pause.
- Xbox browser cursor mode is the same, except the stick points a marker and A acts on what it's on.
- Outbreak bot after this round: 6 of 20 reached level -2 (noisy: 4–11 across runs). New failures are "no rat" or "no bird" (the cat or a stamp got the animal the bot needed) and rooms after an early alarm. The game is harder for animals now, as intended.

**Zoom decides who you control** (playtester's idea)
- Right stick up/down (or LT, which cycles; + / − on a keyboard) has three zoom levels: whole hive, in, close.
- Zoomed in, only the hosts on screen take orders. The ones the zoom cuts off wait where they are and don't lose the signal. Zoom back out and the whole hive moves again. Use it to split the party: leave a few at a door, take the rest elsewhere.
- Closer zoom keeps the feet in frame.
- tests/zoom.cjs (browser): 6 hosts. Zoomed in, 4 are on screen and in control. Those 4 walk right while the 2 cut off stay at 300 and 390. Zoom out: all 6 again, none lost.

## Controller fix: Button check, and prompts that never lie
Playtest: "leave a host on the switch" showed B, and no button did it.
- **Why:** the prompt was shown when B could not work. B refuses to leave your last host behind, and a high switch can only be held by something up there. The prompt didn't check either, so you pressed B and nothing happened.
- **Now:** a prompt only shows a button when that button will really do it. Otherwise it says what is missing, with no button badge, for example "Needs a weight left on it: push a crate on, or bring a second host to leave here" or "Too high. Something has to get up there and stay". Valves and weigh gates work the same way.
- **Button check** (new; runs by itself the first time a controller is used, or Settings > Button check). It asks for A, B, X, Y, RB, LB, RT, LT, left stick in, right stick in and Menu, one at a time. It records whatever Edge actually sends for each: a real gamepad button, a key, a click for A, or "back" for B. Those become the game's buttons. If Edge never sends a button, the step skips after 9 s and keeps the default.
- If Edge passes the controller straight to the game (Gamepad API working), the game leaves cursor mode by itself, since there is no cursor then.
- tests/padcheck.cjs simulates Edge on Xbox. A arrives as a click; B arrives as Escape plus a browser back at once (counted once); the rest arrive as Gamepad keys. All 11 map correctly. In play, B then leaves a host on a floor switch (plate on), and a lone host gets the no-button prompt.

**Why X, the triggers and the stick clicks didn't register on Xbox**
- Edge on Xbox has two controller modes. In Browsing controls (the default), Edge keeps most buttons for itself: the stick moves a cursor, the triggers and right stick scroll, and X and the stick clicks never reach the page. In Game controls, every button reaches the game through the Gamepad API.
- **Switching:** press and hold ☰ Menu; Edge may also prompt "Press ☰ for game controls". Hold Menu again to get the cursor back. (Microsoft: support.xbox.com "How to use Microsoft Edge on Xbox"; webЯcade's Xbox docs; a Microsoft Q&A thread on the "press ≡ for game controls" prompt.)
- The main menu and the Button check now say this on Xbox, until real controller input arrives.
- When Game controls turns on during the Button check, the check starts over by itself and maps every button. The game also leaves cursor mode by itself.
- View pauses as well as Menu, because Edge uses a held Menu for the mode switch.
- The Button check also shows "Last thing the game heard", so if a button still does nothing you can see whether anything arrived at all.
- tests/padcheck-gamemode.cjs: the check starts in browsing mode (tip shown). Game controls switch on mid-check, the check restarts, and all 11 buttons map to gp:A … gp:Menu; controls switch to controller mode.

## Cursor mode removed; the game learns the controller; pause freezes and plans
Playtest: "every time I [press a button] it brings up the cursor mode… x is not working, I have to hit up on the d-pad when it thinks it's x, analog sticks are all inverted and backwards, and A makes me move in one direction." Then: "make the pause menu not invasive: the game freezes and you can use the cursor to tell each infected person its own task for when it is unpaused."

**Controls**
- **Cursor mode is gone.** The controller drives the game directly. Settings has two control choices: controller/keyboard and phone. Old saved settings are moved over once (controls v3); old button maps and checks are reset, because they were built for the cursor mode.
- **Why the buttons were scrambled.** In Game controls, Edge on Xbox can report the controller without the standard layout: buttons in a different order, sticks on other axes and flipped, triggers as axes, and the D-pad as one "hat" axis. The game used to assume the standard order, so A read as D-pad right (walking one way), D-pad up read as X, and the sticks came out backwards.
- **The Button check now learns the raw layout.** It runs by itself the first time a controller with its own layout is used (and once on Xbox), or from Settings > Button check. It has 18 steps: A, B, X, Y, LB, RB, LT, RT, left and right stick in, the four D-pad directions, then the left stick right and down and the right stick right and down. For each step it records the raw button, or the axis and the value it moves to; for sticks, the axis and which way is positive. Everything must return to rest between steps; a step it never hears skips after 10 s. D-pad diagonals count for both directions.
- On Xbox: hold ☰ once to switch Edge to Game controls, then leave ☰ alone. Pause is **LB + RB together** (see below).
- tests/padmap.cjs simulates such a controller: A=raw 15, B=0, X=12, Y=3, triggers on axes 4/5 resting at −1, the D-pad as a hat on axis 9, the left stick on axes 2/3 inverted, the right stick on 0/1. After the check, the left stick walks right, A jumps without walking, and X, LT, RT, LS, right stick down, D-pad up and left all come through under the right names. Pushing the stick up climbs, and View pauses.

**Pause = plan** (playtester's idea)
- View (Esc / P on a keyboard) freezes the world. No panel covers it: a light veil, a small strip at the top, and a pointer.
- Move the pointer with the left stick or D-pad (RT for faster) or the mouse. At the edge of the screen the view slides along.
- **A** on one of your hosts chooses it. **A** again somewhere else gives it that job:
  - on a worker: infect them. The host walks over and waits close by for an opening (back turned, busy, stunned), so it isn't seen. After 20 s with no opening, it stays there.
  - on a floor switch, valve or scale: stand on it and stay.
  - on a button, tank, item, machine or device: use it, then rejoin the hive.
  - on the floor: go there and wait.
- **X** calls a host back. **B** lets go of the choice (or resumes when nothing is chosen). **Y** opens the full menu (settings, restart, quit), and B there goes back to the frozen game. **View** resumes.
- Lines show every job. Hosts with jobs walk there by themselves after you resume: they hop steps and climb crates like the rest of the hive. They still need the hive's signal, and the plan warns when a job is that far out. Everyone else stays with you.
- tests/plan.cjs:
  - The world freezes and the strip shows.
  - Host 1 gets "hold the switch" by mouse, and host 2 gets "go here and wait" by keyboard.
  - Y opens the menu, B returns to the plan, Esc resumes.
  - Host 1 then walks to the plate and holds it (plate on), host 2 walks off and waits, and host 3 stays put.
  - An infect job turns a worker into a fourth host.
- Obsolete tests deleted: padcheck.cjs and padcheck-gamemode.cjs (old key-capture check), xbox-cursor.cjs and xbox-browser.cjs (cursor mode).
- Not tested on a real Xbox. Only the simulated layout above.


## Pause fixes after the Xbox playtest; scientists must reach you
Playtest: "in the pause menu it's interacting with the browser itself and going to full screen mode, and it's blocking half the view with the menu options. It needs to not dark out the screen, and you need to be able to select characters and interactions and things to pick up and places you want someone to go." Also: "scientists shouldn't be able to just kill you because they've seen you move from across the room… bare handed it has to be physically reachable."

**Pause button**
- The Button check no longer asks for View (18 steps now): pressing View on Xbox throws Edge out of Game controls in the middle of the check.
- Edge on Xbox uses View for itself: it leaves Game controls (the cursor comes back) and toggles full screen. A web page can't stop that. On Xbox, View no longer pauses.
- **Pause is now LB + RB pressed together.** Edge never takes that. A bumper on its own waits 70 ms before it counts, so the chord doesn't also dash or strike. LB alone still dashes and RB alone still strikes.
- On a PC with a controller, View still pauses too. On a keyboard: Esc or P.

**Plan screen**
- Nothing darkens the screen now; the veil is gone. The only things drawn are a small strip at the top, the pointer, rings on your hosts and the job lines.
- The pause also works before you have hosts (worm or fly stage): the game freezes, and the strip says there's no one to command yet.
- More you can point at and assign:
  - people to infect
  - animals to take over
  - bodies to reanimate
  - items to pick up
  - buttons, tanks, machines and devices to use
  - side-room doors to go through
  - floor switches, valves and scales to hold
  - any spot on the floor to go and wait
- An animal host is refused for jobs only a person can do, such as picking things up or reanimating a body.
- **Y menu:** now a small card in the top-left corner over the frozen game, with no dark gradient. The controller layout sits behind its own "Controller layout" button instead of filling the card. B goes back to the plan.

**Scientists have to reach you** (the worm in the intro)
- Before, being seen moving was an instant catch from anywhere in the room (the third catch killed you).
- Now the person who sees it walks over. Only a hand that actually gets there catches it, which counts the same as before.
- On the way, the worm can get out of their sight for 1.4 s, or get back into the dish ("They see it back in the dish and leave it."). They also give up after 9 s. Then they walk back to what they were doing.
- During play, kills by people were already in reach only: stamping within 20 px, swatting a bird in their face within 34 px.
- tests/intro-reach.cjs: seen 120 px away, nothing happens at once. The worker walks over, and the catch comes only when they arrive. Seen right next to someone, the catch is immediate.
- tests/padmap.cjs now also checks four things: View does not pause on Xbox, LB+RB pauses without a dash, LB+RB resumes, and LB alone still dashes.

**Hosts left behind** (playtest: "we're leaving people behind… I got control of people and tried to bring them back behind my group and get them to follow the group, and they're staying behind")
- **Why:** every controlled host walks with the stick at the same speed. A host that rejoined far back (after a job, or after being cut off by zoom) stayed exactly that far back. And a host told to "go here and wait" waited until you called it back, even when the group came right up to it.
- **Now:** a controlled host that falls behind the group walks back to it on its own when the stick is still. While the group walks, it moves 1.45× faster, and it doesn't stop until it's back among the others. The gap it allows grows with the size of the hive, so a big still group doesn't shuffle about. Conga-line runs are left alone.
- A host left waiting (not on a switch) rejoins as soon as the hive walks back to it. A host holding a switch stays until you take it back.
- tests/stragglers.cjs:
  - a host 272 px behind with the stick still closes to 49 px
  - while walking, it closes to 41 px
  - a waiting host rejoins when the hive comes back
  - the switch holder stays on the plate
  - a still hive of 12 drifts 0 px

**You keep the last host you ordered; split up or everyone with me** (playtest: "take control of whoever I last commanded" … "they're capable of splitting up: one button where everybody follows me, another where they do their own task")
- **D-pad ↓ (keyboard 2 or T): split up.** Only the host you have moves with the stick, and A, X and B act for it alone. Hosts with jobs go and do them; the rest wait where they stand. You can walk past or through them; nobody gets shoved along. LS / RS switch between any of your hosts (a waiting host you switch to gets going).
- **D-pad ↑ (keyboard 1 or G): everyone with me.** Every host drops its job, steps off its switch and follows you. Stragglers hurry until they're back in the group.
- Climbing and dropping are on the stick now; the D-pad's left and right still move. Saved controls move over once (v4). Custom button choices reset, but the controller map the Button check learned is kept.
- Giving jobs in the pause splits up by itself when you resume. The last host you ordered is the one you have, and the camera rides with it. If it has a job, moving or jumping takes it over. D-pad ↑ brings everyone back.
- While split up, hosts on a job, waiting or holding a switch don't lose the hive's signal for being apart. That's the same rule as hosts cut off by the zoom.
- tests/squad.cjs:
  - Split up, the host you have walks 239 px and the other three move 0, even the one it walked through.
  - After 6 s apart all 4 are alive.
  - Everyone-with-me: all four walk together.
  - Jobs given in the pause: split up on resume, with host 0, the one just ordered, as yours.
- tests/plan.cjs also checks: after resume you have the last host you ordered, and moving takes it over from its job.

**Command the hive like a squad, and infection takes time** (playtest: "more formations you can choose from, spread out, stuff like that: command-and-conquer style while paused, adapted to this game". Also: an instant catch or kill happening to the NPCs feels overpowered, even if it were done to an infected host.)
- **Getting into someone is no longer instant.** The host latches on and a red ring fills over the person:
  - 0.8 s if they're out cold
  - 1.0 s if they're dazed
  - 1.2 s through a wound
  - 1.3 s if they can't see
  - 1.7 s past a turned back
  - If they turn round before it's done, they tear free, shove the host off, raise the alarm and flee.
  - The "touch" cheat in the creator is still instant.
- **Group selection while paused:**
  - **X (keyboard E):** add the host under the pointer to the group, or, on empty space, take every host on screen. (Changed in the last round: this was RB.)
  - **A on a host:** choose only that one.
  - **B:** let go of the group.
- **Formations, RT (keyboard Shift) to cycle** (was LB):
  - Tight (shoulder to shoulder)
  - Spread out (52 px apart: harder to catch them all, easier to be seen)
  - Single file (one behind the other)
  - Flank (half on each side of the spot)
  - Pointing at the floor with a group shows where each one will stand.
- **Group orders:**
  - **A on the floor:** the group goes there in formation.
  - **A on a job** (a person, a switch, a machine…): the nearest host that can do it takes the job, and the rest form up just short of it.
- **The formation also sets how far apart the hive walks while following you.**
- tests/formation.cjs:
  - X takes all 4 on screen; RT picks Spread out; A on the floor sends them.
  - They end up 52, 52 and 52 px apart.
  - Back-turned infection is not done after 0.25 s, and is done by 2.45 s.
  - A worker who turns round halfway tears free and runs, and the host is let go.

**Rupture and infected blood toned down** (playtest: heads were bursting at a distance and it spread to everyone around, even people who weren't infected; "the head exploding thing's cool… but the radius is definitely too much")
- **What was happening:** Rupture (the Y mutation) burst the front host, which could be the one furthest ahead, far from where you were looking. Its blood flew about 300 px, and every drop that touched a person infected them on the spot. Each new infection sprays blood at the neck, so a whole room seemed to burst.
- **Now:**
  - Rupture bursts the host you have (else the one in front).
  - The spray is a third of what it was and reaches about 70 px.
  - Infected blood on a person is a chance, not a certainty: 6% per hit, or 30% if they have an open wound. It takes hold 3–6 s later ("The blood got in."). Nobody turns on the spot.
  - The same rule covers blasts and spores. The grinder's fountain is the exception: it is the Story level's way over the wall, so whoever it soaks still turns, 0.8–2 s later.
  - The "volatile hosts" experiment's burst is smaller too: shove radius 160 → 90 px, a third of the blood.
  - The spore dish now infects only within 60 px (was 110), after 1.5–3 s.
- tests/rupture.cjs, over 12 bursts:
  - nobody turned instantly
  - the person beside it (30 px) caught it 7 times
  - people 85 and 185 px away: 3 times out of 24
  - the one 335 px away: never

**Last round: controls on Xbox, pause orders that work, animals, and finishing what was left unfinished**

Playtest reports this round:
- "killing the host when infecting animals"
- "Every time it says to use B to control something, it doesn't work. X is actually up still on the D-pad."
- The pause orders were "not working hardly at all… They keep not following… They don't interact with things. They can't infect anybody on commands."
- "a lot of mechanics and interactables… went unfinished or never implemented"

- **Xbox Edge sends some buttons as keys.** When Edge is not passing the controller to the page, it turns the D-pad into arrow keys, A into Enter and B into Escape. On an Xbox the game now reads those keys as the buttons they came from:
  - arrows → D-pad
  - Enter → A
  - Escape / Backspace / Browser Back → B
  - So B leaves a host on a switch, and Escape no longer pauses on Xbox.
  - core.js `tokensOf`, under `IS_XBOX_UA()`.
- **D-pad ↑ no longer infects.** An old rule made "up" do the X action; it is gone. X infects and uses things. D-pad ↑ calls everyone back (rally), ↓ splits up.
- **Settings → "Show what the controller sends".** A live panel shows the mode, the pad id and mapping, the learned button map, raw buttons and axes, and the last few key or button events. If a button still does the wrong thing on the Xbox, turn this on and read off what it says.
- **Taking over an animal no longer kills the person.** The host is staggered for a moment and stays in the hive (creatures.js `takeCritter`). The prompt reads "Take over the rat / cat / bird".
- **Pause orders, rebuilt:**
  - The pointer picks the *nearest* thing under it: hosts first, then people, animals, then bodies, doors, plates, valves, scales, buttons, tanks, items, machines and grinders, by distance. Items lying beside a tank used to resolve as "smash the tank".
  - "Pick this up" takes exactly that item, not whatever is nearest the host when it arrives.
  - "Infect" jobs walk up behind the person and wait for them to look away (up to 12 s), then get in the slow, quiet way. They used to give up at once unless the person was already dazed or turned away.
  - Every job has a 30 s limit; a host that can't get there says so and comes back.
  - Orders no longer split the hive by themselves, and moving no longer pulls a host off its job. The hosts without jobs keep following you. D-pad ↓ (keyboard 2) splits up, D-pad ↑ (keyboard 1) calls everyone back.
  - An infection in progress shows a ring.
- **New pause buttons (pad / keyboard):**
  - A / Space or click: choose a host, then give the order
  - RB / R and LB / C: next and previous host (the pointer jumps to it)
  - X / E: add to the group, or every host on screen
  - RT / Shift: formation
  - Y / F: call back the chosen hosts (or everyone)
  - Stick click / V: the menu
  - B / Q: let go, or resume
  - LB + RB / Esc: resume
- **Things that were coded but never used are now in the game:**
  - The **security badge** did nothing. It now gets the hive past one scanner arch or one guard's handheld scanner (the guard waves them through and doesn't scan them again for 30 s). Badges and keycards held show on the HUD.
  - **Security camera, sentry turret and laser tripwire** were never placed. They now make up a new room, **Monitored area** (from level −2):
    - Cameras sweep and raise the alarm if they catch a fit, a swing or a weapon.
    - A tripwire across the floor: jump it, cut the power, or throw an EMP. Animals pass under it.
    - From level −3, or half the time before that, a turret that only fires once the alarm is on.
    - A fuse box at the door kills all of it; the terminal blinds the cameras for 30 s.
    - They watch every host in the room, not only the one being steered.
  - **Incubator, glass panels, bilge pump, bird cage and duct fan** were never placed. They now make up a new room, **Containment** (from level −2):
    - Release a specimen that attacks anyone.
    - Drain a flooded pit with the pump.
    - Let a bird out.
    - Steer an infected bird into the duct fan to spray the room below.
    - Duct fans also turn up in half the checkpoint break rooms, bird cages and incubators in vivariums, and pumps in half the flooded live-cable rooms.
  - The **"sticky" experiment flag** existed with nothing behind it. It is now the experiment **Glue spill**: nobody slips or sprints, everyone moves slower and jumps lower.
  - The pickup hint and the creator's Moves text named fixed buttons ("RB / Strike", "Y to use", "Dash: RB or LB"). They now show the real binding.
- **What the audit covered, and found clean:**
  - all 90 items
  - all 54 devices
  - the 4 mutations
  - the 23 experiments
  - every buff, including the badge
  - No errors. Every buff changes something; every thrown item lands and fires its effect.
  - 30 endless facilities grown 12 rooms deep: every device type now appears in the generated levels (the lunch-trolley foods come from the trolley).
- **New tests:**
  - `fixes.cjs`: the Xbox key mapping, D-pad ↑ not infecting, B on a switch, LB + RB pause, RB host flipping, a pause infect order carried out, and an animal takeover leaving the person alive
  - `jobsweep.cjs`: every kind of pause order on 14 seeds:
    - plate 11/11
    - button 7/7
    - tank 8/8
    - device 14/14
    - pickup 14/14
    - infect 14/14
    - animal 7/7
    - valve 1/1
  - `monkey.cjs`: random controller mashing for 25 s on 4 seeds, checking for errors, NaN positions and stuck latches
  - `audit.cjs` and `item-audit.cjs`: the catalogue audit above
  - `newrooms.cjs`:
    - cameras, tripwire, jumping it, the turret and the power cut in the monitored area
    - incubator, pump, bird cage and fan in containment
  - `plan.cjs`, `formation.cjs` and `squad.cjs` were updated to the new buttons.
- **Two more bugs the full re-run turned up:**
  - **Opening soft-lock.** If the parasite crawled into food while someone was walking over to pick it up, that person stood over it forever and nobody ever ate the food. Hiding now makes them lose it and walk back; a "grab" with nothing to grab also ends by itself.
  - **Pause infect orders tore free.** The host counted as "there" while standing in front of the person, and started getting in during a quick glance away, so the person turned back before the 2 s sneak was done. Now it has to get round to their back, and it waits out short glances.
  - `awareness.cjs` waits 2.6 s for an infection (it is no longer instant).
  - `intro-ways.cjs`: the bot only crawls when nobody can see it, stops just before the researcher turns back, and heads for a wound once someone is cut. Mug, sandwich, slide and waiting get in; "caught" dies, as it should. The scalpel run reaches no host in 40 s: the cut happens and "Into the wound" is offered within 60 px, but the bot never finds a safe moment to crawl there. That is a bot limit, checked by hand.
- **Not tested on a real Xbox.** Everything above was checked in desktop Chromium with simulated controllers and keys.

**Checked against the full design spec, and the gaps filled** (playtest: "every feature ever described")

I went through Daniel's 24-section spec and every playtest request, and built what was missing or only half there:
- **Ladders** (spec 5 and 16: "up/down climbs", "ladders"):
  - Up on the stick at the foot of a ladder climbs it. Down at the top climbs down. A climbing animation goes rung over rung.
  - The hive follows its leader up and down: hosts walk to the ladder and climb in turn.
  - A raised ladder hangs from the top until someone up there walks to it; then it rattles down. The bird loft's ladder is usually raised, so a bird (or a crate stack) gets someone up first.
  - New room, **Maintenance walk** (catwalk): climb over a patrolling scanner guard. The switch for the far shutter is on the catwalk, and the far ladder starts raised.
  - Handheld scanners now only read what is at their own level, so the high route really is a way past.
- **Injuries without health bars** (spec 9):
  - Shoves and slams that don't kill hurt an arm or a leg. Bad falls hurt a leg.
  - A hurt leg limps. A second leg injury crawls: half speed again, no jumping, a hunched drag.
  - A hurt arm hangs. It drops whatever it was carrying, can't pick gear back up (consumables still work), counts for less when pushing or lifting, and climbs at half speed.
  - Field dressings, painkillers, nutrient gel and snacks fix all of it. Checkpoints keep injuries.
- **The people the spec lists that weren't in yet** (spec 4 and 13):
  - **Soldiers**, from level −5 (Security Core) down, about half the guards. Once the alarm is on and they can see a host within ~520 px, they aim (a red line for 0.75 s, time to move) and fire a lethal round every 1.8 s. They are quiet without an alarm.
  - **Containment teams**: from level −3 down, an alarm brings two of them along the corridor, on the hive's side of any obstacle. They wear sealed suits and carry flame lances. A blue pilot flame and a hiss come first; then a 1 s burst that sets hosts alight at short range. Fire is the one thing the parasite can't come back from (spec 12), so water, foam and sprinklers matter. Shock, acid or an EMP takes the suit off. A crowd of 9 drives them off.
  - **Visitors** in plain clothes on levels −1 and −2: they panic faster and scream when they run, which others hear.
  - **"Infected armed characters discard weapons"** (spec 7): a guard drops a baton or taser as it turns, a soldier a pistol, a containment trooper a welding torch.
  - Anyone chasing the hive can now hop up a low step instead of waiting at the foot of it.
- **The facility talks** (spec 13 and 20):
  - A PA chime and a muffled voice (filtered-noise syllables through the ceiling), with the words as a subtitle.
  - Routine announcements now and then.
  - A security call the first time an alarm goes off.
  - A purge order when a containment team is sent.
  - A greeting on each new floor.
- **A look ahead on each new floor** (spec 15: "cinematic reveals"): the camera pulls back and pans ahead for about two seconds, then returns.
- **Environmental clues** (spec 23): whiteboards, memos, sticky notes and posters on the walls (about one room in three). A host walking past reads one out. 25 original notes, matched to depth, hint at what this is without explaining it, ending on "the city". The end screen counts notes read.
- **Secrets:** one specimen jar hidden per floor: up on a catwalk or loft if there is one, else at the back of a side room or a room. The end screen shows "specimen jars x of y".
- **Delivery vans:** at loading docks a van backs up (seen through the bay) and two more staff walk in, twice per dock.
- **Rare rooms** (the "1 in 100" idea): about one in a hundred eligible rooms is something unusual:
  - a birthday party around a cake (a 6-serving food: one spiked cake can take the whole room)
  - a night shift asleep at their posts
  - a specimen already loose
  - a room iced over
  - About one run in a hundred is a **rare strain**: hosts glitter and the hive holds together further.
- **New tests:**
  - `ladder.cjs`: 4 hosts climb a catwalk after their leader, cross over a scanner guard unseen, drop the raised far ladder and climb down.
  - `injury.cjs`: arm and leg injuries, crawl speed, no jumping, dressings fix it.
  - `forces.cjs`:
    - The generator's soldiers and visitors.
    - The soldier is quiet without an alarm, and aims then fires with one.
    - Weapons are dropped when guards and soldiers turn.
    - A containment team comes in at level −3 and burns.
  - `world2.cjs`: notes, jars, a van, the new-floor reveal, the PA, all four rare rooms and the rare strain.
- **Fixes found while testing this round:**
  - In a big hive, hosts stuck behind a crate or at the back stood under the catwalk instead of following the leader up. Now any follower whose leader is up (or down) a ladder steers to that ladder like normal walking, so it hops or pushes whatever is in the way. 14 hosts go up and back down together.
  - The Outbreak test bot didn't know about ladders and treated the catwalk as a bird-loft puzzle. It now climbs, holds the plate on the deck, walks to the far ladder and climbs down.
  - The headless tests now load `js/world2.js`. The game also runs without that file, because each world2 hook is optional.
  - A guard on the floor could shove (and kill) a host standing on the catwalk above it. A shove now only lands on a host within reach (about 60 px up or down). Hosts on a deck, a loft or a ladder are safe from it.
  - `intro-ways.cjs`: the "wait for an accident" run used to walk across the room in plain view when the random cut happened to the far researcher. It now waits for an accident nearby, as a patient player would. All five ways in pass, and being caught three times still kills.
  - With one host the catwalk could be a dead end: someone has to stay on the plate up there, and the room sometimes had nobody to infect. It now always has at least one worker below.
  - **Outbreak bot** (`tests/outbreak.cjs`, 30 facilities in a row, goal level −2): this build cleared 8 of 30 in one run and 4 of 30 in another; last round's build cleared 9 of 30 on the same bot. With the new visitors turned off it cleared 7 of 30, so they aren't what makes it harder. The failures are the bot's own limits: timing on scales, grinders and high switches, and runs that are down to one host. None of them were crashes or dead ends.
  - Ladders were also checked with the experiments that change movement (turbo, glue, magnets, hiccups, drunk, low gravity, bouncy, conga): 10 hosts go up and back down in each case. Glue and drunk hives are slower, so they need longer than the test's 7-second walk to reach the far ladder.

## Independent review fix
- An outside reviewer (a different AI company's model) found that every time the game loaded, it erased the learned controller map and custom bindings, and asked for the controller check again. That's why the controls could feel different each session. Fixed in `js/core.js` (line 22). New test: `tests/keep-binds.cjs`.
- Also flagged, not yet fixed: when every host is standing on a switch (or, in solo mode, the leader is), B can't take one back. The game only frees the last one by itself.

## B takes hosts back, staff act like people
- **B takes a host back off a switch** even when nobody else is free: every host on a switch, or, split up, the one you lead. In solo mode you can now leave your leader on a switch as long as another host exists, and B takes back a host on a switch near the middle of the screen. Test: `tests/takeback.cjs`.
- **Staff are people now.** When there's no alarm, idle staff wander a few steps and look around, or walk over to a colleague and chat. Speech marks show who's talking, and lines are sometimes overheard ("Coffee machine's broken. Again."). Then they go back to work. They stop the moment an alarm goes off, and never start with the hive right next to them.
- **The opening:** the researcher at the dish now leaves on their own about 9–12 seconds in, either to chat with someone across the room or to walk away for 5–9 seconds without turning back, then returns. You no longer have to wait minutes for an opening. Test: `tests/people.cjs` (8 runs: they always leave and always come back).
- On a new floor, moving the stick now cuts the look-ahead camera short (the outside reviewer's point).
- Full suite: all pass. Bot runs of the opening: 42 of 60 got in, 16 were caught (same range as before). Outbreak bot: 7 of 30 (as before).

## 3D look, controller feel, hints read aloud
- The whole game now draws in 3D (Three.js r170, MIT, bundled in js/vendor so it works offline and from file://). The game logic is unchanged: the 3D layer reads the same world. Rooms, walls, floors, catwalks, steps, pipes, beams and ceiling lights are real geometry with shadows; people are 3D figures built from the same animation joints, with cloth, skin, hair and leather textures, hard hats, vests, overalls, armour and helmets.
- Settings > "3D graphics" switches back to the old flat look (keep it on unless it runs slowly).
- Controller: rumble on hard landings, a host dying, a new infection, explosions/grinders/crushes (Settings > "Controller rumble"). The left stick has a gentle curve so half tilt walks and full tilt runs. Coyote time, jump buffer and acceleration were already in and are unchanged.
- The hint line at the bottom of the screen is read aloud once it settles, not repeated within 25 s; button names are spoken in full ("both bumpers"). Settings > "Read hints aloud".
- New tests: tests/speak-rumble.cjs, tests/shot3d.cjs, tests/shot3d-b.cjs, tests/shot3d-ui.cjs.
- Independent review of this change (a separate reviewer with no shared context; the free outside models were all rate-limited) found, and this build fixes: the 3D play plane going wrong after the automatic quality drop or a window resize; floor blood stains culled away; every corpse turning into a default worker; speech carrying on over the pause menu and ignoring volume 0; tens of thousands of small allocations per second in the 3D figures (now pooled); a ceiling-light range that never applied; the 3D checkbox showing on when WebGL failed; the opening-scene fix catching people far from the dish; the stick curve making double-tap run harder. Small body parts no longer cast shadows (far fewer draws).
- Fixed while testing: a second person could walk in to watch the dish in the opening and never look away, leaving no way in.
- Automated test browsers draw WebGL in software (about a third of normal speed), so they default to the flat look; the 3D screenshot tests turn 3D on themselves.
- Browsers only allow speech after a real key press or tap; the first one opens the voice. If Edge on Xbox treats controller presses as not counting, hints are spoken once any key/tap has happened. Rumble needs Edge's Gamepad vibration support; if it is missing nothing happens.

## Phone: run and frozen time
- Run on a phone: push the thumb out past the stick's ring (the ring turns red); ease back inside to walk. Double-tap still works too.
- Frozen time (☰) now works by touch. It used to get no input on a phone at all (the buttons hid and screen taps were ignored), so you couldn't even resume. Now: tap a host, then tap where it goes or what to do; drag to look around; S / D flip through hosts; X adds to the group; F changes formation; Y calls back; B unchooses, then resumes; ☰ opens the full menu.
- Test: tests/phone-plan.cjs.
