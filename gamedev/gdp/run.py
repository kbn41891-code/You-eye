"""Runs a plan: steps in order, each by one tool. Finished steps are remembered, busy tools are tried again, and a step can name a fallback."""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path

from . import glb
from .adapters import ADAPTERS
from .adapters.base import Adapter, Result
from .config import Config
from .errors import BadAsset, NeedsApproval, NotReady, NotSupported, PipelineError, Temporary
from .registry import Registry, digest

CHECKED = ("prop", "character", "environment")


class Runner:
    def __init__(self, cfg: Config, adapters: dict[str, Adapter] | None = None, tries: int = 3, sleep=time.sleep, say=print):
        self.cfg, self.tries, self.sleep, self.say = cfg, tries, sleep, say
        self.tools = adapters or {n: a(cfg.adapter(n), cfg.root) for n, a in ADAPTERS.items() if n in cfg.data["adapters"]}
        self.registry = Registry(cfg.path("registry"), cfg.root)

    # ---- values from earlier steps: "${chair.glb}", "${idea.data.spec}"
    def _fill(self, v, done: dict, used: set):
        if isinstance(v, dict):
            return {k: self._fill(x, done, used) for k, x in v.items()}
        if isinstance(v, list):
            return [self._fill(x, done, used) for x in v]
        m = re.fullmatch(r"\$\{([\w-]+)\.([\w.]+)(\??)\}", v) if isinstance(v, str) else None
        if not m:
            return v
        step, want, maybe = m.groups()  # "${wood.image?}" is empty when that step was skipped
        if step not in done:
            if step not in self.names:
                raise PipelineError(f"{v}: no step is called '{step}'")
            if maybe:
                return None
            raise NotReady(f"it needs '{step}', which was skipped")
        used.add(step)
        r = done[step]
        if want.startswith("data."):
            if want[5:] not in r["data"]:
                raise PipelineError(f"step '{step}' gave no '{want[5:]}'")
            return r["data"][want[5:]]
        if want not in r["files"]:
            raise PipelineError(f"step '{step}' made no '{want}' file; it made: {', '.join(r['files'])}")
        return r["files"][want]

    def _once(self, tool: str, op: str, params: dict, out: Path) -> Result:
        if tool not in self.tools:
            raise NotSupported(f"there is no tool called '{tool}'")
        for n in range(1, self.tries + 1):
            try:
                return self.tools[tool].run(op, params, out)
            except Temporary as e:
                if n == self.tries:
                    raise
                self.say(f"    {e}. Trying again ({n + 1} of {self.tries})")
                self.sleep(min(60, 4 * 2 ** n))

    def _key(self, spec: dict, params: dict) -> str:
        h = hashlib.sha256(json.dumps([spec["tool"], spec["op"], params], sort_keys=True).encode())

        def files(v):
            if isinstance(v, dict):
                for k in sorted(v):
                    files(v[k])
            elif isinstance(v, list):
                for x in v:
                    files(x)
            elif isinstance(v, str) and len(v) < 1000 and "\n" not in v and Path(v).is_absolute() and Path(v).is_file():
                h.update(digest(v).encode())
        files(params)
        for script in sorted((self.cfg.root / "blender").glob("*.py")) if spec["tool"] == "blender" else []:
            h.update(script.read_bytes())
        for part in sorted((self.cfg.root / "web").glob("*.*")) if spec["tool"] == "web" else []:
            h.update(part.read_bytes())
        return h.hexdigest()

    def _step(self, id: str, spec: dict, done: dict, out: Path, old: dict) -> dict:
        used: set = set()
        params = self._fill(spec.get("params", {}), done, used)
        if spec["tool"] == "unity" and spec["op"] == "deliver":
            params["assets"] = [{"id": i, "kind": done[i]["kind"], "fbx": done[i]["files"].get("fbx", ""), "facts": done[i].get("facts", {}), "speeds": done[i]["data"].get("speeds", {})}
                                for i in spec.get("params", {}).get("assets") or [i for i, d in done.items() if d["kind"] in CHECKED]]
            used |= {a["id"] for a in params["assets"]}
        key = self._key(spec, params)
        fresh = old.get("key") == key and spec["tool"] != "unity" and all(Path(p).is_file() and digest(p) == s for p, s in old.get("sums", {}).items())
        if fresh:
            return {**old, "state": "kept"}
        t = time.monotonic()
        r = self._once(spec["tool"], spec["op"], params, out)
        facts = {}
        if r.kind in CHECKED:
            if "glb" not in r.files:
                raise BadAsset(f"{id}: a {r.kind} must come with a GLB to check")
            facts = glb.check(r.files["glb"], r.kind, self.cfg.limits(r.kind))
            if facts["problems"]:
                raise BadAsset(f"{id} did not pass: " + "; ".join(facts["problems"]))
        files = {k: str(Path(p).resolve()) for k, p in r.files.items()}
        if r.kind in (*CHECKED, "image", "raw"):
            keep = {k: facts[k] for k in ("triangles", "size", "clips", "warnings") if k in facts}
            if "clips" in keep:
                keep["clips"] = {k: v["seconds"] for k, v in keep["clips"].items()}
            recipe = {k: v if not isinstance(v, str) or not v.startswith(str(self.cfg.root)) else str(Path(v).relative_to(self.cfg.root)) for k, v in params.items()}
            self.registry.add(id, r.files, kind=r.kind, tool=f"{spec['tool']}.{spec['op']}", recipe=recipe, licence=r.licence, parents=used, facts=keep)
        return {"state": "made", "key": key, "tool": spec["tool"], "files": files, "data": r.data, "kind": r.kind, "facts": facts,
                "sums": {p: digest(p) for p in files.values()}, "seconds": round(time.monotonic() - t, 1)}

    def run(self, plan: dict) -> dict:
        ids = [s["id"] for s in plan["steps"]]
        if len(set(ids)) != len(ids):
            raise PipelineError("two steps have the same id")
        self.names = set(ids)
        base = self.cfg.path("out") / plan["name"]
        base.mkdir(parents=True, exist_ok=True)
        memory = base / "state.json"
        before = json.loads(memory.read_text()) if memory.is_file() else {}
        done, report = {}, []
        for s in plan["steps"]:
            back = s.get("fallback", [])  # one, or a list to go through in order
            id, tries, failed, line = s["id"], [s, *(back if isinstance(back, list) else [back])], [], None
            for n, spec in enumerate(tries):
                try:
                    done[id] = self._step(id, spec, done, base / id, before.get(id, {}))
                    line = {"step": id, "tool": spec["tool"], "state": done[id]["state"] + (" by the fallback" if n else ""), "seconds": done[id].get("seconds", 0)}
                    break
                except PipelineError as e:
                    failed.append({"tool": spec["tool"], "error": type(e).__name__, "why": str(e), "do": e.hint})
                    # a fallback stands in for a tool that is missing, busy, paid or does not do this. A broken recipe is reported instead
                    if n + 1 < len(tries) and not isinstance(e, (NotReady, NotSupported, NeedsApproval, Temporary, BadAsset)):
                        break
            line = line or {"step": id, "tool": s["tool"], "state": "skipped" if s.get("optional") else "failed", "seconds": 0}
            line["problems"] = failed
            report.append(line)
            self.say(f"  {line['state']:<20} {id}  ({line['tool']}, {line['seconds']} s)" + "".join(f"\n      {f['tool']}: {f['why']}" + (f"\n      -> {f['do']}" if f["do"] else "") for f in failed))
            memory.write_text(json.dumps({**before, **done}, indent=1))
            if line["state"] == "failed":
                break
        ok = all(r["state"] != "failed" for r in report) and len(report) == len(plan["steps"])
        result = {"plan": plan["name"], "ok": ok, "steps": report}
        (base / "report.json").write_text(json.dumps(result, indent=1))
        return result
