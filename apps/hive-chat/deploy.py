"""Publish the hive phone app to its private Hugging Face Space.

Run after every change to apps/hive-chat:  python apps/hive-chat/deploy.py
It stamps a new version.json, so phones running the app reload to the new version on their own.
Free-only and private-only: refuses if the account can be billed or the Space is not private.
config.js (keys, pairing secret) lives only in the Space and is never touched here.
"""
import hashlib
import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
SPACE = "Kory9366/youeye-hive"
FILES = ["index.html", "README.md", "manifest.webmanifest", "sw.js", "icon-192.png", "icon-512.png"]


def version() -> str:
    h = hashlib.sha256(b"".join((HERE / f).read_bytes() for f in FILES)).hexdigest()[:12]
    try:
        rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE, capture_output=True, text=True).stdout.strip()
    except OSError:
        rev = ""
    return f"{h}-{rev}" if rev else h


def main():
    os.environ.setdefault("HF_TOKEN", "proxy-injected")  # the proxy supplies the real token
    from huggingface_hub import CommitOperationAdd, HfApi
    from storage.hf_backend import check_free_account
    api = HfApi()
    check_free_account(api)
    if not api.space_info(SPACE).private:
        raise SystemExit(f"{SPACE} is not private: refusing to deploy")
    v = version()
    stamp = json.dumps({"version": v, "deployed": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}).encode()
    ops = [CommitOperationAdd(path_in_repo=f, path_or_fileobj=str(HERE / f)) for f in FILES]
    ops.append(CommitOperationAdd(path_in_repo="version.json", path_or_fileobj=io.BytesIO(stamp)))
    api.create_commit(SPACE, repo_type="space", operations=ops, commit_message=f"hive app {v}")
    # Verify: what the Space serves now matches what was sent, and config.js is still there.
    for f in FILES:
        got = Path(api.hf_hub_download(SPACE, f, repo_type="space", force_download=True)).read_bytes()
        if got != (HERE / f).read_bytes():
            raise SystemExit(f"verify failed: {f} differs in the Space")
    if "config.js" not in api.list_repo_files(SPACE, repo_type="space"):
        raise SystemExit("verify failed: config.js missing from the Space")
    print(f"deployed {v}: {len(FILES) + 1} files verified, config.js intact")


if __name__ == "__main__":
    main()
