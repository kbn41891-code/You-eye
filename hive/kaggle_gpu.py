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
import os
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
                                 headers={"Content-Type": "application/json", "User-Agent": "youeye-hive/1.0"}
                                 # Outside a Claude session (the scheduled runner) the token comes from the
                                 # environment; inside one, the network proxy adds it.
                                 | ({"Authorization": f"Bearer {os.environ['KAGGLE_API_TOKEN']}"}
                                    if os.environ.get("KAGGLE_API_TOKEN") else {}))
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
        try:
            status = _req("GET", f"/kernels/status?userName={USER}&kernelSlug={slug}")
        except RuntimeError as e:   # Kaggle busy ("too many requests"): the job keeps running there, so keep waiting
            if "HTTP 429" not in str(e) and "HTTP 5" not in str(e):
                raise
            time.sleep(120)
            continue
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
try:
    TESTS = [("What is 17 + 25? Reply with only the number.", lambda t: "42" in t),
             ("Which is heavier, a kilogram of iron or a kilogram of feathers? Answer in one short sentence.",
              lambda t: bool(re.search(r"same|equal|neither|both", t, re.I))),
             ("Write a JavaScript function named add that returns the sum of its two arguments. Code only.",
              lambda t: bool(re.search(r"function\s+add|add\s*=\s*\(|const add", t)))]
    t0 = time.time()
    tok = AutoTokenizer.from_pretrained(REPO)
    Q4 = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16, bnb_4bit_quant_type="nf4")
    try:
        model = AutoModelForCausalLM.from_pretrained(REPO, device_map="auto", torch_dtype=torch.float16, quantization_config=Q4)
    except (ValueError, KeyError) as e:  # text+image models (e.g. Mistral3ForConditionalGeneration): same test, text only
        from transformers import AutoModelForImageTextToText
        model = AutoModelForImageTextToText.from_pretrained(REPO, device_map="auto", torch_dtype=torch.float16, quantization_config=Q4)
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
except Exception as e:
    import traceback
    json.dump({"passed": False, "tests": [], "error": f"{type(e).__name__}: {str(e)[:400]}",
               "trace": traceback.format_exc()[-1500:], "summary": f"load or run failed: {type(e).__name__}: {str(e)[:160]}"},
              open("result.json", "w"))
"""


def activate(repo: str, max_tokens: int = 4096, max_hours: float = 2.0, ledger=None, weights: str | None = None) -> dict:
    """Run the standard activation test on Kaggle's GPU and record it like any recruit. `weights`: another
    repository with the same model in a format the T4 can load (e.g. an unquantized re-upload of FP8 weights)."""
    from .recruit import record_activation
    rec = run("activate-" + repo.split("/")[-1], ACTIVATE % {"repo": weights or repo, "max_tokens": max_tokens},
              max_hours=max_hours, ledger=ledger)
    r = rec["result"]
    if not r:
        raise RuntimeError(f"Kaggle job {rec['job']} ended {rec['status']} without a result:\n{rec['log_tail'][-1500:]}")
    r["strict"] = True
    record_activation(repo, f"kaggle:{repo}", r)
    return r


VISION = r"""
# Vision activation test on Kaggle's GPU: a drawn game screen with known content; the model must read it like a tester.
import json, re, subprocess, sys, time, traceback
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers", "accelerate", "bitsandbytes", "qwen-vl-utils"], check=False)
REPO, PRECISION = %(repo)r, %(precision)r
try:
    import torch
    from PIL import Image, ImageDraw, ImageFont
    from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig
    img = Image.new("RGB", (720, 1280), "white")
    d = ImageDraw.Draw(img)
    try:
        big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 72)
    except OSError:
        big = ImageFont.load_default(size=72)   # a tiny default font would make the "cut off" test false
    d.text((40, 40), "SCORE 42", fill="black", font=big)
    d.ellipse((260, 500, 460, 700), fill=(220, 30, 30))
    d.text((420, 1150), "GAME OVER", fill="black", font=big)   # runs off the right edge: a layout bug
    cut_off = d.textbbox((420, 1150), "GAME OVER", font=big)[2] > img.width
    img.save("/kaggle/working/test_screen.png")
    if not cut_off:
        raise RuntimeError("test image is wrong: GAME OVER is not cut off, so the third test would be unfair")
    TESTS = [("What score is shown on this game screen? Reply with only the number.", lambda t: "42" in t),
             ("What colour is the circle in the middle of the screen? One word.", lambda t: "red" in t.lower()),
             ("Is any text cut off at the edge of the screen? Answer yes or no, then name the text.",
              lambda t: t.lower().lstrip().startswith("yes") and ("game" in t.lower() or "over" in t.lower()))]
    t0 = time.time()
    proc = AutoProcessor.from_pretrained(REPO)
    if PRECISION == "fp16":   # full half precision split over both T4s: 4-bit can blur small text in pictures
        model = AutoModelForImageTextToText.from_pretrained(REPO, device_map="auto", torch_dtype=torch.float16)
    else:
        model = AutoModelForImageTextToText.from_pretrained(REPO, device_map="auto", torch_dtype=torch.float16,
            quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16, bnb_4bit_quant_type="nf4"))
    load_s = time.time() - t0
    results, toks, gen_s = [], 0, 0.0
    for prompt, ok in TESTS:
        msgs = [{"role": "user", "content": [{"type": "image", "image": img}, {"type": "text", "text": prompt}]}]
        enc = proc.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True, return_dict=True,
                                       return_tensors="pt").to(model.device)
        t = time.time()
        out = model.generate(**enc, max_new_tokens=200, do_sample=False)
        gen_s += time.time() - t
        new = out[0][enc["input_ids"].shape[1]:]
        toks += len(new)
        text = re.sub(r"<think>.*?</think>", "", proc.decode(new, skip_special_tokens=True), flags=re.S).strip()
        results.append({"prompt": prompt[:50], "passed": bool(ok(text)), "answer": text[:160]})
    passed = sum(r["passed"] for r in results)
    gpu = round(max(torch.cuda.max_memory_allocated(i) for i in range(torch.cuda.device_count())) / 1e9, 1)
    json.dump({"tests": results, "passed": passed == len(results), "load_s": round(load_s, 1),
               "tokens_per_s": round(toks / gen_s, 1) if gen_s else None, "peak_gpu_gb": gpu, "where": "kaggle 2x T4, " + ("fp16" if PRECISION == "fp16" else "4-bit"),
               "summary": f"vision {passed}/{len(results)} game-screen tests, {gpu} GB GPU"}, open("result.json", "w"))
except Exception as e:
    json.dump({"passed": False, "tests": [], "error": f"{type(e).__name__}: {str(e)[:400]}", "trace": traceback.format_exc()[-1500:],
               "summary": f"load or run failed: {type(e).__name__}: {str(e)[:160]}"}, open("result.json", "w"))
"""

IMAGE = r"""
# Image-generation activation test on Kaggle's GPU: each picture must be recognised by an independent judge
# (CLIP, openai/clip-vit-base-patch32, MIT) as what was asked for, among the other prompts. Saves the pictures.
import json, os, subprocess, sys, time, traceback
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")   # less fragmentation on a 16 GB T4
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "diffusers", "transformers", "accelerate"], check=False)
REPO, STEPS, DTYPE, OFFLOAD = %(repo)r, %(steps)d, %(dtype)r, %(offload)r
PROMPTS = ["a single red apple on a plain white background, game sprite",
           "a small blue spaceship on a black starry background, pixel art game sprite",
           "a green treasure chest full of gold coins, cartoon game icon"]
try:
    import torch
    from diffusers import DiffusionPipeline
    from transformers import CLIPModel, CLIPProcessor
    t0 = time.time()
    pipe = DiffusionPipeline.from_pretrained(REPO, torch_dtype=getattr(torch, DTYPE))
    if DTYPE == "float16" and getattr(pipe, "vae", None) is not None:
        pipe.vae.to(torch.float32)   # an fp16 VAE can overflow and decode black pictures (Z-Image, 2026-12-10)
    try:
        if OFFLOAD == "sequential":   # one layer at a time on the GPU: slow, but fits models a T4 cannot hold
            pipe.enable_sequential_cpu_offload()
        else:
            pipe.enable_model_cpu_offload()   # fits a 16 GB T4 by keeping idle parts in RAM
    except Exception:
        pipe.to("cuda")
    load_s = time.time() - t0
    images, secs, sizes = [], [], []
    for i, pr in enumerate(PROMPTS):
        t = time.time()
        for size in (768, 512):   # out of GPU memory at 768: try 512, and say so in the result
            try:
                im = pipe(prompt=pr, num_inference_steps=STEPS, height=size, width=size).images[0]
                break
            except torch.OutOfMemoryError:
                torch.cuda.empty_cache()
                if size == 512:
                    raise
        secs.append(round(time.time() - t, 1)); sizes.append(size)
        im.save(f"image_{i}.png"); images.append(im)
    clip = CLIPModel.from_pretrained("openai/clip-vit-base-patch32"); cp = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
    sims = clip(**cp(text=PROMPTS, images=images, return_tensors="pt", padding=True)).logits_per_image.softmax(-1)
    import numpy as np
    def blank(im):   # an all-black, all-white or flat picture never passes, whatever CLIP says (bug B1: Z-Image)
        L = np.asarray(im.convert("L"), dtype=float)
        m, s = float(L.mean()), float(L.std())
        return {"mean": round(m, 1), "std": round(s, 1), "blank": bool(s < 4 and (m < 8 or m > 247)) or s < 3}
    stats = [blank(im) for im in images]
    results = [{"prompt": PROMPTS[i][:50], "passed": int(sims[i].argmax()) == i and not stats[i]["blank"],
                "clip_prob": round(float(sims[i][i]), 3), "seconds": secs[i], "size": sizes[i], **stats[i]} for i in range(len(PROMPTS))]
    passed = sum(r["passed"] for r in results)
    gpu = round(max(torch.cuda.max_memory_allocated(i) for i in range(torch.cuda.device_count())) / 1e9, 1)
    json.dump({"tests": results, "passed": passed == len(results), "load_s": round(load_s, 1), "peak_gpu_gb": gpu,
               "where": f"kaggle T4, {DTYPE} + {OFFLOAD} CPU offload, {STEPS} steps",
               "summary": f"image {passed}/{len(results)} recognised by CLIP and not blank, {sum(secs) / len(secs):.0f} s per image "
                          f"({'/'.join(str(x) for x in sorted(set(sizes)))} px)"},
              open("result.json", "w"))
except Exception as e:
    json.dump({"passed": False, "tests": [], "error": f"{type(e).__name__}: {str(e)[:400]}", "trace": traceback.format_exc()[-1500:],
               "summary": f"load or run failed: {type(e).__name__}: {str(e)[:160]}"}, open("result.json", "w"))
"""


def activate_kind(repo: str, kind: str, max_hours: float = 2.0, ledger=None, steps: int = 28,
                  dtype: str = "float16", precision: str = "4bit", offload: str = "model") -> dict:
    """Vision ("vision") or image-generation ("image") activation test on Kaggle, recorded like any recruit.
    Generated pictures are saved under registry/verification/images/."""
    from pathlib import Path

    from .recruit import record_activation
    code = (VISION % {"repo": repo, "precision": precision} if kind == "vision" else
            IMAGE % {"repo": repo, "steps": steps, "dtype": dtype, "offload": offload})
    fetch = None
    if kind == "image":
        out = Path(__file__).resolve().parent.parent / "registry" / "verification" / "images" / repo.split("/")[-1]
        fetch = {f"image_{i}.png": str(out / f"image_{i}.png") for i in range(3)}
    rec = run(f"{kind}-" + repo.split("/")[-1], code, max_hours=max_hours, ledger=ledger, fetch=fetch)
    r = rec["result"] or {"passed": False, "tests": [], "summary": f"job ended {rec['status']} without a result"}
    r["strict"], r["kind"] = True, kind
    record_activation(repo, f"kaggle:{repo}", r)
    return r


ACTIVATE_GGUF = r"""
# Activation test of a GGUF build on Kaggle's 2x T4 with llama.cpp (CUDA), for models whose original weights the T4
# cannot load (e.g. FP8). Same three strict tests. The largest build that fits the GPUs with room to work is used.
import json, os, re, subprocess, sys, time, traceback
GGUF_REPO, FILE, MAX_TOKENS, N_CTX = %(gguf_repo)r, %(file)r, %(max_tokens)d, %(n_ctx)d
PARTS, TOTAL_GB, GPU_GB = %(parts)r, %(total_gb)r, %(gpu_gb)r   # big builds: several parts, some layers in RAM
def sh(*a, **k):
    return subprocess.run(list(a), capture_output=True, text=True, **k)
import glob
def gpu_ok():
    out = sh(sys.executable, "-c", "import llama_cpp; print(llama_cpp.llama_supports_gpu_offload())").stdout.strip()
    return out.endswith("True")
r = sh(sys.executable, "-m", "pip", "install", "-q", "llama-cpp-python", "--prefer-binary",
       "--extra-index-url", "https://abetlen.github.io/llama-cpp-python/whl/cu124")
how = "prebuilt CUDA wheel"
if not gpu_ok():
    nvcc = (glob.glob("/usr/local/cuda*/bin/nvcc") or ["nvcc"])[0]
    env = dict(os.environ, CMAKE_ARGS=("-DGGML_CUDA=on -DCMAKE_CUDA_ARCHITECTURES=75 -DGGML_CUDA_NO_VMM=ON "  # VMM links the driver lib,
                          "-DCMAKE_LIBRARY_PATH=" + os.path.dirname(os.path.dirname(nvcc)) + "/lib64/stubs"),  # absent here
               FORCE_CMAKE="1", CUDACXX=nvcc,
               PATH=os.path.dirname(nvcc) + ":" + os.environ.get("PATH", ""))
    r = sh(sys.executable, "-m", "pip", "install", "-v", "--force-reinstall", "--no-cache-dir", "--no-binary",
           "llama-cpp-python", "llama-cpp-python", env=env)   # -v: keep the compiler's own error messages
    how = "built from source with CUDA (" + nvcc + ")"
if not gpu_ok():  # never measure a GPU test on the CPU
    log = r.stdout + r.stderr
    errs = [ln for ln in log.splitlines() if re.search(r"(?i)\berror\b|not found|unsupported", ln)][:40]
    env_info = {"python": sys.version.split()[0], "nvcc": sh("bash", "-lc", "ls /usr/local/ | grep -i cuda; nvcc --version | tail -2").stdout,
                "cmake": sh("cmake", "--version").stdout[:40] if os.path.exists("/usr/bin/cmake") else "no cmake"}
    json.dump({"passed": False, "tests": [], "error": "no CUDA build of llama.cpp", "pip": log[-4000:], "error_lines": errs,
               "env": env_info,
               "summary": "setup failed: llama.cpp could not be built with CUDA (model not tested)"}, open("result.json", "w"))
    raise SystemExit(0)
try:
    import importlib, llama_cpp
    importlib.reload(llama_cpp)
    from llama_cpp import Llama
    from huggingface_hub import hf_hub_download
    TESTS = [("What is 17 + 25? Reply with only the number.", lambda t: "42" in t),
             ("Which is heavier, a kilogram of iron or a kilogram of feathers? Answer in one short sentence.",
              lambda t: bool(re.search(r"same|equal|neither|both", t, re.I))),
             ("Write a JavaScript function named add that returns the sum of its two arguments. Code only.",
              lambda t: bool(re.search(r"function\s+add|add\s*=\s*\(|const add", t)))]
    t0 = time.time()
    import shutil
    disks = {d: shutil.disk_usage(d).free / 1e9 for d in ("/kaggle/tmp", "/tmp", "/kaggle/working", os.path.expanduser("~"))
             if os.path.isdir(d) and os.access(d, os.W_OK)}
    cache = max(disks, key=disks.get) + "/hf"   # big downloads go to the writable disk with the most room
    paths = [hf_hub_download(GGUF_REPO, f, cache_dir=cache) for f in (PARTS or [FILE])]
    path = paths[0]   # llama.cpp finds the other parts beside the first
    ngl = -1
    if TOTAL_GB and TOTAL_GB > GPU_GB:   # bigger than the GPUs: as many layers on them as fit, the rest in RAM
        meta = Llama(model_path=path, vocab_only=True, verbose=False).metadata
        blocks = next((int(v) for k, v in meta.items() if k.endswith(".block_count")), 48)
        ngl = max(1, int(blocks * GPU_GB / TOTAL_GB))
    llm = Llama(model_path=path, n_gpu_layers=ngl, n_ctx=N_CTX, tensor_split=[0.5, 0.5], verbose=False)
    FILE = FILE + (f" ({ngl} layers on GPU, rest in RAM)" if ngl != -1 else "")
    load_s = time.time() - t0
    results, toks, gen_s = [], 0, 0.0
    for prompt, ok in TESTS:
        t = time.time()
        out = llm.create_chat_completion(messages=[{"role": "user", "content": prompt}], max_tokens=MAX_TOKENS, temperature=0.15)
        gen_s += time.time() - t
        toks += out["usage"]["completion_tokens"]
        raw = out["choices"][0]["message"]["content"] or ""
        text = "" if ("<think>" in raw and "</think>" not in raw) else re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
        results.append({"prompt": prompt[:40], "passed": bool(ok(text)), "answer": text[:160]})
    passed = sum(r["passed"] for r in results)
    smi = sh("nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits").stdout.split()
    json.dump({"tests": results, "passed": passed == len(results), "load_s": round(load_s, 1),
               "tokens_per_s": round(toks / gen_s, 1) if gen_s else None,
               "peak_gpu_gb": [round(int(x) / 1024, 1) for x in smi], "disks_free_gb": {k: round(v) for k, v in disks.items()}, "where": f"kaggle 2x T4, llama.cpp ({how}), {FILE}",
               "summary": f"{passed}/{len(results)} tests, {round(toks / gen_s, 1) if gen_s else '?'} tok/s on Kaggle 2x T4 ({FILE})"},
              open("result.json", "w"))
except Exception as e:
    json.dump({"passed": False, "tests": [], "error": f"{type(e).__name__}: {str(e)[:400]}", "trace": traceback.format_exc()[-1500:],
               "pip": (r.stderr or "")[-800:], "summary": f"load or run failed: {type(e).__name__}: {str(e)[:160]}"},
              open("result.json", "w"))
"""

GPU_GGUF_MAX_GB = 24.0  # 2x T4 = 32 GB; leave room for the context cache and compute buffers


def pick_gpu_gguf(gguf_repo: str) -> str:
    """The highest-quality single-file GGUF build that fits the two T4s with room to work."""
    import os
    os.environ.setdefault("HF_TOKEN", "proxy-injected")
    from huggingface_hub import HfApi
    files = [(f.rfilename, f.size or 0) for f in HfApi().model_info(gguf_repo, files_metadata=True).siblings
             if f.rfilename.endswith(".gguf") and "mmproj" not in f.rfilename.lower() and "-of-" not in f.rfilename]
    fit = [(n, f) for f, n in files if n <= GPU_GGUF_MAX_GB * 1e9]
    if not fit:
        raise RuntimeError(f"no single-file build of {gguf_repo} fits {GPU_GGUF_MAX_GB} GB")
    return max(fit)[1]


RAM_SPILL_GB = 20.0   # of Kaggle's 29 GB RAM, for layers that do not fit the GPUs (creator: never reject for size)


def pick_big_gguf(gguf_repo: str, budget_gb: float = GPU_GGUF_MAX_GB + RAM_SPILL_GB) -> tuple[list[str], float]:
    """For models no single build of which fits the GPUs: the highest-quality build (single file or split into
    parts) that fits GPUs + RAM together. 1-bit builds are skipped: too damaged to judge the model fairly."""
    import os
    import re
    os.environ.setdefault("HF_TOKEN", "proxy-injected")
    from huggingface_hub import HfApi
    builds: dict[str, list] = {}
    for f in HfApi().model_info(gguf_repo, files_metadata=True).siblings:
        n = f.rfilename
        if not n.endswith(".gguf") or "mmproj" in n.lower() or "imatrix" in n.lower() or re.search(r"(IQ1|TQ1|Q1_)", n):
            continue
        key = re.sub(r"-\d{5}-of-\d{5}\.gguf$", "", n)
        builds.setdefault(key, []).append((n, f.size or 0))
    fit = [(sum(s for _, s in v) / 1e9, sorted(n for n, _ in v)) for v in builds.values()
           if sum(s for _, s in v) <= budget_gb * 1e9]
    if not fit:
        raise RuntimeError(f"no build of {gguf_repo} fits {budget_gb} GB of GPU + RAM")
    gb, parts = max(fit)
    return parts, round(gb, 1)


def activate_gguf(repo: str, gguf_repo: str, max_tokens: int = 4096, max_hours: float = 2.0, ledger=None,
                  n_ctx: int = 16384) -> dict:
    from .recruit import record_activation
    parts, total = [], None
    try:
        file = pick_gpu_gguf(gguf_repo)
    except RuntimeError:            # bigger than the GPUs: GPUs + RAM route
        parts, total = pick_big_gguf(gguf_repo)
        file, n_ctx = parts[0], min(n_ctx, 8192)
    code = ACTIVATE_GGUF % {"gguf_repo": gguf_repo, "file": file, "max_tokens": max_tokens, "n_ctx": n_ctx,
                            "parts": parts, "total_gb": total, "gpu_gb": GPU_GGUF_MAX_GB}
    rec = run("gguf-" + repo.split("/")[-1], code, max_hours=max_hours, ledger=ledger)
    r = rec["result"] or {"passed": False, "tests": [], "summary": f"job ended {rec['status']} without a result"}
    if r.get("error") == "no CUDA build of llama.cpp":
        return r  # the GPU setup failed, the model was not tested: nothing recorded against it
    r["strict"], r["gguf_file"] = True, file
    record_activation(repo, f"kaggle-gguf:{gguf_repo}", r)
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hive.kaggle_gpu")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("quota")
    a = sub.add_parser("activate"); a.add_argument("repo"); a.add_argument("--max-tokens", type=int, default=4096)
    a.add_argument("--kind", choices=["text", "vision", "image"], default="text")
    a.add_argument("--hours", type=float, default=2.0)
    r = sub.add_parser("run"); r.add_argument("name"); r.add_argument("script")
    r.add_argument("--hours", type=float, default=2.0); r.add_argument("--cpu", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "quota":
        print(json.dumps(quota(), indent=1))
    elif args.cmd == "activate":
        from memory.ledger import default_ledger
        if args.kind == "text":
            print(json.dumps(activate(args.repo, args.max_tokens, args.hours, ledger=default_ledger()), indent=1))
        else:
            print(json.dumps(activate_kind(args.repo, args.kind, args.hours, ledger=default_ledger()), indent=1))
    else:
        from memory.ledger import default_ledger
        rec = run(args.name, open(args.script).read(), gpu=not args.cpu, max_hours=args.hours, ledger=default_ledger())
        print(json.dumps({k: v for k, v in rec.items() if k != "log_tail"}, indent=1))
        if not rec["result"]:
            print(rec["log_tail"][-2000:])


if __name__ == "__main__":
    main()
