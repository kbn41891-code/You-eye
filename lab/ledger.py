"""Reproducible record of predictions and their validation (Experimental Validation Engine).

Append-only JSONL. Each record carries the experiment spec, its hash, the code version (git commit), the
predictions and, once someone measures, the comparison. `model_errors` summarises how each model has fared
against reality, which is the only place a model's track record comes from.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import time
from pathlib import Path

LEDGER = Path(__file__).resolve().parent.parent / "registry" / "lab-ledger" / "ledger.jsonl"


def _commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              cwd=LEDGER.parent.parent.parent, timeout=5).stdout.strip()
    except Exception:
        return "unknown"


def spec_hash(spec: dict) -> str:
    return hashlib.sha256(json.dumps(spec, sort_keys=True, default=str).encode()).hexdigest()[:16]


def append(kind: str, spec: dict, payload: dict, path: Path = LEDGER) -> dict:
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "kind": kind, "spec_hash": spec_hash(spec),
           "code": _commit(), "experiment": spec.get("name", ""), **payload}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(rec, default=float) + "\n")
    return rec


def read(path: Path = LEDGER) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def model_errors(path: Path = LEDGER) -> dict[str, dict]:
    """Per model: number of validations, mean |z|, count by verdict."""
    out: dict[str, dict] = {}
    for rec in read(path):
        for v in rec.get("validation", []):
            d = out.setdefault(v["model"], {"n": 0, "sum_abs_z": 0.0, "consistent": 0, "tension": 0,
                                            "contradiction": 0})
            d["n"] += 1
            d["sum_abs_z"] += abs(v["z"])
            d[v["verdict"]] += 1
    for d in out.values():
        d["mean_abs_z"] = d.pop("sum_abs_z") / d["n"]
    return out
