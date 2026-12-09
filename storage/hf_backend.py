"""Remote object storage in a private Hugging Face dataset repository (free tier).

Free-only guard (creator's rule): on opening, the account is checked live and the back end refuses
to run if the account can be billed (`canPay`, i.e. a payment method is on file) or is on a paid
plan. Only repository storage is used: never Inference Endpoints, Spaces hardware or any other
paid product. Over-quota uploads are refused by Hugging Face, not billed, for an account that
cannot pay.

The token comes from the environment's secure store: the network proxy adds it to requests for
huggingface.co, so `HF_TOKEN` only needs a placeholder.

Limits (official docs, 2026-12-09): 100 GB private storage on free accounts; files up to 50 GB.
Every put/delete is one commit, so this suits backups and records, not high-frequency writes.
Hugging Face keeps history: "delete" removes a file from the current revision, not from history.
"""
from __future__ import annotations

import io
import os
import threading

from .backends import BackendError, BackendUnavailable, Capacity, ObjectNotFound, StorageBackend

FREE_PRIVATE_BYTES = 100 * 10**9
MAX_OBJECT = 50 * 10**9


class PaidAccountRefused(BackendError):
    """The account can be billed; the platform only uses accounts that cannot be charged."""


def check_free_account(api) -> dict:
    info = api.whoami()
    if info.get("canPay") or info.get("isPro"):
        raise PaidAccountRefused("Hugging Face account has a payment method or paid plan; refusing to use it "
                                 "(free-only rule). Remove the payment method to enable this back end.")
    return info


class HFDatasetBackend(StorageBackend):
    kind = "remote"

    def __init__(self, name: str = "huggingface", repo: str = "youeye-storage", api=None,
                 quota_bytes: int = FREE_PRIVATE_BYTES):
        if api is None:
            os.environ.setdefault("HF_TOKEN", "proxy-injected")  # the proxy supplies the real token
            from huggingface_hub import HfApi
            api = HfApi()
        self.api, self.name, self.quota_bytes = api, name, quota_bytes
        self._lock = threading.RLock()
        info = check_free_account(api)
        self.repo_id = repo if "/" in repo else f"{info['name']}/{repo}"
        api.create_repo(self.repo_id, repo_type="dataset", private=True, exist_ok=True)
        if not api.repo_info(self.repo_id, repo_type="dataset").private:
            raise BackendError(f"{self.repo_id} is not private; refusing to store data in it")
        self._sizes: dict[str, int] | None = None

    def _tree(self) -> dict[str, int]:
        if self._sizes is None:
            try:
                files = self.api.list_repo_tree(self.repo_id, repo_type="dataset", recursive=True)
                self._sizes = {f.path: f.size for f in files if getattr(f, "size", None) is not None
                               and f.path != ".gitattributes"}
            except Exception as e:
                raise BackendUnavailable(f"{self.name}: {e}") from e
        return self._sizes

    def put(self, key: str, data: bytes) -> None:
        if len(data) > MAX_OBJECT:
            raise BackendError(f"{self.name}: object exceeds the 50 GB per-file limit")
        with self._lock:
            self._check_room(len(data) - self._tree().get(key, 0))
            try:
                self.api.upload_file(path_or_fileobj=io.BytesIO(data), path_in_repo=key, repo_id=self.repo_id,
                                     repo_type="dataset", commit_message=f"put {key}")
            except Exception as e:
                raise BackendUnavailable(f"{self.name}: upload failed: {e}") from e
            self._tree()[key] = len(data)

    def get(self, key: str) -> bytes:
        from huggingface_hub.errors import EntryNotFoundError
        try:
            path = self.api.hf_hub_download(self.repo_id, key, repo_type="dataset")
        except EntryNotFoundError as e:
            raise ObjectNotFound(f"{self.name}: {key}") from e
        except Exception as e:
            raise BackendUnavailable(f"{self.name}: download failed: {e}") from e
        with open(path, "rb") as f:
            return f.read()

    def delete(self, key: str) -> None:
        with self._lock:
            if key in self._tree():
                self.api.delete_file(key, self.repo_id, repo_type="dataset", commit_message=f"delete {key}")
                self._tree().pop(key, None)

    def exists(self, key: str) -> bool:
        with self._lock:
            return key in self._tree()

    def keys(self) -> list[str]:
        with self._lock:
            return sorted(self._tree())

    def capacity(self) -> Capacity:
        with self._lock:
            return Capacity(self.quota_bytes, sum(self._tree().values()))
