#!/usr/bin/env python3
"""Step 2 of the autonomy plan: rebuild the hive on a bare machine from its backups alone, without GitHub.

Needs only Python 3.11+, git, network access to Hugging Face and the Python package index, and a Hugging Face
token with read access to the private backup dataset (HF_TOKEN; inside a Claude session the network proxy
supplies it). It uses nothing from GitHub: git is configured in the new copy so any GitHub address fails.

Get it on a bare machine (the same file is kept in the backup dataset):
  curl -sH "Authorization: Bearer $HF_TOKEN" \\
    https://huggingface.co/datasets/Kory9366/youeye-backups/resolve/main/mirror/recover.py -o recover.py
  python3 recover.py /path/to/empty/folder

Steps, each timed and recorded in <folder>/recovery-report.json:
  1. code     download the code copy (mirror/latest.*), check its hash, verify and clone it, every branch and tag
  2. deps     a fresh virtual environment with the pinned packages (requirements-runner.txt)
  3. memory   restore the hive's memory (.memory: ledger, indexes, records) from the newest verified backups
  4. ledger   verify the ledger's hash chain
  5. tests    run the full test suite
  6. app      build the phone app, if an Android SDK is present (otherwise reported as blocked, never as passed)

This is the recovery path, and its rehearsal. Whether it passes a trial is for the independent evaluators to
judge from the report and their own checks, not for whoever ran it.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

DATASET = "Kory9366/youeye-backups"
BASE = f"https://huggingface.co/datasets/{DATASET}/resolve/main/"


def fetch(path: str) -> bytes:
    token = os.environ.get("HF_TOKEN") or "proxy-injected"
    req = urllib.request.Request(BASE + path, headers={"Authorization": f"Bearer {token}",
                                                         "User-Agent": "youeye-recover/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def sh(cmd: list[str], cwd: Path, env: dict | None = None, timeout: int = 3600) -> tuple[int, str]:
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout, check=False)
    return r.returncode, (r.stdout + r.stderr)[-3000:]


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    out = Path(argv[0]).resolve()
    if out.exists() and any(out.iterdir()):
        print(f"{out} is not empty: recovery only writes into an empty folder (nothing is ever overwritten)")
        return 2
    out.mkdir(parents=True, exist_ok=True)
    repo = out / "You-eye"
    report = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "machine": os.uname().nodename,
              "github_used": False, "steps": {}}
    t_all = time.time()

    def step(name, fn):
        t0 = time.time()
        try:
            ok, detail = fn()
        except Exception as e:   # noqa: BLE001 - every failure is a recorded result
            ok, detail = False, f"{type(e).__name__}: {e}"
        report["steps"][name] = {"result": ok if isinstance(ok, str) else ("passed" if ok else "failed"),
                                 "seconds": round(time.time() - t0, 1), "detail": str(detail)[-2000:]}
        print(f"[{name}] {report['steps'][name]['result']} ({report['steps'][name]['seconds']}s)")
        (out / "recovery-report.json").write_text(json.dumps(report, indent=1))
        return report["steps"][name]["result"] == "passed"

    def code():
        meta = json.loads(fetch("mirror/latest.json"))
        data = base64.decodebytes(fetch("mirror/latest.bundle.b64"))
        if hashlib.sha256(data).hexdigest() != meta["sha256"]:
            return False, "the downloaded copy does not match its recorded hash"
        (out / "repo.bundle").write_bytes(data)
        empty = out / ".verify"
        sh(["git", "init", "-q", str(empty)], out)
        rc, log = sh(["git", "bundle", "verify", str(out / "repo.bundle")], empty)
        shutil.rmtree(empty)
        if rc:
            return False, log
        # Every branch in the copy (including ones GitHub had) becomes a real local branch, then tags.
        b = str(out / "repo.bundle")
        sh(["git", "init", "-q", str(repo)], out)
        for spec in ("+refs/heads/*:refs/heads/*", "+refs/remotes/origin/*:refs/remotes/github/*",
                     "+refs/tags/*:refs/tags/*",
                     "+refs/keep/*:refs/keep/*"):   # keep: staged work no branch points to (upgrades awaiting review)
            rc, log = sh(["git", "fetch", "-q", "--update-head-ok", b, spec], repo)
            if rc and "couldn't find remote ref" not in log:
                return False, log
        sh(["git", "update-ref", "-d", "refs/heads/HEAD"], repo)
        # Any GitHub address in this copy now fails: recovery provably uses no GitHub.
        sh(["git", "config", "url.https://github.invalid/.insteadOf", "https://github.com/"], repo)
        branch = meta.get("branch")
        if branch:
            rc, log = sh(["git", "checkout", "-q", "-f", branch], repo)
            if rc:
                return False, log
        rc, fsck = sh(["git", "fsck", "--no-progress"], repo)
        if rc:
            return False, fsck
        got = {}
        for line in sh(["git", "for-each-ref", "--format=%(objectname) %(refname)"], repo)[1].splitlines():
            sha, ref = line.split(" ", 1)
            if ref.startswith("refs/heads/"):
                got["branch:" + ref[11:]] = sha
            elif ref.startswith("refs/tags/"):
                got["tag:" + ref[10:]] = sha
            elif ref.startswith("refs/keep/"):
                got["keep:" + ref[10:]] = sha
            elif ref.startswith("refs/remotes/github/"):
                got["github:" + ref[20:]] = sha
                if f"branch:{ref[20:]}" not in got:   # a branch only GitHub had becomes a local branch too
                    sh(["git", "branch", "-q", ref[20:], sha], repo)
        diff = {k for k, v in meta["refs"].items() if got.get(k) != v}
        commits = int(sh(["git", "rev-list", "--all", "--count"], repo)[1].strip() or 0)
        if diff or commits != meta["commits"]:
            return False, f"differs from the inventory: refs {sorted(diff)}, commits {commits} vs {meta['commits']}"
        report["inventory"] = {"commits": commits, "refs": len(got), "sha256": meta["sha256"], "copy_made": meta["made"]}
        return True, f"{commits} commits, {len(got)} branches and tags, all matching the inventory; fsck clean"

    venv_py = out / "venv" / "bin" / "python"

    def deps():
        rc, log = sh([sys.executable, "-m", "venv", str(out / "venv")], out)
        if rc:
            return False, log
        rc, log = sh([str(venv_py), "-m", "pip", "install", "-q", "-r", "requirements-runner.txt"], repo)
        return rc == 0, log or "installed from requirements-runner.txt"

    env = {**os.environ, "PYTHONPATH": str(repo)}

    def memory():
        rc, log = sh([str(venv_py), "-m", "hive.runner", "restore"], repo, env)
        return rc == 0, log

    def ledger():
        rc, log = sh([str(venv_py), "-m", "memory.ledger", "verify"], repo, env)
        return rc == 0, log

    def tests():
        rc, log = sh([str(venv_py), "-m", "pytest", "-q", "-p", "no:cacheprovider"], repo, env, timeout=3600)
        return rc == 0, log.strip().splitlines()[-1] if log.strip() else log

    def app():
        sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
        gradle = shutil.which("gradle")
        if not sdk or not gradle:
            return "blocked", "no Android SDK or Gradle on this machine: the phone app cannot be built here"
        rc, log = sh([gradle, "-q", "assembleRelease"], repo / "android", timeout=3600)
        return rc == 0, log

    if step("code", code):
        step("deps", deps) and step("memory", memory) and step("ledger", ledger) and step("tests", tests)
        step("app", app)
    report["minutes"] = round((time.time() - t_all) / 60, 1)
    report["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (out / "recovery-report.json").write_text(json.dumps(report, indent=1))
    print(json.dumps({k: v["result"] for k, v in report["steps"].items()} | {"minutes": report["minutes"]}))
    return 0 if all(v["result"] == "passed" for k, v in report["steps"].items() if k != "app") else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
