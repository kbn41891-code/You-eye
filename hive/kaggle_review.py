"""Batch reviews on Kaggle's free GPU: observers too big or slow for this machine review finished debates.

One Kaggle job loads the model once (4-bit, the model's own recommended decoding) and writes an observer note for
each recent debate it has not yet reviewed. The hive's full members then judge every note exactly as in a live
debate ("endorse|reject - reason"), and each note is recorded as an observer contribution, so it counts towards
promotion and becomes an apprentice lesson like any other.

Free-only: kaggle_gpu.check refuses if pay-to-scale is on or the weekly free GPU hours are short.

    python -m hive.kaggle_review run microsoft/Phi-4-reasoning [--limit 6] [--hours 2]
    python -m hive.kaggle_review pending microsoft/Phi-4-reasoning
"""
from __future__ import annotations

import argparse
import json
import re
import sys

from . import kaggle_gpu
from .council import OBSERVER_SYSTEM

BATCH_TAG = "BATCH: written after the debate in a Kaggle GPU batch review"

JOB = r"""
import json, os, re, subprocess, sys, time
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers", "accelerate", "bitsandbytes"], check=True)
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
REPO, MAX_TOKENS, ITEMS = %(repo)r, %(max_tokens)d, json.loads(%(items)r)
t0 = time.time()
tok = AutoTokenizer.from_pretrained(REPO)
model = AutoModelForCausalLM.from_pretrained(REPO, device_map="auto", torch_dtype=torch.float16,
    quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16, bnb_4bit_quant_type="nf4"))
gc = model.generation_config
dec = {} if getattr(gc, "do_sample", False) else {"do_sample": False}
notes = []
for it in ITEMS:
    enc = tok.apply_chat_template(it["messages"], add_generation_prompt=True, return_tensors="pt", return_dict=True).to(model.device)
    t = time.time()
    out = model.generate(**enc, max_new_tokens=MAX_TOKENS, **dec)
    new = out[0][enc["input_ids"].shape[1]:]
    raw = tok.decode(new, skip_special_tokens=True)
    note = "" if ("<think>" in raw and "</think>" not in raw) else re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
    notes.append({"question_id": it["question_id"], "note": note, "tokens": len(new), "seconds": round(time.time() - t),
                  "finished": bool(note)})
    json.dump({"notes": notes, "partial": True}, open("result.json", "w"))
json.dump({"notes": notes, "load_and_run_s": round(time.time() - t0), "where": "kaggle T4, 4-bit"}, open("result.json", "w"))
"""


def pending(ledger, model: str, limit: int = 6) -> list[dict]:
    """Recent finished debates (with members' answers) that `model` has not reviewed yet, newest first."""
    from .apprentice import _question
    done = {c.refs[0] for c in ledger.entries("contribution") if c.actor == model and c.refs}
    answers: dict[int, list[str]] = {}
    for c in ledger.entries("contribution"):
        if c.data.get("seat") == "seat" and c.refs:
            answers.setdefault(c.refs[0], []).append(c.body)
    out = []
    for q in sorted(ledger.entries("evidence"), key=lambda e: -e.id):
        if q.title.startswith("Hive question") and q.id not in done and answers.get(q.id):
            out.append({"question_id": q.id, "question": _question(q), "answers": answers[q.id], "final": q.body})
            if len(out) >= limit:
                break
    return out


def messages(item: dict) -> list[dict]:
    """Exactly what a live observer sees."""
    shown = "\n\n".join(f"--- Mind {i + 1} ---\n{a[:1500]}" for i, a in enumerate(item["answers"]))
    return [{"role": "system", "content": OBSERVER_SYSTEM},
            {"role": "user", "content": f"{item['question'][:4000]}\n\nTHE SENIOR MINDS' ANSWERS:\n{shown}"}]


JUDGE_SYSTEM = """You are a full member of the You-eye hive. A trainee observer wrote a note on a finished debate.
Judge the note strictly on its merit: is it correct, specific and useful for the question? Reply with one line:
O1: endorse|reject - <one-sentence reason>"""


def judge(judges, item: dict, note: str) -> dict[str, str]:
    """Each full member's verdict on the note, as in a live debate."""
    user = (f"QUESTION:\n{item['question'][:3000]}\n\nTHE HIVE'S FINAL ANSWER:\n{item['final'][:2500]}\n\n"
            f"OBSERVER NOTE (O1):\n{note[:2500]}")
    out = {}
    for name, prov in judges:
        try:
            text = prov.complete(JUDGE_SYSTEM, user, max_tokens=300).text
        except Exception as e:  # a member that cannot answer gives no verdict; recorded, not invented
            out[name] = f"no verdict ({type(e).__name__})"
            continue
        m = re.search(r"O1\W+(endorse|reject)\w*\W*(.*)", text, re.I)
        out[name] = f"{m.group(1).lower()} - {m.group(2).strip()[:300]}" if m else "no verdict (unparseable reply)"
    return out


def record(ledger, model: str, item: dict, note: str, reviews: dict[str, str]):
    endorsed = sorted(n for n, r in reviews.items() if r.startswith("endorse"))
    lines = "\n".join(f"- {n}: {r}" for n, r in reviews.items()) or "(not reviewed)"
    return ledger.contribution(model, item["question_id"], used=False, endorsed_by=endorsed, seat="observer",
                               detail=f"NOTE:\n{note[:3000]}\n\nREVIEWS BY FULL MEMBERS:\n{lines}\n\n{BATCH_TAG}")


def job_name(model: str) -> str:
    return f"review-{model.split('/')[-1]}"


def run(model: str, ledger, limit: int = 6, max_tokens: int = 3000, max_hours: float = 2.0, judges=None,
        collected: dict | None = None) -> dict:
    """Run a batch on Kaggle, or (collected) judge and record the output of a batch that already ran."""
    items = pending(ledger, model, limit)
    if not items:
        return {"model": model, "reviewed": 0, "why": "no unreviewed debates"}
    if collected is not None:
        res = collected
    else:
        payload = json.dumps([{"question_id": i["question_id"], "messages": messages(i)} for i in items])
        code = JOB % {"repo": model, "max_tokens": max_tokens, "items": payload}
        res = kaggle_gpu.run(job_name(model), code, gpu=True, max_hours=max_hours, ledger=ledger)
    if judges is None:
        from .council import default_minds
        judges = default_minds(3)
    by_id = {i["question_id"]: i for i in items}
    out = {"model": model, "status": res.get("status"), "job": res.get("job"), "reviewed": 0, "unfinished": 0,
           "endorsed": 0, "entries": []}
    notes = (res.get("result") or {}).get("notes", [])
    if not notes:
        out["why"] = "the job returned no notes"
    for n in notes:
        item = by_id.get(n["question_id"])
        if not item:
            continue
        if not n.get("note"):
            out["unfinished"] += 1  # reasoning never closed: no note, nothing recorded as a contribution
            continue
        if n["note"].strip().upper().startswith("NOTHING TO ADD"):
            out.setdefault("nothing_to_add", 0)
            out["nothing_to_add"] += 1
            continue
        reviews = judge(judges, item, n["note"])
        e = record(ledger, model, item, n["note"], reviews)
        out["reviewed"] += 1
        out["endorsed"] += bool(e.data["endorsed_by"])
        out["entries"].append(e.id)
    ledger.add("experiment", f"Kaggle batch review by {model}", division="training", actor="hive.kaggle_review",
               actor_type="system", body=json.dumps(out), refs=out["entries"] + list(by_id),
               data={k: v for k, v in out.items() if k != "entries"})
    from . import seats
    seats.evaluate_all(ledger)
    return out


def collect(model: str) -> dict:
    """Fetch the output of the model's last batch job from Kaggle (no new GPU time)."""
    from .kaggle_gpu import USER, _req, slugify
    slug = slugify(f"youeye-{job_name(model)}")
    status = _req("GET", f"/kernels/status?userName={USER}&kernelSlug={slug}")
    out = _req("GET", f"/kernels/output?userName={USER}&kernelSlug={slug}")
    result = None
    for f in out.get("files", []):
        if f.get("fileName") == "result.json":
            result = json.loads(_req("GET", f["url"], raw=True))
    return {"job": slug, "status": status.get("status"), "result": result}


def main(argv=None) -> int:
    from memory.ledger import default_ledger
    a = argparse.ArgumentParser(prog="python -m hive.kaggle_review")
    sub = a.add_subparsers(dest="cmd", required=True)
    for c in ("run", "pending", "collect"):
        p = sub.add_parser(c)
        p.add_argument("model")
        p.add_argument("--limit", type=int, default=6)
        p.add_argument("--hours", type=float, default=2.0)
        p.add_argument("--max-tokens", type=int, default=3000)
    args = a.parse_args(argv)
    led = default_ledger()
    if args.cmd == "pending":
        print(json.dumps([{"question_id": i["question_id"], "question": i["question"][:100]}
                          for i in pending(led, args.model, args.limit)], indent=1))
        return 0
    collected = collect(args.model) if args.cmd == "collect" else None
    print(json.dumps(run(args.model, led, args.limit, args.max_tokens, args.hours, collected=collected), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
