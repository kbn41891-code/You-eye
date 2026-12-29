# New in 2.8: people use what is on the page behind them

- Tap a picture on the page, or say it ("Leo, try on the cap"). Someone walks under it, reaches in, and takes it out as a solid thing. The picture on the page fades while they have it.
- Shirts, jackets, trousers, jeans and shoes go on along with the hands, in the picture's colour and with its print. Hats and glasses go on the head. Cups are drunk from, phones are answered, everything else is held up and shown.
- "Everyone try", "put it back", "own clothes", "scroll down", "Open it".
- What it is, is worked out from the words beside the picture; sizes are typical sizes, not the seller's.
- Clothes keep the wearer's cut: a hoodie gets its colour and print, not a hood.
- People never press anything that buys, pays, signs in or deletes. They only follow plain links.

How: `gamedev/web/shop.js` (finding, cutting out, making solid, wearing), `Page.java` `run` and `grab` (small scripts in the page, and a picture of part of it). Page text is only shown or matched against words. Test: `play/shop.test.cjs`.
