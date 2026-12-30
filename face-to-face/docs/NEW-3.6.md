# U&I 3.6: anything on a page, made real and used

**On a web page**
- "Generate the car and get in", "make number 3", "sit on the couch", "make it": they open its page, go through its pictures, take it to the yard, build it piece by piece with what each piece is for, then use it. It never answers that it can't: with no match it makes the page's own product, or what you named.
- **Number the products** numbers only things for sale, once each, from the top of the page to the bottom. Search boxes, tabs, menus, adverts and categories get none.
- Press any tab or button by saying what it says. Search with "search for ...".
- Buying still happens in the game only.

**How a thing is made** (`home/make.js`)
1. Its pictures: outline, main color. Its page: sizes, feature list. Wikipedia: size, body, engine and gears for cars (only the name of the thing is sent).
2. With an AI joined (your own key), the AI gets every picture and the page's words, looks the item up, and draws that exact one with its working pieces. Google's AI now searches too; if the key doesn't allow it, it goes on without.
3. Without an AI, 43 kinds of thing have their own working pieces, fitted to its size and color. Anything else is cut solid from its own picture, with a power button if it runs on power.

**Cars, trucks and vans**: the door swings, seats, start button, steering wheel turns the front wheels, wheels roll, headlights, horn, radio, faster, brake, park, hood over the engine, trunk, liftgate or tailgate.

**Fixed**: an opened door, lid or drawer of a looked-up item left a shut copy of itself behind.

**Limits**: not tried on Amazon or Walmart (they turn away the machine this was built on), with a real AI key, or on a real phone. Without an AI, a car has the right size, body type and color but not that model's exact lines.

Tests: `play/make.test.cjs list|car|couch|odd|name|ai`, `home/make.test.cjs <page folder> <part> <parts>`.
