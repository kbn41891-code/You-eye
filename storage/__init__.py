"""Storage and memory subsystem (spec: specs/02-storage-memory-local-first.md)."""
from .backends import (BackendError, BackendUnavailable, Capacity, LocalBackend, ObjectNotFound,
                       QuotaExceeded, SimulatedBackend, StorageBackend)
from .store import ObjectStore, PermissionDenied, Record, StoreError, StoreHandle

__all__ = ["BackendError", "BackendUnavailable", "Capacity", "LocalBackend", "ObjectNotFound",
           "QuotaExceeded", "SimulatedBackend", "StorageBackend", "ObjectStore", "PermissionDenied",
           "Record", "StoreError", "StoreHandle"]
