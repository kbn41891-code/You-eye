"""Remote object storage in a git repository the platform already has access to.

Objects are committed to a dedicated branch (default `youeye-storage`, never merged into main)
and pushed. Custom non-branch refs would keep this data out of clones, but this environment's
git proxy only allows pushing branches (verified: HTTP 403 for refs/youeye-storage/*), so a
full clone of the repository also downloads this branch. Keep it to backups and records.

Uses the repository's existing authorization: no new account. Honest limits:
- GitHub rejects files over 100 MB, so objects over 95 MB are refused (the store places
  them on another back end instead).
- GitHub recommends repositories stay under about 1 GB (5 GB at most); the default quota is
  1 GB and is enforced here.
- Git keeps history: "delete" removes an object from the current tree but not from history.
  Secure deletion is NOT supported (spec 02 §14).
- Every put/delete is one commit and one push, so it suits backups and records, not
  high-frequency writes.
"""
from __future__ import annotations

import os
import subprocess
import threading
from pathlib import Path

from .backends import BackendError, BackendUnavailable, Capacity, ObjectNotFound, StorageBackend

MAX_OBJECT = 95 * 1024 * 1024


class GitRefBackend(StorageBackend):
    kind = "git"

    def __init__(self, name: str, remote_url: str, cache_dir: str | Path,
                 ref: str = "refs/heads/youeye-storage", quota_bytes: int | None = 1_000_000_000):
        self.name, self.remote, self.ref, self.quota_bytes = name, remote_url, ref, quota_bytes
        self.dir = Path(cache_dir)
        self._lock = threading.RLock()
        if not (self.dir / "HEAD").exists():
            self.dir.mkdir(parents=True, exist_ok=True)
            self._git("init", "-q", "--bare")
        self._git("config", "user.name", "you-eye-storage")
        self._git("config", "user.email", "storage@agents.local")
        self._sizes: dict[str, int] | None = None
        self._fetch()

    # ------------------------------------------------------------------ git plumbing
    def _git(self, *args, input: bytes | None = None, env: dict | None = None, check: bool = True) -> bytes:
        r = subprocess.run(["git", "--git-dir", str(self.dir), *args], input=input, capture_output=True,
                           env={**os.environ, **(env or {})}, timeout=300)
        if check and r.returncode:
            raise BackendError(f"{self.name}: git {args[0]} failed: {r.stderr.decode()[-300:]}")
        return r.stdout

    def _fetch(self) -> bool:
        """Bring the local cache to the remote's state. False if the remote is unreachable."""
        r = subprocess.run(["git", "--git-dir", str(self.dir), "fetch", "-q", self.remote, f"+{self.ref}:{self.ref}"],
                           capture_output=True, timeout=300)
        err = r.stderr.decode()
        if r.returncode and "couldn't find remote ref" not in err:
            return False
        self._sizes = None
        return True

    def _head(self) -> str | None:
        out = self._git("rev-parse", "-q", "--verify", self.ref, check=False).strip()
        return out.decode() or None

    def _tree(self) -> dict[str, int]:
        if self._sizes is None:
            head = self._head()
            self._sizes = {}
            if head:
                for line in self._git("ls-tree", "-r", "-l", head).decode().splitlines():
                    meta, path = line.split("\t", 1)
                    self._sizes[path] = int(meta.split()[3])
        return self._sizes

    def _change(self, message: str, add: tuple[str, bytes] | None = None, remove: str | None = None) -> None:
        """Commit one change on top of the remote head and push; retry once if someone else pushed."""
        for attempt in range(2):
            parent = self._head()
            index = {"GIT_INDEX_FILE": str(self.dir / "youeye-index")}
            if parent:
                self._git("read-tree", parent, env=index)
            else:
                self._git("read-tree", "--empty", env=index)
            if add:
                blob = self._git("hash-object", "-w", "--stdin", input=add[1]).decode().strip()
                self._git("update-index", "--add", "--cacheinfo", f"100644,{blob},{add[0]}", env=index)
            if remove:
                # mode 0 removes the path; works without a work tree
                self._git("update-index", "--index-info", input=f"0 {'0' * 40}\t{remove}\n".encode(), env=index)
            tree = self._git("write-tree", env=index).decode().strip()
            commit = self._git("commit-tree", tree, *(["-p", parent] if parent else []), "-m", message).decode().strip()
            r = subprocess.run(["git", "--git-dir", str(self.dir), "push", "-q", self.remote,
                                f"{commit}:{self.ref}"], capture_output=True, timeout=600)
            if r.returncode == 0:
                self._git("update-ref", self.ref, commit)
                self._sizes = None
                return
            err = r.stderr.decode()
            if attempt == 0 and ("non-fast-forward" in err or "rejected" in err or "fetch first" in err):
                if self._fetch():
                    continue
            raise BackendUnavailable(f"{self.name}: push failed: {err[-300:]}")

    # ------------------------------------------------------------------ interface
    def put(self, key: str, data: bytes) -> None:
        if len(data) > MAX_OBJECT:
            raise BackendError(f"{self.name}: object of {len(data)} bytes exceeds the {MAX_OBJECT}-byte git limit")
        with self._lock:
            existing = self._tree().get(key, 0)
            self._check_room(len(data) - existing)
            self._change(f"put {key}", add=(key, data))

    def get(self, key: str) -> bytes:
        with self._lock:
            for attempt in range(2):
                head = self._head()
                if head and key in self._tree():
                    return self._git("cat-file", "blob", f"{head}:{key}")
                if attempt == 0 and not self._fetch():
                    raise BackendUnavailable(f"{self.name}: remote unreachable")
            raise ObjectNotFound(f"{self.name}: {key}")

    def delete(self, key: str) -> None:
        with self._lock:
            if key in self._tree():
                self._change(f"delete {key}", remove=key)

    def exists(self, key: str) -> bool:
        with self._lock:
            return key in self._tree()

    def keys(self) -> list[str]:
        with self._lock:
            return sorted(self._tree())

    def capacity(self) -> Capacity:
        with self._lock:
            return Capacity(self.quota_bytes, sum(self._tree().values()))
