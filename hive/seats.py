"""Hive seats: local models as hive members, observer evaluation and promotion (spec 04 §§8-9;
creator requirements 7 and 13).

- `LocalModel`: a recruited GGUF model run in-process through llama.cpp (no server, no key), with the
  same `complete()` interface as every other provider, so the council treats it like any mind.
- `members(ledger)`: who sits where, from the ledger's permission entries: observers and full seats.
- `evaluate(ledger, module)`: a measurable review of an observer's record, written to the ledger every
  time (history is never overwritten). It never promotes: the seats vote on that (hive/council.py, staged
  pipeline). A "strong record" means ALL of:
    * at least PROMOTE_MIN_COUNTED contributions that counted (used in a final answer, or endorsed by a
      full member other than itself),
    * over at least PROMOTE_MIN_QUESTIONS different questions,
    * a usefulness rate (counted / all contributions) of at least PROMOTE_MIN_RATE,
    * independent verification: endorsements from at least PROMOTE_MIN_ENDORSERS different full members,
      or at least one contribution used in a final answer.
  A promotion (by seat vote) is a new permission entry pointing to the vote; nothing earlier is changed.
  Full members keep their seat while mentoring observers (their endorsements and rejections, with
  reasons, are stored with each observer contribution as training feedback).
"""
from __future__ import annotations

import json
import os
import re
import threading
from pathlib import Path

from .providers import Provider, ProviderError, Reply

ROOT = Path(__file__).resolve().parent.parent
RECRUITS = ROOT / "registry" / "verification" / "recruits-latest.json"

PROMOTE_MIN_COUNTED = 3
PROMOTE_MIN_QUESTIONS = 2
PROMOTE_MIN_RATE = 0.4
PROMOTE_MIN_ENDORSERS = 2


class LocalModel(Provider):
    """A recruited GGUF model, loaded once and run in this process."""
    name = "local"
    _lock = threading.Lock()  # one local generation at a time: they share the CPU

    def __init__(self, repo: str, path: str | Path, n_ctx: int = 8192, lora: str | Path | None = None,
                 opts: dict | None = None):
        # opts (from the model's activation record, "local"): its recommended sampling, a larger token budget for
        # reasoning models (they think before answering), and a smaller context to fit this machine's RAM.
        self.opts = dict(opts or {})
        n_ctx = self.opts.get("n_ctx", n_ctx)
        self.model, self.path, self.n_ctx, self._llm = repo, str(path), n_ctx, None
        self.lora = str(lora) if lora else None  # the apprentice: foundation GGUF + its trained adapter
        self.researcher = bool(lora)  # the apprentice researches before it judges (hive/research.py)

    def _load(self):
        if self._llm is None:
            size = Path(self.path).stat().st_size + (Path(self.lora).stat().st_size if self.lora else 0)
            kv = self._meta().get("kv_bytes_per_token", 0) * self.n_ctx
            need = max(self.opts.get("mem_gb") or 0, (size + kv) / 1e9 + headroom_gb(size))
            free = free_memory_gb()
            if free is not None and free < need:
                raise ProviderError(f"{self.model}: not enough free memory to load (needs {need:.1f} GB, {free:.1f} GB free); "
                                    "skipped so the machine is not overloaded")
            from llama_cpp import Llama
            self._llm = Llama(model_path=self.path, n_ctx=self.n_ctx, n_threads=os.cpu_count(), verbose=False,
                              **({"lora_path": self.lora} if self.lora else {}))
        return self._llm

    def _meta(self) -> dict:
        """The model's trained context and cache cost per token, read from the GGUF header (no weights loaded)."""
        if getattr(self, "_meta_cache", None) is None:
            m = {}
            try:
                from llama_cpp import Llama
                md = Llama(model_path=self.path, vocab_only=True, verbose=False).metadata
                arch = md.get("general.architecture", "")
                g = lambda k: int(md[f"{arch}.{k}"]) if f"{arch}.{k}" in md else None
                heads, kv, emb = g("attention.head_count"), g("attention.head_count_kv"), g("embedding_length")
                head_dim = g("attention.key_length") or (emb // heads if emb and heads else None)
                m["trained_ctx"] = g("context_length")
                if g("block_count") and head_dim:
                    m["kv_bytes_per_token"] = 2 * g("block_count") * (kv or heads) * head_dim * 2  # K and V, f16
            except Exception:
                pass
            self._meta_cache = m
        return self._meta_cache

    def context_tokens(self) -> int:
        """The most this model can read here: its trained maximum, limited by memory free right now."""
        meta = self._meta()
        trained = meta.get("trained_ctx") or self.n_ctx
        kv = meta.get("kv_bytes_per_token")
        free = free_memory_gb()
        if not kv or free is None:
            return min(trained, self.n_ctx)
        loaded = self._llm is not None
        size = Path(self.path).stat().st_size
        spare = free * 1e9 - (0 if loaded else size) - headroom_gb(size) * 1e9
        mem_ctx = int(spare / kv) + (self.n_ctx if loaded else 0)
        return max(2048, min(trained, mem_ctx, self.opts.get("max_ctx", trained)))

    def unload(self) -> None:
        """Free the model's RAM (observers run one after another, so only one is held at a time)."""
        with self._lock:
            self._llm = None
            import gc
            gc.collect()

    def complete(self, system: str, user: str, *, max_tokens: int = 700, role: str = "") -> Reply:
        from .fit import tokens
        reply = self.opts.get("max_tokens") or min(max_tokens, 1200)
        needed = tokens(system) + tokens(user) + reply + 256
        if needed > self.n_ctx:  # grow the window to fit everything, as far as the model and free memory allow
            grown = min(self.context_tokens(), -(-needed // 1024) * 1024)
            if grown > self.n_ctx:
                self.unload()
                self.n_ctx = grown
        budget = (self.n_ctx - max_tokens - 200) * 3  # last resort only: callers use hive/fit.py to avoid this
        if len(system) + len(user) > budget:
            user = user[: max(0, budget - len(system) - 200)] + "\n[... cut to fit this model's context ...]\n" + user[-200:]
        if self.opts.get("reasoning"):
            return self._reason(system, user)
        with self._lock:
            try:
                r = self._load().create_chat_completion(
                    messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                    max_tokens=self.opts.get("max_tokens") or min(max_tokens, 1200),
                    **{k: self.opts[k] for k in ("temperature", "top_p", "top_k") if k in self.opts}
                    | ({} if "temperature" in self.opts else {"temperature": 0.2}))
            except Exception as e:
                raise ProviderError(f"{self.model}: {type(e).__name__}: {e}") from e
        raw = r["choices"][0]["message"]["content"] or ""
        text = "" if ("<think>" in raw and "</think>" not in raw) else re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
        return Reply(text, r["usage"]["prompt_tokens"], r["usage"]["completion_tokens"], self.model)


MEM_HEADROOM_GB = 2.0  # runtime on top of the model file and its context cache (small models)


def headroom_gb(file_bytes: float) -> float:
    """Compute buffers grow with model size: Phi-4-reasoning (9.05 GB file, 6144 context) peaked 3.6 GB above its file
    and cache on this machine, so the margin is 1.5 GB plus a quarter of the file size (3.8 GB for it)."""
    return max(MEM_HEADROOM_GB, 1.5 + 0.25 * file_bytes / 1e9)


def free_memory_gb() -> float | None:
    """Memory free for a new model right now (the container's limit, else the machine's)."""
    try:
        cg = Path("/sys/fs/cgroup")
        if (cg / "memory.max").exists() and (cg / "memory.max").read_text().strip() != "max":
            return (int((cg / "memory.max").read_text()) - int((cg / "memory.current").read_text())) / 1e9
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1e6
    except (OSError, ValueError):
        pass
    return None


def _activation(repo: str) -> dict:
    try:
        return json.loads(RECRUITS.read_text()).get("activations", {}).get(repo, {})
    except (OSError, ValueError):
        return {}


def local_opts(repo: str) -> dict:
    return dict(_activation(repo).get("local") or {})


def _reason_impl(self, system: str, user: str) -> Reply:
    """Reasoning models: generate from the model's own chat template and keep special tokens, because llama.cpp's
    chat completion drops the <think> markers and the reasoning would run into the answer. Only the text after
    </think> is the answer; reasoning that never closes within the budget is no answer."""
    from llama_cpp.llama_chat_format import Jinja2ChatFormatter
    with self._lock:
        try:
            llm = self._load()
            md = llm.metadata
            tok = lambda k: llm.detokenize([int(md[k])], special=True).decode() if k in md else ""
            fmt = Jinja2ChatFormatter(md["tokenizer.chat_template"], eos_token=tok("tokenizer.ggml.eos_token_id"),
                                      bos_token=tok("tokenizer.ggml.bos_token_id"))
            msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
            if "ZZ_SYS_MARK" not in fmt(messages=[{"role": "system", "content": "ZZ_SYS_MARK"},
                                                  {"role": "user", "content": "x"}]).prompt:
                # the template drops our system prompt (Phi-4-reasoning): put the instructions in the user turn
                msgs = [{"role": "user", "content": f"INSTRUCTIONS:\n{system}\n\n{user}"}]
            prompt = fmt(messages=msgs).prompt
            ids = llm.tokenize(prompt.encode(), add_bos=False, special=True)
            budget = min(self.opts.get("max_tokens", 2500), self.n_ctx - len(ids) - 8)
            out = []
            for t in llm.generate(ids, temp=self.opts.get("temperature", 0.8), top_p=self.opts.get("top_p", 0.95),
                                  top_k=self.opts.get("top_k", 50), reset=True):
                if t == llm.token_eos() or len(out) >= budget:
                    break
                out.append(t)
            raw = llm.detokenize(out, special=True).decode(errors="ignore")
        except Exception as e:
            raise ProviderError(f"{self.model}: {type(e).__name__}: {e}") from e
    text = re.sub(r"<\|[a-z_]+\|>", "", raw.split("</think>")[-1]).strip() if "</think>" in raw else ""
    return Reply(text, len(ids), len(out), self.model)


LocalModel._reason = _reason_impl


def model_path(repo: str) -> Path | None:
    """Where the activation test put this model's GGUF file (only models that passed are kept)."""
    act = _activation(repo)
    if not act.get("passed"):
        return None
    # A model verified on the Kaggle GPU may also have a local copy, tested on this machine ("local").
    p = (act.get("local") or {}).get("path") or act.get("path") or (Path.home() / "models" / act.get("gguf_repo", "").replace("/", "__") / act.get("file", ""))
    try:   # a path recorded on another machine may be unreadable here (the runner cannot read /root): not present
        return Path(p) if p and Path(p).is_file() else None
    except OSError:
        return None


def members(ledger) -> dict[str, list[str]]:
    seats = ledger.seats()
    return {"observer": sorted(m for m, s in seats.items() if s == "observer"),
            "seat": sorted(m for m, s in seats.items() if s == "seat")}


def local_members(ledger, seat: str, live_only: bool = False) -> list[tuple[str, LocalModel]]:
    """Local models that hold `seat` and are present on this machine. live_only: only those fast enough here to
    take a turn in a live debate (a model marked "live": false works through Kaggle batch reviews instead)."""
    from . import apprentice, switches
    out, off = [], switches.off_set()
    for repo in members(ledger)[seat]:
        if repo in off:   # the creator switched this member off in the app (hive/switches.py)
            continue
        if repo == apprentice.NAME:  # the hive's own model: foundation + newest trained adapter
            base, lora = model_path(apprentice.FOUNDATION), apprentice.current_adapter()
            if base and lora:
                out.append((repo, LocalModel(repo, base, lora=lora)))
            continue
        p = model_path(repo)
        if p and p.suffix != ".gguf":  # specialists (speech, voice) hold seats but are not text minds
            continue
        if p and not (live_only and local_opts(repo).get("live") is False):
            out.append((repo, LocalModel(repo, p, opts=local_opts(repo))))
    return out


# ---- seat rule (creator, 2026-12-10) -----------------------------------------------------------------
# A model that passes its activation test gets a full seat. A model that fails becomes an observer only if it
# scores better than every current observer; otherwise it gets no seat. (Replaces "new modules start as observers".)
def test_score(rec: dict) -> tuple:
    """(share of tests passed, speed) from an activation record; higher is better."""
    tests = rec.get("tests") or []
    share = sum(1 for t in tests if t.get("passed")) / len(tests) if tests else (1.0 if rec.get("passed") else 0.0)
    return (round(share, 3), rec.get("tokens_per_s") or 0.0)


def seat_after_test(ledger, repo: str, rec: dict, evidence_id: int | None = None) -> str | None:
    """Apply the seat rule to one tested model; returns the seat granted (or None)."""
    from . import apprentice
    ref = f" (entry #{evidence_id})" if evidence_id else ""
    current = ledger.seats().get(repo)
    if rec.get("passed"):
        if current != "seat":
            ledger.grant_seat(repo, "seat", f"Passed its activation test{ref}: full seat (creator's rule, 2026-12-10)")
        return "seat"
    try:
        acts = json.loads(RECRUITS.read_text()).get("activations", {})
    except (OSError, ValueError):
        acts = {}
    rivals = [test_score(acts[m]) for m in members(ledger)["observer"] if m in acts and m not in (repo, apprentice.NAME)]
    mine = test_score(rec)
    if mine[0] > 0 and all(mine > r for r in rivals) and current is None:
        best = max(rivals) if rivals else None
        ledger.grant_seat(repo, "observer", f"Failed its activation test{ref} but scored {mine} , better than every "
                                            f"current observer (best {best}): observer (creator's rule, 2026-12-10)")
        return "observer"
    return current


def apply_seat_rule(ledger) -> dict:
    """Bring every tested model in line with the seat rule (passed observers move up to full seats)."""
    try:
        acts = json.loads(RECRUITS.read_text()).get("activations", {})
    except (OSError, ValueError):
        acts = {}
    out = {}
    for repo, rec in acts.items():
        if rec.get("passed") and ledger.seats().get(repo) != "seat":
            out[repo] = seat_after_test(ledger, repo, rec)
    return out


LOCAL_SEATS_PER_QUESTION = 1  # local full members take turns in live debates (CPU: one at a time is already minutes)


def pick_live_members(ledger, k: int = LOCAL_SEATS_PER_QUESTION) -> list[tuple[str, LocalModel]]:
    """Local full members fast enough for live turns, in fair rotation (fewest recorded answers first)."""
    pool = local_members(ledger, "seat", live_only=True)
    turns: dict[str, int] = {}
    for c in ledger.entries("contribution"):
        if c.data.get("seat") == "seat":
            turns[c.actor] = turns.get(c.actor, 0) + 1
    pool.sort(key=lambda m: (turns.get(m[0], 0), Path(m[1].path).stat().st_size, m[0]))
    return pool[:k]


OBSERVERS_PER_QUESTION = 2  # CPU budget: each local note takes minutes on this machine


def pick_observers(ledger, k: int = OBSERVERS_PER_QUESTION) -> list[tuple[str, LocalModel]]:
    """Fair rotation: the observers with the fewest recorded turns (contributions or outcomes) go next;
    ties go to the smaller model (faster), then by name. Everyone gets turns; nobody is skipped for good."""
    # Models too slow for a live turn on this machine ("live": false) review on Kaggle instead (hive/kaggle_review.py).
    pool = [m for m in local_members(ledger, "observer") if m[1].opts.get("live", True)]
    turns = {}
    for e in ledger.entries("evidence"):
        if e.title.startswith("Hive question"):
            for name in (e.data.get("observer_outcomes") or {}) or e.data.get("observers", []):
                turns[name] = turns.get(name, 0) + 1
    pool.sort(key=lambda m: (turns.get(m[0], 0), Path(m[1].path).stat().st_size, m[0]))
    return pool[:k]


def stats(ledger, module: str) -> dict:
    contribs = [e for e in ledger.entries("contribution") if e.actor == module]
    counted = [e for e in contribs if e.data.get("counted")]
    endorsers = {m for e in contribs for m in e.data.get("endorsed_by", []) if m != module}
    return {"contributions": len(contribs), "counted": len(counted), "used": sum(1 for e in contribs if e.data.get("used")),
            "questions": len({r for e in counted for r in e.refs}), "endorsers": sorted(endorsers),
            "rate": round(len(counted) / len(contribs), 3) if contribs else 0.0, "evidence": [e.id for e in counted]}


def evaluate(ledger, module: str, record: bool = True) -> dict:
    """Review an observer against the promotion rules; promote if every rule is met."""
    s = stats(ledger, module)
    checks = {
        f"at least {PROMOTE_MIN_COUNTED} contributions counted": s["counted"] >= PROMOTE_MIN_COUNTED,
        f"over at least {PROMOTE_MIN_QUESTIONS} questions": s["questions"] >= PROMOTE_MIN_QUESTIONS,
        f"usefulness rate at least {PROMOTE_MIN_RATE}": s["rate"] >= PROMOTE_MIN_RATE,
        f"independently verified ({PROMOTE_MIN_ENDORSERS}+ endorsing members, or used in a final answer)":
            len(s["endorsers"]) >= PROMOTE_MIN_ENDORSERS or s["used"] >= 1,
    }
    # The creator (2026-12-13, docs/hive/HIVE-DESIGN.md): an observer earns a full seat when the seats discuss its
    # genuinely useful input and VOTE for it (council.py, _promotion_votes) - a judgement, never an automatic count.
    # These numbers are the record the seats and the creator see; meeting them only marks a strong candidate.
    strong = all(checks.values()) and ledger.seats().get(module) == "observer"
    result = {"module": module, "stats": s, "checks": checks, "strong_record": strong, "promoted": False}
    if record:
        ledger.add("evidence", f"Seat evaluation {module}: {'strong record' if strong else 'stays observer'} "
                   f"({s['counted']}/{s['contributions']} counted, {s['questions']} questions)",
                   division="training", actor="hive.seats", actor_type="system",
                   refs=s["evidence"][-20:], data={"stats": s, "checks": checks})
    return result


def evaluate_all(ledger) -> list[dict]:
    return [evaluate(ledger, m) for m in members(ledger)["observer"] if stats(ledger, m)["contributions"]]
