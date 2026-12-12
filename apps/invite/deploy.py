"""Publish the one-link invite page to a PUBLIC static Hugging Face Space (free).

The page is generic: it holds no invite codes, names or keys. Each shared link carries its own invites after
the "#", which browsers never send to the server. Refuses if the account could be billed.
Run:  python apps/invite/deploy.py
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
NAME = "youeye-invite"
FILES = ["index.html", "README.md"]


def main():
    os.environ.setdefault("HF_TOKEN", "proxy-injected")  # the proxy supplies the real token
    from huggingface_hub import CommitOperationAdd, HfApi
    from storage.hf_backend import check_free_account
    api = HfApi()
    info = check_free_account(api)
    space = f"{info['name']}/{NAME}"
    api.create_repo(space, repo_type="space", space_sdk="static", private=False, exist_ok=True)
    api.create_commit(space, repo_type="space", commit_message="invite page",
                      operations=[CommitOperationAdd(path_in_repo=f, path_or_fileobj=str(HERE / f)) for f in FILES])
    for f in FILES:
        got = Path(api.hf_hub_download(space, f, repo_type="space", force_download=True)).read_bytes()
        if got != (HERE / f).read_bytes():
            raise SystemExit(f"verify failed: {f}")
    host = space.replace("/", "-").lower()
    print(f"https://{host}.static.hf.space/")


if __name__ == "__main__":
    main()
