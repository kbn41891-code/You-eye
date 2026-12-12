"""HIVE Experimental Intelligence lab (specs/04-hive-experimental-intelligence.md).

  python -m lab models                                   list models, grouped by the question they answer
  python -m lab run lab/experiments/tennis_ball.yaml     full report (markdown) + ledger record
  python -m lab validate lab/experiments/x.yaml range=41.2+-0.8:m [--source "tape, 5 throws"]
  python -m lab track                                    each model's record against real measurements
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

from . import engine, ledger, report
from .models import MODELS

REPORTS = Path(__file__).resolve().parent.parent / "docs" / "lab" / "simulations"


def _run(spec: dict, measured: dict | None = None) -> tuple[str, dict]:
    res = engine.run(spec.get("model") or spec["question"], spec["inputs"])
    rows = opt = None
    best = res.best
    if spec.get("sweep") and best:
        sw = spec["sweep"]
        n = int(sw.get("steps", 8))
        vals = [sw["from"] + (sw["to"] - sw["from"]) * i / (n - 1) for i in range(n)]
        rows = engine.sweep(best, spec["inputs"], sw["input"], vals, sw.get("unit"), sw.get("outputs"))
    if spec.get("optimize") and best:
        o = spec["optimize"]
        opt = engine.optimize(best, spec["inputs"], o["input"], o["output"], o["lo"], o["hi"], o.get("unit"),
                              o.get("goal", "max")) | {"model": best}
    measured = measured or spec.get("measured")
    val = engine.compare(res, measured) if measured else None
    md = report.render(spec, res, rows, opt, val)
    rec = ledger.append("validation" if val else "prediction", spec,
                        {"best": best, "predictions": {m.model: {k: [v["value"], v.get("std_mc")] for k, v in
                                                                  m.outputs.items()} for m in res.models if m.ran},
                         "optimum": opt, "validation": val or []})
    return md, rec


def main(argv=None) -> int:
    a = sys.argv[1:] if argv is None else argv
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if a[0] == "models":
        for q in sorted({m.question for m in MODELS.values()}):
            print(q)
            for m in MODELS.values():
                if m.question == q:
                    print(f"  {m.key:28} {m.domain:18} {m.title}")
        return 0
    if a[0] == "track":
        print(json.dumps(ledger.model_errors(), indent=1))
        return 0
    if a[0] in ("run", "validate"):
        path = Path(a[1])
        spec = yaml.safe_load(path.read_text())
        measured = None
        if a[0] == "validate":
            src = a[a.index("--source") + 1] if "--source" in a else "measured by the creator"
            measured = {}
            for item in a[2:]:
                m = re.fullmatch(r"(\w+)=([-\d.eE+]+)\+-([\d.eE+]+):(\S+)", item)
                if m:
                    measured[m[1]] = {"value": float(m[2]), "unc": float(m[3]), "unit": m[4], "source": src}
            if not measured:
                print("give measurements as name=value+-unc:unit, e.g. range=41.2+-0.8:m")
                return 2
        md, rec = _run(spec, measured)
        REPORTS.mkdir(parents=True, exist_ok=True)
        out = REPORTS / f"{path.stem}.md"
        out.write_text(md)
        print(md)
        print(f"report: {out}\nledger: {rec['kind']} {rec['spec_hash']}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
