"""Takes any model file and makes it fit the game: one scale, standing on the ground, facing forward, few enough triangles, small enough textures."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import *  # noqa: E402,F403

fresh()
src = JOB["file"]
load = {".glb": lambda: bpy.ops.import_scene.gltf(filepath=src), ".gltf": lambda: bpy.ops.import_scene.gltf(filepath=src),
        ".fbx": lambda: bpy.ops.import_scene.fbx(filepath=src), ".obj": lambda: bpy.ops.wm.obj_import(filepath=src),
        ".stl": lambda: bpy.ops.wm.stl_import(filepath=src)}.get(os.path.splitext(src)[1].lower())
if not load:
    raise RuntimeError("Error: only glb, gltf, fbx, obj and stl can be read")
load()
if not meshes():
    raise RuntimeError("Error: there is no model in this file")
before = triangles()
rig = next((o for o in bpy.context.scene.objects if o.type == "ARMATURE"), None)
bpy.context.view_layer.update()
if not rig:  # flatten the whole tree of parts into one object
    parts = meshes()
    for o in parts:
        o.data = o.data.copy()
        w = o.matrix_world.copy()
        o.parent = None
        o.data.transform(w)
        if w.determinant() < 0:
            o.data.flip_normals()
        o.matrix_world.identity()
    with bpy.context.temp_override(active_object=parts[0], selected_editable_objects=parts, selected_objects=parts):
        if len(parts) > 1:
            bpy.ops.object.join()
    for o in list(bpy.context.scene.objects):
        if o != parts[0]:
            bpy.data.objects.remove(o)
    lo, hi = bounds()
    k = JOB["height"] / (hi.z - lo.z) if JOB.get("height") and hi.z > lo.z else 1
    mid = (lo + hi) / 2
    for v in parts[0].data.vertices:
        v.co = ((v.co.x - mid.x) * k, (v.co.y - mid.y) * k, (v.co.z - lo.z) * k)
for step in range(4):  # the count after thinning is only roughly what was asked, so look and thin again
    n = triangles()
    if n <= JOB["max_triangles"]:
        break
    for o in meshes():
        m = o.modifiers.new("thin", "DECIMATE")
        m.ratio, m.use_collapse_triangulate = JOB["max_triangles"] / n * .97, True
        bpy.context.view_layer.objects.active = o
        while o.modifiers[0] != m:
            bpy.ops.object.modifier_move_up(modifier=m.name)
        bpy.ops.object.modifier_apply(modifier=m.name)
for im in bpy.data.images:
    if im.size[0] and max(im.size) > JOB["max_texture"]:
        s = JOB["max_texture"] / max(im.size)
        im.scale(max(4, int(im.size[0] * s)), max(4, int(im.size[1] * s)))
        im.pack()
save("model", bool(rig))
shot()
finish(triangles=triangles(), triangles_before=before)
