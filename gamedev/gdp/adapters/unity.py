"""Unity, in batch mode. Putting assets in its folder works without Unity; importing and building need it installed and signed in."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from ..content import catalogue
from ..errors import BadAsset, NotReady, Temporary
from .base import Adapter, Result

TARGETS = {"android": "Builds/game.apk", "windows": "Builds/windows/game.exe", "linux": "Builds/linux/game.x86_64", "mac": "Builds/game.app"}


class Unity(Adapter):
    name = "unity"
    ops = {"deliver": "put checked assets and the content list in the Unity project", "import": "let Unity import them and make the scene",
           "test": "run the Unity tests", "build": "make the game for android, windows, linux or mac"}

    @property
    def project(self) -> Path:
        return self.root / self.settings["project"]

    def program(self) -> str | None:
        p = self.settings.get("program")
        return shutil.which(p) if p else None

    def status(self) -> dict:
        p = self.program()
        return {"ready": bool(p), "detail": p or "the editor is not installed (deliver still works)", "fix": "" if p else "install Unity and set adapters.unity.program (docs/SETUP.md, part 3)"}

    def do_deliver(self, params, out):
        """params.assets: [{id, kind, fbx, facts}]"""
        into = self.project / "Assets/Pipeline/Incoming"
        shutil.rmtree(into, ignore_errors=True)
        into.mkdir(parents=True)
        listed = []
        for a in params["assets"]:
            f = Path(a["fbx"])
            if not f.is_file():
                raise BadAsset(f"{a['id']} has no FBX for Unity")
            shutil.copyfile(f, into / f"{a['id']}.fbx")
            listed.append({"id": a["id"], "kind": a["kind"], "clips": sorted(a.get("facts", {}).get("clips", {})),
                           "walk": a.get("speeds", {}).get("walk", 0), "run": a.get("speeds", {}).get("run", 0)})
        pack = catalogue(self.root / "content", {a["id"]: a["kind"] for a in listed})
        (into / "assets.json").write_text(json.dumps({"assets": listed}, indent=1))
        (into / "catalogue.json").write_text(json.dumps(pack, indent=1))
        return Result({"assets": into / "assets.json", "catalogue": into / "catalogue.json"}, {"count": len(listed)}, "delivery", "see the registry")

    def batch(self, out: Path, *args: str) -> str:
        p = self.program()
        if not p:
            raise NotReady("Unity is not installed here", self.status()["fix"])
        log = out / "unity.log"
        try:
            r = subprocess.run([p, "-batchmode", "-nographics", "-projectPath", str(self.project), "-logFile", str(log), *args], timeout=self.settings["timeout"])
        except subprocess.TimeoutExpired:
            raise Temporary("Unity took too long") from None
        text = log.read_text(errors="replace") if log.is_file() else ""
        if r.returncode:
            if "license" in text.lower() and "No valid Unity" in text:
                raise NotReady("Unity has no licence on this computer", "open Unity Hub once and sign in")
            why = [x for x in text.splitlines() if "error CS" in x or x.startswith("PIPELINE_ERROR")]
            raise BadAsset(f"Unity stopped: {why[0] if why else 'code ' + str(r.returncode)}", f"read {log}")
        return text

    def do_import(self, params, out):
        self.batch(out, "-quit", "-executeMethod", "Pipeline.EditorTools.PipelineBuild.Import")
        return Result({"log": out / "unity.log"}, {}, "report", "none")

    def do_test(self, params, out):
        self.batch(out, "-runTests", "-testPlatform", params.get("platform", "EditMode"), "-testResults", str((out / "tests.xml").resolve()))
        return Result({"report": out / "tests.xml"}, {}, "report", "none")

    def do_build(self, params, out):
        t = params.get("target", "android")
        if t not in TARGETS:
            raise BadAsset(f"unknown target '{t}'", f"use {', '.join(TARGETS)}")
        self.batch(out, "-quit", "-executeMethod", "Pipeline.EditorTools.PipelineBuild.Build", "-pipelineTarget", t, "-pipelineOut", TARGETS[t])
        f = self.project / TARGETS[t]
        if not f.exists():
            raise BadAsset("Unity finished but there is no game file", f"read {out / 'unity.log'}")
        return Result({"game": f} if f.is_file() else {"log": out / "unity.log"}, {"target": t}, "game", "see the registry")
