"""Manus working on its own, on the hive's schedule, without Claude (the creator, 2026-12-12).

The creator: "I want Manus to also conduct its own audit ... I don't want to rely on you only for autonomy ...
Manus should also be functioning autonomously."

Every runner pass (hive/runner.py) calls step(). It never waits: a Manus task is started on one pass and collected
on a later one (one Manus task at a time, so the spending guard always sees what is really spent).

  1. Collect the Manus task that is running, if it has finished.
  2. If nothing is running, start the most useful job:
     a. audit   once every AUDIT_DAYS days: Manus audits the whole system on its own, from a snapshot of the code
                and raw evidence (Claude's audits are left out of the snapshot), following the creator's forensic
                audit directive (docs/audit/FORENSIC-AUDIT-DIRECTIVE.md). The report is saved unedited in
                docs/audit/manus/<date>/ and the creator is notified.
     b. review  a finished work task waiting for approval: the sources verified by hive/reliability.py (two or
                more model families, each also given one hidden canary check) and Manus check it independently.
                All approve: the hive approves it. All deny: denied. Any split: escalated to the creator.
                Fewer than MIN_SOURCES verified sources: nothing is decided; it waits for Claude or the creator.
  3. Test one more model as a checker (hive/reliability.py), so the pool of reliable sources keeps growing.
     That uses free model APIs only, not Manus.

Limits: Manus's daily credit share and purchase tripwire (hive/manus.py) apply to every task. Manus is never asked
to build, publish, buy, or contact anyone. Self-upgrades (code merges), permissions, spending and publishing still
need Claude or the creator: this only decides finished work tasks.
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "registry" / "manus_duty" / "state.json"
AUDITS = ROOT / "docs" / "audit" / "manus"
DIRECTIVE = ROOT / "docs" / "audit" / "FORENSIC-AUDIT-DIRECTIVE.md"
AUDIT_DAYS, AUDIT_PROFILE, REVIEW_PROFILE = 7, "standard", "standard"
AUDIT_MIN_CREDITS = 150      # start an audit only when at least this much is left
REVIEW_MIN_CREDITS = 30
# Measured 2026-12-12: an API task (the first independent audit) stopped with "not enough credits" the moment the
# account's non-daily credits reached 0, although 298 daily refresh credits were left. Until shown otherwise, only
# the non-daily credits count as usable by tasks started here.
QUALIFY_SECONDS = 240        # one checker test per runner pass, inside the pass's time
STALE_HOURS = 24             # a task still running after this long is recorded as lost and dropped
WORKFLOWS = ("hive-runner", "hive-tests", "hive-evals", "hive-teachers", "android-widget")


def _ts() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def load(path: Path = STATE) -> dict:
    return json.loads(path.read_text()) if path.exists() else {"pending": None, "last_audit": None, "history": []}


def save(d: dict, path: Path = STATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    d["history"] = d["history"][-200:]
    path.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


# ---- the snapshot Manus audits ------------------------------------------------------------------------------------
def _names() -> list[tuple[str, str]]:
    """Account names to hide (taken from the code's own settings, so nothing personal is written here)."""
    from . import kaggle_gpu, relay, resources
    out = []
    gh = (os.environ.get("GITHUB_REPOSITORY") or "").split("/")[0]
    if not gh:
        m = re.search(r'repo: str = "([^/"]+)/', Path(resources.__file__).read_text())
        gh = m.group(1) if m else ""
    for name, tag in ((gh, "<owner-gh>"), (relay.SPACE.split("/")[0], "<owner>"), (kaggle_gpu.USER, "<owner>")):
        if name:
            out.append((name, tag))
    return out


SECRET = re.compile(r"(hf_[A-Za-z0-9]{20,}|gsk_[A-Za-z0-9]{20,}|sk-or-[A-Za-z0-9-]{20,}|AIza[0-9A-Za-z_-]{30,}|"
                    r"ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9]{30,}|KGAT_[A-Za-z0-9]{20,})")


def redact(text: str, names: list[tuple[str, str]]) -> str:
    for name, tag in names:
        text = re.sub(re.escape(name), tag, text, flags=re.IGNORECASE)
    for name, _ in names:   # a first name inside an account name (letters before the digits), as a whole word
        first = re.match(r"[A-Za-z]{3,}(?=\d)", name)
        if first:
            text = re.sub(rf"\b{first.group(0)}\b", "<creator>", text)
    text = re.sub(r"[A-Za-z0-9._%+-]+@gmail\.com", "<email>", text)
    return SECRET.sub("<redacted>", text)


def snapshot(root: Path = ROOT) -> bytes:
    """A zip of the code at HEAD (without Claude's audits) plus raw evidence, with names and secrets hidden."""
    names = _names()
    buf = io.BytesIO()
    tar = subprocess.run(["git", "-C", str(root), "archive", "--format=zip", "HEAD"], capture_output=True, check=True).stdout
    with zipfile.ZipFile(io.BytesIO(tar)) as src, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for info in src.infolist():
            if info.is_dir() or info.filename.startswith("docs/audit/"):
                continue
            data = src.read(info)
            try:
                data = redact(data.decode("utf-8"), names).encode()
            except UnicodeDecodeError:
                pass
            z.writestr("repo/" + info.filename, data)
        for name, text in _evidence(root).items():
            z.writestr("evidence/" + name, redact(text, names))
    return buf.getvalue()


def _evidence(root: Path) -> dict[str, str]:
    import sqlite3
    out = {}
    led = root / ".memory" / "ledger.sqlite"
    if led.exists():
        db = sqlite3.connect(led)
        db.row_factory = sqlite3.Row
        out["ledger.jsonl"] = "".join(json.dumps(dict(r), ensure_ascii=False) + "\n"
                                      for r in db.execute("SELECT * FROM entries ORDER BY id"))
        db.close()
        try:
            from memory.ledger import default_ledger
            lg = default_ledger(root / ".memory")
            out["ledger-verify.json"] = json.dumps(lg.verify(), indent=1, default=str)
            lg.close()
        except Exception as e:  # noqa: BLE001
            out["ledger-verify.json"] = json.dumps({"error": f"{type(e).__name__}: {e}"})
    repo = os.environ.get("GITHUB_REPOSITORY")
    if repo and os.environ.get("GH_TOKEN"):
        for w in WORKFLOWS:
            r = subprocess.run(["gh", "api", f"repos/{repo}/actions/workflows/{w}.yml/runs?per_page=50", "--jq",
                                "[.workflow_runs[]|{id,event,status,conclusion,created_at,updated_at,head_branch}]"],
                               capture_output=True, text=True)
            out[f"runs-{w}.json"] = r.stdout if r.returncode == 0 else json.dumps({"error": r.stderr[-300:]})
    try:
        from . import runner
        out["runner-usage.json"] = json.dumps(runner.usage(), indent=1, default=str)
    except Exception as e:  # noqa: BLE001
        out["runner-usage.json"] = json.dumps({"error": f"{type(e).__name__}: {e}"})
    return out


AUDIT_INTRO = """You are an INDEPENDENT EXTERNAL AUDITOR of an AI system called "the Hive". Its creator asked for
audits by two parties: Claude (the Anthropic coding agent that built most of the system, so it is not independent)
and you, Manus. This is your own scheduled audit; you will NOT see Claude's audits (they were removed from the
snapshot). Previous Manus audits, if any, are summarised at the end so you can say what changed.

ATTACHED: hive-snapshot.zip with repo/ (the source repository at HEAD: code, workflows, registries, docs) and
evidence/ (the hash-chained ledger as ledger.jsonl, its integrity check, GitHub Actions run lists per workflow,
runner status). Account names appear as <owner>/<owner-gh>; secret-shaped strings as <redacted>.

Treat docs, comments and registry claims as claims to verify against the code and the evidence. Label what you
cannot verify (live services, accounts, the phone app, Kaggle, Hugging Face) UNVERIFIED or INACCESSIBLE.
Rules: read-only; do not contact anyone, create accounts, publish, or build websites or apps; keep to roughly
250 credits; reproduce no personal details or secrets.

Deliver your report as markdown following the directive below: key findings first, its sections with its status
labels and the fact/measured/estimate/opinion/unknown distinction, deliverables A-I condensed as needed and J as one
JSON block at the end. Add a section "Reducing dependence on Claude": how dependent the Hive is on Claude now, which
other sources could be made reliable (and the objective tests for that), and what Manus should keep doing on its
own. Put the complete report in your reply; if too long, attach manus-audit.md and put the key findings in the reply.

THE AUDIT DIRECTIVE (verbatim from the creator):
"""


def audit_prompt(state: dict) -> str:
    prev = [h for h in state.get("history", []) if h.get("kind") == "audit" and h.get("summary")][-2:]
    tail = "".join(f"\n\nPREVIOUS MANUS AUDIT ({h['ts']}), first lines:\n{h['summary']}" for h in prev)
    return AUDIT_INTRO + DIRECTIVE.read_text() + tail


def save_audit(result: dict, started: str, root: Path = ROOT) -> Path:
    day = started[:10]
    out = (root / "docs" / "audit" / "manus" / day)
    out.mkdir(parents=True, exist_ok=True)
    names = _names()
    files = []
    for m in result.get("messages", {}).get("messages", []):
        for a in (m.get("assistant_message") or {}).get("attachments", []) or []:
            files.append(a)
    report = redact(result.get("answer") or "", names)
    (out / "REPORT.md").write_text(
        f"# Independent audit by Manus ({day})\n\n- Manus task: {result['task_id']}\n- Status: {result['status']}\n"
        f"- Credits used: {result['credits_used']}\n- Started: {started}; collected: {_ts()}\n"
        f"- Saved unedited (names and secret-shaped strings hidden). Claude did not write or change this report.\n"
        + (f"- Manus also attached {len(files)} file(s); their links are in attachments.json.\n" if files else "")
        + "\n---\n\n" + report + "\n")
    if files:
        (out / "attachments.json").write_text(redact(json.dumps(files, indent=1), names))
    return out / "REPORT.md"


# ---- reviews without Claude ---------------------------------------------------------------------------------------
def _waiting_task(reviews_store=None, work_store=None) -> dict | None:
    from . import final_review, work
    reviewed = {r["subject"] for r in final_review.all_reviews(reviews_store or final_review.STORE)
                if r["state"] not in ("manus_unavailable", "not_enough_sources")}
    tasks = [t for t in work.tasks(work_store or work.STORE)
             if t["state"] == "awaiting_approval" and f"work:{t['id']}" not in reviewed
             and not t.get("creator_only")]
    return min(tasks, key=lambda t: t["id"]) if tasks else None


def _material(task: dict) -> str:
    return (f"WORK TASK #{task['id']} ({task.get('division')}): {task.get('title', '')}\n\nWHAT WAS ASKED:\n"
            f"{task.get('brief') or ''}\n\nFINAL WORK:\n{task.get('final') or ''}")


def ask_sources(subject: str, material: str, sources: list[dict], *, providers=None) -> list[dict]:
    from . import final_review, reliability
    turns = []
    for e in sources:
        prov = (providers or {}).get(e["spec"])
        if prov is None:
            from .providers import make_provider
            prov = make_provider(e["spec"])
        try:
            text = prov.complete(final_review.SENIOR_SYSTEM, f"SUBJECT: {subject}\n\nMATERIAL:\n{material}",
                                 max_tokens=3000, role="final-review").text
            got = final_review.parse(text)
        except Exception as ex:  # noqa: BLE001 - recorded as unavailable, never counted as a vote
            got = {"verdict": "unavailable", "notes": f"{type(ex).__name__}: {str(ex)[:200]}"}
        can = reliability.canary(e["spec"], provider=prov)
        turns.append({"who": e["spec"], "family": e["family"], **got, "canary": can["right"], "ts": _ts()})
    return turns


def start_review(manus, task: dict, *, ledger=None, reviews_store=None, providers=None, sources=None) -> dict:
    from . import final_review, reliability
    store = reviews_store or final_review.STORE
    subject, material = f"work:{task['id']}", _material(task)[:final_review.MAX_MATERIAL]
    srcs = (sources if sources is not None else reliability.verified())[:3]
    turns = ask_sources(subject, material, srcs, providers=providers) if len(srcs) >= final_review.MIN_SOURCES else []
    # a source that missed its hidden canary does not vote on this review
    voting = [t for t in turns if t.get("canary")]
    r = final_review.open_autonomous(subject, material, voting + [{**t, "verdict": "unavailable",
                                     "notes": "missed its hidden check; not counted"} for t in turns if not t.get("canary")],
                                     ledger=ledger, store=store)
    if r["state"] != "waiting_for_manus":
        return {"review": r["id"], "state": r["state"], "task": task["id"]}
    prompt = (final_review.SENIOR_SYSTEM + f"\n\nSUBJECT: {subject}\n\nMATERIAL:\n{material}\n\nAnswer in text only, "
              "in this reply. Do not build websites, apps or files. End with:\nVERDICT: approve, changes or deny\n"
              "NOTES: your reasons")
    t = manus.start(prompt, REVIEW_PROFILE)
    return {"review": r["id"], "state": "waiting_for_manus", "task": task["id"], "manus_task": t["task_id"]}


def finish_review(pending: dict, result: dict, *, ledger=None, reviews_store=None, work_store=None) -> dict:
    from . import final_review, work
    store = reviews_store or final_review.STORE
    got = final_review.parse(result.get("answer") or "")
    if result.get("status") != "stopped" and got["verdict"] == "unclear":
        got = {"verdict": "unavailable", "notes": f"Manus task ended as {result.get('status')}"}
    r = final_review.settle_autonomous(pending["review"], {"who": "manus", **got, "ts": _ts()}, ledger=ledger,
                                       store=store)
    out = {"review": r["id"], "state": r["state"], "outcome": r.get("outcome"), "task": pending["task"]}
    if r["state"] == "settled":
        voices = ", ".join(t["who"] for t in r["turns"] if t["verdict"] not in ("unavailable", "unclear"))
        work.decide(pending["task"], r["outcome"] == "approve", "hive",
                    f"Settled without Claude by {voices} (final review #{r['id']}).", ledger=ledger,
                    store=work_store or work.STORE, reviews_store=store)
        out["decided"] = r["outcome"]
    return out


# ---- one pass -----------------------------------------------------------------------------------------------------
def step(*, ledger=None, manus=None, state_path: Path = STATE, now: float | None = None, qualify: bool = True,
         qualify_seconds: float = QUALIFY_SECONDS) -> dict:
    now = now or time.time()
    st = load(state_path)
    rep: dict = {}
    if qualify:
        try:
            from . import reliability
            spec = reliability.due() if qualify_seconds >= 60 else None
            if spec:
                e = reliability.qualify(spec, ledger=ledger, deadline_s=qualify_seconds)
                rep["checker_tested"] = {"spec": spec, "status": e["status"], "accuracy": e["accuracy"]}
        except Exception as ex:  # noqa: BLE001
            rep["checker_tested"] = f"failed: {type(ex).__name__}: {str(ex)[:200]}"
    try:
        if manus is None:
            from .manus import Manus
            manus = Manus()
        if st.get("paused_until") and now < st["paused_until"]:
            rep["manus"] = f"paused: {st.get('paused_reason')}"
            save(st, state_path)
            return rep
        manus.check()
        from .manus import allowance
        c = manus.credits()
        rep["manus_credits_left_today"] = allowance(c) - manus.spent_today()
        rep["manus_api_credits"] = max(0, int(c.get("total_credits") or 0) - int(c.get("refresh_credits") or 0))
    except Exception as ex:  # noqa: BLE001 - e.g. no Manus key on this machine; recorded, nothing else is done
        rep["manus"] = f"unavailable: {type(ex).__name__}: {str(ex)[:200]}"
        save(st, state_path)
        return rep
    p = st.get("pending")
    if p:
        try:
            res = manus.collect(p["manus_task"])
        except Exception as ex:  # noqa: BLE001
            res, rep["collect_error"] = None, f"{type(ex).__name__}: {str(ex)[:200]}"
        if res is None:
            if now - p["started_at"] > STALE_HOURS * 3600:
                st["history"].append({**p, "ts": _ts(), "result": "lost: still running after a day"})
                st["pending"] = None
                rep["dropped"] = p["manus_task"]
            else:
                rep["waiting"] = p
                save(st, state_path)
                return rep
        elif res.get("quota_limit"):
            end = int(c.get("current_period_end") or 0) or int(now + 7 * 86400)
            st.update(paused_until=end, paused_reason="Manus ran out of credits usable by API tasks; waiting for the "
                      "account's next credit period (the hive never buys credits)")
            st["history"].append({**p, "ts": _ts(), "result": "ran out of credits", "credits": res["credits_used"]})
            st["pending"] = None
            rep["manus"] = "paused: out of usable credits"
            _notify(f"Manus stopped a {p['kind']} task: out of credits usable through the API "
                    f"({res['credits_used']} used). Manus duty paused until the next credit period.")
            save(st, state_path)
            return rep
        else:
            if p["kind"] == "audit":
                path = save_audit(res, p["started"])
                st["last_audit"] = p["started"]
                summary = (res.get("answer") or "")[:1500]
                st["history"].append({"kind": "audit", "ts": _ts(), "manus_task": p["manus_task"],
                                      "credits": res["credits_used"], "report": str(path.relative_to(ROOT)),
                                      "summary": summary})
                rep["audit_saved"] = str(path.relative_to(ROOT))
                if ledger is not None:
                    ledger.add("evidence", f"Independent audit by Manus saved ({res['credits_used']} credits)",
                               body=summary, division="qa", actor="manus", actor_type="ai",
                               data={"manus_task": p["manus_task"], "report": str(path.relative_to(ROOT))})
                _notify(f"Manus finished its independent audit: {path.relative_to(ROOT)}")
            else:
                rep["review_done"] = finish_review(p, res, ledger=ledger)
                st["history"].append({"kind": "review", "ts": _ts(), **rep["review_done"],
                                      "credits": res["credits_used"]})
            st["pending"] = None
    if st.get("pending") is None:
        left = min(rep.get("manus_credits_left_today") or 0, rep.get("manus_api_credits") or 0)
        last = st.get("last_audit")
        audit_due = not last or (now - time.mktime(time.strptime(last, "%Y-%m-%dT%H:%M:%SZ"))) > AUDIT_DAYS * 86400
        try:
            if audit_due and left >= AUDIT_MIN_CREDITS and DIRECTIVE.exists():
                z = snapshot()
                t = manus.start(audit_prompt(st), AUDIT_PROFILE, files=[("hive-snapshot.zip", "application/zip", z)])
                st["pending"] = {"kind": "audit", "manus_task": t["task_id"], "started": _ts(), "started_at": now}
                rep["started"] = "audit"
            else:
                task = _waiting_task() if left >= REVIEW_MIN_CREDITS else None
                if task:
                    out = start_review(manus, task, ledger=ledger)
                    if out.get("manus_task"):
                        st["pending"] = {"kind": "review", "started": _ts(), "started_at": now, **out}
                    rep["started"] = {"review": out}
        except Exception as ex:  # noqa: BLE001 - e.g. today's share is spent; tried again next pass
            rep["start_error"] = f"{type(ex).__name__}: {str(ex)[:200]}"
    save(st, state_path)
    return rep


def _notify(text: str) -> None:
    try:
        from .relay import derive, pairing_secret, publish
        publish(derive(pairing_secret())["notify"], text, {"Title": "Manus", "Tags": "mag", "Priority": "3"})
    except Exception:  # noqa: BLE001 - a missed notice is not worth failing the pass
        pass


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m hive.manus_duty")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("step", help="one pass (what the runner does)")
    sub.add_parser("status")
    sub.add_parser("snapshot", help="write the audit snapshot zip to the current folder (no Manus call)")
    a = ap.parse_args(argv)
    if a.cmd == "status":
        print(json.dumps(load(), indent=1)[:6000])
        return 0
    if a.cmd == "snapshot":
        Path("hive-snapshot.zip").write_bytes(snapshot())
        print("hive-snapshot.zip written")
        return 0
    from memory.ledger import default_ledger
    led = default_ledger(ROOT / ".memory")
    try:
        print(json.dumps(step(ledger=led), indent=1, default=str))
    finally:
        led.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
