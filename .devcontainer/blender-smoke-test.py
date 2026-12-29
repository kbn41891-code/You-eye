"""Create a tiny GLB in Blender background mode to prove modeling and export work."""
import os
from pathlib import Path
import bpy

output = Path(os.environ.get("F2F_BLENDER_OUTPUT", "/tmp/face2face-blender-smoke.glb"))
output.parent.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
cube = bpy.context.object
cube.name = "Face2Face_Blender_SmokeTest"
cube.data.name = "Face2Face_SmokeTest_Mesh"

result = bpy.ops.export_scene.gltf(
    filepath=str(output),
    export_format="GLB",
    use_selection=True,
)
if "FINISHED" not in result:
    raise RuntimeError(f"Blender GLB export did not finish: {result}")
if not output.is_file() or output.stat().st_size < 100:
    raise RuntimeError(f"GLB output missing or unexpectedly small: {output}")

print(f"BLENDER_SMOKE_OK version={bpy.app.version_string} output={output} bytes={output.stat().st_size}")
