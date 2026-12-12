# Security task force

One free AI model (Qwen2.5-Coder-7B, GGUF, about 4.7 GB) plays three roles in turn:
**Lead Architect** (plans the review) → **Static Analyst** (finds flaws, with line numbers) → **Auditor** (re-checks each one: CONFIRMED / FALSE POSITIVE / UNVERIFIED / DUPLICATE).
A quick pattern check (hardcoded keys, `shell=True`, pickle, eval, string-built SQL…) gives the Analyst hints, because a small model misses some obvious things on its own.

## On your phone (Colab, free T4 GPU)
1. Open `notebooks/security_task_force.ipynb` in Colab: colab.research.google.com → **Upload** (or **GitHub** tab) → pick the file.
2. Menu → **Runtime** → **Change runtime type** → **T4 GPU** → Save.
3. Tap ▶ on each cell, top to bottom. Cell 1 installs the engine and downloads the model (first time: a few minutes).
4. Cell 4: paste your code (or use Cell 4b to upload files). The demo code is there so you can try it first.
5. Cell 5 runs the three roles. Cell 6 prints the notes to copy into Project Memory and downloads `security_report.md`.

## On a computer or server (CPU works, slower)
```bash
pip install llama-cpp-python huggingface_hub
python -m security.task_force --model path/to/Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf file1.py file2.py --out report.md
```
After changing `task_force.py`, rebuild the notebook: `python -m security.build_notebook` (a test checks they match).

## Limits
- It reviews about 300–400 lines at a time (8k-token window). Review big projects file by file.
- It is an AI review, not proof of safety. Treat CONFIRMED items as strong leads and check them by hand.
