"""A picture of a delivery, laid out from the same content list the game reads. To see a level without Unity."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import *  # noqa: E402,F403
from mathutils import Matrix  # noqa: E402

fresh()
for i in JOB["items"]:
    old, acts = set(bpy.data.objects), set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=JOB["files"][i["asset"]])
    new = [o for o in bpy.data.objects if o not in old]
    # Unity: y up, people look along z. Blender: z up, people look along -y
    put = Matrix.Translation((i["x"], i["z"], i["y"])) @ Matrix.Rotation(math.radians(180 - i["turn"]), 4, "Z")
    for o in new:
        if o.type == "ARMATURE":
            a = next((a for a in bpy.data.actions if a not in acts and a.name.split(".")[0] == (i["move"] or "idle")), None)
            if a:
                o.animation_data_create().action = a
                o.animation_data.action_slot = a.slots[0]
    for o in new:
        if o.parent is None:
            o.matrix_world = put @ o.matrix_world
bpy.context.scene.frame_set(int(JOB.get("frame", 26)))
JOB["preview_size"] = [1280, 720]
shot("scene")
s, cam = bpy.context.scene, bpy.context.scene.camera
eye, at_ = Vector(JOB.get("eye", (-2.3, -2.75, 2.0))), Vector(JOB.get("look_at", (.35, .7, .75)))
cam.location, cam.data.lens, cam.data.clip_start = eye, 23, .05
cam.rotation_euler = (at_ - eye).to_track_quat("-Z", "Y").to_euler()
s.cycles.samples = 64
bpy.ops.render.render(write_still=True)
finish(items=len(JOB["items"]))
