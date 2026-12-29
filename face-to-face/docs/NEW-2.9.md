# New in 2.9: a real, live web page behind the full characters

Nothing was removed. The 3D room (2.7, 2.8) is still there; this brings its web page to the original whole-body people, with their faces, voices, jobs, tools and outfits.

- **Web page** button (top row), or say "open walmart behind you", or share a page to the app. The page is the live site in the app's own browser view, not a picture.
- Tap a picture, or say "try on the hat". They swipe the page until it is within reach, walk over, turn, take it out, show it, and wear or use it. Clothes are changed off to the side, then they walk back in.
- From a photo of somebody wearing clothes only the garment is taken, never the person.
- "Put it back", "own clothes", "scroll down", "open it", "close the web page". **Use the page** lets you touch the site; **More** brings back all buttons; **Off** closes it.
- If a pop-up covers the page they say so. You close it; they never fill in, sign up, buy or pay.
- Clothes keep the wearer's cut (colour and print change, not the shape). Glasses photographed from the side look turned.

Checked in a desktop browser with the live pages of Allbirds, True Classic, Brixton, Sunski, Fellow and Books to Scrape. Not checked: Amazon (it refuses the test computer) and a real phone.

How: `play/web.js`, `gamedev/web/shop.js`, and small additions in `page/site/body/whole.js`, `body/fig.js`, `act/work.js`. Test: `node play/web.test.cjs <pictures folder> <address> "words|words"`.
