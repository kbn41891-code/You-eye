"""The project's own body (body.bin, MakeHuman CC0) and recorded moves (moves.bin, CMU) as a clothed, rigged person that Unity accepts as a Humanoid.
Adults only and always dressed: body.bin holds no skin for the parts clothes cover."""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import *  # noqa: E402,F403
import numpy as np  # noqa: E402
from mathutils import Matrix, Quaternion  # noqa: E402

X = lambda a, b: (lambda v: v / np.linalg.norm(v))(b - a)  # the direction from a to b
KINDS = {"int16": np.int16, "uint16": np.uint16, "uint8": np.uint8}


def binary(file):
    b = open(file, "rb").read()
    n = struct.unpack("<I", b[:4])[0]
    return json.loads(b[4:4 + n]), b[4 + n:]


# ---- the shape
head, blob = binary(JOB["body"])
part = {k: np.frombuffer(blob, KINDS[t], n, a) for k, t, a, n in head["parts"]}
N, bones = head["n"], head["bones"]
sex, age = min(1, max(0, float(JOB.get("sex", 1)))), min(90, max(25, float(JOB.get("age", 30))))  # sex: 0 man, 1 woman
muscle, weight, tall = (min(1, max(-1, float(JOB.get(k, 0)))) for k in ("muscle", "weight", "height"))
P = part["pos"].reshape(N, 3) / 20000
targets = part["tg"].reshape(-1, N, 3) / 20000
for s, a in (("m", 1 - sex), ("f", sex)):
    for y, b in (("y", 1 - (age - 25) / 65), ("o", (age - 25) / 65)):
        k, c = s + y, a * b
        for name, v in ((f"{k}_avem_avew", max(0, 1 - abs(muscle) - abs(weight))), (f"{k}_{'max' if muscle > 0 else 'min'}m_avew", abs(muscle)),
                        (f"{k}_avem_{'max' if weight > 0 else 'min'}w", abs(weight)), (f"{k}_afr", 1 / 3), (f"{k}_asi", 1 / 3), (f"{k}_cau", 1 / 3),
                        (f"{k}_{'max' if tall > 0 else 'min'}h", abs(tall) * .4)):
            if c * v > .001:
                P = P + targets[head["targets"].index(name)] * c * v
J0 = {b: P[j[0]].mean(0) for b, j in zip(bones, head["joints"])}
J1 = {b: P[j[1]].mean(0) for b, j in zip(bones, head["joints"])}
floor = P[part["f_skin"]][:, 1].min() - .022  # room for soles

# ---- bones: many small ones become the ones a Humanoid has
TO, PARENT, HEAD, TAIL = {}, {}, {}, {}


def bone(name, parent, src, start, end):
    PARENT[name], HEAD[name], TAIL[name] = parent, np.array(start, float), np.array(end, float)
    for b in src:
        TO[b] = name


bone("Hips", None, ["root", "spine05", "pelvis.L", "pelvis.R"], (J0["upperleg01.L"] + J0["upperleg01.R"]) / 2 + [0, .04, 0], J0["spine04"])
bone("Spine", "Hips", ["spine04", "spine03"], J0["spine04"], J0["spine02"])
bone("Chest", "Spine", ["spine02"], J0["spine02"], J0["spine01"])
bone("UpperChest", "Chest", ["spine01"], J0["spine01"], J0["neck01"])
bone("Neck", "UpperChest", ["neck01", "neck02", "neck03"], J0["neck01"], J0["head"])
bone("Head", "Neck", ["head"], J0["head"], J0["head"] + [0, .2, 0])
bone("Jaw", "Head", ["jaw"], J0["jaw"], J1["jaw"])
FINGER = {1: "Thumb", 2: "Index", 3: "Middle", 4: "Ring", 5: "Little"}
PIECE = {1: "Proximal", 2: "Intermediate", 3: "Distal"}
for s, S in (("L", "Left"), ("R", "Right")):
    j = lambda n: J0[f"{n}.{s}"]
    bone(S + "Eye", "Head", ["eye." + s], j("eye"), j("eye") + [0, 0, .03])
    bone(S + "Shoulder", "UpperChest", ["clavicle." + s, "shoulder01." + s], j("clavicle"), j("upperarm01"))
    bone(S + "UpperArm", S + "Shoulder", ["upperarm01." + s, "upperarm02." + s], j("upperarm01"), j("lowerarm01"))
    bone(S + "LowerArm", S + "UpperArm", ["lowerarm01." + s, "lowerarm02." + s], j("lowerarm01"), j("wrist"))
    bone(S + "Hand", S + "LowerArm", ["wrist." + s] + [f"metacarpal{i}.{s}" for i in range(1, 5)], j("wrist"), j("finger3-1"))
    for i, f in FINGER.items():
        for k, p in PIECE.items():
            b = f"finger{i}-{k}.{s}"
            bone(S + f + p, S + f + PIECE[k - 1] if k > 1 else S + "Hand", [b], J0[b], J1[b])
    bone(S + "UpperLeg", "Hips", ["upperleg01." + s, "upperleg02." + s], j("upperleg01"), j("lowerleg01"))
    bone(S + "LowerLeg", S + "UpperLeg", ["lowerleg01." + s, "lowerleg02." + s], j("lowerleg01"), j("foot"))
    toe = (J0[f"toe2-1.{s}"] + J0[f"toe3-1.{s}"]) / 2
    bone(S + "Foot", S + "LowerLeg", ["foot." + s], j("foot"), toe)
    bone(S + "Toes", S + "Foot", [b for b in bones if b.startswith("toe") and b.endswith(s)], toe, toe + [0, 0, .06])
names = list(PARENT)
at = {n: i for i, n in enumerate(names)}
bi, bw = part["bi"].reshape(N, 4), part["bw"].reshape(N, 4) / 255
Wt = np.zeros((N, len(names)))
for k in range(4):
    np.add.at(Wt, (np.arange(N), np.array([at[TO[b]] for b in bones])[bi[:, k]]), bw[:, k])

# ---- surfaces. Corners that only differ in texture position become one corner, so the skin is closed
src, first = np.unique(part["src"], return_index=True)
to = np.zeros(int(part["src"].max()) + 1, int)
to[src] = np.arange(len(src))
V, Wt, UV = P[first], Wt[first], part["uv"].reshape(N, 2) / 65535


def faces(k):
    raw = part["f_" + k].reshape(-1, 3).astype(int)
    return to[part["src"][raw]], raw


def normals(v, f):
    n = np.zeros_like(v)
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3):
        np.add.at(n, f[:, i], c)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


up = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))  # recordings have y up and look along z; Blender has z up and looks along -y
UPN = np.array(up)
out = lambda v: (np.asarray(v) - [0, floor, 0]) @ UPN.T
fresh()
arm = bpy.data.armatures.new("Rig")
rig = bpy.data.objects.new("Rig", arm)
bpy.context.scene.collection.objects.link(rig)
objects = []


def cut(f, g, uv, *per_corner):
    """Keeps the part of the triangles where g > 0, cut along the line g = 0. Returns faces, uv and the longer corner lists."""
    g = np.where(np.abs(g) < 1e-6, 1e-6, g)
    new, faces_, uvs, lists = {}, [], [], [[x] for x in per_corner]
    count = len(g)
    for t, u in zip(f, uv):
        poly = []
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            if g[a] > 0:
                poly.append((a, u[i]))
            if (g[a] > 0) != (g[b] > 0):
                k = (min(a, b), max(a, b))
                if k not in new:
                    new[k] = count + len(new)
                poly.append((new[k], u[i] + (u[(i + 1) % 3] - u[i]) * g[a] / (g[a] - g[b])))
        for i in range(1, len(poly) - 1):
            faces_.append([poly[0][0], poly[i][0], poly[i + 1][0]])
            uvs.append([poly[0][1], poly[i][1], poly[i + 1][1]])
    a, b = np.array(list(new), int).reshape(-1, 2).T
    k = (g[a] / (g[a] - g[b]))[:, None]
    return np.array(faces_), np.array(uvs), *[np.concatenate([x[0], x[0][a] * (1 - k) + x[0][b] * k]) for x in lists]


def fold(f, uv, v, w, inside, deep):
    """Turns each open edge in towards the skin, so cloth has a thickness and no see-through gap."""
    e = {}
    for t, u in zip(f, uv):
        for i in range(3):
            e.setdefault((min(t[i], t[(i + 1) % 3]), max(t[i], t[(i + 1) % 3])), []).append((t[i], t[(i + 1) % 3], u[i], u[(i + 1) % 3]))
    rim = [x[0] for x in e.values() if len(x) == 1]
    ids = sorted({i for a, b, _, _ in rim for i in (a, b)})
    at_ = {i: len(v) + k for k, i in enumerate(ids)}
    way = np.zeros_like(v)
    for t in f:
        m = v[t].mean(0)
        for i in t:
            way[i] += m - v[i]
    way = way[ids] / np.maximum(np.linalg.norm(way[ids], axis=1, keepdims=True), 1e-9)
    more, mu = [], []
    for a, b, ua, ub in rim:
        more += [[b, a, at_[a]], [b, at_[a], at_[b]]]
        mu += [[ub, ua, ua], [ub, ua, ub]]
    return np.concatenate([f, more]), np.concatenate([uv, mu]), np.concatenate([v, inside[ids] + way * deep]), np.concatenate([w, w[ids]])


SHAPES = {}  # what a face can do: how far each corner goes
for k_, d_ in json.load(open(os.path.join(os.path.dirname(__file__), "face.json"))).items():
    if k_ != "about":
        full = np.zeros((int(max(src.max(), max(d_["at"]))) + 1, 3))
        full[d_["at"]] = np.array(d_["move"]).reshape(-1, 3) / 10000
        SHAPES[k_] = full[src]


def surface(name, v, f, w, mat, uv=None, face=False):
    """v: corners, f: triangles, w: pull of each bone, uv: one per triangle corner."""
    used, back = np.unique(f, return_inverse=True)
    f = back.reshape(f.shape)
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    f = f[ok]
    me = bpy.data.meshes.new(name)
    me.from_pydata(out(v[used]).tolist(), [], f.tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    if uv is not None:
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[ok].reshape(-1, 2).astype(np.float32).ravel())
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    if face:
        o.shape_key_add(name="Basis", from_mix=False)
        for k, d in SHAPES.items():
            key = o.shape_key_add(name=k, from_mix=False)
            key.data.foreach_set("co", out(v[used] + d[used]).astype(np.float32).ravel())
    bpy.context.scene.collection.objects.link(o)
    w = w[used].copy()
    order = np.argsort(-w, 1)
    np.put_along_axis(w, order[:, 4:], 0, 1)  # at most four bones a corner, the limit on phones
    w /= w.sum(1, keepdims=True)
    for b, n in enumerate(names):
        g = None
        for i in np.nonzero(w[:, b] > .002)[0]:
            g = g or o.vertex_groups.new(name=n)
            g.add([int(i)], float(w[i, b]), "REPLACE")
    o.parent = rig
    o.modifiers.new("Rig", "ARMATURE").object = rig
    objects.append(o)
    return o


look = {"skin": "#c68e6c", "hair": "#2e211b", "top": "#3f6485", "trousers": "#33363f", "shoes": "#25211f", **JOB.get("look", {})}
fabric = picture(JOB["fabric"]) if JOB.get("fabric") else None
flat = lambda f, k=3.0: np.stack([V[f][..., 0] * k, V[f][..., 1] * k], -1)
domin = Wt.argmax(1)
is_ = lambda *n: np.isin(domin, [at[x] for x in names if any(x.endswith(k) for k in n)])
ankle = J0["foot.L"][1]
elbow, shoulder = J0["lowerarm01.L"], J0["upperarm01.L"]

# clothes: the body's own dress shell, let out a little. Top and trousers overlap at the waist
cf, _ = faces("cloth")
cn = normals(V, cf)
wrist, waist = J0["wrist.L"], J0["spine04"][1] - .02
sleeve = elbow + (wrist - elbow) * .82
arm_v = is_("UpperArm", "LowerArm", "Hand", "Proximal", "Intermediate", "Distal")
armface = arm_v[cf].any(1)
headless = ~is_("Head", "Jaw", "Eye")[cf].all(1)
neck = J0["neck01"]
collar = neck[1] + .030 - .30 * (V[:, 2] - neck[2]) - V[:, 1]  # a round neckline: lower in front, higher at the back
hem = V[:, 1] - (waist - .085)
sx = V * [1, 1, 1]
sx[:, 0] = np.abs(sx[:, 0])
fore = X(elbow, wrist)
cuff = (sleeve - sx) @ fore  # straight across the forearm
tf = cf[headless]
g = np.where(arm_v, np.minimum(cuff, hem + 9), np.minimum(collar, hem))
drop = np.clip((shoulder[1] - V[:, 1]) / .5, 0, 1)
Vt = V + cn * (.010 + .012 * drop * ~is_("Arm", "Hand", "Shoulder"))[:, None]


def drape(v, f, where, times, least):
    """Lets cloth hang across hollows instead of following them, but never closer to the skin than `least`."""
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    n = np.maximum(np.bincount(e.ravel(), minlength=len(v)), 1)[:, None]
    for _ in range(times):
        s = np.zeros_like(v)
        np.add.at(s, e[:, 0], v[e[:, 1]])
        np.add.at(s, e[:, 1], v[e[:, 0]])
        v = v + where[:, None] * (s / n - v) * [.6, 0, .6]  # sideways only, so hems stay level
        v = v + cn * [1, 0, 1] * np.maximum(0, least - ((v - V) * cn).sum(1))[:, None]
    return v


used_ = np.isin(np.arange(len(V)), cf)
soft = used_ * ~arm_v * np.clip((shoulder[1] - .06 - V[:, 1]) / .08, 0, 1)
Vt = drape(Vt, cf, soft, 40, .010)
f_, u_, v_, w_, in_ = cut(tf, g, flat(tf), Vt, Wt, V + cn * .001)
f_, u_, v_, w_ = fold(f_, u_, v_, w_, in_, .003)
surface("Top", v_, f_, w_, material("Top", look["top"] if not fabric else "#ffffff", .85, 0, fabric), u_)
lf = cf[~armface]
down = np.clip((J0["upperleg01.L"][1] - V[:, 1]) / (J0["upperleg01.L"][1] - ankle), 0, 1)
Vl = V + cn * (.007 + .013 * down)[:, None]
Vl = drape(Vl, cf, used_ * ~arm_v * np.clip((V[:, 1] - J0["upperleg01.L"][1] + .10) / .08, 0, 1), 12, .006)
f_, u_, v_, w_, in_ = cut(lf, np.minimum(waist + .02 - V[:, 1], V[:, 1] - (ankle - .012)), flat(lf), Vl, Wt, V + cn * .002)
f_, u_, v_, w_ = fold(f_, u_, v_, w_, in_, .003)
surface("Trousers", v_, f_, w_, material("Trousers", look["trousers"], .85), u_)

# skin: what the clothes do not cover
sf, sraw = faces("skin")
Cs = V[sf].mean(1)
foot = is_("Foot", "Toes", "LowerLeg", "UpperLeg")[sf].any(1)
hidden = is_("UpperArm", "LowerArm", "Shoulder")[sf].any(1) & (np.abs(Cs[:, 0]) < sleeve[0] - .02)
hidden |= is_("Chest", "Spine", "Hips")[sf].any(1) & (Cs[:, 1] < neck[1] - .09)
bare = ~foot & ~hidden
surface("Skin", V, sf[bare], Wt, material("Skin", look["skin"], .55), UV[sraw[bare]], True)
for k, c, r in (("eyes", "#f1efec", .15), ("mouth", "#c9a79c", .4), ("lash", "#1c1512", .9)):
    f, raw = faces(k)
    m = material(k.title(), c, r)
    o = surface(k.title(), V, f, Wt, m, UV[raw], k != "eyes")
    if k == "eyes":  # coloured middle and pupil: the part that looks forward
        o.data.materials.append(material("Iris", look.get("iris", "#5a4632"), .1))
        o.data.materials.append(material("Pupil", "#050505", .05))
        w = out(np.array([J0["eye.L"], J0["eye.R"]]))
        for p in o.data.polygons:
            d = np.array(p.center) - w[0 if p.center.x > 0 else 1]
            g = -d[1] / max(1e-9, np.linalg.norm(d))
            p.material_index = 2 if g > .985 else 1 if g > .885 else 0

# hair: a cap grown out of the scalp, fuller at the crown
sn = normals(V, sf)
skull, ear = J0["head"] + [0, .10, 0], J0["eye.L"]
rel = V - skull
line = ear[1] + .062 - .125 * np.clip((ear[2] - .035 - V[:, 2]) / .09, 0, 1)  # high on the brow, down to the nape behind the ears
scalp = np.isin(domin, [at["Head"], at["Neck"]]) & (V[:, 1] > line)
near = np.isin(domin, [at["Head"], at["Neck"]])
hf = sf[near[sf].all(1) & scalp[sf].any(1)]
rim = np.clip((V[:, 1] - line) / .035, 0, 1)
thick = (.004 + (.016 + .010 * sex) * rim)[:, None]
Vh = V + sn * thick
for _ in range(2):  # smooth it, so it reads as a mass and not as a swollen head
    s, c = np.zeros_like(Vh), np.zeros(len(Vh))
    for a, b in ((0, 1), (1, 2), (2, 0)):
        for x, y in ((a, b), (b, a)):
            np.add.at(s, hf[:, x], Vh[hf[:, y]])
            np.add.at(c, hf[:, x], 1)
    m = c > 0
    Vh[m] = Vh[m] * .5 + s[m] / c[m, None] * .5
hu = UV[sraw[near[sf].all(1) & scalp[sf].any(1)]]
f_, u_, v_, w_, in_ = cut(hf, V[:, 1] - line, hu, Vh, Wt, V - sn * .001)
f_, u_, v_, w_ = fold(f_, u_, v_, w_, in_, 0)
surface("Hair", v_, f_, w_, material("Hair", look["hair"], .6), u_)

# shoes: the foot let out and its toes closed over, on a flat sole
import bmesh  # noqa: E402

for s, S in (("L", "Left"), ("R", "Right")):
    side = 1 if s == "L" else -1
    ids = np.unique(sf[foot])
    ids = ids[(V[ids, 0] * side > 0) & (V[ids, 1] < ankle + .035)]
    n = sn[ids]
    pts = V[ids] + n * .010
    pts[:, 1] = np.maximum(pts[:, 1], floor + .004)
    low = pts[pts[:, 1] < floor + .05].copy()
    low[:, 1] = floor
    b = bmesh.new()
    zs = np.linspace(pts[:, 2].min(), pts[:, 2].max(), 15)
    rings = []
    for i, z in enumerate(zs):  # slices from heel to toe, each closed round
        near = np.concatenate([pts, low])
        near = near[np.abs(near[:, 2] - z) < (zs[1] - zs[0]) * 1.1]
        x0, x1, y1 = near[:, 0].min(), near[:, 0].max(), near[:, 1].max()
        end = min(i, 14 - i)
        q = {0: .72, 1: .94}.get(end, 1)
        cx, hw, h = (x0 + x1) / 2, (x1 - x0) / 2 * q, (y1 - floor) * (.8 if end == 0 else 1)
        ring = [b.verts.new((cx + hw * x, floor + h * y, z)) for x, y in ((-.92, 0), (-1, .10), (-1, .35), (-.82, .72), (-.45, .96), (0, 1), (.45, .96), (.82, .72), (1, .35), (1, .10), (.92, 0), (0, 0))]
        rings.append(ring)
    for a, c in zip(rings, rings[1:]):
        for i in range(12):
            b.faces.new([a[i], a[(i + 1) % 12], c[(i + 1) % 12], c[i]])
    b.faces.new(rings[0])
    b.faces.new(rings[-1][::-1])
    bmesh.ops.triangulate(b, faces=b.faces)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.verts.index_update()
    v = np.array([x.co for x in b.verts])
    f = np.array([[x.index for x in p.verts] for p in b.faces])
    b.free()
    w = np.zeros((len(v), len(names)))
    t = np.clip((v[:, 2] - TAIL[S + "Foot"][2] + .015) / .03, 0, 1)
    w[:, at[S + "Foot"]], w[:, at[S + "Toes"]] = 1 - t, t
    surface(S + "Shoe", v, f, w, material("Shoes", look["shoes"], .5) if s == "L" else bpy.data.materials["Shoes"], np.stack([v[f][..., 0], v[f][..., 2]], -1) * 4)

# ---- the skeleton itself
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
for n in names:
    e = arm.edit_bones.new(n)
    e.head, e.tail = out(HEAD[n]), out(TAIL[n])
    if (e.tail - e.head).length < .005:
        e.tail = e.head + Vector((0, 0, .02))
    if PARENT[n]:
        e.parent = arm.edit_bones[PARENT[n]]
bpy.ops.object.mode_set(mode="OBJECT")

# ---- recorded moves. Each recorded bone gives a turn in the world; the rest pose differs, so each limb is first lined up with the recording's own
mv, mblob = binary(JOB["moves"])
mb = {b: i for i, b in enumerate(mv["bones"])}
line_up = lambda a, b: Vector(a).rotation_difference(Vector(b))
A = {}
for s, S, g in (("L", "Left", 1), ("R", "Right", -1)):
    side = np.array([g, 0, 0.])
    leg = np.array([.34202 * g, -.93969, 0])
    A[S + "UpperArm"] = line_up(X(HEAD[S + "UpperArm"], TAIL[S + "UpperArm"]), side)
    A[S + "LowerArm"] = line_up(X(HEAD[S + "LowerArm"], TAIL[S + "LowerArm"]), side)
    q = line_up(X(HEAD[S + "Hand"], TAIL[S + "Hand"]), side)
    w0 = J0["wrist." + s]
    palm = lambda r: r @ Vector(np.cross(X(w0, J0["finger2-1." + s]), X(w0, J0["finger5-1." + s])) * -g).normalized()
    p = palm(q)
    a = math.atan2(p.z, -p.y)
    A[S + "Hand"] = min((Quaternion((1, 0, 0), a * e) @ q for e in (1, -1)), key=lambda r: palm(r).y)  # palms down when the arms are out
    tw = A[S + "Hand"] @ q.inverted()
    A[S + "LowerArm"] = Quaternion().slerp(tw, .55) @ A[S + "LowerArm"]
    A[S + "UpperLeg"] = line_up(X(HEAD[S + "UpperLeg"], TAIL[S + "UpperLeg"]), leg)
    A[S + "LowerLeg"] = line_up(X(HEAD[S + "LowerLeg"], TAIL[S + "LowerLeg"]), leg)
DRIVE = {"Hips": "hips", "Spine": "sp1", "Chest": "sp2", "UpperChest": "sp3", "Neck": "neck", "Head": "head"}
for s, S in (("L", "Left"), ("R", "Right")):
    DRIVE.update({S + "Shoulder": "sh" + s, S + "UpperArm": "ua" + s, S + "LowerArm": "fa" + s, S + "Hand": "ha" + s, S + "UpperLeg": "th" + s, S + "LowerLeg": "ca" + s, S + "Foot": "ft" + s})
BEND = {}  # relaxed fingers: about the line across the knuckles
for s, S in (("L", "Left"), ("R", "Right")):
    w0 = J0["wrist." + s]
    pn = np.cross(X(w0, J0["finger2-1." + s]), X(w0, J0["finger5-1." + s]))
    pn = pn / np.linalg.norm(pn) * (-1 if s == "L" else 1)
    for i, f in FINGER.items():
        d = X(J0[f"finger{i}-1.{s}"], J0[f"finger{i}-2.{s}"])
        c = np.cross(d, pn)
        c /= np.linalg.norm(c)
        for k, p in PIECE.items():
            BEND[S + f + p] = Quaternion(Vector(c), ((.09, .11, .17) if i == 1 else (.21, .36, .25))[k - 1])
leg_length = sum(np.linalg.norm(TAIL[f"Left{b}"] - HEAD[f"Left{b}"]) for b in ("UpperLeg", "LowerLeg"))
rest = {n: arm.bones[n].matrix_local.to_quaternion() for n in names}
C = up.to_quaternion()
rig.animation_data_create()
FPS = bpy.context.scene.render.fps = mv["fps"]
for pb in rig.pose.bones:
    pb.rotation_mode = "QUATERNION"
lengths, last = {}, 0
hip_rest = out(HEAD["Hips"])
sole_points = {S + "Foot": [np.array([HEAD[S + "Foot"][0], floor, z]) - HEAD[S + "Foot"] for z in (HEAD[S + "Foot"][2] - .05, TAIL[S + "Foot"][2])] for S in ("Left", "Right")}
speeds = {}
STEADY = JOB.get("in_place", ["walk", "run", "jog", "march", "sneak", "stroll about"])  # the game moves these forward, not the recording


def idle(n=80):
    """Standing at ease and breathing, as if it had been recorded: turns per recorded bone."""
    q = np.zeros((n, len(mb), 4))
    q[..., 3] = 1
    for i in range(n):
        t = i / (n - 1) * math.tau
        def put(b, axis, deg):
            h = math.radians(deg) / 2
            q[i, mb[b]] = [*(np.array(axis) * math.sin(h)), math.cos(h)]
        put("sp3", (1, 0, 0), -1.2 * math.sin(2 * t))
        put("sp2", (0, 0, 1), .8 * math.sin(t))
        put("head", (0, 1, 0), 3 * math.sin(t))
        for s_, g in (("L", 1), ("R", -1)):
            a = Quaternion((0, 0, 1), math.radians(-g * (79 + .8 * math.sin(2 * t))))
            for b, bend in (("ua", 4), ("fa", 14), ("ha", 12)):  # down by the sides, elbows a little forward, palms in
                c = Quaternion((1, 0, 0), -math.radians(bend)) @ a @ Quaternion((1, 0, 0), math.radians(12 if b != "ua" else 0))
                q[i, mb[b + s_]] = [c.x, c.y, c.z, c.w]
            for b in ("th", "ca"):
                put(b + s_, (0, 0, 1), -g * 17.5)
            put("ft" + s_, (0, 1, 0), g * 8)
    return q, np.tile([0, leg_length + HEAD["LeftFoot"][1] - floor, 0], (n, 1))


for clip in JOB["clips"]:
    if clip != "idle" and clip not in mv["clips"]:
        raise RuntimeError(f"Error: there is no recorded move '{clip}'")
    a, n, flags = mv["clips"].get(clip, (0, 1, ""))
    q = np.frombuffer(mblob, np.int16, n * len(mb) * 4, a).reshape(n, len(mb), 4) / 32767
    pos = np.frombuffer(mblob, np.int16, n * 3, a + n * len(mb) * 8).reshape(n, 3) / 2000 * 6.5 / 13.1 * leg_length
    if clip == "idle":
        q, pos = idle()
        n = len(q)
    if clip in STEADY and n > 2:
        way = pos[n - 1] - pos[0]
        speeds[clip] = round(float(math.hypot(way[0], way[2]) / ((n - 1) / mv["fps"])), 2)
        pos = pos - np.linspace(0, 1, n)[:, None] * way * [1, 0, 1]
    n = min(n, int(float(JOB.get("max_seconds", 12)) * FPS))
    act = bpy.data.actions.new(clip)
    act.use_fake_user = True
    rig.animation_data.action = act
    before = {}
    # people being recorded tend to watch the floor: lift the gaze by what the move holds on average, keeping its nods
    hq = q[:n, mb["head"]]
    gaze = math.degrees(np.median(np.arcsin(np.clip(2 * (hq[:, 1] * hq[:, 2] - hq[:, 0] * hq[:, 3]), -1, 1)))) if JOB.get("eyes_up", True) and clip != "idle" else 0
    raise_ = Quaternion((1, 0, 0), -math.radians(min(24, max(0, -gaze - 3))))
    turns, hips, lows = [], [], []
    for i in range(n):
        world = {}
        for b in names:
            if b in DRIVE:
                x, y, z, w = q[i, mb[DRIVE[b]]]
                r = Quaternion((w, x, y, z)).normalized()
                r = r @ (raise_ if b == "Head" else Quaternion().slerp(raise_, .5)) if b in ("Head", "Neck") else r
                world[b] = r @ A[b] if b in A else r
            else:
                world[b] = world[PARENT[b]] @ BEND[b] if b in BEND else world[PARENT[b]]
        # where the soles end up, so that feet neither float nor sink
        at_ = {"Hips": Vector(pos[i])}
        for b in names[1:]:
            if b.endswith(("UpperLeg", "LowerLeg", "Foot")):
                at_[b] = at_[PARENT[b]] + world[PARENT[b]] @ Vector(HEAD[b] - HEAD[PARENT[b]])
        lows.append(min((at_[b] + world[b] @ Vector(p)).y for b, L in sole_points.items() for p in L))
        turns.append(world)
        hips.append(pos[i].copy())
    lows = np.array(lows)
    if JOB.get("on_ground", True):
        k = min(5, n)
        soft = np.convolve(np.pad(lows, k // 2, mode="edge"), np.ones(k) / k, "valid")[:n]
        lift = soft if np.ptp(lows) < .12 else np.full(n, np.percentile(lows, 8))  # a jump keeps its height
        for i in range(n):
            hips[i][1] -= lift[i]
    curves = {}
    for i in range(n):
        for b in names:
            parent = turns[i][PARENT[b]] if PARENT[b] else Quaternion()
            local = C @ (parent.inverted() @ turns[i][b]) @ C.inverted()  # turn against the parent, in Blender's axes
            r = rest[b].inverted() @ local @ rest[b]
            if b in before and before[b].dot(r) < 0:
                r = -r
            before[b] = r
            curves.setdefault((b, "rotation_quaternion"), []).append(tuple(r))
        h = Vector(UPN @ hips[i]) - Vector(hip_rest)
        curves.setdefault(("Hips", "location"), []).append(tuple(rest["Hips"].inverted() @ h))
    for (b, what), v in curves.items():
        v = np.array(v)
        pb = rig.pose.bones[b]
        if b != "Hips" and np.ptp(v, axis=0).max() < 1e-5:
            rows = [0]
        else:
            rows = range(n)
        path_ = pb.path_from_id(what)
        for c in range(v.shape[1]):
            fc = act.fcurve_ensure_for_datablock(rig, path_, index=c, group_name=b)
            fc.keyframe_points.add(len(rows))
            fc.keyframe_points.foreach_set("co", np.stack([np.array(list(rows), float), v[list(rows), c]], 1).ravel())
            fc.keyframe_points.foreach_set("interpolation", [1] * len(rows))
            fc.update()
    lengths[clip] = round((n - 1) / FPS, 2)
    last = max(last, n - 1)
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, last
rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.rotation_quaternion, pb.location = (1, 0, 0, 0), (0, 0, 0)
save("character", True)
tri = triangles()
DATA["tall"] = round(float(bounds()[1].z - bounds()[0].z), 3)

# ---- pictures: standing, and the middle of the first move
shot(turn=25)
FILES.pop("preview", None)
if JOB.get("preview", True):
    os.replace(path("preview.png"), path("standing.png"))
    FILES["standing"] = path("standing.png")
    for i, clip in enumerate(JOB["clips"][:3]):
        rig.animation_data.action = bpy.data.actions[clip]
        bpy.context.scene.frame_set(int(lengths[clip] * FPS * .4))
        bpy.context.scene.render.filepath = path(f"move{i}.png")
        c, r = bpy.context.scene.camera, rig.pose.bones["Hips"].head
        keep = c.location.copy()
        c.location = keep + Vector((r.x - hip_rest[0], r.y - hip_rest[1], 0))
        bpy.ops.render.render(write_still=True)
        c.location = keep
        FILES[f"move{i}"] = path(f"move{i}.png")
finish(triangles=tri, clips=lengths, speeds=speeds, bones=len(names))
