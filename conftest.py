import pytest


@pytest.fixture(autouse=True)
def _isolated_notices(tmp_path, monkeypatch):
    """Tests never read or write the creator's real notices (registry/notices/notices.json)."""
    from hive import notices
    monkeypatch.setattr(notices, "FILE", tmp_path / "notices.json")
