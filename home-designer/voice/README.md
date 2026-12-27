The tutorial's voice. The words are in `../tourtext.js`.

The voice is Kokoro 82M (Apache 2.0 license), voice `af_heart`, made ahead of time on a computer. After changing words: `python3 make.py <folder with the model files>`, then `python3 times.py`.

`reader.js` is the narrator's built-in voice, for steps that are different every time. It is meSpeak 2.0.2 and eSpeak under the GNU GPL v3, not the license of the rest of the app. `make_reader.py` makes it from the npm package `mespeak`.
