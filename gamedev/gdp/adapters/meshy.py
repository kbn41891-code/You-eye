"""Meshy API v2 (https://docs.meshy.ai/api/v2). Costs credits, so it does nothing until allow_paid is on."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import time
from pathlib import Path

from ..errors import NeedsApproval, NotReady, NotSupported, PipelineError, Temporary
from ..http import call
from .base import Adapter, Result

class Lost(PipelineError):
    """An order was sent and no answer came back. Not retried: it could be charged twice."""


LICENCE = "Meshy output: the terms of your Meshy plan apply"


class Meshy(Adapter):
    name = "meshy"
    ops = {"text_to_3d": "a model from words", "image_to_3d": "a model from a picture"}
    spent = 0

    def __init__(self, settings, root, env=os.environ, sleep=time.sleep):
        super().__init__(settings, root)
        self.key, self.sleep = env.get(settings["key_env"], ""), sleep

    def _call(self, method, path, data=None):
        try:
            a = call(method, self.settings["url"].rstrip("/") + path, data, {"Authorization": f"Bearer {self.key}"})
        except Temporary as e:
            raise (Lost if method == "POST" else Temporary)(str(e)) from None
        if a.status < 300:
            return a
        said = a.json()
        msg = said.get("message") or str(said)[:200]
        code = str(said.get("code") or "")
        if a.status == 401:
            raise NotReady("Meshy did not accept the key", "make a new one at https://www.meshy.ai/developers/keys")
        if a.status == 402:
            raise NeedsApproval(f"Meshy has no credits left: {msg}", "add credits on meshy.ai")
        if a.status in (429, 503) or (a.status >= 500 and method == "GET"):
            raise Temporary(f"Meshy is busy ({a.status} {code}): {msg}")
        if a.status >= 500:
            raise Lost(f"Meshy had a fault ({a.status})")
        # 400 covers wrong settings and requests its rules turn down. Neither is sent again or reworded
        raise NotSupported(f"Meshy turned this down ({a.status} {code}): {msg}")

    def status(self) -> dict:
        if not self.key:
            return {"ready": False, "detail": "no key", "fix": f"set {self.settings['key_env']} (docs/SETUP.md, part 4)"}
        try:
            left = self._call("GET", "/v2/balance").json().get("balance")
        except PipelineError as e:
            return {"ready": False, "detail": str(e), "fix": e.hint}
        ok = bool(self.settings.get("allow_paid"))
        return {"ready": ok, "detail": f"{left} credits left", "fix": "" if ok else "set adapters.meshy.allow_paid to true when you agree to spend credits"}

    def _make(self, path: str, body: dict, out: Path) -> Result:
        if not self.key:
            raise NotReady("there is no Meshy key", self.status()["fix"])
        if not self.settings.get("allow_paid"):
            raise NeedsApproval("Meshy costs credits, and allow_paid is off", "set adapters.meshy.allow_paid to true in pipeline.json")
        if self.spent >= self.settings["max_credits"]:
            raise NeedsApproval(f"this run already used {self.spent} credits", "raise adapters.meshy.max_credits")
        # a paid task is written down at once, so stopping half way never means paying twice
        note, want = out / "task.json", hashlib.sha256(json.dumps([path, body], sort_keys=True).encode()).hexdigest()
        old = json.loads(note.read_text()) if note.is_file() else {}
        if old.get("want") == want:
            id = old["id"]
        else:
            try:
                task = self._call("POST", path, body).json()
            except Lost:
                raise PipelineError("the connection dropped while ordering a model, so it may or may not have started",
                                    "look at your tasks on meshy.ai before running this again") from None
            id = task.get("id") or task.get("result")
            note.write_text(json.dumps({"id": id, "want": want}))
        end = time.monotonic() + self.settings["timeout"]
        while True:
            try:
                a = self._call("GET", f"/v2/tasks/{id}")
                task, wait = a.json(), float(a.headers.get("Retry-After") or 5)
            except Temporary:
                task, wait = {"status": "PENDING"}, 10
            if task["status"] not in ("PENDING", "IN_PROGRESS"):
                break
            if time.monotonic() > end:
                raise PipelineError(f"Meshy task {id} is still running", "run the plan again later; it carries on with the same task")
            self.sleep(wait)
        if task["status"] != "SUCCEEDED":
            note.unlink()
        self.spent += task.get("consumed_credits") or 0
        if task["status"] != "SUCCEEDED":
            err = task.get("task_error") or {}
            kind = Temporary if err.get("type") in ("timeout", "service_unavailable", "server_error") else NotSupported
            raise kind(f"Meshy task {id} {task['status'].lower()}: {err.get('message') or 'no reason given'}")
        links = task["output"].get("model_urls") or {}
        if not links.get("glb"):
            raise PipelineError(f"Meshy task {id} finished without a GLB")
        f = out / "meshy.glb"
        a = call("GET", links["glb"], timeout=300)
        if a.status != 200:
            raise Temporary(f"the model could not be downloaded ({a.status})")
        f.write_bytes(a.body)
        return Result({"glb": f}, {"task": id, "credits": task.get("consumed_credits"), "licence": LICENCE}, "raw", LICENCE)

    def _body(self, p: dict) -> dict:
        body = {k: p[k] for k in ("ai_model", "target_polycount", "pose_mode", "should_remesh", "topology") if k in p}
        if p.get("texture", True):
            body["texture_model"] = p.get("texture_model", "meshy-7")
        else:
            body["should_texture"] = False
        return body

    def do_text_to_3d(self, params, out):
        if len(params["prompt"]) > 800:
            raise NotSupported("Meshy takes at most 800 letters")
        return self._make("/v2/text-to-3d", {"prompt": params["prompt"], **self._body(params)}, out)

    def do_image_to_3d(self, params, out):
        f = Path(params["file"])
        kind = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg"}.get(f.suffix.lower())
        if not kind:
            raise NotSupported("Meshy needs a PNG or JPG picture")
        url = f"data:image/{kind};base64,{base64.b64encode(f.read_bytes()).decode()}"
        return self._make("/v2/image-to-3d", {"image_url": url, **self._body(params)}, out)
