"""GitRefBackend against a local bare repository standing in for GitHub."""
import subprocess

import pytest

from storage import LocalBackend, ObjectStore
from storage.backends import BackendError, BackendUnavailable, ObjectNotFound, QuotaExceeded
from storage.git_backend import GitRefBackend


@pytest.fixture
def remote(tmp_path):
    r = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(r)], check=True)
    return str(r)


def test_put_get_delete_and_persistence(tmp_path, remote):
    b = GitRefBackend("gh", remote, tmp_path / "c1")
    b.put("objects/aa/x", b"hello")
    b.put("objects/bb/y", b"world")
    assert b.get("objects/aa/x") == b"hello" and b.keys() == ["objects/aa/x", "objects/bb/y"]
    b.delete("objects/aa/x")
    assert not b.exists("objects/aa/x")
    with pytest.raises(ObjectNotFound):
        b.get("objects/aa/x")
    fresh = GitRefBackend("gh", remote, tmp_path / "c2")  # new machine, empty cache
    assert fresh.get("objects/bb/y") == b"world" and fresh.capacity().used_bytes == 5


def test_two_writers_do_not_lose_data(tmp_path, remote):
    a = GitRefBackend("gh", remote, tmp_path / "a")
    b = GitRefBackend("gh", remote, tmp_path / "b")
    a.put("k1", b"1")
    b.put("k2", b"2")  # b's cache is stale: push is rejected, it refetches and retries
    assert GitRefBackend("gh", remote, tmp_path / "c").keys() == ["k1", "k2"]


def test_limits_and_outage(tmp_path, remote):
    b = GitRefBackend("gh", remote, tmp_path / "c", quota_bytes=10)
    with pytest.raises(QuotaExceeded):
        b.put("big", b"x" * 11)
    b.remote = str(tmp_path / "missing.git")
    with pytest.raises(BackendUnavailable):
        b.put("k", b"1")
    from storage import git_backend
    git_backend.MAX_OBJECT, old = 3, git_backend.MAX_OBJECT
    try:
        with pytest.raises(BackendError):
            GitRefBackend("gh", remote, tmp_path / "d").put("k", b"1234")
    finally:
        git_backend.MAX_OBJECT = old


def test_store_replicates_to_git_and_recovers_after_local_loss(tmp_path, remote):
    local = LocalBackend("local", tmp_path / "local")
    store = ObjectStore(tmp_path / "m.sqlite", [local, GitRefBackend("gh", remote, tmp_path / "c")], replicas=2)
    store.put("design.md", b"the design", project="p", source="test")
    for f in (tmp_path / "local").rglob("*"):
        if f.is_file():
            f.unlink()  # local disk lost
    assert store.get("design.md") == b"the design"  # served from the git remote, then re-replicated
    assert local.keys()
