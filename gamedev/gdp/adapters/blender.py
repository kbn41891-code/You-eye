"""Blender, run without its window. Each job is a script in ../../blender that reads job.json and writes result.json."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from ..errors import BadAsset, NotReady, Temporary
from .ai import clean_prop
from .base import Adapter, Result

FREE = "CC0-1.0"


class Blender(Adapter):
    name = "blender"
    ops = {"prop": "build a prop or a room from a recipe", "character": "build a clothed, rigged person with recorded moves",
           "process": "clean up any model file: size, ground, triangle count, formats",
           "scene": "a picture of everything delivered, laid out as in the game"}

    def program(self) -> str | None:
        return shutil.which(self.settings["program"])

    def status(self) -> dict:
        p = self.program()
        if not p:
            return {"ready": False, "detail": "not found", "fix": "install Blender 4.2 or newer, or set adapters.blender.program (docs/SETUP.md, part 2)"}
        try:
            r = subprocess.run([p, "-b", "--version"], capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired) as e:
            return {"ready": False, "detail": f"does not start: {e}", "fix": "run it once by hand to see why"}
        return {"ready": r.returncode == 0, "detail": (r.stdout.splitlines() or ["?"])[0], "fix": ""}

    def script(self, name: str, job: dict, out: Path) -> dict:
        p = self.program()
        if not p:
            raise NotReady("Blender is not installed here", self.status()["fix"])
        out = out.resolve()
        (out / "result.json").unlink(missing_ok=True)
        (out / "job.json").write_text(json.dumps({**job, "out": str(out)}))
        try:
            r = subprocess.run([p, "-b", "--factory-startup", "--python-exit-code", "3", "-P", str(self.root / "blender" / f"{name}.py"), "--", str(out / "job.json")],
                               capture_output=True, text=True, timeout=self.settings["timeout"])
        except subprocess.TimeoutExpired:
            raise Temporary(f"Blender took longer than {self.settings['timeout']} seconds") from None
        (out / "blender.log").write_text(r.stdout + "\n" + r.stderr)
        if r.returncode or not (out / "result.json").is_file():
            why = [x for x in (r.stderr + r.stdout).splitlines() if "Error" in x or "error" in x]
            raise BadAsset(f"Blender could not finish '{name}': {why[-1].strip() if why else 'no reason given'}", f"read {out / 'blender.log'}")
        return json.loads((out / "result.json").read_text())

    def _result(self, d: dict, kind: str, licence: str) -> Result:
        return Result({k: Path(v) for k, v in d["files"].items()}, d.get("data", {}), kind, licence)

    def do_prop(self, params, out):
        spec = clean_prop(params.get("spec") or params)
        return self._result(self.script("prop", {"spec": spec, "texture": params.get("texture"), "preview": params.get("preview", True)}, out),
                            "environment" if spec["kind"] == "room" else "prop", FREE)

    def do_character(self, params, out):
        body, moves = (self.root / params.get(k, d) for k, d in (("body", "../face-to-face/page/site/body/body.bin"), ("moves", "../face-to-face/page/site/body/moves.bin")))
        for f in (body, moves):
            if not f.is_file():
                raise NotReady(f"{f.name} is missing", "it is part of face-to-face/page/site/body")
        job = {**params, "body": str(body.resolve()), "moves": str(moves.resolve()), "clips": params.get("clips", ["conversation", "walk", "run"])}
        return self._result(self.script("character", job, out), "character", "CC0-1.0 (MakeHuman body); CMU motion capture, free for any use")

    def do_scene(self, params, out):
        lay = json.loads(Path(params["catalogue"]).read_text())
        d = self.script("scene", {**params, "items": lay["items"], "files": params["files"]}, out)
        return Result({k: Path(v) for k, v in d["files"].items()}, d["data"], "picture", "for looking at only")

    def do_process(self, params, out):
        src = Path(params["file"])
        if not src.is_file():
            raise BadAsset(f"{src} does not exist")
        job = {"file": str(src.resolve()), "height": params.get("height"), "max_triangles": params.get("max_triangles", 8000),
               "max_texture": params.get("max_texture", 2048), "preview": params.get("preview", True)}
        if not params.get("licence"):
            raise BadAsset(f"say what licence {src.name} has", "add \"licence\" to the step")
        return self._result(self.script("process", job, out), params.get("kind", "prop"), params["licence"])
