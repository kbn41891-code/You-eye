"""Phase 2 storage tests: one or more per storage test in spec section 19.

Remote providers are not connected yet, so failures and full quotas are simulated with
SimulatedBackend alongside real LocalBackend directories on disk.
"""
import time

import pytest

from storage import (LocalBackend, ObjectStore, PermissionDenied, SimulatedBackend, StoreError)
from storage.store import object_key, sha256

META = dict(project="demo", source="test-suite")


@pytest.fixture
def env(tmp_path):
    local = LocalBackend("local", tmp_path / "local")
    remote_a = SimulatedBackend("sim-a")
    remote_b = SimulatedBackend("sim-b")
    store = ObjectStore(tmp_path / "manifest.sqlite", [local, remote_a, remote_b], replicas=2)
    yield store, local, remote_a, remote_b
    store.close()


def test_upload_and_download(env):
    store, local, a, _ = env
    rec = store.put("specs/master.md", b"master concept", provenance={"author": "creator"}, **META)
    assert rec.version == 1 and rec.size == 14
    assert store.get("specs/master.md") == b"master concept"
    # Two copies, local first (local-first allocation).
    assert local.exists(object_key(rec.hash)) and a.exists(object_key(rec.hash))


def test_update_keeps_version_history(env):
    store, *_ = env
    store.put("doc", b"one", **META)
    store.put("doc", b"two", **META)
    store.put("doc", b"two", **META)  # identical content: no new version
    assert [r.version for r in store.versions("doc")] == [1, 2]
    assert store.get("doc") == b"two"
    assert store.get("doc", version=1) == b"one"


def test_provenance_preserved(env):
    store, *_ = env
    store.put("research/r1", b"x", project="p1", source="agent:researcher-3",
              provenance={"url": "https://example.org", "model": "local"})
    rec = store.record("research/r1")
    assert rec.project == "p1" and rec.source == "agent:researcher-3"
    assert rec.provenance == {"url": "https://example.org", "model": "local"}
    assert rec.created_at > 0


def test_search(env):
    store, *_ = env
    store.put("assets/hero.png", b"png", project="game1", source="image-agent")
    store.put("assets/enemy.png", b"png2", project="game2", source="image-agent")
    store.put("specs/storage.md", b"spec", **META)
    assert [r.name for r in store.search("assets")] == ["assets/enemy.png", "assets/hero.png"]
    assert [r.name for r in store.search("assets", project="game1")] == ["assets/hero.png"]
    assert [r.name for r in store.search("image-agent", project="game2")] == ["assets/enemy.png"]


def test_delete_and_restore(env):
    store, *_ = env
    store.put("decision/42", b"use Godot", **META)
    store.delete("decision/42")
    assert store.record("decision/42") is None
    with pytest.raises(StoreError):
        store.get("decision/42")
    store.restore("decision/42")
    assert store.get("decision/42") == b"use Godot"


def test_duplicate_detection(env):
    store, local, *_ = env
    payload = b"same bytes" * 1000
    store.put("a", payload, **META)
    store.put("b", payload, **META)
    assert store.record("a").hash == store.record("b").hash
    assert len(local.keys()) == 1  # stored once
    u = store.usage()
    assert u["saved_by_dedup_bytes"] == len(payload)


def test_integrity_verification_repairs_corrupt_copy(env):
    store, local, a, b = env
    rec = store.put("save/slot1", b"player data", **META)
    # Corrupt the local copy on disk behind the store's back.
    (local.root / object_key(rec.hash)).write_bytes(b"tampered!!!")
    assert store.get("save/slot1") == b"player data"  # served from a healthy replica
    # The corrupt local copy was dropped and rewritten from the healthy replica.
    assert sha256(local.get(object_key(rec.hash))) == rec.hash
    actions = [r[0] for r in store.db.execute("SELECT action FROM audit WHERE backend='local'")]
    assert "copy_corrupt" in actions
    report = store.scrub()
    assert report["bad_copies"] == 0 and report["lost"] == 0


def test_provider_failure_falls_back(env):
    store, local, a, _ = env
    rec = store.put("asset", b"texture", **META)
    a.online = False
    # Local copy still serves reads during the outage.
    assert store.get("asset") == b"texture"
    # Lose local too; the store must say so rather than return bad data.
    (local.root / object_key(rec.hash)).unlink()
    with pytest.raises(StoreError):
        store.get("asset")
    a.online = True
    assert store.get("asset") == b"texture"  # recovered when the provider returns


def test_writes_continue_when_a_provider_is_down(env):
    store, local, a, b = env
    a.online = False
    rec = store.put("x", b"data", **META)
    assert local.exists(object_key(rec.hash)) and b.exists(object_key(rec.hash))


def test_quota_exhaustion_spills_to_next_provider(tmp_path):
    small = SimulatedBackend("small", quota_bytes=10)
    big = SimulatedBackend("big")
    other = SimulatedBackend("other")
    store = ObjectStore(tmp_path / "m.sqlite", [small, big, other], replicas=2)
    rec = store.put("big-file", b"x" * 100, **META)
    assert not small.exists(object_key(rec.hash))
    assert big.exists(object_key(rec.hash)) and other.exists(object_key(rec.hash))
    store.close()


def test_all_providers_full_is_an_error_not_silent_loss(tmp_path):
    store = ObjectStore(tmp_path / "m.sqlite", [SimulatedBackend("tiny", quota_bytes=1)], replicas=1)
    with pytest.raises(StoreError):
        store.put("f", b"too big", **META)
    assert store.record("f") is None
    store.close()


def test_migration(env):
    store, local, a, b = env
    rec = store.put("archive", b"old build", **META)
    assert a.exists(object_key(rec.hash))
    moved = store.migrate("sim-a", "sim-b")
    assert moved == 1
    assert not a.exists(object_key(rec.hash)) and b.exists(object_key(rec.hash))
    assert store.get("archive") == b"old build"


def test_backup_recovery_of_manifest(tmp_path):
    local = LocalBackend("local", tmp_path / "local")
    remote = SimulatedBackend("sim")
    manifest = tmp_path / "manifest.sqlite"
    store = ObjectStore(manifest, [local, remote])
    store.put("critical/requirements", b"must keep", **META)
    assert store.backup_manifest() == 2
    store.close()
    manifest.unlink()  # local manifest lost
    recovered = ObjectStore.recover(tmp_path / "manifest2.sqlite", [local, remote])
    assert recovered.get("critical/requirements") == b"must keep"
    recovered.close()


def test_recovery_downloads_only_the_newest_manifest(tmp_path):
    """Finding the newest backup index must not download every older one (the runner lost nine minutes)."""
    from storage.backends import BackendError
    remote = SimulatedBackend("sim")
    store = ObjectStore(tmp_path / "m.sqlite", [remote])
    for i in range(5):
        store.put(f"doc/{i}", b"v%d" % i, **META)
        store.backup_manifest()
        time.sleep(0.01)
    store.close()
    manifests = sorted(k for k in remote.keys() if "manifest" in k)
    assert len(manifests) >= 2
    fetched = []
    real_get = remote.get

    def get(key):
        fetched.append(key)
        if key == manifests[-1] and broken:
            raise BackendError("newest copy unreadable")
        return real_get(key)
    remote.get = get
    broken = False
    rec = ObjectStore.recover(tmp_path / "r.sqlite", [remote])
    assert [k for k in fetched if "manifest" in k] == [manifests[-1]]
    assert rec.get("doc/4") == b"v4"
    rec.close()
    fetched.clear()
    broken = True   # the newest is unreadable: the next newest is used, still not all of them
    rec = ObjectStore.recover(tmp_path / "r2.sqlite", [remote])
    assert [k for k in fetched if "manifest" in k] == manifests[-1:-3:-1]
    rec.close()


def test_restore_after_losing_local_disk(tmp_path):
    local = LocalBackend("local", tmp_path / "local")
    remote = SimulatedBackend("sim")
    store = ObjectStore(tmp_path / "m.sqlite", [local, remote])
    rec = store.put("game/build.zip", b"zipdata", **META)
    for k in local.keys():
        (local.root / k).unlink()  # whole local copy wiped
    assert store.get("game/build.zip") == b"zipdata"
    assert local.exists(object_key(rec.hash))  # re-replicated back to local
    store.close()


def test_interrupted_transfer_leaves_no_partial_object(tmp_path):
    root = tmp_path / "local"
    LocalBackend("local", root)
    # Simulate a crash mid-write: a partial temp file is left behind.
    partial = root / "objects" / "ab" / ("ab" + "0" * 62 + ".partial")
    partial.parent.mkdir(parents=True)
    partial.write_bytes(b"half")
    reopened = LocalBackend("local", root)
    assert reopened.recovered_partials == 1
    assert reopened.keys() == []
    reopened.put("objects/ab/x", b"complete")
    assert reopened.get("objects/ab/x") == b"complete"


def test_permission_enforcement(env):
    store, *_ = env
    dev = store.handle("dev-swarm", read=True, write=True, delete=True)
    game = store.handle("in-game-swarm", read=True)  # read-only, per the swarm separation rule
    dev.put("config/npc", b"settings", **META)
    assert game.get("config/npc") == b"settings"
    with pytest.raises(PermissionDenied):
        game.put("config/npc", b"hacked", **META)
    with pytest.raises(PermissionDenied):
        game.delete("config/npc")
    assert store.get("config/npc") == b"settings"
    denied = store.db.execute("SELECT COUNT(*) FROM audit WHERE action='denied'").fetchone()[0]
    assert denied == 2


def test_unsafe_keys_rejected(tmp_path):
    b = LocalBackend("local", tmp_path / "l")
    for key in ["../escape", "/abs", ""]:
        with pytest.raises(ValueError):
            b.put(key, b"x")


def test_purge_only_removes_unreferenced_objects(env):
    store, local, *_ = env
    store.put("keep", b"keep", **META)
    assert store.purge() == 0
    assert store.get("keep") == b"keep"


def test_capacity_report_counts_nothing_as_verified():
    from storage.capacity import build_report
    r = build_report()
    f = r["file_storage"]
    assert f["verified_provisioned_gb"] == 0
    assert f["advertised_total_gb"] > 0
    assert "sync-com" in f["unavailable_to_agents"] and "icloud-drive" in f["unavailable_to_agents"]
    assert not any(t["verified_covers"] for t in r["targets"].values())


def test_compression_is_transparent_and_checked(tmp_path):
    a, b = SimulatedBackend("a"), SimulatedBackend("b")
    st = ObjectStore(tmp_path / "m.sqlite", [a, b], replicas=2)
    text = ("The lantern flickers; bats circle the cave. " * 200).encode()
    rec = st.put("lore.md", text, project="p", source="test")
    blob = a.get(object_key(rec.hash))
    assert blob.startswith(b"\x00YZC1") and len(blob) < len(text) // 5
    assert st.get("lore.md") == text
    u = st.usage()
    assert u["saved_by_compression_bytes"] == len(text) - len(blob)
    assert u["stored_bytes_incl_replicas"] == 2 * len(blob)
    a.corrupt(object_key(rec.hash))  # damaged compressed copy: detected, other copy used, repaired
    assert st.get("lore.md") == text and st.scrub()["healthy_copies"] == 2
    tiny = st.put("tiny", b"x" * 10, project="p", source="test")
    assert a.get(object_key(tiny.hash)) == b"x" * 10  # too small to be worth compressing


def test_uncompressed_objects_from_before_still_read(tmp_path):
    be = SimulatedBackend("a")
    old = ObjectStore(tmp_path / "m.sqlite", [be], replicas=1, compress=False)
    data = b"legacy " * 100
    rec = old.put("old", data, project="p", source="test")
    assert be.get(object_key(rec.hash)) == data
    old.close()
    assert ObjectStore(tmp_path / "m.sqlite", [be], replicas=1).get("old") == data
