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


def base_models(repo: str) -> set[str]:
    """The repo and the model(s) it was made from (its card's base_model), so copies are recognised."""
    import os
    os.environ.setdefault("HF_TOKEN", "proxy-injected")
    out = {repo.lower()}
    try:
        from huggingface_hub import HfApi
        bm = (HfApi().model_info(repo).card_data or {}).get("base_model") or []
        out |= {b.lower() for b in ([bm] if isinstance(bm, str) else bm)}
    except Exception:
        pass
    return out


def same_model_as_member(repo: str, ledger) -> str | None:
    """A current member that is the same model as `repo` (same repo, or one is a copy/quantization of the other)."""
    mine = base_models(repo)
    for member in ledger.seats():
        if "/" in member and (member.lower() in mine or repo.lower() in base_models(member)):
            return member
    return None


def next_item(hours: float = 2.5) -> dict | None:
    from memory.ledger import default_ledger

    from . import kaggle_gpu
    todo = [it for it in status() if not it["tested"]]
    led0 = default_ledger()
    while todo and (dup := same_model_as_member(todo[0]["repo"], led0)):
        skipped = todo.pop(0)
        led0.add("note", f"Not recruited: {skipped['repo']} is the same model as member {dup}", division="training",
                 actor="hive.recruit_queue", actor_type="system", body="Creator: never the same model twice.")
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
