# U&I 3.7: better looking things, and do anything with them

**Things look like the real one**
- Made from its own photo: the photo is cut out, its depth is worked out on the phone, and the thing is built in 3D wearing its own picture (`home/shape/`, two free models, no internet needed).
- With no usable photo, new hand-made models: cars, trucks and Jeeps with curved bodies, lights, grille and tinted glass; sofas, office, dining and wooden chairs, bar stools, beds, tubs (corner, oval, square), sinks, toilets, plants, mugs, bowls, fountains (`home/form.js`, `home/make.js`). Materials and colors in the name are used.

**Do anything with anything** (`home/any.js`)
- Say or type it, or press **Do something else with it**: carry, put down, put on something, throw, toss and catch, kick, hit, push, pull, turn, roll, knock over, stand up, stand on, dance on, jump over, hide behind, lean, sit, lie, ride, clean, paint any color, bigger, smaller, smash, take apart, fix, hug, smell, taste, shake, lift like weights, wear on the head, swing, look, listen, talk to, photo, water.
- Join them: "pick up the mug and throw it", "put the mug on the dresser".
- Every one is acted out. Heavy things are lifted like heavy things. Things rest on what is under them and fall off the edge. Where it ends up, its new color and its size are kept.
- An odd request goes to your joined AI, which may only choose from this list.

- On a web page too: "throw the couch", "generate number 5 and smash it", "paint the car red". It is made, then that is what happens to it.

**Fixed**
- What was made is still there after the app is closed. Before, it came back as an empty box: a thing with no price lost its name and size, and the drawings were only read back when signed in to an account.
- 20 people with grey hair, who looked older than they are, are out of the cast.

**Limits**
- One photo shows one side. The back and the hidden sides are worked out, not seen. Small stray patches can show at the edges.
- On an old phone that can't run the photo models, it uses the hand-made model instead.
- Not tried on a real phone, on Amazon or Walmart (they turn away the machine this was built on), or with a real AI key.

Tests: `home/keep.test.cjs <page folder>`, `home/any.test.cjs <page folder> <part> <parts>`, `home/make.test.cjs`, `play/make.test.cjs list|car|couch|odd|name|ai|throw|smash`.
