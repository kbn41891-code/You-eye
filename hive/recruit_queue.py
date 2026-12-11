"""Work through registry/recruitment/queue.json one model at a time (Kaggle runs one GPU job at a time).

    python -m hive.recruit_queue next     # test the first untested item and record it (pass = full seat)
    python -m hive.recruit_queue status
    python -m hive.recruit_queue loop     # continuous: keep testing while GPU hours last, refill from discovery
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
    if not r.get("passed") and not it.get("gguf") and too_big(r.get("summary") or ""):
        retry = larger_route(it)
        led.add("note", f"Too big for the first route: {it['repo']}" + (f"; retrying as {retry}" if retry else
                "; no GGUF build found, waiting for bigger hardware"), division="training",
                actor="hive.recruit_queue", actor_type="system",
                body="Creator, 2026-12-11: never reject a model just because it is bigger than our system; find a way.")
    return {"repo": it["repo"], "kind": it["kind"], "passed": r.get("passed"), "summary": r.get("summary"),
            "seat": led.seats().get(it["repo"])}


TOO_BIG = ("out of memory", "dispatched on the cpu", "not enough gpu", "cuda error: out", "too big")


def too_big(summary: str) -> bool:
    return any(k in summary.lower() for k in TOO_BIG)


def larger_route(it: dict) -> str | None:
    """A model that did not fit loaded whole on the GPUs gets a second route: a GGUF build run with llama.cpp,
    which splits layers across both GPUs and can spill the rest to the 29 GB of RAM. Returns the GGUF repo queued,
    or None (then the model waits in hardware_wanted until the hive finds bigger hardware)."""
    from huggingface_hub import HfApi
    name = it["repo"].split("/")[-1]
    found = None
    try:
        for pub in ("unsloth", "bartowski", "mradermacher"):
            ids = [m.id for m in HfApi().list_models(author=pub, search=name, limit=10)]
            if f"{pub}/{name}-GGUF" in ids:
                found = f"{pub}/{name}-GGUF"
                break
    except Exception:   # noqa: BLE001 - no network: the model waits for hardware instead of being dropped
        found = None
    q = json.loads(QUEUE.read_text())
    for i in q["items"]:
        if i["repo"] == it["repo"]:
            if found:
                i["gguf"] = found
                i["note"] = f"retry as {found}: the first route ran out of GPU memory"
            else:
                i["hardware_wanted"] = "more GPU memory than 2x T4 (30 GB)"
    QUEUE.write_text(json.dumps(q, indent=1))
    return found


AUTO_KINDS = {"reasoning": "text", "vision": "vision"}


def refill(max_add: int = 4, max_gb_4bit: float = 24.0, min_downloads: int = 500) -> list[str]:
    """Queue the most promising discovered models not tried yet: class A (open licence, not gated), text or vision,
    fits the two Kaggle T4s at 4-bit, used by others (downloads), newest first. Duplicates are skipped at try-out."""
    import re

    from .recruit import load
    data = load()
    acts = data.get("activations", {})
    q = json.loads(QUEUE.read_text())
    have = {i["repo"] for i in q["items"]} | set(acts)

    def gb(x):
        m = re.search(r"~([\d.]+) GB at 4-bit", x.get("hardware") or "")
        return float(m.group(1)) if m else None
    pool = [x for x in data.get("models", []) + data.get("discovered", [])
            if x.get("class") == "A" and x.get("category") in AUTO_KINDS and x.get("repo") not in have
            and gb(x) is not None and gb(x) <= max_gb_4bit and (x.get("downloads") or 0) >= min_downloads]
    pool.sort(key=lambda x: x.get("updated") or "", reverse=True)
    added = []
    for x in pool[:max_add]:
        q["items"].append({"repo": x["repo"], "kind": AUTO_KINDS[x["category"]], "why": f"auto-queued: {x['category']},"
                           f" {x.get('params_b')}B, {x.get('downloads')} downloads, updated {x.get('updated')}",
                           "added": "auto (recruit_queue.refill)"})
        added.append(x["repo"])
    if added:
        QUEUE.write_text(json.dumps(q, indent=1))
    return added


def loop(hours: float = 2.5, max_items: int = 20) -> list[dict]:
    """Continuous try-outs (creator, 2026-12-11): test the next model while the Kaggle GPU quota lasts; when the
    queue is empty, discover new models and refill it. Stops when the quota or the candidates run out."""
    from . import kaggle_gpu
    from .recruit import discover
    done = []
    for _ in range(max_items):
        left = (kaggle_gpu.quota() or {}).get("gpu_hours_left")
        if left is not None and left < hours:
            done.append({"stopped": f"only {left} GPU hours left"})
            break
        if not [it for it in status() if not it["tested"]] and not refill():
            discover(max_new=25, activate_n=0)
            if not refill():
                done.append({"stopped": "no promising untested models found"})
                break
        r = next_item(hours)
        if r is None:
            continue
        done.append(r)
        print(json.dumps(r), flush=True)
    return done


if __name__ == "__main__":
    if sys.argv[1:] == ["status"]:
        print(json.dumps(status(), indent=1))
    elif sys.argv[1:] == ["refill"]:
        print(json.dumps(refill(), indent=1))
    elif sys.argv[1:] == ["loop"]:
        print(json.dumps(loop(), indent=1))
    else:
        print(json.dumps(next_item(), indent=1))
