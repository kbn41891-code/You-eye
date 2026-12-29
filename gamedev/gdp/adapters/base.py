from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ..errors import NotSupported


@dataclass
class Result:
    """What a step made. files: name -> path. data: anything the next step may want."""
    files: dict[str, Path] = field(default_factory=dict)
    data: dict = field(default_factory=dict)
    kind: str = "file"
    licence: str = ""


class Adapter:
    """Every tool looks like this from outside.

    ops      name of each thing it can do -> one line about it
    status() is it usable right now? {"ready": bool, "detail": str, "fix": str}. Must not raise, and must not cost money.
    run()    do one thing and return a Result, or raise one of the errors in gdp/errors.py
    """
    name = "adapter"
    ops: dict[str, str] = {}

    def __init__(self, settings: dict, root: Path):
        self.settings, self.root = settings, Path(root)

    def status(self) -> dict:
        raise NotImplementedError

    def run(self, op: str, params: dict, out: Path) -> Result:
        if op not in self.ops:
            raise NotSupported(f"{self.name} can't do '{op}'", f"it can do: {', '.join(self.ops)}")
        out.mkdir(parents=True, exist_ok=True)
        return getattr(self, "do_" + op)(params, out)
