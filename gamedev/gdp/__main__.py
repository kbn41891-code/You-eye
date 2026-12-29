"""python -m gdp status | run <plan> | check <file.glb> <kind> | assets"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from . import glb
from .config import Config
from .errors import PipelineError
from .run import Runner


def main(a: list[str]) -> int:
    cfg = Config.load()
    if not a or a[0] == "status":
        for n, t in Runner(cfg).tools.items():
            s = t.status()
            print(f"{'ready    ' if s['ready'] else 'not ready'} {n:<8} {s['detail']}" + (f"\n          -> {s['fix']}" if s["fix"] else ""))
            print("          can: " + ", ".join(t.ops))
        return 0
    if a[0] == "run" and len(a) == 2:
        f = Path(a[1]) if a[1].endswith(".json") else cfg.root / "plans" / f"{a[1]}.json"
        if not f.is_file():
            raise PipelineError(f"there is no plan {f.name}", "plans: " + ", ".join(p.stem for p in sorted((cfg.root / 'plans').glob('*.json'))))
        return 0 if Runner(cfg).run(json.loads(f.read_text()))["ok"] else 1
    if a[0] == "check" and len(a) == 3:
        r = glb.check(a[1], a[2], cfg.limits(a[2]))
        print(json.dumps({k: v if k != "clips" else {c: d["seconds"] for c, d in v.items()} for k, v in r.items()}, indent=1))
        return 1 if r["problems"] else 0
    if a[0] == "assets":
        reg = Runner(cfg).registry
        for id, state in reg.verify().items():
            i = reg.items[id]
            print(f"{state:<8} {id:<16} v{i['version']}  {i['kind']:<12} {i['tool']:<18} {i['licence']}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except PipelineError as e:
        print(f"{e}" + (f"\n-> {e.hint}" if e.hint else ""), file=sys.stderr)
        sys.exit(1)
