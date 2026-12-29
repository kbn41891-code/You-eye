"""One config for everything: pipeline.json, then pipeline.local.json (this computer only), then GDP_<ADAPTER>_<KEY>."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .errors import PipelineError

ROOT = Path(__file__).resolve().parents[1]


def _merge(a: dict, b: dict) -> dict:
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def _typed(text: str, like):
    if isinstance(like, bool):
        return text.lower() in ("1", "true", "yes")
    if isinstance(like, (int, float)):
        return type(like)(text)
    return text.split(",") if isinstance(like, list) else text


class Config:
    def __init__(self, data: dict, root: Path = ROOT):
        self.data, self.root = data, Path(root)
        for key in ("out", "registry", "limits", "adapters"):
            if key not in data:
                raise PipelineError(f"pipeline.json has no '{key}'")

    @classmethod
    def load(cls, root: Path = ROOT, env=os.environ) -> "Config":
        root = Path(root)
        data = json.loads((root / "pipeline.json").read_text())
        local = root / "pipeline.local.json"
        if local.is_file():
            data = _merge(data, json.loads(local.read_text()))
        for name, part in data["adapters"].items():
            for key, value in part.items():
                text = env.get(f"GDP_{name}_{key}".upper())
                if text is not None:
                    part[key] = _typed(text, value)
        return cls(data, root)

    def adapter(self, name: str) -> dict:
        return self.data["adapters"].get(name, {})

    def path(self, key: str) -> Path:
        return self.root / self.data[key]

    def limits(self, kind: str) -> dict:
        try:
            return self.data["limits"][kind]
        except KeyError:
            raise PipelineError(f"no limits for '{kind}'", f"use one of {', '.join(self.data['limits'])}") from None
