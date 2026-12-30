# The two small models used here
Both run on the phone itself. No picture is sent anywhere.

- `cut.onnx`: U2-Net-p, finds the thing in the picture. Apache License 2.0, https://github.com/xuebinqin/U-2-Net
- `depth.onnx`: Depth Anything V2 Small, tells how far away each spot is. Apache License 2.0, https://github.com/DepthAnything/Depth-Anything-V2 (small, quantized)

`worker.js` runs them beside the page, `shape.js` turns the result into a solid thing, `cast.js` keeps it and draws it.
