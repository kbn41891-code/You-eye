"""Shared by all Blender jobs. Runs inside Blender's own Python."""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

JOB = json.load(open(sys.argv[sys.argv.index("--") + 1]))
OUT = JOB["out"]
FILES, DATA = {}, {}


def path(name):
    return os.path.join(OUT, name)


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system, s.unit_settings.scale_length = "METRIC", 1


def linear(hexa):
    c = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]


def picture(file, limit=2048, seamless=True):
    """Loads a picture, makes it no bigger than the limit and a power of two on each side."""
    im = bpy.data.images.load(file)
    w, h = im.size
    if not w:
        raise RuntimeError(f"Error: {file} is not a picture")
    a, b = (max(4, min(limit, 2 ** round(math.log2(n)))) for n in (w, h))
    if (a, b) != (w, h):
        im.scale(a, b)
    if seamless:  # near the edges, fade into the same picture moved half way, so repeats meet
        p = np.empty(a * b * 4, np.float32)
        im.pixels.foreach_get(p)
        p = p.reshape(b, a, 4)
        edge = lambda n: np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / (n * .16), 0, 1)
        k = np.minimum.outer(edge(b), edge(a))[..., None]
        k = k * k * (3 - 2 * k)
        im.pixels.foreach_set((p * k + np.roll(p, (b // 2, a // 2), (0, 1)) * (1 - k)).ravel().astype(np.float32))
        im.update()
    im.pack()
    return im


def material(name, colour="#ffffff", rough=.7, metal=0, image=None):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    t = m.node_tree
    p = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = linear(colour)
    p.inputs["Roughness"].default_value, p.inputs["Metallic"].default_value = rough, metal
    m.diffuse_color = linear(colour)
    if image:
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = image
        t.links.new(n.outputs["Color"], p.inputs["Base Color"])
    return m


def meshes():
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def triangles():
    d = bpy.context.evaluated_depsgraph_get()
    n = 0
    for o in meshes():
        e = o.evaluated_get(d)
        m = e.to_mesh()
        m.calc_loop_triangles()
        n += len(m.loop_triangles)
        e.to_mesh_clear()
    return n


def bounds():
    p = [o.matrix_world @ v.co for o in meshes() for v in o.data.vertices]
    return [Vector([f(q[i] for q in p) for i in range(3)]) for f in (min, max)]


def save(name, moves=False):
    """GLB to check and share, FBX for Unity, .blend to keep working on."""
    bpy.ops.export_scene.gltf(filepath=path(name + ".glb"), export_format="GLB", export_yup=True, export_apply=not moves, export_animations=moves,
                              export_skins=moves, export_morph_normal=False, export_def_bones=False, **({"export_animation_mode": "ACTIONS"} if moves else {}))
    for im in bpy.data.images:  # FBX keeps pictures as files, so give each one a file first
        if im.packed_file and im.size[0]:
            im.filepath_raw, im.file_format = path(im.name.split(".")[0] + ".png"), "PNG"
            im.save()
    bpy.ops.export_scene.fbx(filepath=path(name + ".fbx"), apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=not moves,
                             add_leaf_bones=False, bake_anim=moves, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=moves, bake_anim_simplify_factor=.2,
                             path_mode="COPY", embed_textures=True, use_mesh_modifiers=True, object_types={"MESH", "ARMATURE"})
    bpy.ops.wm.save_as_mainfile(filepath=path(name + ".blend"), compress=True)
    FILES.update(glb=path(name + ".glb"), fbx=path(name + ".fbx"), blend=path(name + ".blend"))


def shot(name="preview", turn=35, only_height=None):
    """A picture to look at. Its camera and lights are added after saving, so they never reach the game."""
    if not JOB.get("preview", True):
        return
    lo, hi = bounds()
    mid, r = (lo + hi) / 2, max((hi - lo).length / 2, .01)
    s = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 50
    a, e = math.radians(turn), math.radians(14)
    way = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = mid + way * r * 3.7
    cam.data.clip_start, cam.data.clip_end = r / 100, r * 50
    cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(cam)
    s.camera = cam
    for where, power in (((-1, -1.4, 1.6), 3.2), ((1.6, -.6, .6), 1.2), ((.3, 1.5, 1), 1.6)):
        l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        l.data.energy, l.data.angle = power, .2
        l.rotation_euler = (-Vector(where)).to_track_quat("-Z", "Y").to_euler()
        s.collection.objects.link(l)
    w = bpy.data.worlds.new("w")
    w.color = (.32, .34, .38)
    s.world = w
    s.render.engine = "CYCLES"
    s.cycles.device, s.cycles.samples, s.cycles.use_denoising = "CPU", 24, False
    s.render.resolution_x, s.render.resolution_y = JOB.get("preview_size", [512, 640])
    s.render.filepath, s.render.image_settings.file_format = path(name + ".png"), "PNG"
    bpy.ops.render.render(write_still=True)
    FILES[name] = path(name + ".png")


def finish(**data):
    DATA.update(data)
    json.dump({"files": FILES, "data": DATA}, open(path("result.json"), "w"), indent=1)
