import sqlite3

import pytest

from memory import backup
from memory.ledger import Ledger
from storage.store import object_key


@pytest.fixture
def root(tmp_path):
    (tmp_path / ".memory" / "council").mkdir(parents=True)
    (tmp_path / "projects" / "game1").mkdir(parents=True)
    led = Ledger(tmp_path / ".memory" / "ledger.sqlite")
    for i in range(3):
        led.add("decision", f"decision {i}")
    led.close()
    db = sqlite3.connect(tmp_path / "projects" / "game1" / "record.sqlite")
    db.execute("CREATE TABLE events (id INTEGER PRIMARY KEY, kind TEXT)")
    db.executemany("INSERT INTO events (kind) VALUES (?)", [("request",), ("design",)])
    db.commit(); db.close()
    (tmp_path / ".memory" / "council" / "s1.json").write_text('{"turns": []}')
    return tmp_path


def test_backup_verifies_restore_and_records_it(root):
    led = Ledger(root / ".memory" / "ledger.sqlite")
    rep = backup.run(root, local_only=True, ledger=led)
    assert not rep["problems"]
    assert set(rep["backed_up"]) == {".memory/ledger.sqlite", "projects/game1/record.sqlite", ".memory/council/s1.json",
                                     "projects/game1.tar.gz"}
    assert all(v["restore"] == {"backup-local": "ok"} for v in rep["backed_up"].values())
    b = led.entries("backup")[0]
    assert led.status_of(b.id) == "verified"          # raised by restore-check, not by the backup itself
    assert led.entries("restore_check")[0].data["ok"] is True
    # Second run: nothing changed since the final ledger copy of run 1.
    rep2 = backup.run(root, local_only=True, ledger=led)
    assert rep2["backed_up"] == {}  # the final copy of run 1 already holds everything
    assert sorted(rep2["unchanged"]) == [".memory/council/s1.json", ".memory/ledger.sqlite", "projects/game1.tar.gz",
                                         "projects/game1/record.sqlite"]
    led.close()


def test_corrupted_database_is_detected_not_backed_up_and_restored(root):
    led = Ledger(root / ".memory" / "ledger.sqlite")
    backup.run(root, local_only=True, ledger=led)
    led.close()
    rec = root / "projects" / "game1" / "record.sqlite"
    raw = bytearray(rec.read_bytes())
    raw[100:4096] = b"\xff" * (4096 - 100)  # wreck the schema page
    rec.write_bytes(bytes(raw))
    res = backup.check(root)
    assert not res["ok"]
    led = Ledger(root / ".memory" / "ledger.sqlite")
    rep = backup.run(root, local_only=True, ledger=led)
    led.close()
    assert any("record.sqlite" in p for p in rep["problems"])
    dest = backup.restore("projects/game1/record.sqlite", root=root, local_only=True)
    db = sqlite3.connect(dest)
    assert db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 2
    db.close()
    assert list(rec.parent.glob("record.sqlite.before-restore-*"))  # damaged file kept aside, not deleted
    assert backup.check(root)["ok"]


def test_damaged_backup_copy_fails_restore_check(root):
    store = backup.backup_store(root, local_only=True)
    data = backup.snapshot(root / "projects" / "game1" / "record.sqlite")
    rec = store.put("backup/x", data, project="platform", source="test")
    path = root / ".memory" / "backups" / object_key(rec.hash)
    path.write_bytes(b"garbage")
    res = backup.restore_check(store, rec.hash, backup.fingerprint(data))
    store.close()
    assert res == {"backup-local": "hash mismatch"}


def test_ledger_restore_preserves_chain(root):
    led = Ledger(root / ".memory" / "ledger.sqlite")
    backup.run(root, local_only=True, ledger=led)
    head = led.head(); n = led.count()
    led.close()
    (root / ".memory" / "ledger.sqlite").unlink()  # accidental loss
    dest = backup.restore(".memory/ledger.sqlite", root=root, local_only=True)
    lg = Ledger(dest)
    v = lg.verify()
    assert v["ok"] and lg.count() == n and lg.head() == head  # includes the entries recording the backup itself
    lg.close()


def test_project_folders_and_own_models_are_backed_up_and_restorable(root, tmp_path_factory):
    (root / "projects" / "game1" / "index.html").write_text("<canvas></canvas>")
    models = tmp_path_factory.mktemp("models")
    (models / "apprentice-v9-lora.gguf").write_bytes(b"GGUF" + bytes(range(256)))
    assert backup.pack(root / "projects" / "game1") == backup.pack(root / "projects" / "game1")  # deterministic
    led = Ledger(root / ".memory" / "ledger.sqlite")
    rep = backup.run(root, local_only=True, ledger=led, models=models)
    assert not rep["problems"]
    assert {"projects/game1.tar.gz", "external/apprentice/apprentice-v9-lora.gguf"} <= set(rep["backed_up"])
    out = backup.restore("external/apprentice/apprentice-v9-lora.gguf", to=tmp_path_factory.mktemp("r") / "a.gguf",
                         root=root, local_only=True)
    assert out.read_bytes() == (models / "apprentice-v9-lora.gguf").read_bytes()
    import io
    import tarfile
    tar = backup.restore("projects/game1.tar.gz", to=tmp_path_factory.mktemp("r") / "g.tar.gz", root=root, local_only=True)
    with tarfile.open(fileobj=io.BytesIO(tar.read_bytes())) as t:
        assert "game1/index.html" in t.getnames()
    led.close()


def test_fresh_machine_does_not_trust_copies_it_does_not_have(root):
    import shutil
    led = Ledger(root / ".memory" / "ledger.sqlite")
    backup.run(root, local_only=True, ledger=led)
    led.close()
    shutil.rmtree(root / ".memory" / "backups" / "objects")      # the index survives, the local copies do not
    rep = backup.run(root, local_only=True)
    assert rep["stale_local_copies_dropped"] > 0 and not rep["problems"]
    store = backup.backup_store(root, local_only=True)
    try:
        rec = store.record(backup.PREFIX + ".memory/council/s1.json")
        assert store._placements(rec.hash) == ["backup-local"]
        assert store.backends["backup-local"].get(object_key(rec.hash))   # a real copy again
    finally:
        store.close()
