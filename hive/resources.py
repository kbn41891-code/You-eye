"""Resource division: registry, expiry ledger, continuity, workload planning and research intake.

The creator's directive (2026-12-10, "Autonomous self-optimization, resource acquisition & continuity") asks
for a permanent division that finds, measures and uses every legitimate free resource, never loses work
when a temporary resource ends, and only recommends what evidence supports. This module is that division's
machinery. What it does, and what it deliberately does not do:

* Registry (`registry/resources/resources.json`): one entry per resource with the fields the directive's
  section 6 lists. A value is either measured (with `measured_at`) or comes from a cited source; anything not
  known is the string "unknown", never a guess.
* Probes (`probe`): live checks of what can be measured from here (this container's CPU, RAM and disk; Kaggle
  GPU hours and refresh time; Manus credits; Hugging Face back end health; provider cool-downs).
* Warnings (`warnings`): resources that expire or reset soon, temporary resources without a verified backup
  or a replacement, and anything at risk.
* Continuity (`continuity`): before a temporary resource ends (this container ends with every session) it
  backs up everything not in git, restore-checks every copy, repairs under-replicated memory originals, and
  lists what is still only here. It never deletes anything (directive §3: no copy is abandoned before its
  replacement is verified).
* Planning (`plan`): which available resource should take a workload, and why.
* Research intake (`propose`, `research_task`): candidates go through the directive's §5 pipeline:
  proposed -> exists_verified -> tested -> measured -> integrated, or rejected. The free-only rules apply on
  intake: anything that needs a card, is a non-renewing one-time credit pool or a trial is refused
  (decision 21). Nothing here signs up for accounts, buys, or works around a provider's limits (§7).

  python -m hive.resources status | probe | warn | continuity [--local-only] | plan KIND |
                          propose NAME --provider P --category C --claim TEXT --source URL [...] | research
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "registry" / "resources" / "resources.json"
MODELS = Path.home() / "models"

FIELDS = ["id", "name", "provider", "category", "temporary", "capacity", "performance", "access", "cost",
          "restrictions", "licensing", "renewal", "expires_at", "backup_destination", "migration_deadline",
          "replacement", "status", "measured_benefit", "measured_at", "sources", "notes"]
CATEGORIES = {"compute_cpu", "compute_gpu", "ram", "storage", "database", "memory", "model_access", "agent",
              "network", "credits", "software"}
STAGES = ["proposed", "exists_verified", "tested", "measured", "integrated", "rejected"]
UNKNOWN = "unknown"

# Workload -> resources able to take it, best first. `plan` picks the first that is available now.
WORKLOADS = {
    "gpu_large_model": ["kaggle-gpu"],
    "image_generation": ["kaggle-gpu"],
    "training": ["kaggle-gpu"],
    "cpu_small_model": ["container"],
    "speech": ["container"],
    "text_reasoning": ["gemini-free", "groq-free", "openrouter-free", "container"],
    "agent_web_task": ["manus-credits"],
    "durable_storage": ["hf-datasets", "github-repo"],
    "backup": ["hf-datasets", "container"],
}


def _ts(t: float | None = None) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t or time.time()))


def _parse(ts: str | None) -> float | None:
    if not isinstance(ts, str) or ts == UNKNOWN:
        return None
    try:
        d = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()


def entry(**kw) -> dict:
    e = {f: kw.get(f, UNKNOWN) for f in FIELDS}
    e["sources"] = kw.get("sources", [])
    if e["category"] not in CATEGORIES:
        raise ValueError(f"category must be one of {sorted(CATEGORIES)}")
    if e["status"] not in STAGES:
        raise ValueError(f"status must be one of {STAGES}")
    return e


# The starting registry: only what has been used or measured in this project, with where each fact came from.
SEED = [
    entry(id="container", name="Claude Code cloud container", provider="Anthropic (creator's Claude Code session)",
          category="compute_cpu", temporary=True, access="the development session itself",
          cost="included in the creator's Claude plan; no separate charge",
          restrictions="ephemeral: reclaimed after inactivity or when the session ends; outbound network via proxy",
          renewal="a fresh container is built for each session (repository re-cloned; ~/models and .memory are not kept)",
          backup_destination="git push (code, registry) + memory.backup (local copy and private HF dataset youeye-backups)",
          migration_deadline="before every session ends: run `python -m hive.resources continuity`",
          replacement="next session's container (re-clone; restore .memory from backups; re-download public weights)",
          status="integrated", sources=["measured by probe"]),
    entry(id="kaggle-gpu", name="Kaggle notebooks GPU", provider="Kaggle (account korynewman)", category="compute_gpu",
          temporary=True, access="Kaggle API, hive/kaggle_gpu.py", cost="free; job refused if 'pay to scale' is on",
          restrictions="weekly GPU-hour quota; jobs are batch only (no live serving)", renewal="weekly quota refresh",
          backup_destination="results pulled into registry/verification and the ledger after each job",
          replacement="none free with comparable GPU found (decision log); CPU in the container as a slow fallback",
          status="integrated", sources=["Kaggle API /kernels/quota (measured by probe)"]),
    entry(id="hf-datasets", name="Hugging Face private datasets", provider="Hugging Face (free account, cannot pay)",
          category="storage", temporary=False, capacity="100 GB private storage (official docs, 2026-12-09)",
          access="storage/hf_backend.py (refuses an account that can be billed)", cost="free",
          restrictions="each write is one commit; files up to 50 GB", renewal="permanent free allowance",
          backup_destination="local copy in .memory/backups (and the next session's backups)",
          replacement="GitHub repository for small files; other providers need the creator's accounts",
          status="integrated", sources=["storage/hf_backend.py docstring", "backup restore checks in the ledger"]),
    entry(id="github-repo", name="GitHub repository kbn41891-code/You-eye", provider="GitHub", category="storage",
          temporary=False, access="git push to the session branch", cost="free",
          restrictions="code and small records only (large files belong elsewhere)", renewal="permanent",
          backup_destination="Hugging Face backups hold the databases git does not", replacement="hf-datasets",
          status="integrated", sources=["used every session"],
          notes="GitHub Actions minutes are not used yet (always-on runner awaits the creator's decision)"),
    entry(id="gemini-free", name="Gemini API free tier", provider="Google", category="model_access", temporary=True,
          access="hive/gemini_provider.py", cost="free tier", restrictions="per-model daily request caps",
          renewal="daily reset", replacement="groq-free, openrouter-free, local GGUF models",
          backup_destination="nothing is kept there: every answer is saved to the ledger and memory as it arrives",
          status="integrated", sources=["live use; quota errors recorded in work_cooldown.json"]),
    entry(id="groq-free", name="Groq free tier", provider="Groq", category="model_access", temporary=True,
          access="hive/providers.py", cost="free tier", restrictions="per-model rate and daily limits",
          renewal="daily/minute reset", replacement="gemini-free, openrouter-free", backup_destination="nothing is kept there: every answer is saved to the ledger and memory as it arrives",
          status="integrated",
          sources=["onboarding connection check"]),
    entry(id="openrouter-free", name="OpenRouter free models", provider="OpenRouter", category="model_access",
          temporary=True, access="hive/providers.py", cost="free models only",
          restrictions="50 free requests per day on this account", renewal="daily reset",
          replacement="gemini-free, groq-free", backup_destination="nothing is kept there: every answer is saved to the ledger and memory as it arrives",
          status="integrated", sources=["onboarding connection check"]),
    entry(id="manus-credits", name="Manus credits", provider="Manus", category="agent", temporary=True,
          access="hive/manus.py (spending guard, purchase tripwire)",
          cost="existing credits only; the hive never buys (account has a card: guarded)",
          restrictions="paced daily allowance; about 21 credits per review turn (measured)",
          renewal="refresh credits per Manus's plan (amount read live)", replacement="none equivalent (senior council)",
          backup_destination="every Manus answer is saved in registry/reviews and the ledger as it arrives",
          status="integrated", sources=["Manus API usage.availableCredits (measured by probe)"]),
    entry(id="local-models", name="Local GGUF models in ~/models", provider="public Hugging Face repositories",
          category="model_access", temporary=True, access="llama.cpp on the container CPU",
          cost="free (open weights)", restrictions="lost with the container; CPU speed only",
          renewal="re-download each session", backup_destination="not backed up: public weights, re-downloadable; "
          "the hive's own adapters are backed up by memory.backup",
          replacement="re-download from the source repositories recorded in the registry", status="integrated",
          sources=["measured by probe"]),
]


def load(path: Path = REGISTRY) -> list[dict]:
    if path.exists():
        return json.loads(path.read_text())
    return [dict(e) for e in SEED]


def save(rows: list[dict], path: Path = REGISTRY) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, indent=1) + "\n")


def find(rows: list[dict], rid: str) -> dict | None:
    return next((r for r in rows if r["id"] == rid), None)


# ---- probes ------------------------------------------------------------------------------------------------
def probe_container() -> dict:
    mem = {}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            k, v = line.split(":", 1)
            mem[k] = int(v.split()[0]) * 1024
    except OSError:
        pass
    du = shutil.disk_usage(ROOT)
    return {"capacity": {"cpus": os.cpu_count(), "ram_gb": round(mem.get("MemTotal", 0) / 1e9, 1),
                         "ram_available_gb": round(mem.get("MemAvailable", 0) / 1e9, 1),
                         "disk_free_gb": round(du.free / 1e9, 1), "disk_total_gb": round(du.total / 1e9, 1)}}


def probe_local_models(models: Path = MODELS) -> dict:
    files = [p for p in models.rglob("*") if p.is_file()] if models.is_dir() else []
    return {"capacity": {"models": len([d for d in models.iterdir() if d.is_dir()]) if models.is_dir() else 0,
                         "files": len(files), "gb": round(sum(p.stat().st_size for p in files) / 1e9, 1)}}


def probe_kaggle() -> dict:
    from hive import kaggle_gpu
    q = kaggle_gpu.quota()
    out = {"capacity": {"gpu_hours_left": q["gpu_hours_left"]}, "expires_at": q.get("refresh") or UNKNOWN}
    if q["pay_to_scale"]:
        out["notes"] = "WARNING: pay to scale is on; GPU jobs are refused until it is off"
    return out


def probe_manus() -> dict:
    from hive.manus import Manus, allowance, free_credits
    m = Manus()
    try:
        c = m.credits()
        return {"capacity": {"total_credits": c.get("total_credits"), "free_credits": free_credits(c),
                             "today_allowance": allowance(c), "spent_today": m.spent_today()}}
    finally:
        m.db.close()


def probe_cooldowns(path: Path = ROOT / ".memory" / "work_cooldown.json", now: float | None = None) -> dict:
    """Cloud models resting after hitting a limit (written by the work queue): model -> resting until."""
    try:
        cd = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    now = now or time.time()
    return {k: _ts(v) for k, v in cd.items() if isinstance(v, (int, float)) and v > now}


def _key_check(url: str, env: str, header: str = "Authorization", prefix: str = "Bearer ") -> dict:
    """A free request that only proves the key works (lists models; uses no quota)."""
    import urllib.error
    import urllib.request
    key = os.environ.get(env) or "injected-by-proxy"   # inside a Claude session the proxy supplies it
    req = urllib.request.Request(url, headers={header: prefix + key, "User-Agent": "youeye-hive/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return {"key_check": f"ok (HTTP {r.status})", "key_source": "environment" if os.environ.get(env) else "proxy"}
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"key rejected or missing: HTTP {e.code}") from e


def probe_gemini() -> dict:
    return _key_check("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1", "GEMINI_API_KEY",
                      header="x-goog-api-key", prefix="")


def probe_groq() -> dict:
    return _key_check("https://api.groq.com/openai/v1/models", "GROQ_API_KEY")


def free_openrouter_models(prefer: str = "google/gemma-4-31b-it:free") -> list[str]:
    """Models that are free right now (price 0 for input and output). Free lists change: models move to paid."""
    import urllib.request
    with urllib.request.urlopen("https://openrouter.ai/api/v1/models", timeout=30) as r:
        data = json.loads(r.read())["data"]
    free = [m["id"] for m in data if m["id"].endswith(":free")
            and float(m["pricing"].get("prompt", 1)) == 0 and float(m["pricing"].get("completion", 1)) == 0]
    if not free:
        raise RuntimeError("OpenRouter lists no free models right now")
    return sorted(free, key=lambda m: m != prefer)


def probe_openrouter() -> dict:
    """Key check, plus one tiny call to a free model: proves a key with a $0 credit limit still serves the
    free models (the creator set the limit to 0 so nothing can ever be spent). Uses 1 of 50 daily requests."""
    import urllib.error
    import urllib.request
    out = _key_check("https://openrouter.ai/api/v1/key", "OPENROUTER_API_KEY")
    key = os.environ.get("OPENROUTER_API_KEY") or "injected-by-proxy"
    for model in free_openrouter_models()[:3]:
        body = json.dumps({"model": model, "max_tokens": 5,
                           "messages": [{"role": "user", "content": "Reply with: ok"}]}).encode()
        req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=body, method="POST",
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                              "User-Agent": "youeye-hive/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                json.loads(r.read())
            out["free_model_call"], out["free_model"] = "ok", model
            break
        except urllib.error.HTTPError as e:
            out["free_model_call"] = f"failed: HTTP {e.code} {e.read()[:160].decode(errors='replace')}"
            if e.code != 429:
                break          # 429 = that model is busy upstream: try the next free one
    return out


HF_BACKUPS = "Kory9366/youeye-backups"


def probe_hf_storage(repo: str = HF_BACKUPS) -> dict:
    """How much of the free Hugging Face allowance the backups use (sums file sizes; reads only)."""
    from huggingface_hub import HfApi
    used = sum(getattr(f, "size", 0) or 0 for f in HfApi().list_repo_tree(repo, repo_type="dataset", recursive=True))
    return {"capacity": {"safe_gb": 100, "used_gb": round(used / 1e9, 3),
                         "source": "official docs, 2026-12-09: 100 GB private storage on a free account"}}


def probe_github_storage(repo: str = "kbn41891-code/You-eye") -> dict:
    """Repository size as GitHub reports it (kilobytes); read-only, uses the gh command."""
    kb = int(subprocess.run(["gh", "api", f"repos/{repo}", "--jq", ".size"], capture_output=True, text=True,
                            check=True, timeout=60).stdout.strip())
    return {"capacity": {"safe_gb": 1, "used_gb": round(kb / 1e6, 3),
                         "source": "GitHub docs: keep repositories ideally under 1 GB, strongly under 5 GB; files under 100 MB"}}


PROBES = {"container": probe_container, "hf-datasets": probe_hf_storage, "github-repo": probe_github_storage, "local-models": probe_local_models, "kaggle-gpu": probe_kaggle,
          "manus-credits": probe_manus, "gemini-free": probe_gemini, "groq-free": probe_groq,
          "openrouter-free": probe_openrouter}


def probe(rows: list[dict] | None = None, *, probes: dict | None = None, ledger=None) -> dict:
    """Measure everything that can be measured now; failures are recorded, never hidden."""
    rows = rows if rows is not None else load()
    report = {}
    for rid, fn in (probes or PROBES).items():
        r = find(rows, rid)
        if r is None:
            continue
        try:
            got = fn()
            r.update(got)
            r["measured_at"] = _ts()
            if str(r.get("notes", "")).startswith("probe failed"):
                r["notes"] = UNKNOWN   # the old failure no longer applies
            report[rid] = got
        except Exception as e:  # noqa: BLE001 - an unreachable resource is itself a measurement
            report[rid] = {"error": f"{type(e).__name__}: {str(e)[:160]}"}
            r["notes"] = f"probe failed {_ts()}: {report[rid]['error']}"
    rest = probe_cooldowns()
    if rest:
        report["resting_models"] = rest
    if ledger is not None:
        ledger.add("evidence", "Resource probe", body=json.dumps(report, indent=1)[:20000], division="infrastructure",
                   actor="resources", actor_type="system", status="executed", data={"resources": sorted(report)})
    return report


# ---- warnings ----------------------------------------------------------------------------------------------
def warnings(rows: list[dict], now: float | None = None, within_h: float = 48) -> list[str]:
    now = now or time.time()
    out = []
    for r in rows:
        if r["status"] == "rejected":
            continue
        t = _parse(r.get("expires_at"))
        if t is not None and t - now <= within_h * 3600:
            hours = round((t - now) / 3600, 1)
            out.append(f"{r['id']}: {'expired' if hours < 0 else f'resets or expires in {hours} h'} "
                       f"({r['expires_at']}); replacement: {r.get('replacement')}")
        if r.get("temporary") is True and r["status"] == "integrated":
            if r.get("backup_destination") in (None, UNKNOWN, ""):
                out.append(f"{r['id']}: temporary resource with no backup destination")
            if r.get("replacement") in (None, UNKNOWN, ""):
                out.append(f"{r['id']}: temporary resource with no replacement")
        cap = r.get("capacity")
        if isinstance(cap, dict):
            if cap.get("gpu_hours_left") and t is not None and 0 < t - now <= within_h * 3600 and cap["gpu_hours_left"] >= 3:
                out.append(f"{r['id']}: {cap['gpu_hours_left']} unused GPU hours are lost at the reset: schedule GPU work now")
            if cap.get("gpu_hours_left") is not None and cap["gpu_hours_left"] < 3:
                out.append(f"{r['id']}: only {cap['gpu_hours_left']} GPU hours left before refresh")
            if cap.get("disk_free_gb") is not None and cap["disk_free_gb"] < 5:
                out.append(f"{r['id']}: only {cap['disk_free_gb']} GB disk free")
            if cap.get("total_credits") is not None and cap["total_credits"] < 100:
                out.append(f"{r['id']}: only {cap['total_credits']} credits left")
    return out


# ---- continuity --------------------------------------------------------------------------------------------
def git_state(root: Path = ROOT) -> dict:
    def g(*a):
        return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, check=False).stdout.strip()
    branch = g("rev-parse", "--abbrev-ref", "HEAD")
    dirty = [line for line in g("status", "--porcelain").splitlines() if line]
    ahead = g("rev-list", "--count", f"origin/{branch}..HEAD") if branch else ""
    return {"branch": branch, "uncommitted": dirty, "unpushed_commits": int(ahead) if ahead.isdigit() else None}


def continuity(*, local_only: bool = False, ledger=None, root: Path = ROOT, backup_run=None, scrub=None) -> dict:
    """Make the end of this container lose nothing: back up and restore-check, repair replicas, list leftovers.

    Deletes nothing. Returns `at_risk`: things that would still be lost if the container ended now."""
    from memory import backup
    rep = {"at_risk": []}
    b = (backup_run or backup.run)(root=root, local_only=local_only, ledger=ledger)
    rep["backup"] = {"backed_up": sorted(b["backed_up"]), "unchanged": len(b["unchanged"]), "problems": b["problems"],
                     "backends": b["backends"]}
    rep["at_risk"] += [f"backup problem: {p}" for p in b["problems"]]
    if local_only or len(b["backends"]) < 2:
        rep["at_risk"].append("backups exist only on this container's disk (remote back end unavailable)")
    try:
        rep["memory_replicas"] = (scrub or _scrub_memory)(root)
        if rep["memory_replicas"].get("under_replicated") or rep["memory_replicas"].get("lost"):
            rep["at_risk"].append(f"memory originals not fully replicated: {rep['memory_replicas']}")
    except Exception as e:  # noqa: BLE001 - reported as a risk, not swallowed
        rep["memory_replicas"] = {"error": f"{type(e).__name__}: {str(e)[:160]}"}
        rep["at_risk"].append("memory replica check failed")
    gs = git_state(root)
    rep["git"] = gs
    if gs["uncommitted"]:
        rep["at_risk"].append(f"{len(gs['uncommitted'])} uncommitted changes in git")
    if gs["unpushed_commits"]:
        rep["at_risk"].append(f"{gs['unpushed_commits']} commits not pushed")
    if ledger is not None:
        e = ledger.add("evidence", "Continuity check" + (": nothing at risk" if not rep["at_risk"] else
                                                          f": {len(rep['at_risk'])} at risk"),
                       body=json.dumps(rep, indent=1)[:20000], division="infrastructure", actor="resources",
                       actor_type="system", status="executed", data={"at_risk": rep["at_risk"]})
        rep["ledger_id"] = e.id  # verification of the copies is the backup's own restore-check entry
    return rep


def _scrub_memory(root: Path) -> dict:
    from memory.memory import default_store
    store = default_store(root / ".memory")
    try:
        if len(store.backends) < 2:
            return {"error": "remote replica back end not connected", "under_replicated": None}
        return store.scrub(principal="resources")
    finally:
        store.close()


# ---- planning ----------------------------------------------------------------------------------------------
def available(r: dict) -> tuple[bool, str]:
    if r["status"] not in ("integrated", "measured"):
        return False, f"status {r['status']}"
    cap = r.get("capacity") if isinstance(r.get("capacity"), dict) else {}
    if cap.get("gpu_hours_left") is not None and cap["gpu_hours_left"] <= 0:
        return False, "no GPU hours left until refresh"
    if cap.get("today_allowance") is not None and cap.get("spent_today", 0) >= cap["today_allowance"]:
        return False, "today's credit share is used"
    return True, "available"


def plan(kind: str, rows: list[dict] | None = None, resting: dict | None = None) -> dict:
    if kind not in WORKLOADS:
        raise ValueError(f"unknown workload {kind!r}; known: {sorted(WORKLOADS)}")
    rows = rows if rows is not None else load()
    tried = []
    for rid in WORKLOADS[kind]:
        r = find(rows, rid)
        if r is None:
            tried.append((rid, "not in registry"))
            continue
        ok, why = available(r)
        if ok:
            rest = sorted(k for k in (resting or {}) if k.split(":")[0].startswith(rid.split("-")[0]))
            return {"workload": kind, "use": rid, "why": f"first available of {WORKLOADS[kind]}", "skipped": tried,
                    "models_resting_there": rest}
        tried.append((rid, why))
    return {"workload": kind, "use": None, "why": "nothing available now", "skipped": tried}


# ---- research intake ---------------------------------------------------------------------------------------
class Refused(ValueError):
    pass


def propose(rows: list[dict], *, name: str, provider: str, category: str, claim: str, source: str,
            needs_card: bool | None = None, renews: bool | None = None, trial: bool = False, by: str = "claude",
            ledger=None) -> dict:
    """A research candidate enters at `proposed`. Free-only rules are checked on entry (decision 21)."""
    if needs_card:
        raise Refused(f"{name}: asks for card details to sign up (decision 21)")
    if trial or renews is False:
        raise Refused(f"{name}: one-time credit pool or trial that does not renew (decision 21)")
    if not source.startswith("http"):
        raise Refused("a proposal needs a source link to check the claim against")
    rid = "".join(ch if ch.isalnum() else "-" for ch in name.lower()).strip("-")[:40]
    if find(rows, rid):
        raise Refused(f"{rid} is already in the registry")
    e = entry(id=rid, name=name, provider=provider, category=category, temporary=UNKNOWN, status="proposed",
              sources=[source], notes=f"claim (unverified): {claim} | proposed by {by} {_ts()} | "
                                       f"card needed: {needs_card if needs_card is not None else UNKNOWN} | "
                                       f"renews: {renews if renews is not None else UNKNOWN}")
    rows.append(e)
    if ledger is not None:
        ledger.add("note", f"Resource proposed: {name}", body=e["notes"], division="infrastructure", actor=by,
                   actor_type="ai" if by != "creator" else "human", status="proposed", data={"resource": rid})
    return e


def advance(rows: list[dict], rid: str, stage: str, evidence: str, *, by: str = "claude", ledger=None,
            measured_benefit: str | None = None) -> dict:
    """Move a candidate one step along the §5 pipeline; each step needs evidence, and stages cannot be skipped."""
    r = find(rows, rid)
    if r is None:
        raise KeyError(rid)
    if stage not in STAGES:
        raise ValueError(stage)
    if stage != "rejected":
        cur, nxt = STAGES.index(r["status"]), STAGES.index(stage)
        if r["status"] == "rejected" or nxt != cur + 1:
            raise ValueError(f"{rid}: cannot go from {r['status']} to {stage} (one step at a time, with evidence)")
        if stage == "integrated" and r.get("measured_benefit") in (None, UNKNOWN, "") and not measured_benefit:
            raise ValueError("integration needs a measured benefit against the current system")
    if not evidence.strip():
        raise ValueError("evidence is required")
    r["status"] = stage
    if measured_benefit:
        r["measured_benefit"] = measured_benefit
    r["notes"] = f"{r.get('notes', '')} | {stage} {_ts()} by {by}: {evidence}".strip(" |")
    if ledger is not None:
        ledger.add("evidence" if stage != "rejected" else "rejection", f"Resource {rid}: {stage}", body=evidence,
                   division="infrastructure", actor=by, actor_type="ai", status="tested" if stage != "rejected"
                   else "executed", data={"resource": rid, "stage": stage})
    return r


RESEARCH_BRIEF = """You are the hive's resource research division. Find FREE resources that could add useful
capability to the hive for: {focus}.

Rules (the creator's): free only; no service that asks for a card to sign up; no one-time credit pools or trials
that do not renew; no new accounts are created by the hive (the creator decides); never work around a
provider's limits or terms; no paid upgrades.

For each candidate give: name, provider, category (one of {cats}), what it claims, a source link to the
official page, whether it needs a card, whether the free allowance renews, restrictions you know of, and how
the hive would test it. Say plainly what you are not sure about. Do not invent links or numbers.

Already in the registry (do not repeat): {known}.

Answer as a JSON list of objects with keys name, provider, category, claim, source, needs_card, renews,
restrictions, test_plan."""


def research_task(focus: str, *, rows: list[dict] | None = None, by: str = "claude", ledger=None) -> dict:
    """Queue a research job for the hive (reasoning division). Its answer comes back for review like any work;
    accepted candidates are entered with `propose` and then still have to pass the pipeline."""
    from hive import work
    rows = rows if rows is not None else load()
    brief = RESEARCH_BRIEF.format(focus=focus, cats=", ".join(sorted(CATEGORIES)),
                                  known=", ".join(r["name"] for r in rows))
    return work.add(f"Resource research: {focus}", brief, "reasoning", by=by, ledger=ledger)


# ---- what the hive is shortest of ---------------------------------------------------------------------------
def storage_total(rows: list[dict]) -> dict:
    """Safe long-term storage: permanent, free and integrated places only. A container disk is not safe."""
    places, total, used = [], 0.0, 0.0
    for r in rows:
        cap = r.get("capacity")
        if r["category"] != "storage" or r.get("temporary") is not False or r["status"] != "integrated":
            continue
        if isinstance(cap, dict) and cap.get("safe_gb") is not None:
            total += cap["safe_gb"]
            used += cap.get("used_gb") or 0
            places.append({"id": r["id"], "safe_gb": cap["safe_gb"], "used_gb": cap.get("used_gb")})
        else:
            places.append({"id": r["id"], "safe_gb": None, "note": "size not documented"})
    return {"safe_gb": total, "used_gb": round(used, 3), "free_gb": round(total - used, 3), "places": places}


def shortages(rows: list[dict], resting: dict | None = None, now: float | None = None) -> list[dict]:
    """Resources ranked by how little is left (left = fraction 0..1, lowest first): the most lacking come first."""
    out = []

    def add(rid, title, left, summary):
        out.append({"id": rid, "title": title, "left": round(max(0.0, min(1.0, left)), 3), "summary": summary})
    for r in rows:
        cap = r.get("capacity") if isinstance(r.get("capacity"), dict) else {}
        if r["status"] != "integrated" or not cap:
            continue
        at = r.get("measured_at", UNKNOWN)
        if cap.get("disk_free_gb") is not None and cap.get("disk_total_gb"):
            add(r["id"], f"Work disk: {cap['disk_free_gb']} GB free", cap["disk_free_gb"] / cap["disk_total_gb"],
                f"Temporary working space in the cloud machine (not safe storage). Measured {at}.")
        if cap.get("today_allowance"):
            left = cap["today_allowance"] - (cap.get("spent_today") or 0)
            add(r["id"], f"Manus: {left} of {cap['today_allowance']} credits left today",
                left / cap["today_allowance"], f"{cap.get('total_credits')} credits in total. Measured {at}.")
        elif cap.get("total_credits") is not None:
            add(r["id"], f"Manus: {cap['total_credits']} credits", 0.0 if not cap["total_credits"] else 1.0, f"Measured {at}.")
        if cap.get("gpu_hours_left") is not None:
            add(r["id"], f"Kaggle GPU: {cap['gpu_hours_left']} of 30 hours left this week", cap["gpu_hours_left"] / 30,
                f"Refreshes {r.get('expires_at')}. Measured {at}.")
        if cap.get("safe_gb"):
            free = cap["safe_gb"] - (cap.get("used_gb") or 0)
            add(r["id"], f"{r['name']}: {round(free, 1)} of {cap['safe_gb']} GB free", free / cap["safe_gb"], f"Measured {at}.")
    resting = probe_cooldowns(now=now) if resting is None else resting
    if resting:
        names = sorted(resting)
        add("resting-models", f"{len(names)} model{'s' if len(names) != 1 else ''} resting at a free limit",
            1 - min(1.0, len(names) / 10), ", ".join(names)[:400])
    return sorted(out, key=lambda x: x["left"])


def status_lines(rows: list[dict]) -> list[str]:
    out = []
    for r in rows:
        cap = r.get("capacity")
        cap = ", ".join(f"{k}={v}" for k, v in cap.items()) if isinstance(cap, dict) else cap
        out.append(f"{r['id']:<16} {r['status']:<15} {'temp' if r.get('temporary') is True else 'keep':<4} "
                   f"{cap} | renews: {r.get('renewal')} | expires: {r.get('expires_at')}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m hive.resources")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("probe")
    sub.add_parser("warn")
    sub.add_parser("short")
    c = sub.add_parser("continuity"); c.add_argument("--local-only", action="store_true")
    p = sub.add_parser("plan"); p.add_argument("kind", choices=sorted(WORKLOADS))
    pr = sub.add_parser("propose")
    for a in ("name", "--provider", "--category", "--claim", "--source"):
        pr.add_argument(a, required=a != "name") if a.startswith("--") else pr.add_argument(a)
    pr.add_argument("--needs-card", choices=["yes", "no"]); pr.add_argument("--renews", choices=["yes", "no"])
    r = sub.add_parser("research"); r.add_argument("focus")
    a = ap.parse_args(argv)
    from memory.ledger import default_ledger
    rows = load()
    if a.cmd == "status":
        print("\n".join(status_lines(rows)))
        return 0
    if a.cmd == "plan":
        print(json.dumps(plan(a.kind, rows, probe_cooldowns()), indent=1))
        return 0
    led = default_ledger()
    try:
        if a.cmd == "probe":
            print(json.dumps(probe(rows, ledger=led), indent=1))
            save(rows)
            for w in warnings(rows):
                print("WARNING:", w)
        elif a.cmd == "short":
            print(json.dumps({"storage": storage_total(rows), "shortest": shortages(rows)}, indent=1))
        elif a.cmd == "warn":
            ws = warnings(rows)
            print("\n".join(ws) or "no warnings")
        elif a.cmd == "continuity":
            rep = continuity(local_only=a.local_only, ledger=led)
            print(json.dumps({k: v for k, v in rep.items() if k != "git"} | {"git": {k: (v if k != "uncommitted"
                  else len(v)) for k, v in rep["git"].items()}}, indent=1))
            print("NOTHING AT RISK" if not rep["at_risk"] else "AT RISK:\n- " + "\n- ".join(rep["at_risk"]))
            return 1 if rep["at_risk"] else 0
        elif a.cmd == "propose":
            yn = {"yes": True, "no": False, None: None}
            e = propose(rows, name=a.name, provider=a.provider, category=a.category, claim=a.claim, source=a.source,
                        needs_card=yn[a.needs_card], renews=yn[a.renews], ledger=led)
            save(rows)
            print("proposed:", e["id"])
        elif a.cmd == "research":
            t = research_task(a.focus, rows=rows, ledger=led)
            print("queued work task", t["id"])
    finally:
        led.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
