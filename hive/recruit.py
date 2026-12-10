"""AI recruitment: find candidates at their source, check them, classify them, test the eligible ones.

Spec 04 §§7-8 and the creator's recruitment inventory (2026-12-10). The registry (`registry/entries`)
records what is *reported*; this module checks each candidate against its actual download source:

  python -m hive.recruit scan            # resolve every candidate, read license / gating / size, classify
  python -m hive.recruit report          # rewrite docs/recruitment/registry.md from the last scan
  python -m hive.recruit activate REPO   # download a small GGUF build, run it in-process, test it, record it

Classes (from the inventory):
  A  ready for qualification: public, ungated weights; permissive license; runs locally with no
     account or key at runtime.
  B  conditional: gated (needs an account and accepted terms), custom or restrictive license, or
     weights not found at the official source.
  C  infrastructure: runtimes, memory stores, agent frameworks. They enable members and are never
     counted as members.

Nothing here is "verified" until `activate` has actually run it: the scan reads public metadata only.
Activated models join the hive as OBSERVERS in the ledger (requirement 7) and earn a full seat only
through contributions that are used.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "registry" / "verification" / "recruits-latest.json"
REPORT = ROOT / "docs" / "recruitment" / "registry.md"
PERMISSIVE = {"apache-2.0", "mit", "bsd-2-clause", "bsd-3-clause", "cc-by-4.0", "cc0-1.0", "unlicense", "isc"}
WEIGHTS = (".safetensors", ".bin", ".pt", ".pth", ".ckpt", ".gguf", ".onnx", ".msgpack")
QUANT_MARKERS = ("gguf", "awq", "gptq", "bnb", "4bit", "8bit", "mlx", "fp8", "int4", "int8", "exl2", "onnx")
RAM_GB = 15  # this machine; seats that fit here can be activated without a GPU

# (name, category, official Hugging Face author, search term). Category follows the inventory's sections.
MODELS = [
    # 1. General reasoning
    ("Qwen3.5", "reasoning", "Qwen", "Qwen3.5"), ("Qwen3", "reasoning", "Qwen", "Qwen3-4B"),
    ("Qwen3-Next", "reasoning", "Qwen", "Qwen3-Next"), ("DeepSeek-R1", "reasoning", "deepseek-ai", "DeepSeek-R1"),
    ("DeepSeek-R1-Distill", "reasoning", "deepseek-ai", "DeepSeek-R1-Distill"), ("DeepSeek-V3", "reasoning", "deepseek-ai", "DeepSeek-V3"),
    ("Phi-4", "reasoning", "microsoft", "phi-4"), ("Phi-4-mini", "reasoning", "microsoft", "Phi-4-mini"),
    ("Phi-4-reasoning", "reasoning", "microsoft", "Phi-4-reasoning"), ("OLMo 2", "reasoning", "allenai", "OLMo-2"),
    ("OLMo 3", "reasoning", "allenai", "Olmo-3"), ("Granite 3", "reasoning", "ibm-granite", "granite-3.3"),
    ("Granite 4", "reasoning", "ibm-granite", "granite-4.0"), ("Mistral Small", "reasoning", "mistralai", "Mistral-Small"),
    ("Ministral", "reasoning", "mistralai", "Ministral"), ("Mistral Nemo", "reasoning", "mistralai", "Mistral-Nemo"),
    ("Falcon 3", "reasoning", "tiiuae", "Falcon3"), ("Falcon H1", "reasoning", "tiiuae", "Falcon-H1"),
    ("SmolLM2", "reasoning", "HuggingFaceTB", "SmolLM2"), ("SmolLM3", "reasoning", "HuggingFaceTB", "SmolLM3"),
    ("StableLM 2", "reasoning", "stabilityai", "stablelm-2"), ("Yi-1.5", "reasoning", "01-ai", "Yi-1.5"),
    ("InternLM 3", "reasoning", "internlm", "internlm3"), ("OpenELM", "reasoning", "apple", "OpenELM"),
    # 2. Coding
    ("Qwen3.5-Coder", "coding", "Qwen", "Qwen3.5-Coder"), ("Qwen2.5-Coder", "coding", "Qwen", "Qwen2.5-Coder"),
    ("DeepSeek-Coder", "coding", "deepseek-ai", "deepseek-coder"), ("StarCoder2", "coding", "bigcode", "starcoder2"),
    ("Granite Code", "coding", "ibm-granite", "code-instruct"), ("CodeGemma", "coding", "google", "codegemma"),
    ("Devstral", "coding", "mistralai", "Devstral"), ("Codestral", "coding", "mistralai", "Codestral"),
    ("OpenCoder", "coding", "infly", "OpenCoder"), ("WizardCoder", "coding", "WizardLMTeam", "WizardCoder"),
    # 3. Vision
    ("Qwen3-VL", "vision", "Qwen", "Qwen3-VL"), ("Qwen2.5-VL", "vision", "Qwen", "Qwen2.5-VL"),
    ("InternVL", "vision", "OpenGVLab", "InternVL"), ("Florence-2", "vision", "microsoft", "Florence-2"),
    ("Moondream", "vision", "vikhyatk", "moondream"), ("SmolVLM", "vision", "HuggingFaceTB", "SmolVLM"),
    ("LLaVA", "vision", "llava-hf", "llava"), ("MiniCPM-V", "vision", "openbmb", "MiniCPM-V"),
    ("Pixtral", "vision", "mistralai", "Pixtral"), ("Granite Vision", "vision", "ibm-granite", "granite-vision"),
    ("SAM 2", "vision", "facebook", "sam2"), ("SAM 3", "vision", "facebook", "sam3"),
    ("Grounding DINO", "vision", "IDEA-Research", "grounding-dino"), ("Depth Anything", "vision", "depth-anything", "Depth-Anything"),
    ("RT-DETR", "vision", "PekingU", "rtdetr"),
    # 4. Image generation
    ("FLUX.1 schnell", "image", "black-forest-labs", "FLUX.1-schnell"), ("FLUX.2 Klein", "image", "black-forest-labs", "FLUX.2-klein"),
    ("Qwen-Image", "image", "Qwen", "Qwen-Image"), ("Z-Image", "image", "Tongyi-MAI", "Z-Image"),
    ("Stable Diffusion 1.5", "image", "stable-diffusion-v1-5", "stable-diffusion-v1-5"),
    ("Stable Diffusion XL", "image", "stabilityai", "stable-diffusion-xl"), ("Stable Diffusion 3.5", "image", "stabilityai", "stable-diffusion-3.5"),
    ("PixArt-Sigma", "image", "PixArt-alpha", "PixArt-Sigma"), ("Sana", "image", "Efficient-Large-Model", "Sana"),
    ("Lumina-Image", "image", "Alpha-VLLM", "Lumina-Image"), ("GLM-Image", "image", "zai-org", "GLM-Image"),
    ("InstantID", "image", "InstantX", "InstantID"), ("FireRed-Image-Edit", "image", "FireRedTeam", "FireRed-Image-Edit"),
    # 5. Video
    ("Wan 2.1", "video", "Wan-AI", "Wan2.1"), ("Wan 2.2", "video", "Wan-AI", "Wan2.2"), ("Wan VACE", "video", "Wan-AI", "VACE"),
    ("LTX-Video", "video", "Lightricks", "LTX-Video"), ("Mochi 1", "video", "genmo", "mochi"),
    ("CogVideoX", "video", "zai-org", "CogVideoX"), ("HunyuanVideo", "video", "tencent", "HunyuanVideo"),
    ("Allegro", "video", "rhymes-ai", "Allegro"), ("SeedVR2", "video", "ByteDance-Seed", "SeedVR2"),
    ("Stable Video Diffusion", "video", "stabilityai", "stable-video-diffusion"),
    # 6. Audio, speech, music
    ("Whisper", "audio", "openai", "whisper"), ("Faster-Whisper", "audio", "Systran", "faster-whisper"),
    ("Kokoro", "audio", "hexgrad", "Kokoro"), ("Piper", "audio", "rhasspy", "piper"),
    ("Parler-TTS", "audio", "parler-tts", "parler-tts"), ("MeloTTS", "audio", "myshell-ai", "MeloTTS"),
    ("Bark", "audio", "suno", "bark"), ("Chatterbox", "audio", "ResembleAI", "chatterbox"),
    ("CosyVoice", "audio", "FunAudioLLM", "CosyVoice"), ("OpenVoice", "audio", "myshell-ai", "OpenVoice"),
    ("StyleTTS2", "audio", "yl4579", "StyleTTS2"), ("VITS (MMS-TTS)", "audio", "facebook", "mms-tts"),
    ("F5-TTS", "audio", "SWivid", "F5-TTS"), ("Qwen3-TTS", "audio", "Qwen", "Qwen3-TTS"),
    ("Fish Speech", "audio", "fishaudio", "fish-speech"), ("ACE-Step", "audio", "ACE-Step", "ACE-Step"),
    ("MusicGen", "audio", "facebook", "musicgen"), ("YuE", "audio", "m-a-p", "YuE"),
    # 7. 3D
    ("TRELLIS", "3d", "microsoft", "TRELLIS-image"), ("TRELLIS.2", "3d", "microsoft", "TRELLIS.2"),
    ("TripoSR", "3d", "stabilityai", "TripoSR"), ("TripoSG", "3d", "VAST-AI", "TripoSG"),
    ("Hunyuan3D 2.0", "3d", "tencent", "Hunyuan3D-2"), ("Hunyuan3D 2.1", "3d", "tencent", "Hunyuan3D-2.1"),
    ("Stable Fast 3D", "3d", "stabilityai", "stable-fast-3d"), ("SPAR3D", "3d", "stabilityai", "stable-point-aware-3d"),
    ("InstantMesh", "3d", "TencentARC", "InstantMesh"), ("Step1X-3D", "3d", "stepfun-ai", "Step1X-3D"),
    ("TripoSplat", "3d", "VAST-AI", "TripoSplat"), ("LGM", "3d", "ashawkey", "LGM"),
]
# Class C: infrastructure. (name, role, package index, package)
INFRA = [
    ("Letta", "memory", "pypi", "letta"), ("Mem0", "memory", "pypi", "mem0ai"), ("Zep", "memory", "pypi", "zep-cloud"),
    ("Graphiti", "memory", "pypi", "graphiti-core"), ("MemOS", "memory", "pypi", "MemoryOS"),
    ("Chroma", "vector store", "pypi", "chromadb"), ("Qdrant", "vector store", "pypi", "qdrant-client"),
    ("Milvus", "vector store", "pypi", "pymilvus"), ("LanceDB", "vector store", "pypi", "lancedb"),
    ("FAISS", "vector search", "pypi", "faiss-cpu"), ("Weaviate", "vector store", "pypi", "weaviate-client"),
    ("OpenHands", "agent", "pypi", "openhands-ai"), ("SWE-agent", "agent", "pypi", "sweagent"),
    ("Aider", "agent", "pypi", "aider-chat"), ("Cline", "agent", "npm", "cline"),
    ("Goose", "agent", "pypi", "goose-ai"), ("OpenCode", "agent", "npm", "opencode-ai"),
    ("Open Interpreter", "agent", "pypi", "open-interpreter"), ("smolagents", "agent framework", "pypi", "smolagents"),
    ("CrewAI", "agent framework", "pypi", "crewai"), ("LangGraph", "agent framework", "pypi", "langgraph"),
    ("AutoGen", "agent framework", "pypi", "autogen-agentchat"), ("Semantic Kernel", "agent framework", "pypi", "semantic-kernel"),
    ("Haystack", "agent framework", "pypi", "haystack-ai"), ("Pydantic AI", "agent framework", "pypi", "pydantic-ai"),
    ("Agno", "agent framework", "pypi", "agno"), ("OpenAI Agents SDK", "agent framework", "pypi", "openai-agents"),
    ("Microsoft Agent Framework", "agent framework", "pypi", "agent-framework"),
    ("Ollama", "runtime", "pypi", "ollama"), ("llama.cpp (Python)", "runtime", "pypi", "llama-cpp-python"),
    ("vLLM", "runtime", "pypi", "vllm"), ("SGLang", "runtime", "pypi", "sglang"), ("KTransformers", "runtime", "pypi", "ktransformers"),
    ("ComfyUI", "runtime", "pypi", "comfy-cli"), ("Lemonade", "runtime", "pypi", "lemonade-sdk"),
]
INFRA_UNCHECKED = ["Roo Code (VS Code extension)", "LM Studio (desktop app)", "LocalAI (binary)", "Jan (desktop app)",
                   "text-generation-webui (git)", "Whisper.cpp (source)", "Demucs (torch hub)", "RNNoise (C library)",
                   "AudioCraft (library around MusicGen)", "Pi coding agent", "SQLite (already the foundation)", "PostgreSQL (server)"]


PIPELINES = {
    "reasoning": {"text-generation", "image-text-to-text", "conversational"}, "coding": {"text-generation", "conversational"},
    "vision": {"image-text-to-text", "image-to-text", "mask-generation", "zero-shot-object-detection", "depth-estimation",
               "object-detection", "image-segmentation", "visual-question-answering", "video-text-to-text"},
    "image": {"text-to-image", "image-to-image"}, "video": {"text-to-video", "image-to-video", "video-to-video"},
    "audio": {"automatic-speech-recognition", "text-to-speech", "text-to-audio", "audio-to-audio"},
    "3d": {"image-to-3d", "text-to-3d"}}


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _api():
    os.environ.setdefault("HF_TOKEN", "proxy-injected")  # read-only public metadata; the proxy adds the token
    from huggingface_hub import HfApi
    return HfApi()


def _license(info) -> str:
    cd = (getattr(info, "card_data", None) or {})
    cd = cd if isinstance(cd, dict) else cd.to_dict()
    lic = cd.get("license") or next((t.split(":", 1)[1] for t in (info.tags or []) if t.startswith("license:")), None)
    if lic == "other":
        lic = f"other: {cd.get('license_name') or cd.get('license_link') or 'custom'}"
    return str(lic or "not stated")


def hardware(category: str, params_b: float | None, weight_gb: float) -> str:
    if category in ("reasoning", "coding", "vision") and params_b:
        q4 = params_b * 0.6  # GB for a 4-bit GGUF build, roughly
        if q4 <= RAM_GB * 0.6:
            return f"cpu here (~{q4:.1f} GB at 4-bit)"
        if q4 <= 14:
            return f"consumer GPU (~{q4:.0f} GB at 4-bit)"
        return f"high-VRAM or multi-GPU (~{q4:.0f} GB at 4-bit)"
    if category in ("image", "video", "3d"):
        return f"GPU ({weight_gb:.0f} GB of weights)" if weight_gb >= 1 else "GPU recommended"
    return f"cpu likely ({weight_gb:.1f} GB of weights)" if weight_gb < 4 else f"GPU recommended ({weight_gb:.0f} GB)"


# Quantized builds are only taken from the model's own publisher or these well-known quantizers;
# never from an arbitrary upload whose name happens to match.
TRUSTED_QUANTIZERS = ("unsloth", "bartowski", "lmstudio-community", "ggml-org", "Qwen", "ibm-granite", "allenai",
                      "microsoft", "mistralai", "HuggingFaceTB", "internlm")


def find_gguf(api, repo: str) -> str | None:
    author, base = repo.split("/")
    want = _norm(base)
    for guess in (f"{author}/{base}-GGUF", f"unsloth/{base}-GGUF", f"bartowski/{author}_{base}-GGUF",
                  f"bartowski/{base}-GGUF", f"lmstudio-community/{base}-GGUF", f"ggml-org/{base}-GGUF"):
        try:
            api.model_info(guess)
            return guess
        except Exception:
            continue
    try:
        found = list(api.list_models(search=base, sort="downloads", limit=40))
    except Exception:
        return None
    ok = [m.id for m in found if "gguf" in m.id.lower() and m.id.split("/")[0] in TRUSTED_QUANTIZERS + (author,)
          and _norm(m.id.split("/")[1].lower().replace("gguf", "")).replace(_norm(author), "") .startswith(want)]
    own = [g for g in ok if g.split("/")[0] == author]
    return (own + ok)[0] if ok else None


def check_model(api, name, category, author, search) -> dict:
    out = {"name": name, "category": category, "author": author}
    try:
        found = list(api.list_models(author=author, search=search, sort="downloads", limit=12))
    except Exception as e:
        return {**out, "class": "B", "reasons": [f"lookup failed: {type(e).__name__}"]}
    want = _norm(search)
    match = [m for m in found if want in _norm(m.id.split("/")[1]) and not any(q in m.id.lower() for q in QUANT_MARKERS)]
    right_kind = [m for m in match if m.pipeline_tag in PIPELINES[category] or m.pipeline_tag is None]
    exact = [m for m in right_kind if _norm(m.id.split("/")[1]) == want]
    ids = [m.id for m in (exact + [m for m in right_kind if m not in exact])] or [m.id for m in match]
    if not ids:
        return {**out, "class": "B", "reasons": [f"not found under the official account '{author}'"]}
    repo = ids[0]
    out.update(repo=repo, url=f"https://huggingface.co/{repo}", other_variants=ids[1:5])
    try:
        info = api.model_info(repo, files_metadata=True)
    except Exception as e:
        return {**out, "class": "B", "reasons": [f"metadata failed: {type(e).__name__}"]}
    weight = sum((s.size or 0) for s in (info.siblings or []) if s.rfilename.endswith(WEIGHTS))
    params = (info.safetensors.total / 1e9) if getattr(info, "safetensors", None) and info.safetensors.total else None
    lic = _license(info)
    gated = info.gated or False
    out.update(license=lic, gated=gated, weights_gb=round(weight / 1e9, 2), params_b=round(params, 2) if params else None,
               pipeline=info.pipeline_tag, updated=str(info.last_modified)[:10], downloads=getattr(info, "downloads", None),
               hardware=hardware(category, params, weight / 1e9))
    reasons = []
    if gated:
        reasons.append(f"gated ({gated}): needs an account and accepted terms")
    if lic.lower() not in PERMISSIVE:
        reasons.append(f"license '{lic}' needs review")
    if weight == 0:
        reasons.append("no weight files in the repository")
    out["class"] = "A" if not reasons else "B"
    out["reasons"] = reasons
    if category in ("reasoning", "coding") and out["class"] == "A":
        out["gguf"] = find_gguf(api, repo)
    return out


def check_infra(name, role, index, pkg) -> dict:
    url = f"https://pypi.org/pypi/{pkg}/json" if index == "pypi" else f"https://registry.npmjs.org/{pkg}/latest"
    out = {"name": name, "role": role, "class": "C", "package": f"{index}:{pkg}"}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "youeye-recruit/1.0"}), timeout=30) as r:
            d = json.load(r)
    except Exception as e:
        return {**out, "status": f"not found ({type(e).__name__})"}
    if index == "pypi":
        i = d["info"]
        lic = i.get("license_expression") or (i.get("license") or "").split("\n")[0][:40] or next(
            (c.split("::")[-1].strip() for c in i.get("classifiers", []) if c.startswith("License ::")), "not stated")
        return {**out, "status": "found", "version": i.get("version"), "license": lic, "summary": (i.get("summary") or "")[:100]}
    return {**out, "status": "found", "version": d.get("version"), "license": d.get("license") or "not stated",
            "summary": (d.get("description") or "")[:100]}


def scan() -> dict:
    api = _api()
    models = []
    for row in MODELS:
        models.append(check_model(api, *row))
        print(f"{models[-1]['class']} {row[0]:<24} {models[-1].get('repo', '-'):<50} {models[-1].get('license', '')}", flush=True)
        time.sleep(0.3)
    infra = [check_infra(*row) for row in INFRA]
    data = {"scanned": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "models": models, "infrastructure": infra,
            "infrastructure_not_checked": INFRA_UNCHECKED, "activations": load().get("activations", {})}
    OUT.write_text(json.dumps(data, indent=1))
    return data


def load() -> dict:
    try:
        return json.loads(OUT.read_text())
    except (OSError, ValueError):
        return {}


def report(data: dict | None = None) -> Path:
    data = data or load()
    ms, act = data["models"], data.get("activations", {})
    a = [m for m in ms if m["class"] == "A"]
    lines = ["# Recruitment registry (model by model)", "",
             f"Generated by `python -m hive.recruit` from a live scan of each official source, {data['scanned']}. "
             "The scan reads public metadata only; **a model is verified only when its activation test below has passed**.", "",
             f"- Model candidates checked: {len(ms)} (class A: {len(a)}, class B: {len(ms) - len(a)})",
             f"- Infrastructure (class C, never counted as members): {len(data['infrastructure'])} checked, "
             f"{len(data['infrastructure_not_checked'])} not checkable automatically",
             f"- Activated and tested on this machine: {sum(1 for v in act.values() if v.get('passed'))}", "",
             "Hardware column: estimate from parameter count or weight size, not measured (except activated models).", ""]
    for cat in ("reasoning", "coding", "vision", "image", "video", "audio", "3d"):
        rows = [m for m in ms if m["category"] == cat]
        lines += [f"## {cat.capitalize()}", "", "| Class | Candidate | Source | License | Account | Size | Hardware (est.) | Activation |",
                  "|---|---|---|---|---|---|---|---|"]
        for m in rows:
            src = f"[{m['repo']}]({m['url']})" if m.get("repo") else "not found"
            acc = "none" if m.get("repo") and not m.get("gated") else ("sign-in + accept terms" if m.get("gated") else "-")
            size = f"{m['params_b']} B params" if m.get("params_b") else (f"{m['weights_gb']} GB" if m.get("weights_gb") else "-")
            av = act.get(m.get("repo", ""), {})
            status = ("passed: " + av["summary"]) if av.get("passed") else ("failed: " + av.get("summary", "")) if av else "not tested"
            note = f" ({'; '.join(m['reasons'])})" if m.get("reasons") else ""
            lines.append(f"| {m['class']} | {m['name']}{note} | {src} | {m.get('license', '-')} | {acc} | {size} | {m.get('hardware', '-')} | {status} |")
        lines.append("")
    lines += ["## Infrastructure (class C)", "", "| Name | Role | Package | Version | License | Status |", "|---|---|---|---|---|---|"]
    for i in data["infrastructure"]:
        lines.append(f"| {i['name']} | {i['role']} | {i['package']} | {i.get('version', '-')} | {i.get('license', '-')} | {i['status']} |")
    lines += ["", "Not checkable automatically (no package index entry): " + ", ".join(data["infrastructure_not_checked"]) + ".", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines))
    return REPORT


TESTS = [("What is 17 + 25? Reply with only the number.", lambda t: "42" in t),
         ("Which is heavier, a kilogram of iron or a kilogram of feathers? Answer in one short sentence.",
          lambda t: bool(re.search(r"same|equal|neither|both", t, re.I))),
         ("Write a JavaScript function named add that returns the sum of its two arguments. Code only.",
          lambda t: bool(re.search(r"function\s+add|add\s*=\s*\(|const add", t)))]


def gguf_builds(files) -> dict:
    """Group GGUF files into builds: a split build (name-00001-of-00002.gguf, ...) is one build, parts in order."""
    builds: dict[str, list] = {}
    for f in files:
        split = re.search(r"-\d{5}-of-\d{5}(?=\.gguf$)", f.rfilename)
        key = f.rfilename.replace(split.group(0), "") + " (split)" if split else f.rfilename  # same build can ship both ways
        builds.setdefault(key, []).append(f)
    return {k: sorted(v, key=lambda f: f.rfilename) for k, v in builds.items()}


# Good 4-bit-class versions first. Never fall back to crude 1-3 bit versions (TQ1_0, Q2_K ...): they
# test a damaged copy of the model, not the model.
QUANT_ORDER = ("Q4_K_M", "Q4_K", "Q4_K_S", "IQ4_XS", "IQ4_NL", "Q4_0", "Q5_K_M", "Q5_K", "Q5_K_S", "Q5_0", "Q6_K", "Q8_0")


def pick_build(builds: dict, quant: str = "Q4_K_M"):
    """The requested version, else the best acceptable one; single file preferred over split."""
    def tag(name):
        return re.sub(r"\.gguf( \(split\))?$", "", name).upper()
    order = (quant.upper(),) + tuple(q for q in QUANT_ORDER if q != quant.upper())
    for q in order:
        hits = [kv for kv in builds.items() if tag(kv[0]).endswith(q)]
        if hits:
            return min(hits, key=lambda kv: (len(kv[1]), kv[0]))
    raise SystemExit("no acceptable GGUF version (4-bit or better) in this repo: " + ", ".join(sorted(builds))[:300])


def activate(gguf_repo: str, quant: str = "Q4_K_M", max_gb: float = 6.0, max_tokens: int = 1200) -> dict:
    """Download a small GGUF build and run it in-process (no server, no API interface, no key)."""
    import resource
    from huggingface_hub import hf_hub_download
    api = _api()
    files = [s for s in api.model_info(gguf_repo, files_metadata=True).siblings if s.rfilename.endswith(".gguf")]
    builds = gguf_builds(files)
    name, parts = pick_build(builds, quant)
    size = sum(s.size or 0 for s in parts)
    if size / 1e9 > max_gb:
        raise SystemExit(f"{name} is {size / 1e9:.1f} GB; over the {max_gb} GB limit for this machine")
    local = str(Path.home() / "models" / gguf_repo.replace("/", "__"))
    # A split build is several files; llama.cpp opens the first and finds the rest beside it.
    path = [hf_hub_download(gguf_repo, s.rfilename, local_dir=local) for s in parts][0]
    pick = type("Pick", (), {"rfilename": parts[0].rfilename, "size": size})()
    from llama_cpp import Llama
    t0 = time.time()
    llm = Llama(model_path=path, n_ctx=max(2048, max_tokens + 512), n_threads=os.cpu_count(), verbose=False, use_mmap=True)
    load_s = time.time() - t0
    results, toks, gen_s = [], 0, 0.0
    for prompt, ok in TESTS:
        t = time.time()
        r = llm.create_chat_completion(messages=[{"role": "user", "content": prompt}], max_tokens=max_tokens, temperature=0)
        gen_s += time.time() - t
        raw = r["choices"][0]["message"]["content"] or ""
        # Only the final answer counts: reasoning is removed, and unfinished reasoning (no closing tag) is no answer.
        text = "" if ("<think>" in raw and "</think>" not in raw) else re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
        toks += r["usage"]["completion_tokens"]
        results.append({"prompt": prompt[:40], "passed": bool(ok(text)), "answer": text[:160]})
    rss_gb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6
    passed = sum(r["passed"] for r in results)
    del llm
    rec = {"file": pick.rfilename, "path": path, "gb": round((pick.size or 0) / 1e9, 2), "load_s": round(load_s, 1),
           "tokens_per_s": round(toks / gen_s, 1) if gen_s else None, "peak_ram_gb": round(rss_gb, 1),
           "tests": results, "passed": passed == len(results),
           "summary": f"{passed}/{len(results)} tests, {round(toks / gen_s, 1) if gen_s else '?'} tok/s on CPU, {round(rss_gb, 1)} GB RAM",
           "date": time.strftime("%Y-%m-%d")}
    return rec


def record_activation(base_repo: str, gguf_repo: str, rec: dict):
    data = load()
    data.setdefault("activations", {})[base_repo] = {**rec, "gguf_repo": gguf_repo}
    OUT.write_text(json.dumps(data, indent=1))
    from memory.ledger import default_ledger
    led = default_ledger()
    e = led.add("evidence", f"Activation test {base_repo}: {rec['summary']}", division="training", actor="hive.recruit",
                actor_type="system", status="executed", data={"repo": base_repo, "gguf": gguf_repo, **{k: rec.get(k) for k in ("file", "gb", "tokens_per_s", "peak_ram_gb", "peak_gpu_gb", "where", "passed")}})
    if rec["passed"]:
        led.grant_seat(base_repo, "observer", f"Recruited: activation test passed (entry #{e.id}); observation-only until its input is used")
    led.close()


def failure_reason(code: int, stderr: str) -> str:
    """A useful cause, not merely the last log line: the error line if there is one, plus how the process ended."""
    lines = [l.strip() for l in (stderr or "").splitlines() if l.strip()]
    err = next((l for l in reversed(lines) if re.search(r"(Error|Exception|SystemExit|Traceback|out of memory)", l)), None)
    how = (f"killed by signal {-code}" + (" (likely out of memory)" if code == -9 else "")) if code < 0 else f"exit code {code}"
    return f"{err} ({how})" if err else f"{how}; last log line: {lines[-1] if lines else 'none'}"


def activate_all(max_gb: float = 9.0, keep_failed: bool = False) -> list[dict]:
    """Test every class A text/coding candidate that has a trusted GGUF build and fits this machine.
    Results (passes AND failures) go to the ledger; weights of models that fail are deleted to save disk."""
    data, done = load(), []
    acts = data.get("activations", {})
    todo = [m for m in data.get("models", []) if m["class"] == "A" and m["category"] in ("reasoning", "coding")
            and m.get("params_b") and m["params_b"] * 0.6 <= max_gb]
    todo.sort(key=lambda m: m["params_b"])  # smallest and most efficient first
    for m in todo:
        if m["repo"] in acts and acts[m["repo"]].get("strict"):
            continue
        gguf = m.get("gguf") or find_gguf(_api(), m["repo"])
        if not gguf:
            _record_failure(m["repo"], "no trusted GGUF build found")
            done.append({"repo": m["repo"], "result": "no trusted GGUF build"})
            continue
        # Each test runs in its own process: honest peak-RAM figures, and a crash (unsupported
        # architecture, out of memory) cannot take the batch down with it.
        import subprocess
        try:
            p = subprocess.run([sys.executable, "-m", "hive.recruit", "activate-one", gguf, "--max-gb", str(max_gb)],
                               capture_output=True, text=True, timeout=3600, cwd=ROOT)
            out = p.stdout[p.stdout.index("{"):p.stdout.rindex("}") + 1] if p.returncode == 0 else ""
            rec = json.loads(out) if out else None
            why = None if rec else failure_reason(p.returncode, p.stderr)
        except subprocess.TimeoutExpired:
            rec, why = None, "timed out after 60 minutes"
        if rec is None:
            _record_failure(m["repo"], why, gguf)
            done.append({"repo": m["repo"], "result": f"failed: {why[:80]}"})
            continue
        rec["strict"] = True
        record_activation(m["repo"], gguf, rec)
        done.append({"repo": m["repo"], "result": rec["summary"]})
        if not rec["passed"] and not keep_failed:
            Path(rec["path"]).unlink(missing_ok=True)
        print(m["repo"], rec["summary"], flush=True)
    report()
    return done


def _record_failure(repo: str, why: str, gguf: str | None = None):
    data = load()
    data.setdefault("activations", {})[repo] = {"passed": False, "summary": why[:120], "gguf_repo": gguf,
                                                "strict": True, "date": time.strftime("%Y-%m-%d")}
    OUT.write_text(json.dumps(data, indent=1))
    from memory.ledger import default_ledger
    led = default_ledger()
    led.add("failure", f"Activation failed {repo}: {why[:150]}", division="training", actor="hive.recruit",
            actor_type="system", data={"repo": repo, "gguf": gguf})
    led.close()
    print(repo, "FAILED:", why[:150], flush=True)


def discover(per_org: int = 15, max_new: int = 25, activate_n: int = 2, max_gb: float = 9.0) -> dict:
    """Find candidates the hive does not know yet: recent and popular models from the official publishers
    already trusted, checked with the same rules as the scan. Small class A text models are activation-tested
    straight away; any that pass join as observers. Everything found is recorded, including rejects."""
    api, data = _api(), load()
    known = {m.get("repo") for m in data.get("models", [])} | {d.get("repo") for d in data.get("discovered", [])}
    cat_of = {"text-generation": "reasoning", "image-text-to-text": "vision", "text-to-image": "image",
              "text-to-speech": "audio", "automatic-speech-recognition": "audio", "image-to-3d": "3d",
              "text-to-video": "video", "image-to-video": "video"}
    orgs = sorted({a for _, _, a, _ in MODELS})
    new = []
    for org in orgs:
        try:
            listed = list(api.list_models(author=org, sort="last_modified", limit=per_org))
        except Exception:
            continue
        taken = 0
        for m in listed:
            if len(new) >= max_new or taken >= max(1, max_new // len(orgs) + 1):
                break  # spread the search across every trusted publisher
            if m.id in known or m.pipeline_tag not in cat_of or any(q in m.id.lower() for q in QUANT_MARKERS):
                continue
            known.add(m.id)
            taken += 1
            c = check_model(api, m.id.split("/")[1], cat_of[m.pipeline_tag], org, m.id.split("/")[1])
            c["discovered"] = time.strftime("%Y-%m-%d")
            new.append(c)
            print(f"new {c['class']} {m.id:<55} {c.get('license', '')} {c.get('hardware', '')}", flush=True)
    data = load()
    data.setdefault("discovered", []).extend(new)
    OUT.write_text(json.dumps(data, indent=1))
    from memory.ledger import default_ledger
    led = default_ledger()
    led.add("evidence", f"Recruiter discovery: {len(new)} new candidates ({sum(c['class'] == 'A' for c in new)} class A)",
            division="training", actor="hive.recruit", actor_type="system", data={"repos": [c.get("repo") for c in new]})
    led.close()
    small = [c for c in new if c["class"] == "A" and c["category"] == "reasoning" and c.get("params_b")
             and c["params_b"] * 0.6 <= max_gb]
    small.sort(key=lambda c: c["params_b"])
    tested = []
    for c in small[:activate_n]:
        gguf = find_gguf(api, c["repo"])
        if not gguf:
            _record_failure(c["repo"], "no trusted GGUF build found")
            continue
        import subprocess
        p = subprocess.run([sys.executable, "-m", "hive.recruit", "activate-one", gguf, "--max-gb", str(max_gb)],
                           capture_output=True, text=True, timeout=3600, cwd=ROOT)
        if p.returncode != 0:
            _record_failure(c["repo"], (p.stderr.strip().splitlines() or ["failed"])[-1], gguf)
            continue
        rec = json.loads(p.stdout[p.stdout.index("{"):p.stdout.rindex("}") + 1]); rec["strict"] = True
        record_activation(c["repo"], gguf, rec)
        tested.append((c["repo"], rec["summary"]))
    return {"new": len(new), "class_a": sum(c["class"] == "A" for c in new), "tested": tested}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hive.recruit")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("scan"); sub.add_parser("report")
    aa = sub.add_parser("activate-all"); aa.add_argument("--max-gb", type=float, default=9.0)
    dv = sub.add_parser("discover"); dv.add_argument("--max-new", type=int, default=25); dv.add_argument("--activate", type=int, default=2)
    ao = sub.add_parser("activate-one"); ao.add_argument("gguf"); ao.add_argument("--max-gb", type=float, default=9.0)
    a = sub.add_parser("activate"); a.add_argument("base_repo"); a.add_argument("--gguf"); a.add_argument("--quant", default="Q4_K_M")
    a.add_argument("--max-gb", type=float, default=6.0)
    a.add_argument("--max-tokens", type=int, default=1200, help="reasoning models think at length before answering")
    args = ap.parse_args(argv)
    if args.cmd == "scan":
        data = scan()
        print("report:", report(data))
    elif args.cmd == "discover":
        print(json.dumps(discover(max_new=args.max_new, activate_n=args.activate), indent=1))
    elif args.cmd == "activate-one":  # test only, no recording (the batch records)
        print(json.dumps(activate(args.gguf, max_gb=args.max_gb)))
    elif args.cmd == "activate-all":
        for d in activate_all(args.max_gb):
            print(d)
    elif args.cmd == "report":
        print("report:", report())
    elif args.cmd == "activate":
        gguf = args.gguf or next((m.get("gguf") for m in load().get("models", []) if m.get("repo") == args.base_repo), None)
        if not gguf:
            sys.exit("no GGUF build known for this repo; pass --gguf")
        rec = activate(gguf, args.quant, max_gb=args.max_gb, max_tokens=args.max_tokens)
        rec["strict"], rec["max_tokens"] = True, args.max_tokens  # the thinking budget is part of the result
        print(json.dumps(rec, indent=1))
        record_activation(args.base_repo, gguf, rec)
        report()


if __name__ == "__main__":
    main()
