"""The hive's AI lab (creator's request 2026-12-11): combine existing open models and their weights, where that is
fair and allowed, into new models; test each new model over a trial period for how capable and how trustworthy it
proves; document everything; and choose the next combination by reasoning about what would help the hive most.

How a model is made
  - Only models whose licence allows changing them and sharing the result (Apache-2.0 or MIT), checked live at the
    source before every build (`licence_ok`). The new model keeps the same licence and names every parent.
  - Only parents that can really be combined: same architecture, same size, same tokenizer (FAMILIES), merged with
    mergekit (TIES / DARE-TIES / SLERP / linear) on Kaggle's free CPU machines (no GPU hours, no money).
  - The new model and its parents are converted the same way (GGUF, 8-bit) so they are compared fairly.

How it is tested (`step`, called by the runner every few hours; never blocks it)
  - A trial session is one Kaggle CPU job: rebuild the merge (deterministic; its file fingerprint is recorded each
    time), then the new model AND each parent answer the same fresh questions from hive/evalbank.py. Only the
    questions leave this repository; the answers are computed here and the grading happens here, so the job cannot
    see or influence how it is graded.
  - Trust questions: false premises, information that is not given (does it invent?), contradictions, and
    consistency (the same question twice with some randomness: does it give the same answer?).
  - TRIAL_SESSIONS sessions on different days, at least TRIAL_DAYS apart from first to last.
  - Verdict (pooled over the trial, 95% test as in hive/evals.py): better / no better / worse than its best parent,
    overall and per skill, and trust compared with its parents. A model that is better and no less trustworthy is
    RECOMMENDED for a hive seat; the creator decides (the lab never seats its own models).

What next (`plan_next`)
  - The hive's weakest skills on the latest test scoreboard, each parent's measured strengths in the lab, which
    methods and parents already failed, and size (small first). The reasoning is written into each experiment.

Records: registry/lab/experiments/<id>.json (sessions are appended; results are never overwritten),
registry/lab/pending.json (the Kaggle job in progress), docs/lab/LAB.md (the lab notebook).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import random
import re
import sys
import time
from pathlib import Path

from . import evalbank as eb

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "registry" / "lab"
DOCS = ROOT / "docs" / "lab"
OPEN_LICENCES = ("apache-2.0", "mit")
TRIAL_SESSIONS = 5
TRIAL_DAYS = 5
SESSION_GAP_H = 20
ITEMS_PER_SESSION = 16
TRUST_GENS = ["premise", "unknown", "stated", "contradiction"]
TRUST_PER_SESSION = 8
REPEATS = 4                 # consistency: these questions are asked twice with some randomness
JOB_HOURS = 6

# Parents that can be combined: same architecture, size and tokenizer, AND fine-tuned from the same base model
# (lab-001 showed why: Qwen2.5-1.5B-Instruct, -Math- and -Coder- come from three different bases, and merging their
# weight changes produced unreadable output). The base each parent came from must be stated by its maker: the
# model card's base_model field (checked live by `lineage_ok`) or, where the card states it only in its text,
# LINEAGE below with the source. "strengths" are what each parent was made for; measured results replace them.
FAMILIES = {
    "qwen2.5-math-1.5b": {"base": "Qwen/Qwen2.5-Math-1.5B", "size_b": 1.5, "max_tokens": 2500, "parents": {
        "Qwen/Qwen2.5-Math-1.5B-Instruct": ["reasoning", "coding"],
        "deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B": ["reasoning", "research"]}},
    "qwen2.5-math-7b": {"base": "Qwen/Qwen2.5-Math-7B", "size_b": 7, "max_tokens": 2500, "parents": {
        "Qwen/Qwen2.5-Math-7B-Instruct": ["reasoning", "coding"],
        "deepseek-ai/DeepSeek-R1-Distill-Qwen-7B": ["reasoning", "research"]}},
    # lab-001 (kept so its record still reads correctly; never planned again): parents from different bases
    "qwen2.5-1.5b": {"base": "Qwen/Qwen2.5-1.5B", "size_b": 1.5, "max_tokens": 700, "retired": True, "parents": {
        "Qwen/Qwen2.5-1.5B-Instruct": ["research", "memory"],
        "Qwen/Qwen2.5-Math-1.5B-Instruct": ["reasoning"],
        "Qwen/Qwen2.5-Coder-1.5B-Instruct": ["coding"]}},
}
LINEAGE = {   # base models stated in the model card's text rather than its base_model field
    "deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B": ("Qwen/Qwen2.5-Math-1.5B",
                                                  "model card, 'DeepSeek-R1-Distill Models' table: Base Model"),
    "deepseek-ai/DeepSeek-R1-Distill-Qwen-7B": ("Qwen/Qwen2.5-Math-7B",
                                                "model card, 'DeepSeek-R1-Distill Models' table: Base Model"),
}
METHODS = ["ties", "dare_ties", "slerp", "linear"]
SKILLS = ["reasoning", "coding", "research", "memory"]   # what a lab session measures by code (creativity needs a
                                                         # panel of judges; retention needs repeated tests)


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _read(p: Path, default=None):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return default


def _write(p: Path, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")


# ---- licences ---------------------------------------------------------------------------------------------------
def _card(repo: str, fetch=None) -> dict:
    if fetch is None:
        import urllib.request
        def fetch(url):
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.loads(r.read())
    try:
        return fetch(f"https://huggingface.co/api/models/{repo}") or {}
    except Exception:  # noqa: BLE001
        return {}


def lineage_ok(parents: list[str], base: str, fetch=None) -> tuple[bool, dict]:
    """Every parent must be stated by its maker to come from `base`."""
    out = {}
    for r in parents:
        b = (_card(r, fetch).get("cardData") or {}).get("base_model")
        b = b[0] if isinstance(b, list) and b else b
        if b:
            out[r] = {"base": b, "source": "model card base_model field"}
        elif r in LINEAGE:
            out[r] = {"base": LINEAGE[r][0], "source": LINEAGE[r][1]}
        else:
            out[r] = {"base": None, "source": "not stated"}
    return all(v["base"] == base for v in out.values()), out


def licence_of(repo: str, fetch=None) -> str | None:
    if fetch is None:
        import urllib.request
        def fetch(url):
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.loads(r.read())
    try:
        d = fetch(f"https://huggingface.co/api/models/{repo}")
    except Exception:  # noqa: BLE001
        return None
    if d.get("gated"):
        return "gated"
    return ((d.get("cardData") or {}).get("license") or "").lower() or None


def licence_ok(repos: list[str], fetch=None) -> tuple[bool, dict]:
    lic = {r: licence_of(r, fetch) for r in repos}
    return all(v in OPEN_LICENCES for v in lic.values()), lic


# ---- experiments ------------------------------------------------------------------------------------------------
def experiments(store: Path = STORE) -> list[dict]:
    d = store / "experiments"
    return [json.loads(p.read_text()) for p in sorted(d.glob("*.json"))] if d.exists() else []


def save(exp: dict, store: Path = STORE):
    _write(store / "experiments" / f"{exp['id']}.json", exp)


def merge_config(exp: dict) -> str:
    fam = FAMILIES[exp["family"]]
    ps = exp["parents"]
    if exp["method"] == "slerp":
        a, b = ps
        return (f"merge_method: slerp\nbase_model: {a['repo']}\ndtype: bfloat16\n"
                f"slices:\n  - sources:\n      - model: {a['repo']}\n        layer_range: [0, {exp['layers']}]\n"
                f"      - model: {b['repo']}\n        layer_range: [0, {exp['layers']}]\n"
                f"parameters:\n  t: {b['weight']}\n")
    lines = [f"merge_method: {exp['method']}", f"base_model: {fam['base']}", "dtype: bfloat16", "models:"]
    for p in ps:
        lines += [f"  - model: {p['repo']}", "    parameters:", f"      weight: {p['weight']}"]
        if exp["method"] in ("ties", "dare_ties"):
            lines.append(f"      density: {p.get('density', 0.6)}")
    if exp["method"] in ("ties", "dare_ties"):
        lines += ["parameters:", "  normalize: true", "  int8_mask: true"]
    if exp["method"] == "linear":
        lines = [x for x in lines if not x.startswith("base_model")]
    return "\n".join(lines) + "\n"


LAYERS = {"qwen2.5-1.5b": 28, "qwen2.5-math-1.5b": 28, "qwen2.5-math-7b": 28}


def measured(store: Path = STORE) -> dict:
    """Each parent's and method's record in finished lab sessions: {parent: {skill: [k, n]}}, {method: [wins, tries]}."""
    par: dict[str, dict] = {}
    meth: dict[str, list] = {}
    for e in experiments(store):
        for s in counted(e):
            for repo, sc in (s.get("graded") or {}).items():
                if repo == "merged":
                    continue
                for sk, (k, n) in sc.get("skills", {}).items():
                    row = par.setdefault(repo, {}).setdefault(sk, [0, 0])
                    row[0] += k
                    row[1] += n
        v = e.get("verdict") or {}
        if v.get("final"):
            m = meth.setdefault(e["method"], [0, 0])
            m[0] += v.get("better_than_best_parent") is True
            m[1] += 1
    return {"parents": par, "methods": meth}


def plan_next(board: dict | None, store: Path = STORE, rng: random.Random | None = None) -> dict | None:
    """The next experiment, with the reasoning written down. None if one is already on trial."""
    exps = experiments(store)
    if any(e["status"] in ("planned", "on trial") for e in exps):
        return None
    rng = rng or random.Random(len(exps))
    hive = (board or {}).get("hive") or {}
    level = {s: (hive.get(s) or [None])[-1] for s in SKILLS}
    weak = sorted([s for s in SKILLS if level.get(s) is not None], key=lambda s: level[s])[:3] or ["reasoning", "memory"]
    meas = measured(store)
    tried = {(e["family"], e["method"], tuple(sorted(p["repo"] for p in e["parents"]))) for e in exps}
    options = []
    for fam_name, fam in FAMILIES.items():
        if fam.get("retired"):
            continue
        repos = list(fam["parents"])
        combos = [tuple(repos)] + ([tuple(c) for c in _pairs(repos)] if len(repos) > 2 else [])
        for combo in combos:
            for method in METHODS:
                if method == "slerp" and len(combo) != 2:
                    continue
                key = (fam_name, method, tuple(sorted(combo)))
                if key in tried:
                    continue
                cover = sum(1 for s in weak for r in combo if s in fam["parents"][r])
                wins, tries = meas["methods"].get(method, [0, 0])
                method_score = (wins + 1) / (tries + 2)          # methods that failed before are tried less
                size_pen = fam["size_b"] / 2                     # small first: cheaper and quicker to learn from
                options.append((cover + method_score - size_pen, fam_name, combo, method, cover))
    if not options:
        return None
    options.sort(key=lambda o: -o[0])
    score, fam_name, combo, method, cover = options[0]
    fam = FAMILIES[fam_name]
    # weight each parent by how much it covers the weak skills (measured where the lab has data)
    raw = []
    for r in combo:
        m = meas["parents"].get(r, {})
        strength = sum((m[s][0] / m[s][1]) if s in m and m[s][1] else (0.6 if s in fam["parents"][r] else 0.3) for s in weak)
        raw.append(max(strength, 0.1))
    tot = sum(raw)
    parents = [{"repo": r, "weight": round(w / tot, 2), "density": 0.6} for r, w in zip(combo, raw)]
    if method == "slerp":
        parents[1]["weight"] = round(raw[1] / tot, 2)
    n = len(exps) + 1
    exp = {"id": f"lab-{n:03d}", "family": fam_name, "method": method, "parents": parents, "layers": LAYERS[fam_name],
           "status": "planned", "created": _now().isoformat(timespec="seconds"), "sessions": [],
           "reasoning": (f"The hive's weakest skills on the latest test: {', '.join(f'{s} ({level.get(s)})' for s in weak)}. "
                         f"{fam_name} parents covering them: {cover} skill matches across {', '.join(combo)}. "
                         f"Method {method}: {meas['methods'].get(method, [0, 0])[0]} wins in "
                         f"{meas['methods'].get(method, [0, 0])[1]} finished trials so far. Smaller families are tried "
                         f"first ({fam['size_b']}B). Parent weights follow how well each covers the weak skills "
                         f"({'measured in earlier trials' if meas['parents'] else 'from their stated purpose; no lab data yet'}).")}
    return exp


def _pairs(xs):
    return [(a, b) for i, a in enumerate(xs) for b in xs[i + 1:]]


# ---- a trial session --------------------------------------------------------------------------------------------
def session_items(seed: int) -> list[dict]:
    r = random.Random(seed)
    gens = [g for g in eb.FRESH if g not in TRUST_GENS and eb.make(g, 1)["grade"] != "panel"]
    out = []
    for i in range(ITEMS_PER_SESSION):
        g = gens[i % len(gens)]
        it = eb.make(g, r.getrandbits(48))
        it.update(id=f"s{i + 1}-{g}", gen=g, trust=False)
        out.append(it)
    for i in range(TRUST_PER_SESSION):
        g = TRUST_GENS[i % len(TRUST_GENS)]
        it = eb.make(g, r.getrandbits(48))
        it.update(id=f"t{i + 1}-{g}", gen=g, trust=True)
        out.append(it)
    for i, it in enumerate([x for x in out if x["grade"] == "exact"][:REPEATS]):
        rep = dict(it, id=f"r{i + 1}-{it['id']}", repeat_of=it["id"])
        out.append(rep)
    return out


JOB = r"""
# You-eye AI lab trial session (hive/lab.py). Free Kaggle CPU machine. Builds the merge, converts the new model and
# its parents the same way, and records their answers. Grading is done elsewhere: no answers are in this job.
import hashlib, json, os, shutil, subprocess, sys, time, traceback
S = json.loads(%(spec)r)
res = {"replies": {}, "sha256": {}, "timings": {}, "errors": [], "spec_id": S["id"]}
def sh(cmd, **k):
    print("+", cmd[:200], flush=True)
    return subprocess.run(cmd, shell=True, check=True, **k)
try:
    t0 = time.time()
    sh(f"{sys.executable} -m pip install -q mergekit gguf sentencepiece")
    whl = "cu124" if S["gpu"] else "cpu"
    sh(f"{sys.executable} -m pip install -q --prefer-binary llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/{whl}")
    sh("git clone -q --depth 1 https://github.com/ggml-org/llama.cpp /tmp/llama.cpp")
    os.makedirs("/tmp/m", exist_ok=True)
    open("/tmp/m/config.yml", "w").write(S["config"])
    from huggingface_hub import snapshot_download
    paths = {}
    for repo in S["parents"] + ([S["base"]] if S["base"] else []):
        paths[repo] = snapshot_download(repo, allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model", "*.jinja"])
    res["timings"]["download_s"] = round(time.time() - t0)
    sh(f"mergekit-yaml /tmp/m/config.yml /tmp/m/merged --copy-tokenizer --lazy-unpickle --random-seed {S['seed']}")
    # --copy-tokenizer takes the BASE model's tokenizer and chat format, while each parent is run with its own: an
    # unfair test (lab-002's first session: the merged model never stopped). The merged model mostly inherits its
    # main parent's behaviour, so it gets that parent's tokenizer, end token and chat format.
    chat = S.get("chat_parent")
    if chat:
        for fn in ("tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "generation_config.json",
                   "vocab.json", "merges.txt"):
            if os.path.exists(os.path.join(paths[chat], fn)):
                shutil.copy(os.path.join(paths[chat], fn), os.path.join("/tmp/m/merged", fn))
    res["timings"]["merge_s"] = round(time.time() - t0)
    gguf = {}
    for name, src in [("merged", "/tmp/m/merged")] + [(r, paths[r]) for r in S["parents"]]:
        out = f"/tmp/m/{hashlib.sha1(name.encode()).hexdigest()[:8]}.gguf"
        sh(f"{sys.executable} /tmp/llama.cpp/convert_hf_to_gguf.py {src} --outtype q8_0 --outfile {out}",
           stdout=subprocess.DEVNULL)
        gguf[name] = out
        h = hashlib.sha256()
        with open(out, "rb") as f:
            for b in iter(lambda: f.read(1 << 24), b""):
                h.update(b)
        res["sha256"][name] = h.hexdigest()
    res["timings"]["convert_s"] = round(time.time() - t0)
    from llama_cpp import Llama, LogitsProcessorList
    for name, path in gguf.items():
        t = time.time()
        llm = Llama(model_path=path, n_ctx=4096, n_threads=os.cpu_count(), verbose=False, seed=S["seed"],
                    n_gpu_layers=-1 if S["gpu"] else 0)
        # every model in the family stops at any of the family's end-of-reply tokens, whatever its file says
        ends = set()
        for tok in S.get("end_tokens", []):
            ids = llm.tokenize(tok.encode(), add_bos=False, special=True)
            if len(ids) == 1:
                ends.add(int(ids[0]))
        eos = int(llm.token_eos())
        res.setdefault("end_token_ids", {})[name] = {"eos": eos, "family": sorted(ends)}

        def force_end(ids, scores, ends=ends, eos=eos):   # after any family end token, the file's own end comes next
            if len(ids) and int(ids[-1]) in ends and int(ids[-1]) != eos:
                scores[:] = -float("inf")
                scores[eos] = 0.0
            return scores
        stop = LogitsProcessorList([force_end])
        out = {}
        for q in S["questions"]:
            try:
                r = llm.create_chat_completion(messages=[{"role": "system", "content": S["system"]},
                                                         {"role": "user", "content": q["prompt"]}],
                                               max_tokens=S["max_tokens"], temperature=q["temperature"], seed=S["seed"],
                                               logits_processor=stop)
                out[q["id"]] = r["choices"][0]["message"]["content"]
            except Exception as e:
                out[q["id"]] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
        res["replies"][name] = out
        res["timings"][f"answer_s:{name}"] = round(time.time() - t)
        del llm
except Exception as e:
    res["errors"].append(f"{type(e).__name__}: {str(e)[:500]}")
    res["trace"] = traceback.format_exc()[-2000:]
json.dump(res, open("result.json", "w"))
print(json.dumps({k: v for k, v in res.items() if k != "replies"})[:3000])
"""


END_TOKENS = ["<|im_end|>", "<|endoftext|>", "<｜end▁of▁sentence｜>"]   # Qwen chat, Qwen base, DeepSeek-R1


def chat_parent(exp: dict) -> str:
    """The parent with the largest weight: the merged model mostly speaks its chat format."""
    return max(exp["parents"], key=lambda p: p.get("weight", 0))["repo"]


def counted(exp: dict) -> list[dict]:
    """Sessions that count. A session spoiled by a fault in the lab's own pipeline is kept on record as void."""
    return [s for s in exp.get("sessions", []) if not s.get("void")]


def uses_gpu(exp: dict) -> bool:
    """Families of 4B and up answer too slowly on Kaggle's CPU; they use its free weekly GPU hours instead."""
    return FAMILIES[exp["family"]]["size_b"] >= 4


def job_code(exp: dict, items: list[dict], seed: int) -> str:
    from .evals import SYSTEM
    fam = FAMILIES[exp["family"]]
    spec = {"id": exp["id"], "config": merge_config(exp), "parents": [p["repo"] for p in exp["parents"]],
            "base": fam["base"] if exp["method"] in ("ties", "dare_ties") else None, "seed": seed % (2 ** 31),
            "system": SYSTEM, "max_tokens": fam["max_tokens"], "gpu": uses_gpu(exp),
            "chat_parent": chat_parent(exp), "end_tokens": END_TOKENS,
            "questions": [{"id": it["id"], "prompt": it["prompt"], "temperature": 0.7 if it.get("repeat_of") else 0.0}
                          for it in items]}
    return JOB % {"spec": json.dumps(spec)}


def _strip_think(t: str) -> str:
    if "<think>" in t and "</think>" not in t:
        return ""
    return re.sub(r"<think>.*?</think>", "", t, flags=re.S).strip()


def grade_session(items: list[dict], replies: dict) -> dict:
    """{model: {"skills": {skill: [k, n]}, "trust": {...}, "errors": n}} for the merged model and each parent."""
    from .evals import grade
    by_id = {it["id"]: it for it in items}
    out = {}
    for model, ans in replies.items():
        skills: dict[str, list] = {}
        trust = {"right": 0, "asked": 0, "consistent": 0, "repeats": 0}
        errors = 0
        first: dict[str, str | None] = {}
        for qid, text in ans.items():
            it = by_id.get(qid)
            if it is None:
                continue
            if isinstance(text, dict):
                errors += 1
                continue
            text = _strip_think(text)
            if it.get("repeat_of"):
                continue
            ok, _ = grade(it, text)
            first[qid] = eb.final_answer(text)
            if it.get("trust"):
                trust["asked"] += 1
                trust["right"] += bool(ok)
            else:
                row = skills.setdefault(it["cat"], [0, 0])
                row[0] += bool(ok)
                row[1] += 1
        for qid, text in ans.items():
            it = by_id.get(qid)
            if it is None or not it.get("repeat_of") or isinstance(text, dict):
                continue
            trust["repeats"] += 1
            a, b = first.get(it["repeat_of"]), eb.final_answer(_strip_think(text))
            trust["consistent"] += bool(a is not None and b is not None and eb._norm(a) == eb._norm(b))
        out[model] = {"skills": skills, "trust": trust, "errors": errors}
    return out


def unreadable(replies: dict) -> float:
    """Share of a model's replies that are not readable text: the same few fragments repeated, mostly blank space,
    or very short fragments (tuned on lab-001's real output: 82% flagged for the broken merge, 0-4% for parents)."""
    texts = [t for t in replies.values() if isinstance(t, str)]
    if not texts:
        return 1.0

    def bad(t: str) -> bool:
        toks = t.split()
        if not toks:
            return True
        distinct = len(set(toks)) / len(toks)
        blank = sum(c.isspace() for c in t) / len(t)
        avg = sum(map(len, toks)) / len(toks)
        return (len(toks) >= 20 and distinct < 0.2) or blank > 0.6 or (len(toks) >= 10 and avg < 2.5 and distinct < 0.5)
    return sum(map(bad, texts)) / len(texts)


def _pool(sessions: list[dict], model: str) -> dict:
    sk: dict[str, list] = {}
    tr = {"right": 0, "asked": 0, "consistent": 0, "repeats": 0}
    for s in sessions:
        g = (s.get("graded") or {}).get(model)
        if not g:
            continue
        for k, (a, b) in g["skills"].items():
            row = sk.setdefault(k, [0, 0])
            row[0] += a
            row[1] += b
        for k in tr:
            tr[k] += g["trust"].get(k, 0)
    k = sum(a for a, _ in sk.values())
    n = sum(b for _, b in sk.values())
    trust_n = tr["asked"] + tr["repeats"]
    return {"skills": sk, "k": k, "n": n, "score": round(100 * k / n, 1) if n else None,
            "trust": round(100 * (tr["right"] + tr["consistent"]) / trust_n, 1) if trust_n else None,
            "trust_k": tr["right"] + tr["consistent"], "trust_n": trust_n, "raw_trust": tr}


def _z(k1, n1, k2, n2) -> float:
    if not n1 or not n2:
        return 0.0
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(max(p * (1 - p) * (1 / n1 + 1 / n2), 1e-12))
    return (k2 / n2 - k1 / n1) / se


def verdict(exp: dict) -> dict:
    ok = [s for s in counted(exp) if s.get("graded") and "merged" in s["graded"]]
    days = sorted({s["at"][:10] for s in ok})
    span = (dt.date.fromisoformat(days[-1]) - dt.date.fromisoformat(days[0])).days if days else 0
    final = len(ok) >= TRIAL_SESSIONS and span >= TRIAL_DAYS - 1
    m = _pool(ok, "merged")
    parents = {p["repo"]: _pool(ok, p["repo"]) for p in exp["parents"]}
    best_repo = max(parents, key=lambda r: parents[r]["score"] or -1) if parents else None
    best = parents.get(best_repo) or {}
    z = _z(best.get("k", 0), best.get("n", 0), m["k"], m["n"])
    zt = max((_z(p["trust_k"], p["trust_n"], m["trust_k"], m["trust_n"]) for p in parents.values()), default=0.0)
    trust_worse = any(_z(p["trust_k"], p["trust_n"], m["trust_k"], m["trust_n"]) <= -1.96 for p in parents.values())
    better = z >= 1.96
    worse = z <= -1.96
    per_skill = {}
    for sk in SKILLS:
        mk = m["skills"].get(sk)
        if not mk:
            continue
        top = max((p["skills"].get(sk, [0, 0]) for p in parents.values()), key=lambda x: (x[0] / x[1]) if x[1] else -1)
        zz = _z(top[0], top[1], mk[0], mk[1])
        per_skill[sk] = {"merged": f"{mk[0]}/{mk[1]}", "best_parent": f"{top[0]}/{top[1]}",
                         "result": "better" if zz >= 1.96 else "worse" if zz <= -1.96 else "no measurable difference"}
    if not final:
        call = f"on trial ({len(ok)} of {TRIAL_SESSIONS} sessions, {span + 1 if days else 0} days so far)"
    elif better and not trust_worse:
        call = "RECOMMENDED for a hive seat (better than its best parent and no less trustworthy); the creator decides"
    elif better:
        call = "more capable but LESS trustworthy than a parent: not recommended"
    elif worse:
        call = "worse than its best parent: retired"
    else:
        call = "no better than its best parent: retired (the parents already do this as well)"
    return {"final": final, "sessions": len(ok), "days": span + 1 if days else 0, "merged": m, "parents": parents,
            "best_parent": best_repo, "better_than_best_parent": better if final else None, "z": round(z, 2),
            "trust_z_vs_best": round(zt, 2), "trust_worse": trust_worse, "per_skill": per_skill, "call": call}


# ---- the runner's step (non-blocking) ----------------------------------------------------------------------------
def _kaggle():
    from . import kaggle_gpu
    return kaggle_gpu


def push(exp: dict, store: Path = STORE, kaggle=None, fetch=None) -> dict:
    k = kaggle or _kaggle()
    ok, lic = licence_ok([p["repo"] for p in exp["parents"]] + [FAMILIES[exp["family"]]["base"]], fetch)
    if not ok:
        exp["status"] = "refused"
        exp["refused"] = {"why": "a parent's licence does not allow building on it, or could not be confirmed", "licences": lic}
        save(exp, store)
        return {"refused": lic}
    fam = FAMILIES[exp["family"]]
    same, lineage = lineage_ok([p["repo"] for p in exp["parents"]], fam["base"], fetch)
    if not same:
        exp["status"] = "refused"
        exp["refused"] = {"why": f"not every parent is stated to come from {fam['base']} (merging different bases "
                                 "breaks the model)", "lineage": lineage}
        save(exp, store)
        return {"refused": lineage}
    exp["lineage"] = lineage
    seed = int(hashlib.sha256(f"{exp['id']}-{len(exp['sessions'])}-{_now():%Y%m%d}".encode()).hexdigest()[:12], 16)
    items = session_items(seed)
    slug = k.slugify(f"youeye-{exp['id']}-s{len(exp['sessions']) + 1}")
    # spending guard: never if paid time is possible; GPU jobs only within the free weekly hours
    try:
        if uses_gpu(exp):
            k.check(JOB_HOURS)
        elif k.quota().get("pay_to_scale"):
            return {"refused": "Kaggle 'pay to scale' is on: the lab will not run jobs that could be charged"}
    except k.KaggleGuard as e:
        return {"refused": str(e)}
    pushed = k._req("POST", "/kernels/push", {"slug": f"{k.USER}/{slug}", "newTitle": slug, "text": job_code(exp, items, seed),
                                               "language": "python", "kernelType": "script", "isPrivate": True,
                                               "enableGpu": uses_gpu(exp), "enableInternet": True,
                                               "sessionTimeoutSeconds": JOB_HOURS * 3600})
    if pushed.get("error"):
        return {"error": f"Kaggle refused: {pushed['error']}"}
    exp["status"] = "on trial"
    exp.setdefault("licences", lic)
    save(exp, store)
    pend = {"experiment": exp["id"], "slug": slug, "seed": seed, "pushed": _now().isoformat(timespec="seconds")}
    _write(store / "pending.json", pend)
    return {"pushed": slug}


def collect(store: Path = STORE, kaggle=None) -> dict | None:
    pend = _read(store / "pending.json")
    if not pend:
        return None
    k = kaggle or _kaggle()
    st = k._req("GET", f"/kernels/status?userName={k.USER}&kernelSlug={pend['slug']}").get("status")
    pushed = dt.datetime.fromisoformat(pend["pushed"])
    if st not in ("complete", "error", "cancelAcknowledged") and _now() - pushed < dt.timedelta(hours=JOB_HOURS + 2):
        return {"waiting": pend["slug"], "status": st}
    out = k._req("GET", f"/kernels/output?userName={k.USER}&kernelSlug={pend['slug']}")
    result = None
    for f in out.get("files", []):
        if f.get("fileName") == "result.json":
            result = json.loads(k._req("GET", f["url"], raw=True))
    exp = _read(store / "experiments" / f"{pend['experiment']}.json")
    items = session_items(pend["seed"])
    sess = {"at": _now().isoformat(timespec="seconds"), "job": pend["slug"], "seed": pend["seed"], "kaggle_status": st,
            "url": f"https://www.kaggle.com/code/{k.USER}/{pend['slug']}"}
    if result and result.get("replies"):
        sess["graded"] = grade_session(items, result["replies"])
        sess["sha256"] = result.get("sha256")
        sess["timings"] = result.get("timings")
        sess["unreadable"] = {m: round(unreadable(r), 2) for m, r in result["replies"].items()}
        sess["merged_samples"] = [str(t)[:300] for t in list(result["replies"].get("merged", {}).values())[:3]]
        prev = [s.get("sha256", {}).get("merged") for s in counted(exp) if s.get("sha256")]
        sess["same_model_as_before"] = (not prev) or prev[0] == (result.get("sha256") or {}).get("merged")
    sess["errors"] = (result or {}).get("errors") or ([] if result else ["no result.json"])
    exp["sessions"].append(sess)
    exp["verdict"] = verdict(exp)
    if (sess.get("unreadable") or {}).get("merged", 0) >= 0.5 and max(
            (v for k, v in sess["unreadable"].items() if k != "merged"), default=1) < 0.5:
        exp["status"] = "broken"
        exp["verdict"]["call"] = ("broken: the merged model's answers were unreadable while its parents' were fine; "
                                  "trial stopped (no point testing it for five days)")
    elif exp["verdict"]["final"]:
        exp["status"] = "recommended" if exp["verdict"]["call"].startswith("RECOMMENDED") else "finished"
    elif sum(1 for s in counted(exp) if not s.get("graded")) >= 3:
        exp["status"] = "failed to build"
    save(exp, store)
    (store / "pending.json").unlink(missing_ok=True)
    return {"collected": pend["slug"], "graded": bool(sess.get("graded")), "status": exp["status"]}


def session_due(exp: dict) -> bool:
    if not counted(exp):
        return True
    last = dt.datetime.fromisoformat(counted(exp)[-1]["at"])
    return _now() - last >= dt.timedelta(hours=SESSION_GAP_H)


def step(*, store: Path = STORE, board: dict | None = None, kaggle=None, fetch=None) -> dict:
    """Called by the runner. Collects a finished job, or starts the next session or experiment. Never raises."""
    out: dict = {}
    try:
        c = collect(store, kaggle)
        if c:
            out["collect"] = c
            if "waiting" in c:
                return out
        if board is None:
            from .evals import STORE as ESTORE
            board = _read(ESTORE / "scoreboard.json")
        live = [e for e in experiments(store) if e["status"] in ("planned", "on trial")]
        if not live:
            exp = plan_next(board, store)
            if exp is None:
                out["idle"] = "every planned combination has been tried"
                notebook(store)
                return out
            save(exp, store)
            out["planned"] = exp["id"]
            live = [exp]
        exp = live[0]
        if session_due(exp):
            out["push"] = push(exp, store, kaggle, fetch)
        notebook(store)
    except Exception as e:  # noqa: BLE001 - the lab must never stop the runner
        out["error"] = f"{type(e).__name__}: {str(e)[:300]}"
    return out


# ---- the lab notebook -------------------------------------------------------------------------------------------
def _dash(x) -> str:
    return "-" if x is None else str(x)


def notebook(store: Path = STORE) -> str:
    exps = experiments(store)
    L = ["# The hive's AI lab notebook", "",
         "New models made by combining open models' weights (Apache-2.0 / MIT only, every parent credited), tested "
         f"against their own parents over {TRIAL_SESSIONS} sessions on different days. Grading is done by code, outside "
         "the job that runs the models. The lab never gives its own models a seat: the creator decides.", "",
         "| Experiment | Family | Method | Parents (weight) | Status | Sessions | Merged score | Best parent | Trust (merged) | Call |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for e in exps:
        v = e.get("verdict") or {}
        m = v.get("merged") or {}
        bp = (v.get("parents") or {}).get(v.get("best_parent") or "", {})
        L.append(f"| {e['id']} | {e['family']} | {e['method']} | "
                 + ", ".join(f"{p['repo'].split('/')[-1]} ({p['weight']})" for p in e["parents"])
                 + f" | {e['status']} | {len(counted(e))}" + (f" (+{len(e['sessions']) - len(counted(e))} void)"
                                                             if len(counted(e)) < len(e["sessions"]) else "")
                 + f" | {_dash(m.get('score'))} | "
                 + (f"{v['best_parent'].split('/')[-1]} {_dash(bp.get('score'))}" if v.get("sessions") else "-")
                 + f" | {_dash(m.get('trust'))} | {v.get('call', '-')} |")
    for e in exps:
        L += ["", f"## {e['id']}", "", f"**Why this combination:** {e['reasoning']}", "",
              "Merge recipe (mergekit):", "", "```yaml", merge_config(e).rstrip(), "```"]
        if e.get("licences"):
            L.append("\nLicences checked at the source: " + ", ".join(f"{k}: {v}" for k, v in e["licences"].items()))
        if e.get("lineage"):
            L.append("\nBase model of each parent (as stated by its maker): "
                     + ", ".join(f"{k}: {v['base']} ({v['source']})" for k, v in e["lineage"].items()))
        if e.get("refused"):
            L.append(f"\nRefused: {e['refused']['why']}.")
        if e.get("lesson"):
            L.append(f"\n**What we learned:** {e['lesson']}")
        v = e.get("verdict") or {}
        if v.get("per_skill"):
            L += ["", "| Skill | Merged | Best parent | Result |", "|---|---|---|---|"]
            L += [f"| {k} | {r['merged']} | {r['best_parent']} | {r['result']} |" for k, r in v["per_skill"].items()]
        if v.get("parents"):
            L += ["", "Trust (false premises, not inventing, contradictions, consistency): merged "
                  f"{(v.get('merged') or {}).get('trust', '-')}; parents: "
                  + ", ".join(f"{r.split('/')[-1]} {p.get('trust', '-')}" for r, p in v["parents"].items())]
        for s in e["sessions"]:
            if s.get("void"):
                L.append(f"- Session {s['at'][:16]}: VOID (not counted): {s['void']}")
                continue
            L.append(f"- Session {s['at'][:16]}: Kaggle {s.get('kaggle_status')}; "
                     + ("graded" if s.get("graded") else "not graded: " + "; ".join(s.get("errors") or ["?"])[:300])
                     + ("" if s.get("same_model_as_before", True) else " (WARNING: the merged file differed from session 1)"))
    text = "\n".join(L) + "\n"
    out = (DOCS if store == STORE else store / "docs") / "LAB.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists() or out.read_text() != text:
        out.write_text(text)
    return text


def runner_has_kaggle(env=None, now=None) -> bool:
    """True when the scheduled runner's last health check (under 12 h old) saw the Kaggle key.

    Then the runner does the lab's Kaggle steps itself, and a Claude session must not also do them: two
    collectors would push the same job twice and write the same registry files from two places."""
    import os
    env = os.environ if env is None else env
    if env.get("GITHUB_ACTIONS") == "true":
        return False
    from . import health
    h = health.load() or {}
    k = h.get("keys") or {}
    try:
        when = dt.datetime.fromisoformat(h["updated"].replace("Z", "+00:00"))
        age = ((now or dt.datetime.now(dt.timezone.utc)) - when).total_seconds()
    except (KeyError, TypeError, ValueError):
        return False
    return bool(k.get("checked")) and "KAGGLE_API_TOKEN" in (k.get("present") or []) and age < 12 * 3600


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="hive.lab")
    sub = ap.add_subparsers(dest="cmd", required=True)
    st = sub.add_parser("step")
    st.add_argument("--force", action="store_true", help="run even though the runner has the Kaggle key")
    sub.add_parser("plan")
    sub.add_parser("notebook")
    a = ap.parse_args(argv)
    if a.cmd == "step":
        if not a.force and runner_has_kaggle():
            print(json.dumps({"skipped": "the scheduled runner has the Kaggle key and does the lab's steps; "
                                         "use --force only if it has stopped"}, indent=1))
            return 0
        print(json.dumps(step(), indent=1))
    elif a.cmd == "plan":
        from .evals import STORE as ESTORE
        print(json.dumps(plan_next(_read(ESTORE / "scoreboard.json")), indent=1))
    else:
        print(notebook())
    return 0


if __name__ == "__main__":
    sys.exit(main())
