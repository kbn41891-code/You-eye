"""Build notebooks/security_task_force.ipynb from security/task_force.py (keeps them in step).

  python -m security.build_notebook
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = (ROOT / "security" / "task_force.py").read_text()
SAMPLE = (ROOT / "security" / "samples" / "vulnerable_app.py").read_text()

INTRO = """# Security task force (free, runs in Colab)

One free AI model plays three roles in turn: **Lead Architect** (plans) → **Static Analyst** (finds flaws) → **Auditor** (checks them).

**Before you start:** Menu → **Runtime** → **Change runtime type** → **T4 GPU** → Save.

Then tap ▶ on each cell from top to bottom and wait for each to finish.
- Cell 1 takes about 3–10 minutes the first time (installs the engine and downloads a ~4.7 GB model).
- If Colab disconnects after being idle, just run the cells again from the top."""

SETUP = r'''# CELL 1: check the GPU, install the engine, download the model
import os, subprocess, sys

gpu = subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader",
                     shell=True, capture_output=True, text=True).stdout.strip()
print("GPU:", gpu or "NONE - Runtime > Change runtime type > T4 GPU, then run this cell again (CPU works but is ~10x slower)")

def pip(*args, env=None):
    return subprocess.run([sys.executable, "-m", "pip", "install", "-q", *args], env=env).returncode == 0

try:
    import llama_cpp
    print("Engine already installed:", llama_cpp.__version__)
except ImportError:
    if gpu:
        # Fast path: a ready-made CUDA build. Slow path (10-20 min): compile with CUDA.
        ok = pip("llama-cpp-python==0.3.37", "--prefer-binary",
                 "--extra-index-url", "https://abetlen.github.io/llama-cpp-python/whl/cu124")
        if not ok:
            print("Ready-made build not available, compiling with CUDA (10-20 minutes)...")
            ok = pip("llama-cpp-python", "--no-cache-dir",
                     env={**os.environ, "CMAKE_ARGS": "-DGGML_CUDA=on", "FORCE_CMAKE": "1"})
    else:
        ok = pip("llama-cpp-python")
    print("Engine install:", "OK" if ok else "FAILED (scroll up for the error)")

pip("huggingface_hub")
import llama_cpp
print("GPU offload supported:", llama_cpp.llama_supports_gpu_offload())

from huggingface_hub import hf_hub_download
MODEL_PATH = hf_hub_download("bartowski/Qwen2.5-Coder-7B-Instruct-GGUF",
                             "Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf", local_dir="/content/models")
print("Model ready:", MODEL_PATH)'''

LOAD = "%%writefile task_force.py\n" + SCRIPT

LOAD2 = r'''# CELL 3: load the model onto the GPU (about 30 seconds)
import importlib, task_force
importlib.reload(task_force)
tf = task_force.TaskForce(MODEL_PATH, n_ctx=8192, n_gpu_layers=-1)
print("Task force ready.")'''

CODE = """# CELL 4: PASTE YOUR CODE between the triple quotes below (replace the demo code).
# The demo code has planted flaws, so you can see the task force work first.
# If your code itself contains three single quotes in a row, use CELL 4b (upload) instead.
FILE_NAME = "my_code.py"
GOAL = "Find security flaws."
CODE = r'''
""" + SAMPLE + """'''"""

UPLOAD = r'''# CELL 4b (optional): upload files from your phone instead of pasting. Skip if you pasted.
from google.colab import files
up = files.upload()
FILE_NAME = ", ".join(up)
CODE = "\n\n".join(task_force.number_lines(n, b.decode("utf-8", "replace")) for n, b in up.items())
UPLOADED = True'''

RUN = r'''# CELL 5: run the task force: Architect -> Analyst -> Auditor (about 1-3 minutes on a T4)
listing = CODE if globals().get("UPLOADED") else task_force.number_lines(FILE_NAME, CODE.strip("\n"))
result = tf.run(listing, GOAL)
REPORT = task_force.report(result, [FILE_NAME], os.path.basename(MODEL_PATH))
print("\n\nTimings:", ", ".join(f"{r} {s:.0f}s" for r, _, s in tf.log))'''

SAVE = r'''# CELL 6: save your work. Copy the notes printed below into your Project Memory.
from IPython.display import Markdown, display
open("security_report.md", "w").write(REPORT)
print(result["notes"])
display(Markdown(REPORT))
try:
    from google.colab import files
    files.download("security_report.md")  # also saves the full report to your phone
except Exception as e:
    print("Download skipped:", e)'''


def cell(kind, src):
    c = {"cell_type": kind, "metadata": {}, "source": src.splitlines(keepends=True)}
    if kind == "code":
        c.update(execution_count=None, outputs=[])
    return c


nb = {
    "nbformat": 4, "nbformat_minor": 0,
    "metadata": {"accelerator": "GPU", "colab": {"provenance": [], "gpuType": "T4"},
                 "kernelspec": {"name": "python3", "display_name": "Python 3"},
                 "language_info": {"name": "python"}},
    "cells": [cell("markdown", INTRO), cell("code", SETUP),
              cell("markdown", "CELL 2 saves the task force program (no need to read it)."),
              cell("code", LOAD), cell("code", LOAD2), cell("code", CODE), cell("code", UPLOAD),
              cell("code", RUN), cell("code", SAVE)],
}
out = ROOT / "notebooks" / "security_task_force.ipynb"
out.write_text(json.dumps(nb, indent=1) + "\n")
print("wrote", out)
