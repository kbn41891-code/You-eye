"""Batch reviewers on Kaggle's free GPU (2x Tesla T4, about 30 GPU hours a week, no card on file).

An open model too large for the free APIs is loaded once in 4-bit on Kaggle's machine and reviews a batch of
compact entity cards with the same prompt as team/review_cards.py. Answers are leads for the team, never facts.

Spending guard (the creator's rule: never pay): before every push the GPU quota is read, and the job is refused
if Kaggle's paid "pay to scale" option is on or the free GPU time left this week is below the job's limit.
The Kaggle key is never in code or files: the session's network proxy adds it (or KAGGLE_API_TOKEN, if set).

    python3 -m team.kaggle quota
    python3 -m team.kaggle review <round_dir> <member> <card.md> [...]   # member: a key of KAGGLE_MEMBERS
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request

API = "https://www.kaggle.com/api/v1"
USER = "korynewman"  # the creator's Kaggle account

# Models already proven to load and run on Kaggle's 2x T4 in 4-bit (activation tests, December 2026).
KAGGLE_MEMBERS = {
    "phi-4-reasoning": {"repo": "microsoft/Phi-4-reasoning", "max_new_tokens": 9000, "hours": 4.0},  # it reasons at length: 4,096 cut off 10 of 17
    "mistral-small-3.1-24b": {"repo": "mistralai/Mistral-Small-3.1-24B-Instruct-2503", "max_new_tokens": 1200,
                              "hours": 3.0},
}


class KaggleGuard(Exception):
    """A job was refused to keep the account free."""


def _req(method, path, body=None, raw=False):
    headers = {"Content-Type": "application/json", "User-Agent": "betterment-team/0.1"}
    if os.environ.get("KAGGLE_API_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['KAGGLE_API_TOKEN']}"
    req = urllib.request.Request(path if path.startswith("http") else API + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None, headers=headers)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
                return data if raw else json.loads(data)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503) or attempt == 4:
                raise RuntimeError(f"Kaggle {path}: HTTP {e.code} {e.read()[:300]!r}") from e
            time.sleep(10 * (attempt + 1))


def quota():
    q = _req("GET", "/kernels/quota")
    g = q.get("gpuQuota", {})
    sec = lambda d: (d or {}).get("seconds", 0)
    left = sec(g.get("totalTimeAllowed")) - sec(g.get("timeUsed")) - sec(g.get("timeReserved"))
    return {"pay_to_scale": bool(g.get("isPayToScaleEnabled")), "gpu_hours_left": round(left / 3600, 2),
            "refresh": q.get("quotaRefreshTime")}


def check(max_hours):
    q = quota()
    if q["pay_to_scale"]:
        raise KaggleGuard("Kaggle 'pay to scale' is on: paid GPU time is possible, so no job is pushed")
    if q["gpu_hours_left"] < max_hours:
        raise KaggleGuard(f"only {q['gpu_hours_left']} free GPU hours left this week (job may use {max_hours})")
    return q


def push(slug, code, max_hours):
    check(max_hours)
    r = _req("POST", "/kernels/push", {"slug": f"{USER}/{slug}", "newTitle": slug, "text": code,
                                       "language": "python", "kernelType": "script", "isPrivate": True,
                                       "enableGpu": True, "enableInternet": True,
                                       "sessionTimeoutSeconds": int(max_hours * 3600)})
    if r.get("error"):
        raise RuntimeError(f"Kaggle push refused: {r['error']}")
    return r


def status(slug):
    return _req("GET", f"/kernels/status?userName={USER}&kernelSlug={slug}").get("status")


def collect(slug):
    """Return (result.json or None, log tail)."""
    out = _req("GET", f"/kernels/output?userName={USER}&kernelSlug={slug}")
    log = "".join(x.get("data", "") for x in json.loads(out.get("logNullable") or "[]"))
    for f in out.get("files", []):
        if f.get("fileName") == "result.json":
            return json.loads(_req("GET", f["url"], raw=True)), log[-3000:]
    return None, log[-3000:]


def wait(slug, max_hours, poll_s=60):
    t0, st = time.time(), None
    while time.time() - t0 < max_hours * 3600 + 900:
        time.sleep(poll_s)
        try:
            st = status(slug)
        except RuntimeError as e:  # Kaggle busy: the job keeps running there
            if "HTTP 429" not in str(e) and "HTTP 5" not in str(e):
                raise
            continue
        if st in ("complete", "error", "cancelAcknowledged", "cancelRequested"):
            break
    return st


# The job stops starting new cards when its time is nearly spent and rewrites result.json after every card,
# so a slow model still returns what it finished.
JOB = r"""
import json, os, re, subprocess, sys, time
T0 = time.time()
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers", "accelerate", "bitsandbytes"],
               check=True)
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, DynamicCache
REPO, MAX_NEW, DEADLINE, PROMPT, CARDS = %(repo)r, %(max_new)d, %(deadline)d, %(prompt)r, json.loads(%(cards)r)
Q4 = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16, bnb_4bit_quant_type="nf4")
tok = AutoTokenizer.from_pretrained(REPO)
try:
    model = AutoModelForCausalLM.from_pretrained(REPO, device_map="auto", torch_dtype=torch.float16,
                                                 quantization_config=Q4)
except (ValueError, KeyError):  # text+image models: text only
    from transformers import AutoModelForImageTextToText
    model = AutoModelForImageTextToText.from_pretrained(REPO, device_map="auto", torch_dtype=torch.float16,
                                                        quantization_config=Q4)
dec = {} if getattr(model.generation_config, "do_sample", False) else {"do_sample": False}
res = {"repo": REPO, "load_s": round(time.time() - T0), "reviews": {}}
per = []
for name, text in CARDS.items():
    if per and time.time() - T0 + max(per) > DEADLINE:
        res["stopped"] = "time limit"; break
    t = time.time()
    enc = tok.apply_chat_template([{"role": "user", "content": PROMPT + text}], add_generation_prompt=True,
                                  return_tensors="pt", return_dict=True).to(model.device)
    try:
        # A long prompt read in one pass needs a table of every token against every other token (about 14k tokens
        # ran a T4 out of memory), so it is read 2,048 tokens at a time into the cache, and generate goes on from there.
        ids, cache, CH = enc["input_ids"], DynamicCache(), 2048
        with torch.no_grad():
            for i in range(0, ids.shape[1] - 1, CH):
                j = min(i + CH, ids.shape[1] - 1)
                model(input_ids=ids[:, i:j], past_key_values=cache, use_cache=True, logits_to_keep=1,
                      cache_position=torch.arange(i, j, device=ids.device))
        out = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids), past_key_values=cache,
                             max_new_tokens=MAX_NEW, **dec)
        del cache
    except (torch.OutOfMemoryError, RuntimeError) as e:  # one item too big must not lose the rest
        enc = cache = None; torch.cuda.empty_cache()
        res["reviews"][name] = {"text": "", "error": f"{type(e).__name__}: {str(e)[:300]}", "cut_off": False}
        json.dump(res, open("result.json", "w")); continue
    new = out[0][enc["input_ids"].shape[1]:]
    raw = tok.decode(new, skip_special_tokens=True)
    cut = len(new) >= MAX_NEW
    if "<think>" in raw and "</think>" not in raw:
        answer = ""
    else:
        answer = re.sub(r"^.*?</think>", "", raw, flags=re.S).strip() if "</think>" in raw else raw.strip()
    per.append(time.time() - t)
    res["reviews"][name] = {"text": answer, "tokens": len(new), "seconds": round(per[-1]), "cut_off": cut}
    json.dump(res, open("result.json", "w"))
res["total_s"] = round(time.time() - T0)
json.dump(res, open("result.json", "w"))
"""


def review(round_dir, member, cards, prompt, wait_for_it=True):
    """Push one Kaggle job reviewing `cards` ({file name: compact card text}); save answers like review_cards."""
    m = KAGGLE_MEMBERS[member]
    slug = re.sub(r"[^a-z0-9-]+", "-", f"betterment-review-{member}".lower())[:50]
    code = JOB % {"repo": m["repo"], "max_new": m["max_new_tokens"], "deadline": int(m["hours"] * 3600 - 1200),
                  "prompt": prompt, "cards": json.dumps(cards)}
    push(slug, code, m["hours"])
    print(f"pushed {slug} ({len(cards)} cards)", flush=True)
    if not wait_for_it:
        return slug
    st = wait(slug, m["hours"])
    return save(round_dir, member, slug, st)


def save(round_dir, member, slug, st=None):
    result, log = collect(slug)
    out = pathlib.Path(round_dir) / member
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "calls.jsonl", "a") as f:
        f.write(json.dumps({"job": slug, "status": st, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                            "load_s": (result or {}).get("load_s"), "total_s": (result or {}).get("total_s"),
                            "stopped": (result or {}).get("stopped"),
                            "cards": {k: {x: v.get(x) for x in ("tokens", "seconds", "cut_off", "error")}
                                      for k, v in (result or {}).get("reviews", {}).items()}}) + "\n")
    if result is None:
        (out / "job-log-tail.txt").write_text(log)
        print(slug, st, "no result.json; log tail saved", flush=True)
        return 0
    n = 0
    for name, r in result["reviews"].items():
        if not r["text"]:
            continue
        flag = " (CUT OFF)" if r["cut_off"] else ""
        (out / name).write_text(f"<!-- {member} (Kaggle GPU) review of {name}{flag} -->\n{r['text']}\n")
        n += 1
    print(slug, st, f"{n} reviews saved", flush=True)
    return n


if __name__ == "__main__":
    if sys.argv[1] == "quota":
        print(quota())
    elif sys.argv[1] in ("review", "push"):
        sys.path.insert(0, str(pathlib.Path(__file__).parent))
        from review_cards import PROMPT  # noqa: E402  (same prompt as the API reviewers)
        cards = {pathlib.Path(p).name: pathlib.Path(p).read_text() for p in sys.argv[4:]}
        review(sys.argv[2], sys.argv[3], cards, PROMPT, wait_for_it=sys.argv[1] == "review")
    elif sys.argv[1] == "collect":
        save(sys.argv[2], sys.argv[3], sys.argv[4])
