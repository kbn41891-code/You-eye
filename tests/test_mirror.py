"""Step 1: the code copy outside GitHub must restore completely, and a damaged copy must be caught."""
import subprocess

from hive import mirror


def repo(tmp_path):
    r = tmp_path / "r"
    r.mkdir()
    g = lambda *a: subprocess.run(["git", *a], cwd=r, check=True, capture_output=True)
    g("init", "-q", "-b", "main")
    g("config", "user.email", "t@t"); g("config", "user.name", "t")
    (r / "a.txt").write_text("1")
    g("add", "."); g("commit", "-qm", "one")
    g("checkout", "-qb", "side"); (r / "b.txt").write_text("2"); g("add", "."); g("commit", "-qm", "two")
    g("tag", "v1")
    return r


def test_bundle_restores_every_branch_tag_and_commit(tmp_path):
    data, meta = mirror.bundle(repo(tmp_path))
    assert set(meta["refs"]) == {"branch:main", "branch:side", "tag:v1"} and meta["commits"] == 2
    assert mirror.check_bundle(data, meta) == "ok"


def test_damaged_or_incomplete_copies_are_caught(tmp_path):
    data, meta = mirror.bundle(repo(tmp_path))
    assert mirror.check_bundle(data[:-40], meta) == "hash mismatch"
    wrong = {**meta, "refs": {**meta["refs"], "branch:gone": "0" * 40}}
    assert "missing or different" in mirror.check_bundle(data, wrong)
