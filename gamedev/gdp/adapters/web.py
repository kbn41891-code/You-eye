"""The same delivery as a page that plays in any browser, phones included. Needs Node; no editor, licence or sign-in."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from ..errors import BadAsset, NotReady
from .base import Adapter, Result


class Web(Adapter):
    name = "web"
    ops = {"build": "the game as one page for a browser"}

    def status(self) -> dict:
        if not shutil.which("node"):
            return {"ready": False, "detail": "Node is not installed", "fix": "get it from https://nodejs.org"}
        ok = (self.root / "web/node_modules/three").is_dir()
        return {"ready": ok, "detail": "ready to pack" if ok else "its parts are not installed", "fix": "" if ok else "run: npm install  in gamedev/web"}

    def do_build(self, params, out):
        s = self.status()
        if not s["ready"]:
            raise NotReady(s["detail"], s["fix"])
        lay = json.loads(Path(params["catalogue"]).read_text())
        kit = json.loads(Path(params["assets"]).read_text())["assets"]
        page, job = (out / "game.html").resolve(), (out / "job.json").resolve()
        job.write_text(json.dumps({"out": str(page), "models": params["files"], "data": {"items": lay["items"], "assets": kit}}))
        r = subprocess.run(["node", str(self.root / "web/build.mjs"), str(job)], capture_output=True, text=True, timeout=self.settings["timeout"])
        if r.returncode:
            raise BadAsset(f"the page could not be packed: {r.stderr.strip()[-300:]}")
        return Result({"game": page}, {}, "game", "see the registry")
