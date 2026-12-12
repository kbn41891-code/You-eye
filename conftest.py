import pytest


@pytest.fixture(autouse=True)
def _isolated_notices(tmp_path, monkeypatch):
    """Tests never read or write the creator's real notices (registry/notices/)."""
    from hive import notices
    monkeypatch.setattr(notices, "FILE", tmp_path / "notices.json")
    monkeypatch.setattr(notices, "HIVE_FILE", tmp_path / "notices-hive.json")
