# U&I 3.4: everything in the house works

Anything that stands in the house or the yard can be used, whether it was built in, found online or drawn by Claude. The character does it all by hand, step by step, and puts things back after.

## How to use something

- **In the yard (Build):** tap a thing. A button appears: **Get in the bathtub**, **Sit on the sofa**, **Use the stove**.
- **Walking round the house:** look at a thing and the same button appears.
- **Say or type it:** "get in the tub", "open the fridge", "lie down", "cook on the stove".
- While it is being used there are buttons for what the real thing does (**Jets on**, **Warmer**, **Use the oven**, **Faster**). Tap the light button, or say "get out" or "stop", to finish.

## What happens

| Thing | What the character does |
|---|---|
| Bathtub, whirlpool, hot tub | shoes off, trousers rolled up, tap on, it fills, tap off, over the rim, sit back, jets and bubbles, out again, water out, shoes on |
| Shower, pool | opens the door, water on, washes; or climbs in and swims or floats |
| Fridge, washer, dishwasher, oven, microwave, grill | opens the real door or lid, loads it, switches it on, takes things out |
| Sofa, chair, bed, lounger, toilet | walks to it, turns, sits or lies down on its real surface |
| Table, desk, piano, TV, lamp, fireplace, curtains | eats at it, types, plays, watches, lights it, draws them |
| Bike, car, mower | rides, drives or pushes it on a loop that is clear of walls, then parks it |
| Swing, treadmill, trampoline, weights, pool table | uses it the way you would, faster or slower |
| Anything small | picks up that very thing and uses it in the hand |

It works from the thing's own shape: how high the seat is, how deep the basin is, which piece is the door. When Claude looks up a new item it is now also asked how the real one is used, so an unusual item gets its own steps.

Guns can be looked at and taken apart for cleaning as before. They are not picked up or fired.

## Good to know

- Things looked up **before** 3.4 have no steps of their own. They are used by what kind of thing they are. Look one up again to get its steps.
- If a tub was drawn as a solid block, the water sits at its top. New look-ups ask for hollow ones.
- A car or bike stays still if there is no clear space round it.
- Characters are also drawn at their true size next to furniture now. They were about 17% too big.

## For developers

`home/use.js` holds all of it (`window.HomeUse`), `home/link.js` hands over the person, `home/mkhome.py` adds the question to Claude. Test: `node home/use.test.cjs <page folder> <part> 9`, part 0 for the words, 1 to 9 for every kind of thing.

Every kind of built-in thing (92) was used from start to finish in a browser. On an emulated phone with a 2020 browser engine the house was opened and the words "sit on the sofa" were acted out.

**Fixed: the house on phones with an old browser engine.** `builder.js` used shortcuts those phones don't know, so the house never opened there. `android/old.cjs` now spells them out when the app is built. Slow phones also get three minutes to load the house instead of 45 seconds.

Not tested: a real phone, real store pages, and an item drawn by the real Claude app with the new question.
