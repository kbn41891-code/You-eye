"""Can a model the hive runs itself take a seat that free hosted models hold today?

Audit 2026-12-11: the hive depends on free hosted tiers (Gemini slow, Groq limits may drop) for its council and BADE
teams. This trial runs open-weight models on Kaggle's free GPUs (llama.cpp with CUDA; the job refuses to measure on
the CPU) and gives each the SAME real work the hosted teams did: the BADE build prompts of a finished task, both
directions. Their replies are graded here exactly as team builds are: the shared contract tests plus the model's own
tests, in a throwaway worktree. Speed and memory are measured on the GPU.

    python -m hive.selfhost_trial run --task 3 --hours 4
    python -m hive.selfhost_trial grade   # re-grade the stored replies

Results: registry/verification/selfhost-trial.json and the ledger. Nothing is seated by this: a seat still goes through
the usual seat rules, with these results as evidence.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import bade

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "registry" / "verification" / "selfhost-trial.json"

MODELS = [  # (name, GGUF repo, file): open weights, sized to fit two T4s (32 GB) with room for the context
    ("Qwen3-Coder-30B-A3B", "unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF", "Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf"),
    ("Devstral-Small-2-24B", "unsloth/Devstral-Small-2-24B-Instruct-2512-GGUF",
     "Devstral-Small-2-24B-Instruct-2512-Q4_K_M.gguf"),
    ("gpt-oss-20b", "unsloth/gpt-oss-20b-GGUF", "gpt-oss-20b-Q4_K_M.gguf"),
]

JOB = r'''
# Self-hosted model trial on Kaggle 2x T4: llama.cpp with CUDA (never measured on the CPU), the hive's real prompts.
import glob, json, os, re, shutil, subprocess, sys, time, traceback
CFG = json.loads(__CFG__)
os.environ["HF_HOME"] = "/tmp/hf"
def sh(*a, **k):
    return subprocess.run(list(a), capture_output=True, text=True, **k)
def gpu_ok():
    return sh(sys.executable, "-c", "import llama_cpp; print(llama_cpp.llama_supports_gpu_offload())").stdout.strip().endswith("True")
out = {"models": [], "setup": None}
r = sh(sys.executable, "-m", "pip", "install", "-q", "llama-cpp-python", "--prefer-binary",
       "--extra-index-url", "https://abetlen.github.io/llama-cpp-python/whl/cu124")
how = "prebuilt CUDA wheel"
if not gpu_ok():
    nvcc = (glob.glob("/usr/local/cuda*/bin/nvcc") or ["nvcc"])[0]
    env = dict(os.environ, CMAKE_ARGS=("-DGGML_CUDA=on -DCMAKE_CUDA_ARCHITECTURES=75 -DGGML_CUDA_NO_VMM=ON "
                          "-DCMAKE_LIBRARY_PATH=" + os.path.dirname(os.path.dirname(nvcc)) + "/lib64/stubs"),
               FORCE_CMAKE="1", CUDACXX=nvcc, PATH=os.path.dirname(nvcc) + ":" + os.environ.get("PATH", ""))
    t = time.time()
    r = sh(sys.executable, "-m", "pip", "install", "--force-reinstall", "--no-cache-dir", "--no-binary",
           "llama-cpp-python", "llama-cpp-python", env=env)
    how = f"built from source with CUDA in {time.time() - t:.0f} s"
out["setup"] = how
if not gpu_ok():
    out["error"] = "no CUDA build of llama.cpp"; out["pip"] = (r.stdout + r.stderr)[-3000:]
    json.dump(out, open("result.json", "w")); raise SystemExit(0)
import importlib, llama_cpp
importlib.reload(llama_cpp)
from llama_cpp import Llama
from huggingface_hub import hf_hub_download
STRICT = [("What is 17 + 25? Reply with only the number.", r"\b42\b"),
          ("Which is heavier, a kilogram of iron or a kilogram of feathers? Answer in one short sentence.", r"(?i)same|equal|neither|both"),
          ("Write a JavaScript function named add that returns the sum of its two arguments. Code only.", r"function\s+add|add\s*=\s*\(|const add")]
def clean(raw):
    raw = raw or ""
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.S)
    return raw.split("<|channel|>final<|message|>")[-1].strip()
for name, repo, fname in CFG["models"]:
    m = {"name": name, "repo": repo, "file": fname}
    try:
        t = time.time(); path = hf_hub_download(repo, fname); m["download_s"] = round(time.time() - t)
        t = time.time()
        llm = Llama(model_path=path, n_gpu_layers=-1, n_ctx=CFG["n_ctx"], tensor_split=[0.5, 0.5], flash_attn=True, verbose=False)
        m["load_s"] = round(time.time() - t, 1)
        def ask(system, user, max_tokens):
            msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": user}]
            t = time.time()
            o = llm.create_chat_completion(messages=msgs, max_tokens=max_tokens, temperature=0.2)
            return clean(o["choices"][0]["message"]["content"]), o["usage"]["completion_tokens"], time.time() - t
        m["strict"] = []
        for q, pat in STRICT:
            a, n, s = ask("", q, 1024)
            m["strict"].append({"q": q[:40], "passed": bool(re.search(pat, a)), "answer": a[:160]})
        m["builds"] = []
        toks = secs = 0
        for b in CFG["prompts"]:
            a, n, s = ask(b["system"], b["user"], CFG["max_tokens"])
            toks += n; secs += s
            m["builds"].append({"team": b["team"], "reply": a, "tokens": n, "seconds": round(s, 1)})
        m["tokens_per_s"] = round(toks / secs, 1) if secs else None
        smi = sh("nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits").stdout.split()
        m["gpu_gb"] = [round(int(x) / 1024, 1) for x in smi]
        del llm
    except Exception as e:
        m["error"] = f"{type(e).__name__}: {str(e)[:300]}"; m["trace"] = traceback.format_exc()[-1200:]
    shutil.rmtree("/tmp/hf", ignore_errors=True)   # room for the next model
    out["models"].append(m)
    json.dump(out, open("result.json", "w"))         # partial results survive a timeout
json.dump(out, open("result.json", "w"))
'''


def prompts(task: dict) -> list[dict]:
    out = []
    for team, t in task["teams"].items():
        system = bade.BUILD_SYSTEM.format(team=f"team {team}",
                                          direction=bade.FORWARD if t["direction"] == "forward" else bade.BACKWARD,
                                          files=", ".join(task["layers"]["foundation"] + task["layers"]["top"]),
                                          test_file=bade._test_file(task, team))
        out.append({"team": team, "system": system, "user": bade._spec(task)})
    return out


def grade(task: dict, team: str, reply: str, root: Path = ROOT) -> dict:
    """Grade one reply exactly as a team build is graded."""
    files, why, learned = bade._parse(task, team, reply)
    if files is None:
        return {"usable": False, "problem": why, "reply_head": reply[:300]}
    with bade.Workspace(root, f"selfhost-{team}") as ws:
        res = bade._team_tests(task, ws, team, files)
        contract = ws.pytest([task["contract_path"]])
    c_pass, c_fail = bade._counts(contract["summary"])
    return {"usable": True, "all_tests": res["summary"], "ok": res["ok"], "contract": contract["summary"],
            "contract_passed": c_pass, "contract_failed": c_fail, "learned": learned,
            "lines": sum(s.count("\n") + 1 for s in files.values())}


def baseline(task: dict) -> dict:
    """The hosted teams' FIRST attempt on the same prompts, for a fair comparison (first try vs first try)."""
    out = {}
    for team, t in task["teams"].items():
        first = next((v for v in t["versions"] if v.get("kind", "build") == "build"), None)
        out[team] = {"by": first["by"], "tests": (first.get("tests") or {}).get("summary") or first.get("error")} if first else None
    return out


def run(task_id: int, hours: float, ledger=None, models=None) -> dict:
    from . import kaggle_gpu
    task = bade.load(task_id)
    cfg = {"models": models or MODELS, "prompts": prompts(task), "n_ctx": 16384, "max_tokens": 8000}
    rec = kaggle_gpu.run(f"selfhost-trial-{task_id}", JOB.replace("__CFG__", repr(json.dumps(cfg))), max_hours=hours,
                         ledger=ledger)
    result = {"task": task_id, "job": rec["url"], "status": rec["status"], "minutes": rec["minutes"],
              "raw": rec["result"], "log_tail": None if rec["result"] else rec["log_tail"][-2500:], "ts": bade._now()}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1))
    return regrade(ledger=ledger)


def regrade(ledger=None) -> dict:
    result = json.loads(OUT.read_text())
    task = bade.load(result["task"])
    raw = result.get("raw") or {}
    summary = []
    for m in raw.get("models", []):
        for b in m.get("builds", []):
            b["grade"] = grade(task, b["team"], b["reply"])
        strict = sum(s["passed"] for s in m.get("strict", []))
        line = (f"{m['name']}: " + (m["error"] if m.get("error") else
                f"strict {strict}/3, {m.get('tokens_per_s')} tok/s on GPU {m.get('gpu_gb')}; " +
                "; ".join(f"team {b['team']} build: " + (b["grade"]["all_tests"] if b["grade"]["usable"]
                                                          else "unusable: " + b["grade"]["problem"][:80])
                          for b in m.get("builds", []))))
        summary.append(line)
    result["summary"] = summary
    result["hosted_first_attempts"] = baseline(task)
    result["setup"] = raw.get("setup") or raw.get("error")
    OUT.write_text(json.dumps(result, indent=1))
    if ledger is not None:
        ledger.add("experiment", f"Self-hosted model trial on BADE task {result['task']} ({result['status']})",
                   body="\n".join(summary) + "\nHosted teams' first attempts: " + json.dumps(result["hosted_first_attempts"]),
                   division="research", actor="claude", actor_type="ai",
                   data={"job": result["job"], "setup": result["setup"]})
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hive.selfhost_trial")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--task", type=int, default=3)
    r.add_argument("--hours", type=float, default=4.0)
    sub.add_parser("grade")
    a = ap.parse_args(argv)
    from memory.ledger import default_ledger
    led = default_ledger(ROOT / ".memory")
    res = run(a.task, a.hours, ledger=led) if a.cmd == "run" else regrade(ledger=led)
    print(json.dumps({k: v for k, v in res.items() if k != "raw"}, indent=1)[:6000])


if __name__ == "__main__":
    main()
