"""Storage back ends: the places bytes can live.

Every provider (local disk, MEGA, R2, ...) is wrapped in the same small interface so the
store can treat them alike. Phase 2 ships two back ends:

- LocalBackend: a directory on the local disk (the local-first base layer).
- SimulatedBackend: an in-memory stand-in used ONLY by tests and drills to simulate
  outages and full quotas. It is never counted as real capacity.

Remote providers arrive in Phase 3 (likely through rclone) once the creator has created
and authorized the accounts.
"""
from __future__ import annotations

import os
import shutil
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


class BackendError(Exception):
    """Base class for back-end failures."""


class BackendUnavailable(BackendError):
    """The back end cannot be reached (outage, network loss, revoked access)."""


class QuotaExceeded(BackendError):
    """The back end has no room for this object."""


class ObjectNotFound(BackendError):
    """The key is not stored on this back end."""


@dataclass
class Capacity:
    total_bytes: int | None  # None = unknown or unlimited
    used_bytes: int

    @property
    def free_bytes(self) -> int | None:
        return None if self.total_bytes is None else max(0, self.total_bytes - self.used_bytes)


class StorageBackend(ABC):
    name: str
    #: "local", "remote" or "simulated". Only verified remote back ends count toward
    #: the distributed-storage target; simulated ones never count.
    kind: str

    @abstractmethod
    def put(self, key: str, data: bytes) -> None: ...

    @abstractmethod
    def get(self, key: str) -> bytes: ...

    @abstractmethod
    def delete(self, key: str) -> None: ...

    @abstractmethod
    def exists(self, key: str) -> bool: ...

    @abstractmethod
    def keys(self) -> list[str]: ...

    @abstractmethod
    def capacity(self) -> Capacity: ...

    def _check_room(self, size: int) -> None:
        cap = self.capacity()
        if cap.free_bytes is not None and size > cap.free_bytes:
            raise QuotaExceeded(f"{self.name}: need {size} bytes, {cap.free_bytes} free")


class LocalBackend(StorageBackend):
    """Objects stored as files under a root directory.

    Writes go to a temporary file and are atomically renamed, so an interrupted
    transfer can never leave a half-written object under its real key. Leftover
    temporary files are cleaned up when the back end is opened.
    """

    kind = "local"
    _TMP = ".partial"

    def __init__(self, name: str, root: str | Path, quota_bytes: int | None = None):
        self.name = name
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.quota_bytes = quota_bytes
        self.recovered_partials = self._clean_partials()

    def _clean_partials(self) -> int:
        n = 0
        for p in self.root.rglob(f"*{self._TMP}"):
            p.unlink(missing_ok=True)
            n += 1
        return n

    def _path(self, key: str) -> Path:
        if not key or key.startswith("/") or ".." in Path(key).parts:
            raise ValueError(f"unsafe key {key!r}")
        return self.root / key

    def put(self, key: str, data: bytes) -> None:
        path = self._path(key)
        existing = path.stat().st_size if path.exists() else 0
        self._check_room(len(data) - existing)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + self._TMP)
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)

    def get(self, key: str) -> bytes:
        path = self._path(key)
        if not path.is_file():
            raise ObjectNotFound(f"{self.name}: {key}")
        return path.read_bytes()

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)

    def exists(self, key: str) -> bool:
        return self._path(key).is_file()

    def keys(self) -> list[str]:
        return sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*")
                      if p.is_file() and not p.name.endswith(self._TMP))

    def capacity(self) -> Capacity:
        used = sum(p.stat().st_size for p in self.root.rglob("*") if p.is_file())
        if self.quota_bytes is not None:
            return Capacity(self.quota_bytes, used)
        disk = shutil.disk_usage(self.root)
        return Capacity(used + disk.free, used)


class SimulatedBackend(StorageBackend):
    """In-memory back end for tests and failure drills. Never real capacity."""

    kind = "simulated"

    def __init__(self, name: str, quota_bytes: int | None = None):
        self.name = name
        self.quota_bytes = quota_bytes
        self.online = True
        self._data: dict[str, bytes] = {}

    def _require_online(self) -> None:
        if not self.online:
            raise BackendUnavailable(f"{self.name} is offline")

    def put(self, key: str, data: bytes) -> None:
        self._require_online()
        self._check_room(len(data) - len(self._data.get(key, b"")))
        self._data[key] = bytes(data)

    def get(self, key: str) -> bytes:
        self._require_online()
        if key not in self._data:
            raise ObjectNotFound(f"{self.name}: {key}")
        return self._data[key]

    def delete(self, key: str) -> None:
        self._require_online()
        self._data.pop(key, None)

    def exists(self, key: str) -> bool:
        self._require_online()
        return key in self._data

    def keys(self) -> list[str]:
        self._require_online()
        return sorted(self._data)

    def capacity(self) -> Capacity:
        return Capacity(self.quota_bytes, sum(len(v) for v in self._data.values()))

    # Test helper: damage a stored object without going through the store.
    def corrupt(self, key: str) -> None:
        self._data[key] = b"corrupted" + self._data[key][9:]
