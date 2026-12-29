#!/usr/bin/env bash
set -euo pipefail

if ! command -v blender >/dev/null 2>&1; then
  echo "ERROR: Blender executable not found." >&2
  exit 1
fi

echo "Blender version:"
blender --version | head -n 2

tmp_dir="$(mktemp -d)"
trap 'rm -rf "$tmp_dir"' EXIT
export F2F_BLENDER_OUTPUT="$tmp_dir/smoke-test.glb"

blender --background --factory-startup --python .devcontainer/blender-smoke-test.py

python3 - "$F2F_BLENDER_OUTPUT" <<'PY'
import json
import pathlib
import struct
import sys

path = pathlib.Path(sys.argv[1])
data = path.read_bytes()
if len(data) < 20:
    raise SystemExit("ERROR: GLB is too small")
magic, version, total_length = struct.unpack_from("<4sII", data, 0)
if magic != b"glTF" or version != 2 or total_length != len(data):
    raise SystemExit("ERROR: Invalid GLB header or length")
chunk_length, chunk_type = struct.unpack_from("<I4s", data, 12)
if chunk_type != b"JSON":
    raise SystemExit("ERROR: First GLB chunk is not JSON")
document = json.loads(data[20:20 + chunk_length].decode("utf-8"))
meshes = document.get("meshes", [])
if not meshes:
    raise SystemExit("ERROR: Exported GLB contains no meshes")
print(f"GLB_VALIDATION_OK meshes={len(meshes)} bytes={len(data)}")
PY

echo "Blender headless modeling and GLB export verification passed."
