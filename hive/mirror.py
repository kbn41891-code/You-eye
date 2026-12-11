"""Step 1 of the autonomy plan: a complete copy of the code and its history outside GitHub, checked by restoring it.

GitHub held the only copy of the code (audit: the weakest dependency). This makes a git bundle of every branch
and tag, with full history, and stores it:
- in the hive's backup store (versioned; a local copy plus the private Hugging Face dataset `youeye-backups`;
  old versions are never overwritten);
- under a fixed, plainly named path in that dataset (`mirror/latest.bundle` and `mirror/latest.json`), so a
  recovery on a bare machine needs nothing but Hugging Face access to find it.

Every copy is then restored and checked: downloaded fresh from each place, `git bundle verify`, cloned into an
empty folder, `git fsck`, and every branch and tag compared with the inventory taken from the live repository.
The result goes into the ledger. A copy that fails the check is reported, never counted as a backup.

  python -m hive.mirror run       # bundle, store, restore-check, record
  python -m hive.mirror verify    # restore-check the newest copy only
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASET = "youeye-backups"
# Stored as base64 text: Hugging Face refuses plain binary uploads to this dataset ("use Xet"); text always works
# and a bare machine decodes it with `base64 -d`.
PLAIN_BUNDLE, PLAIN_META = "mirror/latest.bundle.b64", "mirror/latest.json"
STORE_KEY = "mirror/repo.bundle.b64"


def _git(cwd: Path, *a: str, check: bool = True) -> str:
    return subprocess.run(["git", *a], cwd=cwd, check=check, capture_output=True, text=True).stdout


def refresh(root: Path = ROOT) -> str:
    """Bring in every branch GitHub has (while it is still there), so the copy is complete. Failure is reported.
    A shallow checkout (GitHub Actions' default) is completed first: a copy without full history is no copy."""
    if _git(root, "rev-parse", "--is-shallow-repository", check=False).strip() == "true":
        subprocess.run(["git", "fetch", "--quiet", "--unshallow", "origin"], cwd=root, capture_output=True, check=False)
    r = subprocess.run(["git", "fetch", "--quiet", "--prune", "origin", "+refs/heads/*:refs/remotes/origin/*",
                        "+refs/tags/*:refs/tags/*"], cwd=root, capture_output=True, text=True, check=False)
    return "ok" if r.returncode == 0 else f"fetch failed (copy has the branches known here): {r.stderr.strip()[:200]}"


def inventory(repo: Path) -> dict:
    """Every branch and tag with the commit it points to, and the commit count. Remote-tracking branches
    (origin/x) count as branches: a recovery restores them as real branches."""
    refs = {}
    for line in _git(repo, "for-each-ref", "--format=%(objectname) %(refname)").splitlines():
        sha, ref = line.split(" ", 1)
        if ref.endswith("/HEAD"):
            continue
        # GitHub's copy of a branch ("github:x") is kept apart from this machine's ("branch:x"): either may be
        # ahead (found by the second recovery rehearsal: an older local main hid two of GitHub's commits).
        name = (ref.replace("refs/remotes/origin/", "github:").replace("refs/remotes/github/", "github:")
                .replace("refs/heads/", "branch:").replace("refs/tags/", "tag:").replace("refs/keep/", "keep:"))
        refs[name] = sha
    commits = int(_git(repo, "rev-list", "--all", "--count").strip() or 0)
    return {"refs": dict(sorted(refs.items())), "commits": commits}


def keep_worktrees(root: Path = ROOT) -> list[str]:
    """Staged work (BADE builds, upgrades awaiting review) lives in worktrees on detached commits that no branch
    points to; a bundle of branches would silently leave it out (found by the first recovery rehearsal).
    Give each such commit a ref under refs/keep/, so it is copied and restored too."""
    kept = []
    for block in _git(root, "worktree", "list", "--porcelain", check=False).split("\n\n"):
        lines = block.splitlines()
        head = next((x.split()[1] for x in lines if x.startswith("HEAD ")), None)
        if head and "detached" in lines:   # on a branch: already copied with the branch
            sha = head
            if _git(root, "cat-file", "-t", sha, check=False).strip() == "commit":
                _git(root, "update-ref", f"refs/keep/{sha[:12]}", sha, check=False)
                kept.append(sha)
    return kept


def bundle(root: Path = ROOT) -> tuple[bytes, dict]:
    keep_worktrees(root)
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "repo.bundle"
        _git(root, "bundle", "create", str(f), "--all")
        data = f.read_bytes()
    inv = inventory(root)
    branch = _git(root, "rev-parse", "--abbrev-ref", "HEAD", check=False).strip()
    return data, {"branch": branch if branch != "HEAD" else None, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), **inv,
                  "made": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def encode(data: bytes) -> bytes:
    import base64
    return base64.encodebytes(data)


def decode(text: bytes) -> bytes:
    import base64
    return base64.decodebytes(text)


def check_bundle(data: bytes, expected: dict) -> str:
    """Restore a copy into an empty folder and compare it with the inventory. Returns "ok" or the problem.
    `data` is the bundle itself or its base64 text."""
    if not data.startswith(b"# v2 git bundle") and not data.startswith(b"# v3 git bundle"):
        try:
            data = decode(data)
        except Exception:   # noqa: BLE001
            return "not a bundle"
    if hashlib.sha256(data).hexdigest() != expected["sha256"]:
        return "hash mismatch"
    with tempfile.TemporaryDirectory() as d:
        f, clone = Path(d) / "repo.bundle", Path(d) / "clone"
        f.write_bytes(data)
        empty = Path(d) / "empty"   # git verifies a bundle from inside a repository; an empty one proves self-containment
        subprocess.run(["git", "init", "-q", str(empty)], check=True, capture_output=True)
        r = subprocess.run(["git", "bundle", "verify", str(f)], cwd=empty, capture_output=True, text=True, check=False)
        if r.returncode != 0:
            return f"bundle verify failed: {r.stderr.strip()[:200]}"
        r = subprocess.run(["git", "clone", "--quiet", "--mirror", str(f), str(clone)], capture_output=True, text=True, check=False)
        if r.returncode != 0:
            return f"clone failed: {r.stderr.strip()[:200]}"
        fsck = subprocess.run(["git", "fsck", "--no-progress"], cwd=clone, capture_output=True, text=True, check=False)
        if fsck.returncode != 0:
            return f"fsck failed: {fsck.stderr.strip()[:200]}"
        got = inventory(clone)
    missing = {k: v for k, v in expected["refs"].items() if got["refs"].get(k) != v}
    if missing:
        return f"{len(missing)} branch(es)/tag(s) missing or different: {sorted(missing)[:5]}"
    if got["commits"] != expected["commits"]:
        return f"commit count {got['commits']} != {expected['commits']}"
    return "ok"


def _hf():
    import os

    from huggingface_hub import HfApi
    os.environ.setdefault("HF_TOKEN", "proxy-injected")
    api = HfApi()
    who = api.whoami()["name"]
    return api, f"{who}/{DATASET}"


def run(root: Path = ROOT, *, ledger=None, local_only: bool = False, force: bool = False) -> dict:
    from memory.backup import backup_store, fetch_fresh
    from storage.store import ObjectStore, object_key
    report = {"fetch": refresh(root)}
    if not local_only:
        report["carried_over"] = carry_over(root)
    data, meta = bundle(root)
    if not local_only and not force:
        try:   # nothing new since the last checked copy: do not store the same history again
            api, repo = _hf()
            with tempfile.TemporaryDirectory() as d:
                last = json.loads(Path(api.hf_hub_download(repo, PLAIN_META, repo_type="dataset", local_dir=d,
                                                           force_download=True)).read_text())
            if last.get("refs") == meta["refs"]:
                return {**report, "ok": True, "unchanged": True, "copy": {"commits": meta["commits"], "refs": len(meta["refs"])}}
        except Exception:   # noqa: BLE001, S110 - no earlier copy (or unreachable): make one
            pass
    report["copy"] = {k: meta[k] for k in ("sha256", "bytes", "commits")} | {"refs": len(meta["refs"])}
    checks = {}
    store = backup_store(root, local_only)
    try:
        rec = store.put(STORE_KEY, encode(data), project="platform", source="mirror", provenance=meta)
        for name in store._placements(rec.hash):
            try:
                got = ObjectStore._decode(fetch_fresh(store.backends[name], object_key(rec.hash)), rec.hash)
                checks[f"{name} (versioned)"] = check_bundle(got, meta) if got is not None else "hash mismatch"
            except Exception as e:   # noqa: BLE001 - a failed restore is a result, recorded
                checks[f"{name} (versioned)"] = f"failed: {type(e).__name__}: {str(e)[:120]}"
        store.backup_manifest(principal="backup")
    finally:
        store.close()
    if not local_only:
        try:
            api, repo = _hf()
            with tempfile.TemporaryDirectory() as d:   # Hugging Face takes binary files only from disk (Xet)
                f = Path(d) / "repo.bundle.b64"
                f.write_bytes(encode(data))
                api.upload_file(path_or_fileobj=str(f), path_in_repo=PLAIN_BUNDLE, repo_id=repo, repo_type="dataset",
                                commit_message="code mirror")
            api.upload_file(path_or_fileobj=json.dumps(meta, indent=1).encode(), path_in_repo=PLAIN_META,
                            repo_id=repo, repo_type="dataset", commit_message="code mirror inventory")
            api.upload_file(path_or_fileobj=(root / "scripts" / "recover.py").read_bytes(), path_in_repo="mirror/recover.py",
                            repo_id=repo, repo_type="dataset", commit_message="recovery script")
            checks["huggingface (plain path)"] = verify(meta)
        except Exception as e:   # noqa: BLE001
            checks["huggingface (plain path)"] = f"failed: {type(e).__name__}: {str(e)[:160]}"
    report["restore_checks"] = checks
    report["ok"] = bool(checks) and all(v == "ok" for v in checks.values())
    if ledger is not None:
        e = ledger.add("backup", f"Code copy outside GitHub: {meta['commits']} commits, {len(meta['refs'])} branches/tags",
                       body=json.dumps(report, indent=1), division="infrastructure", actor="mirror", actor_type="system",
                       status="executed", data={"sha256": meta["sha256"]})
        ledger.add("restore_check", "Code copy restored and matched" if report["ok"] else "Code copy restore check failed",
                   body=json.dumps(checks, indent=1), division="infrastructure", actor="restore-check",
                   actor_type="system", refs=[e.id], data={"ok": report["ok"]})
        if report["ok"]:
            ledger.set_status(e.id, "verified", "every copy cloned, fsck-clean, all branches and tags matched",
                              actor="restore-check", actor_type="system")
    return report


def carry_over(root: Path = ROOT) -> int:
    """Staged work kept in the previous copy (refs/keep/) but not on this machine (e.g. the scheduled runner,
    which never had those worktrees) is fetched from that copy, so a new copy never drops it."""
    try:
        api, repo = _hf()
        with tempfile.TemporaryDirectory() as d:
            last = json.loads(Path(api.hf_hub_download(repo, PLAIN_META, repo_type="dataset", local_dir=d,
                                                       force_download=True)).read_text())
            have = inventory(root)["refs"]
            need = [k for k in last.get("refs", {}) if k.startswith("keep:") and k not in have]
            if not need:
                return 0
            p = Path(api.hf_hub_download(repo, PLAIN_BUNDLE, repo_type="dataset", local_dir=d, force_download=True))
            b = Path(d) / "prev.bundle"
            b.write_bytes(decode(p.read_bytes()))
            _git(root, "fetch", "-q", str(b), "+refs/keep/*:refs/keep/*", check=False)
            return len(need)
    except Exception:   # noqa: BLE001 - nothing to carry over (first copy, or unreachable): reported as 0
        return 0


def verify(expected: dict | None = None) -> str:
    """Download the plain copy fresh from Hugging Face and restore-check it."""
    api, repo = _hf()
    with tempfile.TemporaryDirectory() as d:
        meta = expected or json.loads(Path(api.hf_hub_download(repo, PLAIN_META, repo_type="dataset", local_dir=d,
                                                                force_download=True)).read_text())
        p = api.hf_hub_download(repo, PLAIN_BUNDLE, repo_type="dataset", local_dir=d, force_download=True)
        return check_bundle(Path(p).read_bytes(), meta)


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m hive.mirror", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--local-only", action="store_true")
    sub.add_parser("verify")
    a = ap.parse_args(argv)
    if a.cmd == "verify":
        print(verify())
        return 0
    from memory.ledger import default_ledger
    rep = run(ledger=default_ledger(ROOT / ".memory"), local_only=a.local_only)
    print(json.dumps(rep, indent=1))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
