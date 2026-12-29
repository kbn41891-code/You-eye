"""ComfyUI, over its own web API. A workflow is a file in ../../comfy/workflows; a model is an entry in ../../comfy/models.json."""
from __future__ import annotations

import json
import random
import time
import urllib.parse
import uuid
from pathlib import Path

from ..errors import NotReady, NotSupported, PipelineError, Temporary
from ..http import call
from .base import Adapter, Result


def fill(node, values: dict):
    """Puts values in for "{{name}}". A whole-string match keeps its type, so numbers stay numbers."""
    if isinstance(node, dict):
        return {k: fill(v, values) for k, v in node.items()}
    if isinstance(node, list):
        return [fill(v, values) for v in node]
    if isinstance(node, str) and node.startswith("{{") and node.endswith("}}"):
        if node[2:-2] not in values:
            raise PipelineError(f"the workflow needs a value for '{node[2:-2]}'")
        return values[node[2:-2]]
    return node


class ComfyUI(Adapter):
    name = "comfyui"
    ops = {"image": "run a picture workflow"}

    def _url(self, path: str) -> str:
        return self.settings["url"].rstrip("/") + "/api" + path

    def workflows(self) -> dict:
        return {f.stem: json.loads(f.read_text()) for f in sorted((self.root / "comfy/workflows").glob("*.json"))}

    def models(self) -> dict:
        return json.loads((self.root / "comfy/models.json").read_text())

    def status(self) -> dict:
        try:
            d = call("GET", self._url("/system_stats"), timeout=5).json()
            return {"ready": True, "detail": f"ComfyUI {d['system']['comfyui_version']} on {d['devices'][0]['type']}", "fix": ""}
        except (Temporary, KeyError, IndexError):
            return {"ready": False, "detail": "not running", "fix": "start ComfyUI, or set adapters.comfyui.url (docs/SETUP.md, part 5)"}

    def check(self, flow: dict) -> list[str]:
        """What this ComfyUI lacks for a workflow: nodes and model files."""
        nodes, lack = call("GET", self._url("/object_info"), timeout=60).json(), []
        for n in flow["graph"].values():
            if n["class_type"] not in nodes:
                lack.append(f"the node {n['class_type']}")
        for id in flow.get("models", []):
            m = self.models()[id]
            if m["file"] not in call("GET", self._url("/models/" + m["folder"])).json():
                lack.append(f"the model {m['file']} in models/{m['folder']} ({m['url']}, licence: {m['licence']})")
        return lack

    def do_image(self, params, out):
        if not self.status()["ready"]:
            raise NotReady("ComfyUI is not running", self.status()["fix"])
        name = params.get("workflow", "concept")
        flow = self.workflows().get(name)
        if not flow:
            raise NotSupported(f"there is no workflow '{name}'", f"there are: {', '.join(self.workflows())}")
        lack = self.check(flow)
        if lack:
            raise NotReady(f"ComfyUI is missing {'; '.join(lack)}", "download it into the ComfyUI folder")
        values = {**flow.get("defaults", {}), "seed": random.randrange(2**32), **{k: v for k, v in params.items() if k != "workflow"}}
        for id in flow.get("models", []):
            values.setdefault(f"model_{id}", self.models()[id]["file"])
        a = call("POST", self._url("/prompt"), {"prompt": fill(flow["graph"], values), "client_id": uuid.uuid4().hex})
        if a.status != 200:
            raise PipelineError(f"ComfyUI did not accept '{name}': {str(a.json())[:400]}")
        id, end = a.json()["prompt_id"], time.monotonic() + self.settings["timeout"]
        while True:
            h = call("GET", self._url(f"/history/{id}")).json().get(id)
            if h and (h.get("status") or {}).get("completed") is not None:
                break
            if time.monotonic() > end:
                call("POST", self._url("/interrupt"), {})
                raise Temporary(f"the picture took longer than {self.settings['timeout']} seconds")
            time.sleep(1)
        if not h["status"]["completed"]:
            why = [m[1].get("exception_message", "") for m in h["status"].get("messages", []) if m[0] == "execution_error"]
            raise PipelineError(f"ComfyUI stopped: {(why or ['no reason given'])[0].strip()}")
        files = {}
        for im in [i for o in h["outputs"].values() for i in o.get("images", []) if i.get("type") == "output"]:
            q = urllib.parse.urlencode({k: im[k] for k in ("filename", "subfolder", "type")})
            f = out / f"image{len(files) or ''}.png"
            f.write_bytes(call("GET", self._url("/view?" + q)).body)
            files["image" + (str(len(files)) if files else "")] = f
        if not files:
            raise PipelineError("the workflow made no picture")
        licence = "; ".join(self.models()[m]["licence"] for m in flow.get("models", [])) or "CC0-1.0"
        return Result(files, {"seed": values["seed"], "workflow": name}, "image", licence)
