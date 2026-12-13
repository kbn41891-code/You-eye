"""Backups with verified restoration (audit finding B-1, creator requirement 9).

What is backed up: every SQLite database the platform keeps outside git (the ledger, memory index,
memory manifest, Gemini state, each project's record and artifacts), the council sessions, each
git-ignored project folder (as one deterministic .tar.gz per project), and the hive's own trained
files kept outside the repository (the apprentice adapters: they exist nowhere else, unlike public
model weights, which can be downloaded again). See `items()`.

How:
1. Snapshot each database with SQLite's online backup API (consistent even while in use).
2. Store the snapshot as a new version in a dedicated object store: a local copy plus a private
   Hugging Face dataset (`youeye-backups`, free account guard included). Old versions are kept;
   nothing is overwritten.
3. Restore check: every copy is downloaded again from each back end separately (fresh, not from a
   cache), its hash verified, opened as a database, integrity-checked and compared with the
   snapshot (row counts of every table; for the ledger, the full hash chain and its head).
4. The result goes into the ledger: a `backup` entry by "backup", and a `restore_check` entry by
   "restore-check" that raises it to `verified` only if every copy restored correctly.

Corruption protection: `check` runs SQLite's integrity check on every database and the ledger's
hash chain; `restore` puts back the newest verified backup, moving the damaged file aside first
(it is never deleted).

  python -m memory.backup run [--local-only]   # back up what changed, verify restores, record
  python -m memory.backup check                 # integrity of every live database
  python -m memory.backup restore .memory/ledger.sqlite [--to PATH]
  python -m memory.backup list
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import shutil
import sqlite3
import sys
import tarfile
import tempfile
import time
from pathlib import Path

from storage.backends import BackendError, LocalBackend
from storage.store import ObjectStore, object_key

ROOT = Path(__file__).resolve().parent.parent
PREFIX = "backup/"


REBUILT = ("archive.sqlite",)


def targets(root: Path = ROOT) -> list[Path]:
    """Every file worth backing up that git does not hold."""
    found = sorted((root / ".memory").glob("*.sqlite")) + sorted((root / "projects").glob("*/*.sqlite"))
    found += sorted((root / ".memory" / "council").glob("*.json"))
    # The search index of the permanent record (hive/archive.py) is rebuilt from the ledger, so it is not copied.
    return [p for p in found if p.is_file() and p.name not in REBUILT]


APPRENTICE_DIR = Path.home() / "models" / "youeye-apprentice"
EXTERNAL_PREFIX = "external/"


def external(models: Path | None = APPRENTICE_DIR) -> dict[str, Path]:
    """Files the hive made that live outside the repository: backup name -> real location."""
    if models is None or not models.is_dir():
        return {}
    return {f"{EXTERNAL_PREFIX}apprentice/{p.name}": p for p in sorted(models.iterdir()) if p.is_file()}


def pack(folder: Path) -> bytes:
    """A deterministic .tar.gz of a folder: same files, same bytes, so unchanged folders are not re-uploaded."""
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as gz, tarfile.open(fileobj=gz, mode="w") as tar:
        for p in sorted(folder.rglob("*")):
            if p.is_file() and not p.is_symlink():
                info = tarfile.TarInfo(str(p.relative_to(folder.parent)))
                info.size, info.mtime, info.mode = p.stat().st_size, 0, 0o644
                with open(p, "rb") as f:
                    tar.addfile(info, f)
    return buf.getvalue()


def items(root: Path = ROOT, models: Path | None = APPRENTICE_DIR) -> list[tuple[str, callable]]:
    """(backup name, function returning the bytes to store) for everything that must survive the container."""
    out = [(str(p.relative_to(root)), (lambda p=p: snapshot(p))) for p in targets(root)]
    proj = root / "projects"
    if proj.is_dir():
        out += [(f"projects/{d.name}.tar.gz", (lambda d=d: pack(d))) for d in sorted(proj.iterdir()) if d.is_dir()]
    out += [(rel, (lambda p=p: p.read_bytes())) for rel, p in external(models).items()]
    return out


def is_sqlite(path: Path) -> bool:
    with open(path, "rb") as f:
        return f.read(16) == b"SQLite format 3\x00"


def snapshot(path: Path) -> bytes:
    """A consistent copy of a database (or the bytes of any other file)."""
    if not is_sqlite(path):
        return path.read_bytes()
    with tempfile.TemporaryDirectory() as d:
        dst_path = Path(d) / "snap.sqlite"
        src = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        dst = sqlite3.connect(dst_path)
        src.backup(dst)
        dst.execute("PRAGMA journal_mode=DELETE")  # a single self-contained file, no -wal sidecar
        dst.close(); src.close()
        return dst_path.read_bytes()


def fingerprint(data: bytes) -> dict:
    """What a correct restore must reproduce: integrity, row counts, and for the ledger its chain."""
    if not data.startswith(b"SQLite format 3\x00"):
        return {"type": "file", "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "x.sqlite"
        p.write_bytes(data)
        db = sqlite3.connect(p)
        try:
            out = {"type": "sqlite", "integrity": db.execute("PRAGMA integrity_check").fetchone()[0], "tables": {}}
            for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
                out["tables"][t] = db.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
            if "entries" in out["tables"] and {"prev_hash", "hash"} <= {r[1] for r in db.execute("PRAGMA table_info(entries)")}:
                db.close()
                from memory.ledger import Ledger
                lg = Ledger(p)
                v = lg.verify()
                lg.close()
                out["ledger_chain_ok"], out["ledger_head"] = v["ok"], v.get("head")
        except sqlite3.DatabaseError as e:
            out = {"type": "sqlite", "integrity": f"unreadable: {e}"}
        finally:
            try:
                db.close()
            except Exception:
                pass
        return out


def healthy(fp: dict) -> bool:
    if fp["type"] == "file":
        return True
    return fp.get("integrity") == "ok" and fp.get("ledger_chain_ok", True)


def backup_store(root: Path = ROOT, local_only: bool = False) -> ObjectStore:
    backends = [LocalBackend("backup-local", root / ".memory" / "backups")]
    if not local_only:
        try:
            from storage.hf_backend import HFDatasetBackend
            backends.append(HFDatasetBackend(name="huggingface-backups", repo="youeye-backups"))
        except Exception as e:  # never silent: the run reports it and the ledger records it
            print(f"backup: Hugging Face unavailable ({type(e).__name__}: {str(e)[:150]}); local copy only", file=sys.stderr)
    return ObjectStore(root / ".memory" / "backups.sqlite", backends, replicas=len(backends))


def reconcile_local(store: ObjectStore) -> int:
    """Forget local copies that are not on this machine's disk.

    A backup index restored on a fresh machine (the scheduled runner, a new session container) still lists
    copies on the old machine's local disk. Left alone, new backups would trust those copies and never make
    real ones. Returns how many stale entries were dropped; nothing is deleted from any back end."""
    dropped = 0
    for name, b in store.backends.items():
        if not isinstance(b, LocalBackend):
            continue
        present = set(b.keys())
        for (digest,) in store.db.execute("SELECT hash FROM placements WHERE backend=?", (name,)).fetchall():
            if object_key(digest) not in present:
                store._drop_placement(digest, name, "backup", "missing_on_this_machine")
                dropped += 1
    store.db.commit()
    return dropped


def fetch_fresh(backend, key: str) -> bytes:
    """Download a copy straight from the back end, bypassing any local download cache."""
    api = getattr(backend, "api", None)
    if api is not None and hasattr(backend, "repo_id"):
        with tempfile.TemporaryDirectory() as d:
            p = api.hf_hub_download(backend.repo_id, key, repo_type="dataset", local_dir=d, force_download=True)
            return Path(p).read_bytes()
    return backend.get(key)


def restore_check(store: ObjectStore, digest: str, expected: dict) -> dict:
    """Restore one backup from every back end that holds it and compare with the snapshot."""
    results = {}
    for name in store._placements(digest):
        try:
            blob = fetch_fresh(store.backends[name], object_key(digest))
            data = ObjectStore._decode(blob, digest)
            if data is None:
                results[name] = "hash mismatch"
                continue
            got = fingerprint(data)
            results[name] = "ok" if got == expected and healthy(got) else f"differs: {got}"
        except (BackendError, OSError, Exception) as e:  # any failure is a failed restore, recorded
            results[name] = f"failed: {type(e).__name__}: {str(e)[:120]}"
    return results


def run(root: Path = ROOT, local_only: bool = False, ledger=None, force: bool = False,
        models: Path | None = None) -> dict:
    """`models`: folder of the hive's own trained files outside the repository; by default the real one, but only
    when backing up the real project (a test's temporary root never picks up the machine's files)."""
    if models is None and Path(root).resolve() == ROOT:
        models = APPRENTICE_DIR
    from memory.ledger import default_ledger
    led = ledger or default_ledger(root / ".memory")
    store = backup_store(root, local_only)
    report = {"backed_up": {}, "unchanged": [], "problems": [], "backends": store.order,
              "stale_local_copies_dropped": reconcile_local(store)}
    try:
        for rel, load in items(root, models):
            if rel.endswith("backups.sqlite"):
                continue  # the backup store's own manifest: covered by backup_manifest() below
            try:
                data = load()
            except (sqlite3.DatabaseError, OSError) as e:
                report["problems"].append(f"{rel}: cannot snapshot ({e}); run check")
                continue
            fp = fingerprint(data)
            if not healthy(fp):
                report["problems"].append(f"{rel}: live database is damaged ({fp}); not backed up over good copies")
                continue
            latest = store.record(PREFIX + rel)
            if latest and latest.hash == hashlib.sha256(data).hexdigest() and not force:
                if len(store._placements(latest.hash)) < store.replicas:   # e.g. after reconcile_local
                    store._place(latest.hash, data, "backup")
                report["unchanged"].append(rel)
                continue
            rec = store.put(PREFIX + rel, data, project="platform", source="backup", provenance={"fingerprint": fp})
            checks = restore_check(store, rec.hash, fp)
            report["backed_up"][rel] = {"version": rec.version, "bytes": len(data), "restore": checks}
            if any(v != "ok" for v in checks.values()):
                report["problems"].append(f"{rel}: restore check failed: {checks}")
        copies = store.backup_manifest(principal="backup")
        report["manifest_copies"] = copies
    finally:
        store.close()
    if report["backed_up"] or report["problems"]:
        b = led.add("backup", f"Backup: {len(report['backed_up'])} files, {len(report['unchanged'])} unchanged",
                    body=json.dumps(report, indent=1)[:20000], division="memory", actor="backup", actor_type="system",
                    status="executed", data={"backends": report["backends"], "files": sorted(report["backed_up"])})
        ok = not report["problems"] and report["backed_up"]
        led.add("restore_check", "All copies restored and matched" if ok else "Restore check found problems",
                body="; ".join(report["problems"]) or "every copy downloaded fresh, hash-verified, integrity-checked and "
                     "matched the snapshot (row counts, ledger chain head)", division="memory", actor="restore-check",
                actor_type="system", refs=[b.id], data={"ok": bool(ok)})
        if ok:
            led.set_status(b.id, "verified", "restore check passed on every back end", actor="restore-check", actor_type="system")
        # Close the gap: the entries just written must themselves be in the backup. One last ledger copy,
        # restore-checked; it records nothing new, so there is nothing left outside the backup.
        lpath = Path(led.path)
        try:
            rel = str(lpath.relative_to(root))
        except ValueError:
            rel = None
        if rel:
            store = backup_store(root, local_only)
            try:
                data = snapshot(lpath)
                fp = fingerprint(data)
                rec = store.put(PREFIX + rel, data, project="platform", source="backup", provenance={"fingerprint": fp})
                checks = restore_check(store, rec.hash, fp)
                report["final_ledger_copy"] = {"version": rec.version, "restore": checks}
                if any(v != "ok" for v in checks.values()):
                    report["problems"].append(f"{rel} (final copy): restore check failed: {checks}")
                store.backup_manifest(principal="backup")
            finally:
                store.close()
    if ledger is None:
        led.close()
    return report


def check(root: Path = ROOT) -> dict:
    """Integrity of every live database (and the ledger's hash chain)."""
    out = {}
    for path in targets(root):
        if is_sqlite(path):
            try:
                out[str(path.relative_to(root))] = fingerprint(snapshot(path))
            except sqlite3.DatabaseError as e:
                out[str(path.relative_to(root))] = {"type": "sqlite", "integrity": f"unreadable: {e}"}
    return {"ok": all(healthy(v) for v in out.values()), "databases": out}


def restore(rel: str, to: Path | None = None, root: Path = ROOT, local_only: bool = False) -> Path:
    """Put back the newest backup that passes verification. An existing file is moved aside, never deleted."""
    store = backup_store(root, local_only)
    try:
        for rec in reversed(store.versions(PREFIX + rel)):
            try:
                data = store.read_object(rec.hash, principal="restore")
            except Exception:
                continue
            if healthy(fingerprint(data)):
                dest = Path(to) if to else external().get(rel, root / rel)
                if dest.exists():
                    aside = dest.with_name(f"{dest.name}.before-restore-{time.strftime('%Y%m%dT%H%M%S')}")
                    shutil.move(str(dest), aside)
                    for side in ("-wal", "-shm"):
                        s = dest.with_name(dest.name + side)
                        if s.exists():
                            shutil.move(str(s), aside.with_name(aside.name + side))
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                return dest
        raise RuntimeError(f"no healthy backup of {rel}")
    finally:
        store.close()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m memory.backup")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("--local-only", action="store_true"); r.add_argument("--force", action="store_true")
    sub.add_parser("check"); sub.add_parser("list")
    rs = sub.add_parser("restore"); rs.add_argument("path"); rs.add_argument("--to"); rs.add_argument("--local-only", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        rep = run(local_only=a.local_only, force=a.force)
        for rel, v in rep["backed_up"].items():
            print(f"backed up {rel} v{v['version']} ({v['bytes']} B): restore {v['restore']}")
        print(f"unchanged: {len(rep['unchanged'])} | manifest copies: {rep.get('manifest_copies')} | back ends: {rep['backends']}")
        for p in rep["problems"]:
            print("PROBLEM:", p)
        sys.exit(1 if rep["problems"] else 0)
    if a.cmd == "check":
        res = check()
        for rel, fp in res["databases"].items():
            print(f"{'ok ' if healthy(fp) else 'BAD'} {rel} {fp.get('integrity')}"
                  + (f" chain={'ok' if fp.get('ledger_chain_ok') else 'BROKEN'}" if "ledger_chain_ok" in fp else ""))
        sys.exit(0 if res["ok"] else 1)
    if a.cmd == "list":
        store = backup_store(local_only=True)
        for (name,) in store.db.execute("SELECT DISTINCT name FROM records ORDER BY name"):
            vs = store.versions(name)
            print(f"{name[len(PREFIX):]}: {len(vs)} versions, latest {time.strftime('%Y-%m-%d %H:%M', time.gmtime(vs[-1].created_at))} UTC")
        store.close()
    if a.cmd == "restore":
        print("restored to", restore(a.path, Path(a.to) if a.to else None, local_only=a.local_only))


if __name__ == "__main__":
    main()
