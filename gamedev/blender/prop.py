"""Builds a prop or a room from {"kind", "size", "colour", "trim"}: real measurements, bevelled edges, on the ground, origin at the bottom."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import *  # noqa: E402,F403
import bmesh  # noqa: E402

spec = JOB["spec"]
W, H, D = spec["size"]  # wide, high, deep; Blender's z is up
fresh()
wood = material("main", spec["colour"], .72, 0, picture(JOB["texture"]) if JOB.get("texture") else None)
trim = material("trim", spec["trim"], .45, .6 if spec["kind"] == "barrel" else 0)
parts = []


def box(x, y, z, w, d, h, m=wood, bevel=None):
    """A box whose bottom middle is at x, y, z."""
    me = bpy.data.meshes.new("part")
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    for v in b.verts:
        v.co = (v.co.x * w + x, v.co.y * d + y, (v.co.z + .5) * h + z)
    b.to_mesh(me)
    b.free()
    me.materials.append(m)
    o = bpy.data.objects.new("part", me)
    bpy.context.scene.collection.objects.link(o)
    r = min(w, d, h) * .12 if bevel is None else bevel
    if r:
        k = o.modifiers.new("bevel", "BEVEL")
        k.width, k.segments = min(r, .012), 2
    parts.append(o)


def crate():
    t = min(W, H, D) * .06
    box(0, 0, t, W - 2 * t, D - 2 * t, H - 2 * t)
    e = t * 2
    for x in (-1, 1):
        for y in (-1, 1):
            box(x * (W - e) / 2, y * (D - e) / 2, 0, e, e, H, trim)
    for z in (0, H - e):
        for s in (-1, 1):
            box(0, s * (D - e) / 2, z, W - 2 * e, e, e, trim)
            box(s * (W - e) / 2, 0, z, e, D - 2 * e, e, trim)


def table(top=.05):
    t, leg = min(top, H * .12), min(W, D) * .09
    box(0, 0, H - t, W, D, t)
    for x in (-1, 1):
        for y in (-1, 1):
            box(x * (W / 2 - leg), y * (D / 2 - leg), 0, leg, leg, H - t, trim)
    for s in (-1, 1):
        box(0, s * (D / 2 - leg), H - t - leg * 1.4, W - 3 * leg, leg * .5, leg * 1.4)
        box(s * (W / 2 - leg), 0, H - t - leg * 1.4, leg * .5, D - 3 * leg, leg * 1.4)


def shelf():
    t = min(.03, W * .05)
    for s in (-1, 1):
        box(s * (W - t) / 2, 0, 0, t, D, H, trim)
    n = max(2, round(H / .38) + 1)
    for i in range(n):
        box(0, 0, (H - t) * i / (n - 1), W - 2 * t, D, t)
    box(0, (D - t * .4) / 2, t, W - 2 * t, t * .4, H - 2 * t)


def barrel():
    me = bpy.data.meshes.new("part")
    b = bmesh.new()
    n, rows, uv = 24, [], b.loops.layers.uv.new("UVMap")
    prof = [(0, 0), (.80, 0), (.90, .2), (.97, .4), (.97, .6), (.90, .8), (.80, 1), (.74, 1), (.74, .96), (0, .96)]
    for r, z in prof:
        rows.append([b.verts.new((math.cos(i / n * math.tau) * r * W / 2, math.sin(i / n * math.tau) * r * D / 2, z * H)) for i in range(n if r else 1)])
    for k in range(len(rows) - 1):
        p, q = rows[k], rows[k + 1]
        for i in range(n):
            j = (i + 1) % n
            v = [p[0], q[j], q[i]] if len(p) == 1 else [p[i], p[j], q[0]] if len(q) == 1 else [p[i], p[j], q[j], q[i]]
            f = b.faces.new(v)
            f.smooth = 0 < k < 6 and k not in (0, 6)
            for l in f.loops:
                a = (math.atan2(l.vert.co.y, l.vert.co.x) / math.tau) % 1
                l[uv].uv = ((a + 1 if i == n - 1 and a < .5 else a) * 3, l.vert.co.z / H)
    for r0, z in ((.875, .14), (.985, .5), (.875, .86)):  # hoops
        ring = []
        for dr, dz in ((0, -.03), (.03, -.03), (.03, .03), (0, .03)):
            ring.append([b.verts.new((math.cos(i / n * math.tau) * (r0 + dr - .005) * W / 2, math.sin(i / n * math.tau) * (r0 + dr - .005) * D / 2, (z + dz) * H)) for i in range(n)])
        for k in range(4):
            for i in range(n):
                j = (i + 1) % n
                b.faces.new([ring[k][i], ring[k][j], ring[(k + 1) % 4][j], ring[(k + 1) % 4][i]]).material_index = 1
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(me)
    b.free()
    me.materials.append(wood)
    me.materials.append(trim)
    o = bpy.data.objects.new("part", me)
    bpy.context.scene.collection.objects.link(o)
    parts.append(o)


def radio():
    box(0, 0, 0, W, D, H * .82)
    for s in (-1, 1):
        for r, h, m in ((.30, .010, trim), (.24, .016, wood), (.08, .024, trim)):
            disc(s * W * .29, H * .40, r * H, h, m)
    box(0, -D / 2, H * .30, W * .13, .012, H * .24, trim, .002)
    for s in (-1, 0, 1):
        disc(s * W * .045, H * .18, H * .035, .022, trim)
    for s in (-1, 1):
        box(s * W * .36, 0, H * .82, W * .03, D * .18, H * .14, trim, .002)
    box(0, 0, H * .95, W * .75, D * .18, H * .05, trim, .002)


def computer():
    screen = material("screen", "#10141c", .3, 0)
    d = D * .10
    box(0, D * .30, H * .22, W, d, H * .78, wood, .006)
    box(0, D * .30 - d / 2 - .001, H * .27, W * .94, .003, H * .69, screen, 0)
    box(0, D * .34, .012, W * .10, d * .7, H * .30, wood, .003)
    box(0, D * .32, 0, W * .40, D * .34, .014, wood, .003)
    box(0, -D * .30, 0, W * .74, D * .36, .016, wood, .003)
    for r in range(4):
        for c in range(12):
            box((c - 5.5) * W * .058, -D * .30 + (1.5 - r) * D * .078, .016, W * .046, D * .058, .005, trim, 0)
    box(W * .45, -D * .30, 0, W * .09, D * .26, .024, trim, .008)


def disc(x, z, r, h, m):
    """A flat round part on the front."""
    me = bpy.data.meshes.new("part")
    b = bmesh.new()
    bmesh.ops.create_cone(b, cap_ends=True, segments=20, radius1=r, radius2=r * .92, depth=h)
    for v in b.verts:
        v.co = (x + v.co.x, -D / 2 - h / 2 - v.co.z + .001, z + v.co.y)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(me)
    b.free()
    me.materials.append(m)
    o = bpy.data.objects.new("part", me)
    bpy.context.scene.collection.objects.link(o)
    parts.append(o)


def room():
    t = .1
    box(0, 0, -t, W + 2 * t, D + 2 * t, t, wood, 0)
    box(0, (D + t) / 2, 0, W + 2 * t, t, H, trim, 0)
    box(-(W + t) / 2, 0, 0, t, D, H, trim, 0)
    box((W + t) / 2, 0, 0, t, D, H, trim, 0)
    door = min(1, W / 3)
    side = (W + 2 * t - door) / 2
    for s in (-1, 1):  # front wall with a doorway
        box(s * (door + side) / 2, -(D + t) / 2, 0, side, t, H, trim, 0)
    if H > 2.15:
        box(0, -(D + t) / 2, 2.05, door, t, H - 2.05, trim, 0)


{"crate": crate, "table": table, "stool": lambda: table(.04), "shelf": shelf, "barrel": barrel, "radio": radio, "computer": computer, "room": room}[spec["kind"]]()

for o in parts:  # apply bevels
    bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
with bpy.context.temp_override(active_object=parts[0], selected_editable_objects=parts, selected_objects=parts):
    if len(parts) > 1:
        bpy.ops.object.join()
ob = parts[0]
ob.name = ob.data.name = spec["kind"]
if spec["kind"] != "barrel":  # texture laid on in real size: one repeat a metre, along each face
    me = ob.data
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        a = max(range(3), key=lambda i: abs(p.normal[i]))
        u, v = [(1, 2), (0, 2), (0, 1)][a]
        for l in p.loop_indices:
            c = me.vertices[me.loops[l].vertex_index].co
            uv.data[l].uv = (c[u], c[v])
save(spec["kind"])
shot(turn=30)
lo, hi = bounds()
finish(size=[round(hi.x - lo.x, 3), round(hi.z - lo.z, 3), round(hi.y - lo.y, 3)], triangles=triangles())
