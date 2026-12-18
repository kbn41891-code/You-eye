"""Central object store: one interface over every back end.

Design (storage spec sections 2, 6, 7, 19):
- Content-addressed: objects are stored under their SHA-256 hash, so identical content is
  stored once (deduplication) and every read can be checked (integrity verification).
- Named records point at objects. Writing new content to a name adds a version; old
  versions are kept (version history). Deleting a record is a soft delete that can be
  restored; `purge` is the only operation that removes bytes.
- Every record keeps its project, source, creation time, version and provenance.
- Each object is written to `replicas` back ends where possible. Reads fall back to other
  copies when a back end is down or a copy is corrupt, and repair the bad copy.
- A manifest (SQLite) tracks records, objects and where each object is stored, plus an
  audit log. The manifest itself can be backed up to the back ends and recovered from
  them if the local copy is lost.
- Access goes through handles with explicit permissions, so a game-runtime agent can be
  given read-only access while development agents can write.
- Compression (on by default): objects are stored zlib-compressed when that saves at least 5%
  (measured 2026-12-09 on project files: 31% of raw size). The hash is always of the original
  content, so integrity checks and deduplication are unchanged; uncompressed objects written
  earlier still read normally.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
import zlib
from dataclasses import dataclass
from pathlib import Path

from .backends import BackendError, BackendUnavailable, ObjectNotFound, StorageBackend

SCHEMA = """
CREATE TABLE IF NOT EXISTS objects (
    hash TEXT PRIMARY KEY, size INTEGER NOT NULL, created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS placements (
    hash TEXT NOT NULL, backend TEXT NOT NULL, stored_at REAL NOT NULL, verified_at REAL,
    PRIMARY KEY (hash, backend));
CREATE TABLE IF NOT EXISTS records (
    id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, version INTEGER NOT NULL,
    hash TEXT NOT NULL, project TEXT NOT NULL, source TEXT NOT NULL,
    created_at REAL NOT NULL, provenance TEXT NOT NULL, deleted_at REAL,
    UNIQUE (name, version));
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL, principal TEXT NOT NULL,
    action TEXT NOT NULL, name TEXT, hash TEXT, backend TEXT, detail TEXT);
"""

MANIFEST_PREFIX = "manifest/"
MAGIC = b"\x00YZC1"  # marks a zlib-compressed object
MIN_COMPRESS = 256


class StoreError(Exception):
    pass


class PermissionDenied(StoreError):
    pass


@dataclass
class Record:
    name: str
    version: int
    hash: str
    size: int
    project: str
    source: str
    created_at: float
    provenance: dict
    deleted: bool


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def object_key(digest: str) -> str:
    return f"objects/{digest[:2]}/{digest}"


class ObjectStore:
    def __init__(self, manifest_path: str | Path, backends: list[StorageBackend], replicas: int = 2,
                 compress: bool = True):
        if not backends:
            raise StoreError("at least one back end is required")
        names = [b.name for b in backends]
        if len(set(names)) != len(names):
            raise StoreError("back-end names must be unique")
        self.backends = {b.name: b for b in backends}
        self.order = names  # allocation preference: earlier back ends are tried first
        self.replicas = replicas
        self.manifest_path = Path(manifest_path)
        # Callers serialize access (see hive.record); allow use from worker threads.
        self.db = sqlite3.connect(self.manifest_path, check_same_thread=False)
        self.db.executescript(SCHEMA)
        if "stored" not in {r[1] for r in self.db.execute("PRAGMA table_info(objects)")}:
            self.db.execute("ALTER TABLE objects ADD COLUMN stored INTEGER")  # bytes on a back end
        self.compress = compress
        self.db.commit()

    # ---------------------------------------------------------------- encoding
    def _encode(self, data: bytes) -> bytes:
        if self.compress and len(data) >= MIN_COMPRESS:
            packed = MAGIC + zlib.compress(data, 9)
            if len(packed) <= len(data) * 0.95:
                return packed
        return data

    @staticmethod
    def _decode(blob: bytes, digest: str) -> bytes | None:
        """The original content if `blob` is a healthy copy of `digest`, else None."""
        if sha256(blob) == digest:
            return blob
        if blob.startswith(MAGIC):
            try:
                data = zlib.decompress(blob[len(MAGIC):])
            except zlib.error:
                return None
            return data if sha256(data) == digest else None
        return None

    # ---------------------------------------------------------------- helpers
    def _audit(self, principal, action, name=None, digest=None, backend=None, detail=None):
        self.db.execute(
            "INSERT INTO audit (ts, principal, action, name, hash, backend, detail) VALUES (?,?,?,?,?,?,?)",
            (time.time(), principal, action, name, digest, backend, detail))

    def _placements(self, digest: str) -> list[str]:
        rows = self.db.execute("SELECT backend FROM placements WHERE hash=?", (digest,)).fetchall()
        held = {r[0] for r in rows}
        return [n for n in self.order if n in held]

    def _place(self, digest: str, data: bytes, principal: str, exclude: set[str] = frozenset()) -> int:
        """Write the object to back ends until it has `replicas` copies. Returns copy count."""
        held = set(self._placements(digest))
        blob = None
        for name in self.order:
            if len(held) >= self.replicas:
                break
            if name in held or name in exclude:
                continue
            if blob is None:
                blob = self._encode(data)
                self.db.execute("UPDATE objects SET stored=? WHERE hash=?", (len(blob), digest))
            try:
                self.backends[name].put(object_key(digest), blob)
            except BackendError as e:
                self._audit(principal, "place_failed", digest=digest, backend=name, detail=str(e))
                continue
            now = time.time()
            self.db.execute("INSERT OR REPLACE INTO placements VALUES (?,?,?,?)", (digest, name, now, now))
            self._audit(principal, "placed", digest=digest, backend=name)
            held.add(name)
        return len(held)

    def _row_to_record(self, row) -> Record:
        name, version, digest, project, source, created, prov, deleted, size = row
        return Record(name, version, digest, size, project, source, created, json.loads(prov), deleted is not None)

    _RECORD_SQL = ("SELECT r.name, r.version, r.hash, r.project, r.source, r.created_at, r.provenance, "
                   "r.deleted_at, o.size FROM records r JOIN objects o ON o.hash = r.hash ")

    # ---------------------------------------------------------------- writes
    def put(self, name: str, data: bytes, *, project: str, source: str,
            provenance: dict | None = None, principal: str = "system") -> Record:
        """Store content under a name. Same content as the latest version: no new version."""
        digest = sha256(data)
        latest = self.record(name, include_deleted=True)
        if latest and latest.hash == digest and not latest.deleted:
            return latest
        self.db.execute("INSERT OR IGNORE INTO objects (hash, size, created_at) VALUES (?,?,?)",
                        (digest, len(data), time.time()))
        copies = self._place(digest, data, principal)
        if copies == 0:
            self.db.rollback()
            raise StoreError(f"no back end could store {name!r} (all unavailable or full)")
        version = (latest.version + 1) if latest else 1
        self.db.execute(
            "INSERT INTO records (name, version, hash, project, source, created_at, provenance) VALUES (?,?,?,?,?,?,?)",
            (name, version, digest, project, source, time.time(), json.dumps(provenance or {}, sort_keys=True)))
        self._audit(principal, "put", name, digest, detail=f"v{version}, {copies} copies")
        self.db.commit()
        return self.record(name, version)

    def delete(self, name: str, principal: str = "system") -> None:
        """Soft delete: hide all versions; bytes stay until purge()."""
        cur = self.db.execute("UPDATE records SET deleted_at=? WHERE name=? AND deleted_at IS NULL",
                              (time.time(), name))
        if cur.rowcount == 0:
            raise StoreError(f"no live record {name!r}")
        self._audit(principal, "delete", name)
        self.db.commit()

    def restore(self, name: str, principal: str = "system") -> Record:
        cur = self.db.execute("UPDATE records SET deleted_at=NULL WHERE name=? AND deleted_at IS NOT NULL", (name,))
        if cur.rowcount == 0:
            raise StoreError(f"nothing to restore for {name!r}")
        self._audit(principal, "restore", name)
        self.db.commit()
        return self.record(name)

    def purge(self, principal: str = "system") -> int:
        """Remove bytes of objects that no record (live or deleted-but-restorable) needs.

        Only objects with zero records are purged; to purge deleted records too, they must
        first be expired by a retention rule (later phase)."""
        orphans = [r[0] for r in self.db.execute(
            "SELECT hash FROM objects WHERE hash NOT IN (SELECT hash FROM records)")]
        for digest in orphans:
            for name in self._placements(digest):
                try:
                    self.backends[name].delete(object_key(digest))
                except BackendError:
                    continue
                self.db.execute("DELETE FROM placements WHERE hash=? AND backend=?", (digest, name))
            if not self._placements(digest):
                self.db.execute("DELETE FROM objects WHERE hash=?", (digest,))
                self._audit(principal, "purged", digest=digest)
        self.db.commit()
        return len(orphans)

    # ---------------------------------------------------------------- reads
    def record(self, name: str, version: int | None = None, include_deleted: bool = False) -> Record | None:
        sql = self._RECORD_SQL + "WHERE r.name=?"
        args: list = [name]
        if version is not None:
            sql += " AND r.version=?"
            args.append(version)
        if not include_deleted:
            sql += " AND r.deleted_at IS NULL"
        row = self.db.execute(sql + " ORDER BY r.version DESC LIMIT 1", args).fetchone()
        return self._row_to_record(row) if row else None

    def versions(self, name: str) -> list[Record]:
        rows = self.db.execute(self._RECORD_SQL + "WHERE r.name=? ORDER BY r.version", (name,))
        return [self._row_to_record(r) for r in rows]

    def search(self, text: str = "", project: str | None = None) -> list[Record]:
        """Latest live version of each matching record (by name, source or provenance).
        Semantic search arrives in Phase 4."""
        sql = self._RECORD_SQL + ("WHERE r.deleted_at IS NULL AND r.version = "
                                  "(SELECT MAX(version) FROM records x WHERE x.name = r.name) "
                                  "AND (r.name LIKE ? OR r.source LIKE ? OR r.provenance LIKE ?)")
        like = f"%{text}%"
        args: list = [like, like, like]
        if project:
            sql += " AND r.project=?"
            args.append(project)
        return [self._row_to_record(r) for r in self.db.execute(sql + " ORDER BY r.name", args)]

    def get(self, name: str, version: int | None = None, principal: str = "system") -> bytes:
        rec = self.record(name, version)
        if rec is None:
            raise StoreError(f"no record {name!r}" + (f" v{version}" if version else ""))
        return self.read_object(rec.hash, principal)

    def read_object(self, digest: str, principal: str = "system") -> bytes:
        """Read from the first healthy copy; drop corrupt copies and re-replicate."""
        problems = []
        data = None
        for name in self._placements(digest):
            try:
                blob = self.backends[name].get(object_key(digest))
            except BackendUnavailable as e:
                problems.append(f"{name}: unavailable")  # keep placement; it may come back
                self._audit(principal, "read_unavailable", digest=digest, backend=name, detail=str(e))
                continue
            except ObjectNotFound:
                problems.append(f"{name}: missing")
                self._drop_placement(digest, name, principal, "missing")
                continue
            data = self._decode(blob, digest)
            if data is None:
                problems.append(f"{name}: corrupt")
                self._drop_placement(digest, name, principal, "corrupt")
                continue
            self.db.execute("UPDATE placements SET verified_at=? WHERE hash=? AND backend=?",
                            (time.time(), digest, name))
            break
        if data is None:
            self.db.commit()
            raise StoreError(f"no healthy copy of {digest[:12]}: {'; '.join(problems) or 'no placements'}")
        if len(self._placements(digest)) < self.replicas:
            self._place(digest, data, principal)
        self.db.commit()
        return data

    def _drop_placement(self, digest, backend, principal, why):
        self.db.execute("DELETE FROM placements WHERE hash=? AND backend=?", (digest, backend))
        self._audit(principal, f"copy_{why}", digest=digest, backend=backend)

    # ---------------------------------------------------------------- maintenance
    def scrub(self, principal: str = "system") -> dict:
        """Check every copy of every object; repair what can be repaired."""
        report = {"objects": 0, "healthy_copies": 0, "bad_copies": 0, "unreachable_copies": 0,
                  "under_replicated": 0, "lost": 0}
        for (digest,) in self.db.execute("SELECT hash FROM objects").fetchall():
            report["objects"] += 1
            good = None
            for name in self._placements(digest):
                try:
                    blob = self.backends[name].get(object_key(digest))
                except BackendUnavailable:
                    report["unreachable_copies"] += 1
                    continue
                except ObjectNotFound:
                    report["bad_copies"] += 1
                    self._drop_placement(digest, name, principal, "missing")
                    continue
                data = self._decode(blob, digest)
                if data is not None:
                    report["healthy_copies"] += 1
                    good = data
                else:
                    report["bad_copies"] += 1
                    self._drop_placement(digest, name, principal, "corrupt")
            if good is None:
                if not self._placements(digest):
                    report["lost"] += 1
                continue
            if self._place(digest, good, principal) < self.replicas:
                report["under_replicated"] += 1
        self._audit(principal, "scrub", detail=json.dumps(report))
        self.db.commit()
        return report

    def migrate(self, source: str, target: str, principal: str = "system") -> int:
        """Move every object off `source` onto `target` (provider full, closing, or changed terms)."""
        moved = 0
        for (digest,) in self.db.execute("SELECT hash FROM placements WHERE backend=?", (source,)).fetchall():
            data = self.read_object(digest, principal)
            if target not in self._placements(digest):
                self.backends[target].put(object_key(digest), self._encode(data))
                now = time.time()
                self.db.execute("INSERT OR REPLACE INTO placements VALUES (?,?,?,?)", (digest, target, now, now))
            try:
                self.backends[source].delete(object_key(digest))
            except BackendError:
                pass
            self.db.execute("DELETE FROM placements WHERE hash=? AND backend=?", (digest, source))
            self._audit(principal, "migrated", digest=digest, backend=f"{source}->{target}")
            moved += 1
        self.db.commit()
        return moved

    def backup_manifest(self, principal: str = "system") -> int:
        """Copy the manifest to every reachable back end. Returns how many copies were written."""
        self.db.commit()
        snap = self.manifest_path.with_suffix(".snapshot")
        dst = sqlite3.connect(snap)
        self.db.backup(dst)
        dst.close()
        data = snap.read_bytes()
        snap.unlink()
        key = f"{MANIFEST_PREFIX}{time.time_ns():020d}.sqlite"
        written = 0
        for name in self.order:
            try:
                self.backends[name].put(key, data)
                written += 1
            except BackendError:
                continue
        self._audit(principal, "manifest_backup", detail=f"{written} copies, key {key}")
        self.db.commit()
        return written

    @classmethod
    def recover(cls, manifest_path: str | Path, backends: list[StorageBackend], replicas: int = 2) -> "ObjectStore":
        """Rebuild a lost local manifest from the newest backup found on any back end."""
        # Newest first, and stop at the first copy that downloads: fetching every index ever saved, oldest
        # first, took the runner over nine of its twenty minutes on 18 Dec 2026 (about 245 indexes).
        candidates = []
        for i, b in enumerate(backends):
            try:
                candidates += [(k, i, b) for k in b.keys() if k.startswith(MANIFEST_PREFIX)]
            except BackendError:
                continue
        best_key, best_data = None, None
        for k, _, b in sorted(candidates, key=lambda c: (c[0], -c[1]), reverse=True):
            try:
                best_data, best_key = b.get(k), k
                break
            except BackendError:
                continue
        if best_data is None:
            raise StoreError("no manifest backup found on any back end")
        Path(manifest_path).write_bytes(best_data)
        store = cls(manifest_path, backends, replicas)
        store._audit("system", "manifest_recovered", detail=best_key)
        store.db.commit()
        return store

    def usage(self) -> dict:
        """Logical vs physical bytes: the 'duplicated capacity' the spec asks to report."""
        logical = self.db.execute(
            "SELECT COALESCE(SUM(o.size),0) FROM records r JOIN objects o ON o.hash=r.hash").fetchone()[0]
        unique = self.db.execute("SELECT COALESCE(SUM(size),0) FROM objects").fetchone()[0]
        physical = self.db.execute(
            "SELECT COALESCE(SUM(COALESCE(o.stored, o.size)),0) FROM placements p JOIN objects o ON o.hash=p.hash").fetchone()[0]
        compressed = self.db.execute("SELECT COALESCE(SUM(COALESCE(stored, size)),0) FROM objects").fetchone()[0]
        per_backend = {}
        for name, b in self.backends.items():
            cap = b.capacity()
            per_backend[name] = {"kind": b.kind, "used_bytes": cap.used_bytes,
                                 "total_bytes": cap.total_bytes, "free_bytes": cap.free_bytes}
        return {"logical_bytes": logical, "unique_bytes": unique, "stored_bytes_incl_replicas": physical,
                "saved_by_dedup_bytes": logical - unique, "saved_by_compression_bytes": unique - compressed,
                "replica_overhead_bytes": physical - compressed,
                "backends": per_backend}

    def handle(self, principal: str, *, read: bool = True, write: bool = False, delete: bool = False) -> "StoreHandle":
        return StoreHandle(self, principal, read, write, delete)

    def close(self) -> None:
        self.db.close()


class StoreHandle:
    """Permission-checked access for one principal (agent, swarm or subsystem)."""

    def __init__(self, store: ObjectStore, principal: str, read: bool, write: bool, delete: bool):
        self._s, self.principal = store, principal
        self._read, self._write, self._delete = read, write, delete

    def _need(self, allowed: bool, action: str):
        if not allowed:
            self._s._audit(self.principal, "denied", detail=action)
            self._s.db.commit()
            raise PermissionDenied(f"{self.principal} may not {action}")

    def get(self, name, version=None):
        self._need(self._read, "read")
        return self._s.get(name, version, principal=self.principal)

    def search(self, text="", project=None):
        self._need(self._read, "read")
        return self._s.search(text, project)

    def put(self, name, data, **kw):
        self._need(self._write, "write")
        return self._s.put(name, data, principal=self.principal, **kw)

    def delete(self, name):
        self._need(self._delete, "delete")
        return self._s.delete(name, principal=self.principal)

    def restore(self, name):
        self._need(self._delete, "restore")
        return self._s.restore(name, principal=self.principal)
