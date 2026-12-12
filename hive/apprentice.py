"""The hive's own model (the apprentice): lessons from the hive's debates, and its training data.

Foundation: SmolLM3-3B (Apache-2.0; its training data and recipe are public). Everything the apprentice learns about
its job comes only from the hive:

- Each observer note in a debate is a lesson. The members' reviews are the reward: used in the final answer +1,
  each endorsing member +0.5, each rejecting member -0.5, with their stated reasons kept.
- Good notes (reward >= GOOD) become examples to imitate (supervised fine-tuning).
- Two notes on the same question with clearly different rewards become a preference pair (the better note is
  "chosen", the worse "rejected"), so it learns what the hive values, not only what it says.

The apprentice holds an observer seat like any recruit, and is promoted only by the same rules (hive/seats.py).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

FOUNDATION = "HuggingFaceTB/SmolLM3-3B"
NAME = "youeye-apprentice"
GOOD = 1.0          # minimum reward for a note to be imitated
TRAIN_TOKENS = 8192  # longest training example (one T4, 3B QLoRA with gradient checkpointing)
PROMPT_TOKENS = 6400  # room for the question and answers; the rest is for the note
PAIR_GAP = 1.0      # minimum reward difference for a preference pair


def _question(q) -> str:
    return q.data.get("question") or q.title.removeprefix("Hive question: ")


def parse_reviews(body: str) -> tuple[str, list[tuple[str, str, str]]]:
    """Split an observer contribution into its note and the members' reviews (member, verdict, reason)."""
    body, _, research = body.partition("\n\nRESEARCH:")
    note, _, rest = body.partition("\n\nREVIEWS BY FULL MEMBERS:\n")
    note = note.removeprefix("NOTE:\n").strip()
    reviews = []
    for line in rest.splitlines():
        m = re.match(r"- (.+?): (endorse|reject)\b\W*(.*)", line.strip())
        if m:
            reviews.append((m.group(1), m.group(2), m.group(3).strip()))
    return note, reviews


def lessons(ledger) -> list[dict]:
    """One lesson per observer note, with the debate it was written for and the hive's verdict on it."""
    questions = {e.id: e for e in ledger.entries("evidence") if e.title.startswith("Hive question")}
    contribs = ledger.entries("contribution")
    answers: dict[int, list[str]] = {}
    for c in contribs:
        if c.data.get("seat") == "seat" and c.refs and c.refs[0] in questions:
            answers.setdefault(c.refs[0], []).append(c.body)
    out = []
    for c in contribs:
        if c.data.get("seat") != "observer" or not c.refs or c.refs[0] not in questions:
            continue
        note, reviews = parse_reviews(c.body)
        endorsed = sum(1 for _, v, _ in reviews if v == "endorse")
        rejected = sum(1 for _, v, _ in reviews if v == "reject")
        reward = (1.0 if c.data.get("used") else 0.0) + 0.5 * endorsed - 0.5 * rejected
        out.append({"question_id": c.refs[0], "question": _question(questions[c.refs[0]]),
                    "answers": answers.get(c.refs[0], []), "author": c.actor, "note": note, "used": bool(c.data.get("used")),
                    "endorsed": endorsed, "rejected": rejected, "reward": reward,
                    "reasons": [f"{v}: {r}" for _, v, r in reviews], "ledger_entry": c.id})
    return sorted(out, key=lambda l: (l["question_id"], l["ledger_entry"]))


def prompt(lesson: dict) -> list[dict]:
    """What the apprentice sees: exactly what an observer sees in a debate."""
    from .council import OBSERVER_SYSTEM
    from .fit import pack
    # Every answer in full when the example fits the training length; otherwise a fair share each, cuts marked.
    shown = pack(lesson["question"], {f"Mind {i + 1}": a for i, a in enumerate(lesson["answers"])}, PROMPT_TOKENS)
    return [{"role": "system", "content": OBSERVER_SYSTEM},
            {"role": "user", "content": f"{lesson['question']}\n\nTHE SENIOR MINDS' ANSWERS:\n{shown}"}]


def training_data(ledger) -> dict:
    from memory.knowledge import label
    # Only notes whose author's output may be trained on (memory/knowledge.py labels) become targets.
    all_lessons = lessons(ledger)
    ls = [l for l in all_lessons if label(l["author"]) == "training:allowed"]
    sft = [{"messages": prompt(l) + [{"role": "assistant", "content": l["note"]}], "reward": l["reward"],
            "source": l["ledger_entry"]} for l in ls if l["reward"] >= GOOD]
    pairs, by_q = [], {}
    for l in ls:
        by_q.setdefault(l["question_id"], []).append(l)
    for group in by_q.values():
        for a in group:
            for b in group:
                if a["reward"] - b["reward"] >= PAIR_GAP:
                    pairs.append({"prompt": prompt(a), "chosen": a["note"], "rejected": b["note"],
                                  "why": b["reasons"], "sources": [a["ledger_entry"], b["ledger_entry"]]})
    return {"foundation": FOUNDATION, "lessons": len(ls), "skipped_read_only": len(all_lessons) - len(ls), "questions": len(by_q), "sft": sft, "pairs": pairs}


TRAIN_JOB = r"""
# Apprentice training on Kaggle's GPU: QLoRA on the foundation, first imitating good notes (SFT), then learning
# the hive's preferences (DPO). Writes the adapter (safetensors and GGUF for llama.cpp) and result.json.
import json, os, subprocess, sys, time
os.environ["CUDA_VISIBLE_DEVICES"] = "0"  # one T4 is enough for a 3B QLoRA; the trainer refuses two in one process
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers", "trl", "peft", "bitsandbytes",
                "accelerate", "datasets", "gguf"], check=True)
import torch
from datasets import Dataset
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from trl import DPOConfig, DPOTrainer, SFTConfig, SFTTrainer
DATA = json.loads(%(data)r)
BASE = DATA["foundation"]
t0, log = time.time(), {}
tok = AutoTokenizer.from_pretrained(BASE)
tok.pad_token = tok.pad_token or tok.eos_token
q4 = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16, bnb_4bit_quant_type="nf4")
model = AutoModelForCausalLM.from_pretrained(BASE, quantization_config=q4, torch_dtype=torch.float16, device_map={"": 0})
lora = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
                  target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])
common = dict(per_device_train_batch_size=1, gradient_accumulation_steps=2, learning_rate=1e-4, fp16=True, bf16=False,
              logging_steps=1, save_strategy="no", report_to=[], max_length=8192,
              gradient_checkpointing=True)
sft = SFTTrainer(model=model, processing_class=tok, peft_config=lora, train_dataset=Dataset.from_list(
    # prompt/completion form: the loss is on the note only, not on the senior minds' answers shown in the prompt
    [{"prompt": e["messages"][:-1], "completion": e["messages"][-1:]} for e in DATA["sft"]]),
    args=SFTConfig(output_dir="sft", num_train_epochs=3, completion_only_loss=True, **common))
log["sft"] = sft.train().metrics
model = sft.model
if DATA["pairs"]:
    tok_chat = lambda msgs: tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    pairs = Dataset.from_list([{"prompt": tok_chat(p["prompt"]), "chosen": p["chosen"], "rejected": p["rejected"]}
                               for p in DATA["pairs"]])
    dpo = DPOTrainer(model=model, ref_model=None, processing_class=tok, train_dataset=pairs,
                     args=DPOConfig(output_dir="dpo", num_train_epochs=2, beta=0.1, max_prompt_length=7000,
                                    **{**common, "learning_rate": 5e-6}))
    log["dpo"] = dpo.train().metrics
    model = dpo.model
os.makedirs("adapter", exist_ok=True)
model.save_pretrained("adapter")
import shutil
shutil.rmtree("sft", ignore_errors=True); shutil.rmtree("dpo", ignore_errors=True)
# A note from the trained apprentice on the newest question, for a first look.
sample = DATA["sft"][-1]["messages"][:2] if DATA["sft"] else []
note = ""
if sample:
    enc = tok.apply_chat_template(sample, add_generation_prompt=True, return_tensors="pt", return_dict=True).to(model.device)
    note = tok.decode(model.generate(**enc, max_new_tokens=300, do_sample=False)[0][enc["input_ids"].shape[1]:],
                      skip_special_tokens=True)
# GGUF adapter so the hive's own machine (llama.cpp) can run the apprentice on top of the foundation's GGUF.
# Clone outside the working folder: everything left there becomes job output (and buried result.json).
subprocess.run(["git", "clone", "-q", "--depth", "1", "https://github.com/ggml-org/llama.cpp", "/tmp/llama.cpp"], check=True)
conv = subprocess.run([sys.executable, "/tmp/llama.cpp/convert_lora_to_gguf.py", "adapter", "--base-model-id", BASE,
                       "--outtype", "f16", "--outfile", "apprentice-lora.gguf"], capture_output=True, text=True)
log["gguf"] = "ok" if conv.returncode == 0 else conv.stderr[-800:]
json.dump({"foundation": BASE, "lessons": DATA["lessons"], "sft_examples": len(DATA["sft"]), "pairs": len(DATA["pairs"]),
           "metrics": log, "minutes": round((time.time() - t0) / 60, 1), "sample_note": note[:2000],
           "files": [f for f in ("apprentice-lora.gguf",) if os.path.exists(f)]}, open("result.json", "w"))
print(open("result.json").read())
"""


VERSIONS = Path(__file__).resolve().parent.parent / "registry" / "apprentice" / "versions.json"
MODELS = Path.home() / "models" / NAME


def train(ledger, max_hours: float = 2.0) -> dict:
    """Build the lessons, train on Kaggle's free GPU, keep every version (nothing is overwritten)."""
    from . import kaggle_gpu
    data = training_data(ledger)
    if not data["sft"]:
        raise SystemExit("no lessons good enough to learn from yet")
    versions = json.loads(VERSIONS.read_text()) if VERSIONS.exists() else []
    v = len(versions) + 1
    adapter = MODELS / f"apprentice-v{v}-lora.gguf"
    rec = kaggle_gpu.run(f"apprentice-train-v{v}", TRAIN_JOB % {"data": json.dumps(data)}, max_hours=max_hours,
                         ledger=ledger, fetch={"apprentice-lora.gguf": str(adapter)})
    r = rec["result"] or {}
    entry = {"version": v, "foundation": FOUNDATION, "adapter": str(adapter) if adapter.exists() else None,
             "lessons": data["lessons"], "sft": len(data["sft"]), "pairs": len(data["pairs"]),
             "metrics": r.get("metrics"), "minutes": rec["minutes"], "status": rec["status"], "kaggle": rec["url"],
             "sources": sorted({e["source"] for e in data["sft"]})}
    versions.append(entry)
    VERSIONS.parent.mkdir(parents=True, exist_ok=True)
    VERSIONS.write_text(json.dumps(versions, indent=1))
    ledger.add("experiment", f"Apprentice v{v} trained: {data['lessons']} lessons, {len(data['sft'])} imitated, "
                             f"{len(data['pairs'])} pairs ({rec['status']})", division="training", actor="hive.apprentice",
               actor_type="system", status="executed" if entry["adapter"] else None,
               refs=entry["sources"], data={k: entry[k] for k in ("version", "adapter", "metrics", "kaggle")},
               body=("SAMPLE NOTE:\n" + r.get("sample_note", ""))[:6000] if r else rec["log_tail"][-4000:])
    return {**entry, "sample_note": r.get("sample_note"), "log_tail": None if r else rec["log_tail"][-2000:]}


def current_adapter() -> Path | None:
    """The newest trained version that produced an adapter (older ones are kept for rollback)."""
    if not VERSIONS.exists():
        return None
    for v in reversed(json.loads(VERSIONS.read_text())):
        try:   # a path from another machine may be unreadable here: not present
            if v.get("adapter") and Path(v["adapter"]).is_file():
                return Path(v["adapter"])
        except OSError:
            continue
    return None


def main(argv=None):
    import argparse

    from memory.ledger import default_ledger
    ap = argparse.ArgumentParser(prog="python -m hive.apprentice")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("lessons"); sub.add_parser("train")
    d = sub.add_parser("data"); d.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "registry" / "apprentice" / "training.json"))
    args = ap.parse_args(argv)
    led = default_ledger()
    if args.cmd == "lessons":
        for l in lessons(led):
            print(f"#{l['ledger_entry']} q{l['question_id']} {l['author'].split('/')[-1]:28} reward {l['reward']:+.1f} "
                  f"(used {l['used']}, +{l['endorsed']} -{l['rejected']})")
    elif args.cmd == "train":
        r = train(led)
        print(json.dumps({k: v for k, v in r.items() if v is not None}, indent=1)[:5000])
    else:
        data = training_data(led)
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(data, indent=1))
        print(f"{data['lessons']} lessons from {data['questions']} questions: {len(data['sft'])} to imitate, "
              f"{len(data['pairs'])} preference pairs -> {args.out}")


if __name__ == "__main__":
    main()
