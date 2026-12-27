The tutorial's voice. The words are in `../tourtext.js`.

The voice is Kokoro 82M (Apache 2.0 license), voice `af_heart`, made ahead of time on a computer. After changing words: `python3 make.py <folder with the model files>`, then `python3 times.py`.

`talk/` is the narrator's own voice, for words that are different every time. It is Supertonic 2 by Supertone under the OpenRAIL-M license (`talk/LICENSE.txt`), changed here by packing its numbers into 8 bits with `pack.py`, and run by ONNX Runtime Web 1.22.0 (MIT). `talk/talker.js` turns text into sound in a background worker. No text leaves the device.
