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
from .fit import READ_SYSTEM

BATCH_TAG = "BATCH: written after the debate in a Kaggle GPU batch review"

JOB = r"""
# Batch review on Kaggle's GPU. Every answer is read in full: in one prompt when it all fits the model's context,
# otherwise each answer (in parts if needed) is read separately for findings, and the note is written from them.
import json, os, re, subprocess, sys, time
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers", "accelerate", "bitsandbytes"], check=True)
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
REPO, MAX_TOKENS, ITEMS, READ_SYSTEM = %(repo)r, %(max_tokens)d, json.loads(%(items)r), %(read_system)r
t0 = time.time()
tok = AutoTokenizer.from_pretrained(REPO)
model = AutoModelForCausalLM.from_pretrained(REPO, device_map="auto", torch_dtype=torch.float16,
    quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16, bnb_4bit_quant_type="nf4"))
CTX = getattr(model.config, "max_position_embeddings", 8192)
gcfg = model.generation_config
dec = {} if getattr(gcfg, "do_sample", False) else {"do_sample": False}
# Some templates (Phi-4-reasoning) always insert their own system prompt and drop ours: then our instructions go
# at the top of the user turn, or the model never sees them.
_probe = tok.apply_chat_template([{"role": "system", "content": "ZZ_SYS_MARK"}, {"role": "user", "content": "x"}],
                                 tokenize=False, add_generation_prompt=True)
KEEPS_SYSTEM = "ZZ_SYS_MARK" in _probe
def msgs(system, user):
    if KEEPS_SYSTEM:
        return [{"role": "system", "content": system}, {"role": "user", "content": user}]
    return [{"role": "user", "content": "INSTRUCTIONS:\n" + system + "\n\n" + user}]
def enc_of(system, user):
    return tok.apply_chat_template(msgs(system, user), add_generation_prompt=True, return_tensors="pt", return_dict=True)
def gen(system, user, budget):
    enc = enc_of(system, user).to(model.device)
    o = model.generate(**enc, max_new_tokens=budget, **dec)
    new = o[0][enc["input_ids"].shape[1]:]
    raw = tok.decode(new, skip_special_tokens=True)
    text = "" if ("<think>" in raw and "</think>" not in raw) else re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
    return text, len(new), int(enc["input_ids"].shape[1])
def block(answers):
    return "\n\n".join(f"--- {k} ---\n{v}" for k, v in answers.items())
def parts(text, max_tokens):
    ids = tok(text, add_special_tokens=False)["input_ids"]
    return [tok.decode(ids[i:i + max_tokens]) for i in range(0, len(ids), max_tokens)] or [text]
notes = []
for it in ITEMS:
    t = time.time()
    head, answers, system = it["head"], it["answers"], it["system"]
    user = head + "\n\nTHE SENIOR MINDS' ANSWERS:\n" + block(answers)
    n_prompt = enc_of(system, user)["input_ids"].shape[1]
    read, passes, toks = "full", 0, 0
    if n_prompt + MAX_TOKENS > CTX:
        read_budget = min(MAX_TOKENS, 6000)  # thinking room for each reading pass
        room = CTX - read_budget - enc_of(READ_SYSTEM, head)["input_ids"].shape[1] - 200
        findings = []
        for k, v in answers.items():
            ps = parts(v, room)
            for i, part in enumerate(ps):
                tag = k + (f" (part {i + 1} of {len(ps)})" if len(ps) > 1 else "")
                f, n, _ = gen(READ_SYSTEM, head + "\n\n--- " + tag + " ---\n" + part, read_budget)
                passes += 1; toks += n
                findings.append("--- " + tag + ": your findings after reading it in full ---\n" + (f or "(no findings)"))
        user = (head + "\n\nTHE SENIOR MINDS' ANSWERS were too long to show together, so you read each one in full, "
                "separately. Your findings from each:\n\n" + "\n\n".join(findings))
        read = "read in parts"
    note, n, n_prompt = gen(system, user, MAX_TOKENS)
    notes.append({"question_id": it["question_id"], "note": note, "tokens": n + toks, "prompt_tokens": n_prompt,
                  "read": read, "read_passes": passes, "seconds": round(time.time() - t), "finished": bool(note)})
    json.dump({"notes": notes, "partial": True}, open("result.json", "w"))
json.dump({"notes": notes, "load_and_run_s": round(time.time() - t0), "where": "kaggle T4, 4-bit", "context": CTX,
           "keeps_system": KEEPS_SYSTEM}, open("result.json", "w"))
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


def job_item(item: dict) -> dict:
    """Everything the Kaggle job needs to show the model every answer in full."""
    return {"question_id": item["question_id"], "system": OBSERVER_SYSTEM, "head": item["question"],
            "answers": {f"Mind {i + 1}": a for i, a in enumerate(item["answers"])}}


def messages(item: dict, per_answer: int = 1500) -> list[dict]:
    """What a live observer sees (per_answer: characters kept of each mind's answer)."""
    shown = "\n\n".join(f"--- Mind {i + 1} ---\n{a[:per_answer]}" for i, a in enumerate(item["answers"]))
    return [{"role": "system", "content": OBSERVER_SYSTEM},
            {"role": "user", "content": f"{item['question'][:4000]}\n\nTHE SENIOR MINDS' ANSWERS:\n{shown}"}]


JUDGE_SYSTEM = """You are a full member of the You-eye hive. A trainee OBSERVER wrote a note on a finished debate.
An observer's job is to ADD value: show a factual error, a weakness or risk the minds missed, a better idea, or a
check that should be run. Endorse only if the note does that, correctly and specifically, beyond what the final
answer already says. Reject a note that mainly restates or re-answers the question, is generic, or is wrong.
Reply with one line:
O1: endorse|reject - <one-sentence reason>"""


def judge(judges, item: dict, note: str) -> dict[str, str]:
    """Each full member's verdict on the note, as in a live debate."""
    user = (f"QUESTION:\n{item['question']}\n\nTHE HIVE'S FINAL ANSWER:\n{item['final']}\n\n"
            f"OBSERVER NOTE (O1):\n{note}")
    out = {}
    for name, prov in judges:
        try:
            text = prov.complete(JUDGE_SYSTEM, user, max_tokens=300).text
        except Exception as e:  # a member that cannot answer gives no verdict; recorded, not invented
            out[name] = f"no verdict ({type(e).__name__})"
            continue
        m = re.search(r"O1\W+(endorse|reject)\w*\W*(.*)", text, re.IGNORECASE)
        out[name] = f"{m.group(1).lower()} - {m.group(2).strip()[:300]}" if m else "no verdict (unparseable reply)"
    return out


def record(ledger, model: str, item: dict, note: str, reviews: dict[str, str]):
    endorsed = sorted(n for n, r in reviews.items() if r.startswith("endorse"))
    lines = "\n".join(f"- {n}: {r}" for n, r in reviews.items()) or "(not reviewed)"
    return ledger.contribution(model, item["question_id"], used=False, endorsed_by=endorsed, seat="observer",
                               detail=f"NOTE:\n{note}\n\nREVIEWS BY FULL MEMBERS:\n{lines}\n\n{BATCH_TAG}")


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
        payload = json.dumps([job_item(i) for i in items])
        code = JOB % {"repo": model, "max_tokens": max_tokens, "items": payload, "read_system": READ_SYSTEM}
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


CALIBRATE = r"""
# Find a model's best settings on Kaggle's 2x T4: each precision reviews the same debates with a large thinking budget.
import gc, json, re, subprocess, sys, time
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers", "accelerate", "bitsandbytes"], check=True)
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
REPO, BUDGET, ITEMS, CONFIGS = %(repo)r, %(budget)d, json.loads(%(items)r), %(configs)r
tok = AutoTokenizer.from_pretrained(REPO)
probe = tok.apply_chat_template([{"role": "system", "content": "ZZ_SYS_MARK"}, {"role": "user", "content": "x"}],
                                tokenize=False, add_generation_prompt=True)
KEEPS_SYSTEM = "ZZ_SYS_MARK" in probe
def fit(msgs):
    if KEEPS_SYSTEM or msgs[0]["role"] != "system":
        return msgs
    return [{"role": "user", "content": "INSTRUCTIONS:\n" + msgs[0]["content"] + "\n\n" + msgs[1]["content"]}] + msgs[2:]
out = {"keeps_system": KEEPS_SYSTEM, "budget": BUDGET, "configs": {}}
def save():
    json.dump(out, open("result.json", "w"))
for cfg in CONFIGS:
    rec = {"notes": []}
    out["configs"][cfg] = rec
    try:
        q = (BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16, bnb_4bit_quant_type="nf4")
             if cfg == "4bit" else BitsAndBytesConfig(load_in_8bit=True) if cfg == "8bit" else None)
        t0 = time.time()
        model = AutoModelForCausalLM.from_pretrained(REPO, device_map="auto", torch_dtype=torch.float16,
                                                     **({"quantization_config": q} if q else {}))
        rec["load_s"] = round(time.time() - t0)
        gcfg = model.generation_config
        dec = {} if getattr(gcfg, "do_sample", False) else {"do_sample": False}
        for i in range(torch.cuda.device_count()):
            torch.cuda.reset_peak_memory_stats(i)
        toks = secs = 0
        for it in ITEMS:
            enc = tok.apply_chat_template(fit(it["messages"]), add_generation_prompt=True, return_tensors="pt",
                                          return_dict=True).to(model.device)
            t = time.time()
            o = model.generate(**enc, max_new_tokens=BUDGET, **dec)
            new = o[0][enc["input_ids"].shape[1]:]
            raw = tok.decode(new, skip_special_tokens=True)
            note = "" if ("<think>" in raw and "</think>" not in raw) else re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
            dt = time.time() - t
            toks += len(new); secs += dt
            rec["notes"].append({"question_id": it["question_id"], "note": note, "tokens": len(new),
                                 "prompt_tokens": int(enc["input_ids"].shape[1]), "seconds": round(dt), "finished": bool(note)})
            rec["tok_s"] = round(toks / secs, 2)
            rec["peak_gpu_gb"] = [round(torch.cuda.max_memory_allocated(i) / 1e9, 1) for i in range(torch.cuda.device_count())]
            save()
        del model
    except Exception as e:  # e.g. out of GPU memory: that is the limit for this precision
        rec["error"] = f"{type(e).__name__}: {str(e)[:300]}"
    gc.collect(); torch.cuda.empty_cache(); save()
save()
"""


TASK_FRAME = """Question to solve: the creator asked the You-eye hive the question below, and senior AI minds answered it.
Find what their answers get wrong, miss or risk, a better idea they overlooked, and any check that should be run to
verify them. Do NOT answer the creator's question yourself and do not repeat what the answers already say.
Solution format: a short list (under 150 words) of specific points, each naming the mind it concerns; or, if there is
nothing of value to add, exactly: NOTHING TO ADD

THE CREATOR'S QUESTION:
{question}

THE SENIOR MINDS' ANSWERS:
{answers}"""


def framed(item: dict, framing: str, per_answer: int) -> list[dict]:
    """How the observer task is put to the model. "observer": our system prompt (merged into the user turn when the
    template drops it). "task": the critique itself is the question to solve, for reasoning models whose built-in
    prompt says to solve the question they are given (Phi-4-reasoning)."""
    if framing == "task":
        from .fit import block
        from .policy import CONTENT_RULE
        shown = block({f"Mind {i + 1}": a[:per_answer] for i, a in enumerate(item["answers"])})
        return [{"role": "user", "content": TASK_FRAME.format(question=item["question"], answers=shown)
                 + "\n\n" + CONTENT_RULE}]
    return messages(item, per_answer)


def strict_counted(reviews: dict[str, str]) -> bool:
    """A note counts only if more members endorse it than reject it."""
    e = sum(r.startswith("endorse") for r in reviews.values())
    return e > sum(r.startswith("reject") for r in reviews.values())


def calibrate(model: str, ledger, question_ids: list[int], configs=("4bit", "8bit"), budget: int = 16000,
              per_answer: int = 6000, max_hours: float = 5.0, judges=None, collected: dict | None = None,
              record_best: bool = True, framing: str = "observer") -> dict:
    """Run every precision on the same debates, judge every note, record the comparison. Contributions are recorded
    only for the best configuration, so the comparison itself never inflates the model's record."""
    from .apprentice import _question
    qs = {e.id: e for e in ledger.entries("evidence")}
    answers: dict[int, list[str]] = {}
    for c in ledger.entries("contribution"):
        if c.data.get("seat") == "seat" and c.refs:
            answers.setdefault(c.refs[0], []).append(c.body)
    items = [{"question_id": q, "question": _question(qs[q]), "answers": answers.get(q, []), "final": qs[q].body}
             for q in question_ids]
    if collected is None:
        payload = json.dumps([{"question_id": i["question_id"], "messages": framed(i, framing, per_answer)} for i in items])
        code = CALIBRATE % {"repo": model, "budget": budget, "items": payload, "configs": list(configs)}
        collected = kaggle_gpu.run(f"calibrate-{model.split('/')[-1]}", code, gpu=True, max_hours=max_hours, ledger=ledger)
    res = collected.get("result") or {}
    if judges is None:
        from .council import default_minds
        judges = default_minds(3)
    by_id = {i["question_id"]: i for i in items}
    summary = {"model": model, "framing": framing, "job": collected.get("job"), "status": collected.get("status"),
               "keeps_system": res.get("keeps_system"), "budget": res.get("budget"), "configs": {}}
    judged = {}
    for cfg, rec in (res.get("configs") or {}).items():
        notes = rec.get("notes", [])
        verdicts = []
        for n in notes:
            if n.get("note") and n["question_id"] in by_id:
                v = judge(judges, by_id[n["question_id"]], n["note"])
                verdicts.append((n, v))
        judged[cfg] = verdicts
        summary["configs"][cfg] = {
            "error": rec.get("error"), "tok_s": rec.get("tok_s"), "peak_gpu_gb": rec.get("peak_gpu_gb"),
            "load_s": rec.get("load_s"), "finished": sum(bool(n.get("note")) for n in notes), "of": len(notes),
            "max_tokens_used": max((n["tokens"] for n in notes), default=0),
            "max_prompt_tokens": max((n.get("prompt_tokens", 0) for n in notes), default=0),
            "majority_endorsed": sum(strict_counted(v) for _, v in verdicts),
            "endorsements": sum(r.startswith("endorse") for _, v in verdicts for r in v.values()),
            "rejections": sum(r.startswith("reject") for _, v in verdicts for r in v.values())}
    ok = {c: s for c, s in summary["configs"].items() if not s["error"] and s["finished"]}
    best = max(ok, key=lambda c: (ok[c]["majority_endorsed"], ok[c]["endorsements"] - ok[c]["rejections"],
                                  ok[c]["tok_s"] or 0), default=None)
    summary["best"] = best
    entries = ([record(ledger, model, by_id[n["question_id"]], n["note"], v).id for n, v in judged.get(best, [])]
               if record_best else [])
    summary["recorded"] = entries
    ledger.add("experiment", f"Calibration of {model} on Kaggle: best {best}", division="training",
               actor="hive.kaggle_review", actor_type="system", body=json.dumps(summary, indent=1),
               refs=entries + list(by_id), data=summary)
    return summary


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
    c = sub.add_parser("calibrate")
    c.add_argument("model")
    c.add_argument("questions", type=int, nargs="+")
    c.add_argument("--configs", nargs="+", default=["4bit", "8bit"])
    c.add_argument("--budget", type=int, default=16000)
    c.add_argument("--hours", type=float, default=5.0)
    c.add_argument("--collect", action="store_true", help="judge the last calibration job's output (no new GPU time)")
    c.add_argument("--no-record", action="store_true", help="compare only; record no contributions")
    c.add_argument("--framing", choices=["observer", "task"], default="observer")
    args = a.parse_args(argv)
    if args.cmd == "calibrate":
        led = default_ledger()
        got = None
        if args.collect:
            from .kaggle_gpu import USER, _req, slugify
            slug = slugify(f"youeye-calibrate-{args.model.split('/')[-1]}")
            out = _req("GET", f"/kernels/output?userName={USER}&kernelSlug={slug}")
            f = next((f for f in out.get("files", []) if f.get("fileName") == "result.json"), None)
            got = {"job": slug, "status": "collected", "result": json.loads(_req("GET", f["url"], raw=True)) if f else None}
        print(json.dumps(calibrate(args.model, led, args.questions, tuple(args.configs), args.budget,
                                   max_hours=args.hours, collected=got, record_best=not args.no_record,
                                   framing=args.framing), indent=1))
        return 0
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
