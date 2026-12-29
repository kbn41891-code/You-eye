"""What every asset is, where it came from, what it was made from, and its licence. Plain JSON, so git tracks changes."""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path

from .errors import BadAsset


def digest(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class Registry:
    def __init__(self, path: Path, root: Path):
        self.path, self.root = Path(path), Path(root)
        self.items = json.loads(self.path.read_text()) if self.path.is_file() else {}

    def add(self, id: str, files: dict, *, kind: str, tool: str, recipe: dict, licence: str, parents=(), facts=None) -> dict:
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", id):
            raise BadAsset(f"'{id}' can't be an asset name: use small letters, digits, - and _")
        if not licence:
            raise BadAsset(f"{id} has no licence written down")
        new = {k: {"path": os.path.relpath(p, self.root), "sha256": digest(p)} for k, p in files.items()}
        old = self.items.get(id)
        same = old and {k: v["sha256"] for k, v in old["files"].items()} == {k: v["sha256"] for k, v in new.items()}
        version = old["version"] if same else (old["version"] + 1 if old else 1)
        self.items[id] = {"kind": kind, "version": version, "files": new, "tool": tool, "recipe": recipe, "licence": licence,
                          "parents": sorted(parents), "facts": facts or {}, "made": old["made"] if same else time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        self.save()
        return self.items[id]

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.items, indent=1, sort_keys=True) + "\n")
        tmp.replace(self.path)

    def verify(self) -> dict[str, str]:
        """id -> 'ok', 'missing' (rebuild it) or 'changed' (edited by hand since)."""
        out = {}
        for id, a in self.items.items():
            state = "ok"
            for f in a["files"].values():
                p = self.root / f["path"]
                state = "missing" if not p.is_file() else state if digest(p) == f["sha256"] else "changed"
                if state != "ok":
                    break
            out[id] = state
        return out
