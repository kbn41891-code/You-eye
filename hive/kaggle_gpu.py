"""Free GPU jobs on Kaggle (2x Tesla T4, about 30 GPU hours a week, renewed weekly, no card).

A job is a Python script. It is pushed as a private Kaggle notebook, runs on Kaggle's GPU machine, and must write
`result.json` in its working directory. The runner waits for it, downloads `result.json` and records the job in
the ledger.

Spending guard (the creator's rule: never pay): before every push the GPU quota is read, and the job is refused
if Kaggle's paid "pay to scale" option is on, or if the weekly free GPU time left is below the job's limit.

The key is never in code or files: the network proxy adds the Kaggle API token.
"""
from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.request

API = "https://www.kaggle.com/api/v1"
USER = "korynewman"  # the creator's Kaggle account (from the first push's reply)


class KaggleGuard(Exception):
    """A job was refused to keep the account free."""


def _req(method: str, path: str, body: dict | None = None, raw: bool = False):
    req = urllib.request.Request(path if path.startswith("http") else API + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", "User-Agent": "youeye-hive/1.0"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
                return data if raw else json.loads(data)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503) or attempt == 4:
                raise RuntimeError(f"Kaggle {path}: HTTP {e.code} {e.read()[:300]!r}") from e
            time.sleep(10 * (attempt + 1))


def quota() -> dict:
    q = _req("GET", "/kernels/quota")
    g = q.get("gpuQuota", {})
    sec = lambda d: (d or {}).get("seconds", 0)
    return {"pay_to_scale": bool(g.get("isPayToScaleEnabled")), "gpu_hours_left":
            round((sec(g.get("totalTimeAllowed")) - sec(g.get("timeUsed")) - sec(g.get("timeReserved"))) / 3600, 2),
            "refresh": q.get("quotaRefreshTime")}


def check(max_hours: float) -> dict:
    q = quota()
    if q["pay_to_scale"]:
        raise KaggleGuard("Kaggle 'pay to scale' is on: paid GPU time is possible, so the hive will not run jobs")
    if q["gpu_hours_left"] < max_hours:
        raise KaggleGuard(f"only {q['gpu_hours_left']} free GPU hours left this week (job may use {max_hours})")
    return q


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-")[:50]


def run(name: str, code: str, gpu: bool = True, max_hours: float = 2.0, poll_s: float = 20, ledger=None,
        fetch: dict | None = None) -> dict:
    """`fetch` maps output file names to local paths to download them to (besides result.json)."""
    """Run `code` on Kaggle and return its result.json (plus status and the tail of its log)."""
    q = check(max_hours) if gpu else quota()
    slug = slugify(f"youeye-{name}")
    pushed = _req("POST", "/kernels/push", {"slug": f"{USER}/{slug}", "newTitle": slug, "text": code, "language": "python",
                                             "kernelType": "script", "isPrivate": True, "enableGpu": gpu,
                                             "enableInternet": True, "sessionTimeoutSeconds": int(max_hours * 3600)})
    if pushed.get("error"):
        raise RuntimeError(f"Kaggle push refused: {pushed['error']}")
    t0, status = time.time(), {}
    while time.time() - t0 < max_hours * 3600 + 900:
        time.sleep(poll_s)
        status = _req("GET", f"/kernels/status?userName={USER}&kernelSlug={slug}")
        if status.get("status") in ("complete", "error", "cancelAcknowledged", "cancelRequested"):
            break
    out = _req("GET", f"/kernels/output?userName={USER}&kernelSlug={slug}")
    log = "".join(x.get("data", "") for x in json.loads(out.get("logNullable") or "[]"))
    result = None
    for f in out.get("files", []):
        if f.get("fileName") == "result.json":
            result = json.loads(_req("GET", f["url"], raw=True))
        elif fetch and f.get("fileName") in fetch:
            from pathlib import Path
            dest = Path(fetch[f["fileName"]]); dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(_req("GET", f["url"], raw=True))
    rec = {"job": slug, "status": status.get("status"), "minutes": round((time.time() - t0) / 60, 1),
           "result": result, "log_tail": log[-3000:], "gpu_hours_left_before": q["gpu_hours_left"],
           "url": f"https://www.kaggle.com/code/{USER}/{slug}"}
    if ledger is not None:
        ledger.add("resource_use", f"Kaggle GPU job {slug}: {rec['status']}, {rec['minutes']} min"[:200],
                   division="training", actor="hive.kaggle", actor_type="system",
                   data={k: v for k, v in rec.items() if k != "log_tail"})
    return rec


ACTIVATE = r"""
# Activation test on Kaggle's GPU: the same three strict tests as hive/recruit.py, on the original weights
# loaded in 4-bit (bitsandbytes). Writes result.json.
import json, re, subprocess, sys, time
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "bitsandbytes", "accelerate"], check=False)
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
REPO, MAX_TOKENS = %(repo)r, %(max_tokens)d
TESTS = [("What is 17 + 25? Reply with only the number.", lambda t: "42" in t),
         ("Which is heavier, a kilogram of iron or a kilogram of feathers? Answer in one short sentence.",
          lambda t: bool(re.search(r"same|equal|neither|both", t, re.I))),
         ("Write a JavaScript function named add that returns the sum of its two arguments. Code only.",
          lambda t: bool(re.search(r"function\s+add|add\s*=\s*\(|const add", t)))]
t0 = time.time()
tok = AutoTokenizer.from_pretrained(REPO)
model = AutoModelForCausalLM.from_pretrained(REPO, device_map="auto", torch_dtype=torch.float16,
    quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16, bnb_4bit_quant_type="nf4"))
load_s = time.time() - t0
results, toks, gen_s = [], 0, 0.0
for prompt, ok in TESTS:
    # Newer transformers return a dict here: pass it whole, measure the prompt from input_ids.
    enc = tok.apply_chat_template([{"role": "user", "content": prompt}], add_generation_prompt=True,
                                  return_tensors="pt", return_dict=True).to(model.device)
    t = time.time()
    # Use the model's own recommended decoding (reasoning models such as Phi-4-reasoning loop under greedy).
    gc = model.generation_config
    dec = {} if getattr(gc, "do_sample", False) else {"do_sample": False}
    out = model.generate(**enc, max_new_tokens=MAX_TOKENS, **dec)
    gen_s += time.time() - t
    new = out[0][enc["input_ids"].shape[1]:]
    toks += len(new)
    raw = tok.decode(new, skip_special_tokens=True)
    # Only the final answer counts; unfinished reasoning (no closing tag) is no answer.
    text = "" if ("<think>" in raw and "</think>" not in raw) else re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
    results.append({"prompt": prompt[:40], "passed": bool(ok(text)), "answer": text[:160], "new_tokens": len(new),
                    "sampled": bool(getattr(gc, "do_sample", False)), "raw_tail": raw[-300:]})
passed = sum(r["passed"] for r in results)
gpu_gb = round(max(torch.cuda.max_memory_allocated(i) for i in range(torch.cuda.device_count())) / 1e9, 1)
json.dump({"tests": results, "passed": passed == len(results), "load_s": round(load_s, 1),
           "tokens_per_s": round(toks / gen_s, 1) if gen_s else None, "peak_gpu_gb": gpu_gb, "where": "kaggle 2x T4, 4-bit",
           "max_tokens": MAX_TOKENS,
           "summary": f"{passed}/{len(results)} tests, {round(toks / gen_s, 1) if gen_s else '?'} tok/s on Kaggle T4 (4-bit), {gpu_gb} GB GPU"},
          open("result.json", "w"))
print(open("result.json").read())
"""


def activate(repo: str, max_tokens: int = 4096, max_hours: float = 2.0, ledger=None) -> dict:
    """Run the standard activation test on Kaggle's GPU and record it like any recruit."""
    from .recruit import record_activation
    rec = run("activate-" + repo.split("/")[-1], ACTIVATE % {"repo": repo, "max_tokens": max_tokens},
              max_hours=max_hours, ledger=ledger)
    r = rec["result"]
    if not r:
        raise RuntimeError(f"Kaggle job {rec['job']} ended {rec['status']} without a result:\n{rec['log_tail'][-1500:]}")
    r["strict"] = True
    record_activation(repo, f"kaggle:{repo}", r)
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hive.kaggle_gpu")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("quota")
    a = sub.add_parser("activate"); a.add_argument("repo"); a.add_argument("--max-tokens", type=int, default=4096)
    r = sub.add_parser("run"); r.add_argument("name"); r.add_argument("script")
    r.add_argument("--hours", type=float, default=2.0); r.add_argument("--cpu", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "quota":
        print(json.dumps(quota(), indent=1))
    elif args.cmd == "activate":
        from memory.ledger import default_ledger
        print(json.dumps(activate(args.repo, args.max_tokens, ledger=default_ledger()), indent=1))
    else:
        from memory.ledger import default_ledger
        rec = run(args.name, open(args.script).read(), gpu=not args.cpu, max_hours=args.hours, ledger=default_ledger())
        print(json.dumps({k: v for k, v in rec.items() if k != "log_tail"}, indent=1))
        if not rec["result"]:
            print(rec["log_tail"][-2000:])


if __name__ == "__main__":
    main()
