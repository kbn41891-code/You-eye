"""Hugging Face back end against a fake HfApi: free-only guard, privacy, round trip."""
from types import SimpleNamespace as NS

import pytest

from storage import LocalBackend, ObjectStore
from storage.backends import ObjectNotFound
from storage.hf_backend import HFDatasetBackend, PaidAccountRefused


class FakeHf:
    def __init__(self, can_pay=False, private=True, tmp=None):
        self.can_pay, self.private, self.tmp, self.files = can_pay, private, tmp, {}

    def whoami(self):
        return {"name": "creator", "canPay": self.can_pay, "isPro": False}

    def create_repo(self, repo_id, repo_type, private, exist_ok):
        assert private and repo_type == "dataset"

    def repo_info(self, repo_id, repo_type):
        return NS(private=self.private)

    def list_repo_tree(self, repo_id, repo_type, recursive):
        return [NS(path=k, size=len(v)) for k, v in self.files.items()]

    def upload_file(self, path_or_fileobj, path_in_repo, repo_id, repo_type, commit_message):
        self.files[path_in_repo] = path_or_fileobj.read()

    def hf_hub_download(self, repo_id, key, repo_type):
        from huggingface_hub.errors import EntryNotFoundError
        if key not in self.files:
            raise EntryNotFoundError(key)
        p = self.tmp / key.replace("/", "_")
        p.write_bytes(self.files[key])
        return str(p)

    def delete_file(self, key, repo_id, repo_type, commit_message):
        self.files.pop(key)


def test_refuses_accounts_that_can_be_charged(tmp_path):
    with pytest.raises(PaidAccountRefused):
        HFDatasetBackend(api=FakeHf(can_pay=True, tmp=tmp_path))


def test_refuses_public_repo(tmp_path):
    with pytest.raises(Exception, match="not private"):
        HFDatasetBackend(api=FakeHf(private=False, tmp=tmp_path))


def test_round_trip_and_replication(tmp_path):
    api = FakeHf(tmp=tmp_path)
    hf = HFDatasetBackend(api=api)
    assert hf.repo_id == "creator/youeye-storage"
    store = ObjectStore(tmp_path / "m.sqlite", [LocalBackend("local", tmp_path / "o"), hf], replicas=2)
    store.put("notes.md", b"remember the lantern " * 50, project="p", source="t")
    assert len(api.files) == 1 and store.get("notes.md") == b"remember the lantern " * 50
    hf.delete(next(iter(api.files)))
    with pytest.raises(ObjectNotFound):
        hf.get("missing")
    assert store.scrub()["healthy_copies"] == 1 and store.scrub()["healthy_copies"] == 2  # re-replicated
