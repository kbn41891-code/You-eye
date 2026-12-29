"""The real programs. Each part is skipped, and says so, when its program is not there.
GDP_BLENDER_PROGRAM and GDP_COMFYUI_URL say where they are."""
import json

import pytest

from gdp import glb
from gdp.adapters.blender import Blender
from gdp.adapters.comfyui import ComfyUI
from gdp.config import ROOT, Config
from gdp.errors import BadAsset, NotReady, PipelineError

CFG = Config.load()


def tool(cls):
    t = cls(CFG.adapter(cls.name), ROOT)
    s = t.status()
    return t if s["ready"] else pytest.skip(f"{cls.name}: {s['detail']}")


@pytest.mark.parametrize("kind,size", [("crate", [.4, .3, .3]), ("table", [1.4, .75, .8]), ("barrel", [.6, .9, .6]), ("shelf", [.9, 1.8, .3]), ("stool", [.4, .45, .4]), ("room", [6, 2.7, 5])])
def test_props_have_the_size_asked_for(tmp_path, kind, size):
    r = tool(Blender).run("prop", {"kind": kind, "size": size, "preview": False}, tmp_path)
    f = glb.check(r.files["glb"], r.kind, CFG.limits(r.kind))
    grow = .25 if kind == "room" else .012
    assert not f["problems"] and all(abs(a - b) <= grow for a, b in zip(f["size"], size)), f["size"]
    assert r.files["fbx"].read_bytes()[:18] == b"Kaydara FBX Binary"


@pytest.mark.parametrize("who", [{"sex": 1, "age": 30}, {"sex": 0, "age": 70, "weight": .8, "height": -1}, {"sex": 0, "muscle": 1, "height": 1}, {"sex": 1, "age": 5}])
def test_people(tmp_path, who):
    r = tool(Blender).run("character", {**who, "clips": ["idle", "walk"], "preview": False}, tmp_path)
    f = glb.check(r.files["glb"], "character", CFG.limits("character"))
    assert not f["problems"], f["problems"]
    assert 1.45 < f["size"][1] < 2.1 and set(f["clips"]) == {"idle", "walk"}  # an age under 25 becomes 25: adults only
    assert .8 < r.data["speeds"]["walk"] < 2


def test_feet_stay_on_the_ground(tmp_path):
    """Plays the moves from the finished file and measures the lowest corner of the shoes in every frame."""
    import subprocess
    b = tool(Blender)
    r = b.run("character", {"clips": ["idle", "walk", "sit down"], "preview": False}, tmp_path)
    look = tmp_path / "look.py"
    look.write_text("""
import bpy, json, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
shoes = [o for o in bpy.data.objects if o.type == "MESH" and "Shoe" in o.name]
out = {}
for a in bpy.data.actions:
    rig.animation_data_create().action = a
    if hasattr(rig.animation_data, "action_slot") and a.slots: rig.animation_data.action_slot = a.slots[0]
    low = []
    for i in range(int(a.frame_range[1])):
        bpy.context.scene.frame_set(i)
        d = bpy.context.evaluated_depsgraph_get()
        low.append(min((o.matrix_world @ v.co).z for s in shoes for o in [s.evaluated_get(d)] for v in o.data.vertices))
    out[a.name] = [min(low), max(low)]
print("LOW" + json.dumps(out))
""")
    p = subprocess.run([b.program(), "-b", "--factory-startup", "-P", str(look), "--", str(r.files["glb"])], capture_output=True, text=True)
    low = json.loads(next(x for x in p.stdout.splitlines() if x.startswith("LOW"))[3:])
    assert len(low) == 3
    for name, (a, z) in low.items():
        assert -.04 < a and z < .05, (name, a, z)


def test_cleaning_up_a_foreign_model(tmp_path):
    b = tool(Blender)
    big = b.run("prop", {"kind": "barrel", "size": [6, 9, 6], "preview": False}, tmp_path / "a")
    r = b.run("process", {"file": str(big.files["glb"]), "height": .5, "max_triangles": 400, "licence": "CC0-1.0", "preview": False}, tmp_path / "b")
    f = glb.check(r.files["glb"], "prop", {**CFG.limits("prop"), "max_triangles": 400})
    assert not f["problems"] and abs(f["size"][1] - .5) < .02
    with pytest.raises(BadAsset):
        b.run("process", {"file": str(big.files["glb"])}, tmp_path / "c")  # no licence given
    bad = tmp_path / "bad.glb"
    bad.write_bytes(b"nonsense")
    with pytest.raises(BadAsset) as e:
        b.run("process", {"file": str(bad), "licence": "CC0-1.0"}, tmp_path / "d")
    assert "blender.log" in e.value.hint


def test_comfyui_makes_and_refuses(tmp_path):
    c = tool(ComfyUI)
    r = c.run("image", {"workflow": "swatch", "width": 64, "height": 32}, tmp_path)
    assert glb.picture_size(r.files["image"].read_bytes()) == (64, 32)
    with pytest.raises(PipelineError):
        c.run("image", {"workflow": "swatch", "width": -5}, tmp_path)
    assert c.check({"graph": {"1": {"class_type": "NoSuchNode"}}}) == ["the node NoSuchNode"]


def test_blender_missing_is_said_plainly(tmp_path):
    with pytest.raises(NotReady):
        Blender({"program": "no-such-blender", "timeout": 5}, ROOT).run("prop", {"kind": "crate", "size": [1, 1, 1]}, tmp_path)


def test_the_fbx_for_unity_matches_the_checked_glb(tmp_path):
    """Unity reads the FBX, so read it back: same height, same moves, bones and pictures inside the file."""
    import subprocess
    b = tool(Blender)
    pic = tool(ComfyUI).run("image", {"workflow": "swatch", "width": 64, "height": 64}, tmp_path / "p").files["image"]
    r = b.run("character", {"clips": ["idle", "walk"], "fabric": str(pic), "preview": False}, tmp_path)
    want = glb.inspect(r.files["glb"])
    look = tmp_path / "look.py"
    look.write_text("""
import bpy, json, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=sys.argv[-1])
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
z = [(o.matrix_world @ v.co).z for o in bpy.data.objects if o.type == "MESH" for v in o.data.vertices]
print("GOT" + json.dumps([max(z) - min(z), sorted(b.name for b in rig.data.bones), sorted(a.name.split("|")[-1] for a in bpy.data.actions), sum(bool(i.packed_file) for i in bpy.data.images)]))
""")
    p = subprocess.run([b.program(), "-b", "--factory-startup", "-P", str(look), "--", str(r.files["fbx"])], capture_output=True, text=True)
    tall, bones, moves, pictures = json.loads(next(x for x in p.stdout.splitlines() if x.startswith("GOT"))[3:])
    assert abs(tall - want["size"][1]) < .03 and set(bones) == set(want["bones"]) and moves == ["idle", "walk"] and pictures == 1
