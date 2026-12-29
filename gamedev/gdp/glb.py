"""Reads a .glb without any 3D program and checks it is fit for the game: meshes, textures, skeleton, moves."""
from __future__ import annotations

import json
import math
import struct
from pathlib import Path

from .errors import BadAsset

SIZE = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read(path) -> tuple[dict, bytes]:
    b = Path(path).read_bytes()
    if len(b) < 20 or b[:4] != b"glTF":
        raise BadAsset(f"{Path(path).name} is not a GLB file")
    version, total = struct.unpack("<II", b[4:12])
    if version != 2 or total != len(b):
        raise BadAsset(f"{Path(path).name} is cut short or not glTF 2")
    doc, data, at = None, b"", 12
    while at < total:
        n, kind = struct.unpack("<II", b[at:at + 8])
        part = b[at + 8:at + 8 + n]
        at += 8 + n
        if kind == 0x4E4F534A:
            doc = json.loads(part)
        elif kind == 0x004E4942:
            data = part
    if doc is None:
        raise BadAsset(f"{Path(path).name} has no contents list")
    return doc, data


def values(doc: dict, data: bytes, index: int) -> list[tuple]:
    a = doc["accessors"][index]
    if "bufferView" not in a:
        return [(0,) * WIDE[a["type"]]] * a["count"]
    v = doc["bufferViews"][a["bufferView"]]
    code, size = SIZE[a["componentType"]]
    n = WIDE[a["type"]]
    step = v.get("byteStride") or size * n
    start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    if start + step * (a["count"] - 1) + size * n > len(data):
        raise BadAsset("the data runs past the end of the file")
    return [struct.unpack_from(f"<{n}{code}", data, start + i * step) for i in range(a["count"])]


def picture_size(b: bytes) -> tuple[int, int] | None:
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:2] == b"\xff\xd8":
        at = 2
        while at + 9 < len(b):
            if b[at] != 0xFF:
                at += 1
                continue
            mark = b[at + 1]
            if 0xC0 <= mark <= 0xCF and mark not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", b[at + 5:at + 9])
                return w, h
            at += 2 if mark in (0xFF, 0x01) or 0xD0 <= mark <= 0xD8 else 2 + struct.unpack(">H", b[at + 2:at + 4])[0]
    return None


def inspect(path) -> dict:
    """The facts about a file. Raises BadAsset when it is broken."""
    doc, data = read(path)
    used = [n["mesh"] for n in doc.get("nodes", []) if "mesh" in n]
    tris, low, high, no_uv, influences, weight_bad = 0, [math.inf] * 3, [-math.inf] * 3, 0, 0, 0
    for mi in used:
        for p in doc["meshes"][mi]["primitives"]:
            at = p["attributes"]
            pos = doc["accessors"][at["POSITION"]]
            count = pos["count"]
            if "indices" in p:
                idx = values(doc, data, p["indices"])
                if idx and max(i[0] for i in idx) >= count:
                    raise BadAsset("a face points at a corner that does not exist")
                tris += len(idx) // 3
            else:
                tris += count // 3
            if not all(math.isfinite(x) for x in pos.get("min", []) + pos.get("max", [])):
                raise BadAsset("some corners have no valid position")
            low = [min(a, b) for a, b in zip(low, pos["min"])]
            high = [max(a, b) for a, b in zip(high, pos["max"])]
            no_uv += "TEXCOORD_0" not in at
            sets = [k for k in at if k.startswith("WEIGHTS_")]
            influences = max(influences, 4 * len(sets))
            if sets:
                rows = [values(doc, data, at[k]) for k in sorted(sets)]
                top = {5121: 255, 5123: 65535}.get(doc["accessors"][at[sets[0]]]["componentType"], 1)
                weight_bad += sum(abs(sum(sum(r) for r in v) / top - 1) > .02 for v in zip(*rows))
    pictures = []
    for im in doc.get("images", []):
        if "bufferView" in im:
            v = doc["bufferViews"][im["bufferView"]]
            pictures.append(picture_size(data[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]))
    skins = doc.get("skins", [])
    names = [n.get("name", "") for n in doc.get("nodes", [])]
    clips = {}
    for c in doc.get("animations", []):
        length = max((doc["accessors"][s["input"]].get("max", [0])[0] for s in c["samplers"]), default=0)
        clips[c.get("name", "")] = {"seconds": round(length, 3), "bones": sorted({names[h["target"]["node"]] for h in c["channels"] if "node" in h["target"]})}
    return {"triangles": tris, "size": [round(b - a, 4) for a, b in zip(low, high)] if used else [0, 0, 0], "meshes": len(used),
            "materials": len(doc.get("materials", [])), "parts_without_uv": no_uv, "textures": pictures,
            "bones": [names[j] for j in skins[0]["joints"]] if skins else [], "influences": influences, "bad_weights": weight_bad,
            "clips": clips, "bytes": Path(path).stat().st_size}


# the bones Unity needs before it accepts a body as a person
HUMAN = ["Hips", "Spine", "Head"] + [s + b for s in ("Left", "Right") for b in ("UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot")]


def check(path, kind: str, limits: dict) -> dict:
    """inspect() plus the game's limits. `problems` stop an asset; `warnings` do not."""
    f = inspect(path)
    bad, warn = [], []
    if not f["triangles"]:
        bad.append("it has no surface")
    if f["triangles"] > limits["max_triangles"]:
        bad.append(f"{f['triangles']} triangles, the limit is {limits['max_triangles']}")
    if f["triangles"] and max(f["size"]) < .001:
        bad.append("it has no size")
    if f["parts_without_uv"] and f["textures"]:
        bad.append(f"{f['parts_without_uv']} part(s) have nowhere to put the texture")
    for t in f["textures"]:
        if t is None:
            warn.append("a texture is in a format this check can't measure")
        elif max(t) > limits["max_texture"]:
            bad.append(f"a texture is {t[0]} x {t[1]}, the limit is {limits['max_texture']}")
        elif any(n & (n - 1) for n in t):
            warn.append(f"a texture is {t[0]} x {t[1]}; powers of two compress better on phones")
    if len(f["bones"]) > limits["max_bones"]:
        bad.append(f"{len(f['bones'])} bones, the limit is {limits['max_bones']}")
    if f["influences"] > limits["max_influences"]:
        bad.append(f"{f['influences']} bones pull on one corner, the limit is {limits['max_influences']}")
    if f["bad_weights"]:
        bad.append(f"{f['bad_weights']} corners have bone weights that do not add up")
    if kind == "character":
        missing = [b for b in HUMAN if b not in f["bones"]]
        if missing:
            bad.append("missing bones: " + ", ".join(missing))
        tall = f["size"][1]
        if not .4 < tall < 3:
            bad.append(f"it is {tall} m tall; the scale is wrong")
    known = set(f["bones"])
    for name, c in f["clips"].items():
        if c["seconds"] <= 0:
            bad.append(f"move '{name}' has no length")
        lost = [b for b in c["bones"] if known and b not in known and b != "Rig"]
        if lost:
            bad.append(f"move '{name}' turns bones this body does not have: {', '.join(lost[:4])}")
    return {**f, "problems": bad, "warnings": warn}
