"""Work through registry/recruitment/queue.json one model at a time (Kaggle runs one GPU job at a time).

    python -m hive.recruit_queue next     # test the first untested item and record it (pass = full seat)
    python -m hive.recruit_queue status
A model counts as tested once registry/verification/recruits-latest.json has a strict activation for it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE = ROOT / "registry" / "recruitment" / "queue.json"


def status() -> list[dict]:
    from .recruit import load
    acts = load().get("activations", {})
    def tested(it):
        a = acts.get(it["repo"], {})
        return bool(a.get("strict")) and (not it.get("gguf") or a.get("gguf_repo") == f"kaggle-gguf:{it['gguf']}")
    return [{**it, "tested": tested(it),
             "result": acts.get(it["repo"], {}).get("summary")} for it in json.loads(QUEUE.read_text())["items"]]


def next_item(hours: float = 2.5) -> dict | None:
    from memory.ledger import default_ledger
    from . import kaggle_gpu
    from .recruit import load
    acts = load().get("activations", {})
    # backups run only if the first choice failed (creator: no duplicate models)
    todo = [it for it in status() if not it["tested"]
            and not (it.get("only_if_failed") and acts.get(it["only_if_failed"], {}).get("passed", True))]
    if not todo:
        return None
    it = todo[0]
    led = default_ledger()
    if it.get("gguf"):
        r = kaggle_gpu.activate_gguf(it["repo"], it["gguf"], 4096, hours, ledger=led)
    elif it["kind"] == "text":
        r = kaggle_gpu.activate(it["repo"], 4096, hours, ledger=led)
    else:
        r = kaggle_gpu.activate_kind(it["repo"], it["kind"], hours, ledger=led)
    return {"repo": it["repo"], "kind": it["kind"], "passed": r.get("passed"), "summary": r.get("summary"),
            "seat": led.seats().get(it["repo"])}


if __name__ == "__main__":
    if sys.argv[1:] == ["status"]:
        print(json.dumps(status(), indent=1))
    else:
        print(json.dumps(next_item(), indent=1))
