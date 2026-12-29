"""The thinking part. Claude is first in line; any provider from hive/providers.py can take its place through the config."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from ..errors import BadAsset, NeedsApproval, NotReady
from .base import Adapter, Result

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # hive already had this part, so it is used, not copied
from hive.providers import Agent, Budget, BudgetExceeded, ProviderError, extract_json, make_provider  # noqa: E402

FREE = ("groq", "gemini", "cerebras", "ollama", "llamacpp")  # free tiers and local programs; the rest needs allow_paid
PROP = """You design simple game props. Answer with one JSON object only, no other words:
{"kind":"crate|table|barrel|shelf|stool","size":[width,height,depth in metres],"colour":"#rrggbb","trim":"#rrggbb"}
Pick the closest kind. Sizes must be real-life sizes."""


class AI(Adapter):
    name = "ai"
    ops = {"ask": "answer a question in words", "design_prop": "turn words into a prop recipe that Blender can build"}

    def __init__(self, settings, root, make=make_provider):
        super().__init__(settings, root)
        self.make = make
        self.budget = Budget(max_usd=settings.get("max_usd", 1.0), max_tokens=settings.get("max_tokens", 60000))

    def _free(self, spec: str) -> bool:
        kind, _, model = spec.partition(":")
        return kind in FREE or (kind == "openrouter" and (not model or model.endswith(":free")))

    def status(self) -> dict:
        use = [p for p in self.settings["providers"] if self.settings.get("allow_paid") or self._free(p)]
        return {"ready": bool(use), "detail": "in order: " + (", ".join(use) or "none") + " (not called by this check)",
                "fix": "" if use else "add a provider to adapters.ai.providers"}

    def _ask(self, system: str, user: str, good) -> tuple[object, str]:
        said = []
        for spec in self.settings["providers"]:
            if not self._free(spec) and not self.settings.get("allow_paid"):
                said.append(f"{spec}: costs money, and allow_paid is off")
                continue
            try:
                p = self.make(spec)
                r = Agent(spec, p).ask(self.budget, system, user, role="gamedev", max_tokens=1500)
                return good(r.text), spec
            except BudgetExceeded as e:
                raise NeedsApproval(str(e), "raise adapters.ai.max_usd or max_tokens") from None
            except (ProviderError, ImportError, BadAsset) as e:
                said.append(f"{spec}: {e}")
        raise NotReady("no AI provider answered. " + " | ".join(said), "see docs/SETUP.md, part 1")

    def do_ask(self, params, out):
        text, who = self._ask(params.get("system", "You help build a video game. Be brief."), params["prompt"], str)
        f = out / "answer.txt"
        f.write_text(text)
        return Result({"text": f}, {"text": text, "provider": who}, "text", "written for this project")

    def do_design_prop(self, params, out):
        def good(text):
            try:
                return clean_prop(extract_json(text))
            except ProviderError as e:
                raise BadAsset(str(e)) from None
        spec, who = self._ask(PROP, params["prompt"], good)
        f = out / "prop.json"
        f.write_text(json.dumps(spec, indent=1))
        return Result({"spec": f}, {"spec": spec, "provider": who}, "recipe", "written for this project")


KINDS = ("crate", "table", "barrel", "computer", "shelf", "stool", "radio", "room")


def clean_prop(d) -> dict:
    """An AI's answer is never trusted: only known kinds, sane sizes and real colours get through."""
    import re
    if not isinstance(d, dict) or d.get("kind") not in KINDS:
        raise BadAsset(f"unknown prop kind {d.get('kind') if isinstance(d, dict) else d!r}")
    try:
        size = [float(x) for x in d["size"]]
    except (KeyError, TypeError, ValueError):
        raise BadAsset("the size must be three numbers") from None
    if len(size) != 3 or not all(.02 <= x <= 40 for x in size):
        raise BadAsset(f"{size} is not a sane size in metres")
    c = {k: d.get(k) or v for k, v in (("colour", "#8a6242"), ("trim", "#4a4a4f"))}
    if not all(isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v) for v in c.values()):
        raise BadAsset("colours must look like #8a6242")
    return {"kind": d["kind"], "size": size, **c}
