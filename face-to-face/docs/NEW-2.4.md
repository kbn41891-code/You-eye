# What 2.4 adds
- **Choose**: a gallery of 415 whole invented people. The one chosen stays until changed (`page/addpick.py`, run after `make2.py`).
- **Music**: like, dislike, shuffle, repeat, jump ahead/back, place in song, queue, speed where offered, volume, sleep timer, stop after this song, YouTube Music and YouTube pages and searches (`android/remote.js`, `Playing.java`, `Main.java`). Needs the owner's "current song" access; play, pause, skip don't.
- **Helper** (`android/helper/`): a small open sentence model matches a request to one of ~70 actions, on the phone. `node ta.js words helper/try2.txt` scores it: 59/60 on sentences written after the examples (hints were then adjusted using them), 55/58 on the first set.
- **Truck**: sound through a phone-calls-only radio, with a test, a second method, auto-connect, and a service that keeps it going in the background (`Call.java`, `Talk.java`, `Keep.java`).
- Tried and left out: small chat models (Qwen 0.5B–0.8B). They made up facts and one said it was a real person.
- Not tried: a real truck, a real phone, the real YouTube Music app.
