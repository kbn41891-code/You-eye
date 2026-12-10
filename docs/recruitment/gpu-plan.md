# GPU plan ($0)

This cloud machine has 4 CPU cores, about 15 GB of RAM and no GPU. These have passed live tests on CPU:
- text models up to about 7B (as GGUF)
- speech: Piper TTS and Faster-Whisper small

These need a GPU and are blocked until we have one:

| Category | Examples from the registry | Why it needs a GPU |
|---|---|---|
| Image | FLUX.1-schnell, SDXL, Sana | Diffusion takes minutes per image on CPU and needs 12+ GB |
| Video | Wan 2.x, LTX-Video, CogVideoX | Needs 16–24 GB of VRAM |
| 3D | TRELLIS, Hunyuan3D, TripoSR | CUDA-only kernels |
| Large TTS | Kokoro is the exception (CPU); F5/XTTS-class models need CUDA for real-time |
| Text over 9 GB | 14B–32B reasoning and coding models | Over this machine's RAM |

## Free GPU options

1. **Kaggle Notebooks (recommended).** About 30 GPU hours a week (T4 x2 or P100), renewed weekly. No card, only phone verification. A Kaggle API token lets the hive push a notebook, run it and pull the results.
2. **Google Colab, free tier.** A T4 with no guaranteed quota. Hard to automate (needs a browser session). Backup option only.
3. **Hugging Face ZeroGPU Spaces.** Needs a PRO subscription to host one, so it's excluded. Calling other people's public ZeroGPU Spaces is free but rate-limited, and they aren't ours to test with.

Excluded under the standing rules: anything that needs a card, and any one-time credits that don't renew. That includes Cerebras, Modal, RunPod, Lambda and paid tiers.

## Steps (blocked on the creator)

1. The creator signs up at kaggle.com with an email, then verifies a phone number (Settings → Phone verification).
2. The creator says "Kaggle done". The session then asks for the API token through the secure credential form, never in chat.
3. The hive pushes `gpu-activation` notebooks: one per specialist, the same 3-test format, results written back as JSON.
4. Results go into the ledger as evidence. Passing specialists get observer seats, the same as the CPU recruits.
