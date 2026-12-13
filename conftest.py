import pytest


@pytest.fixture(autouse=True)
def _isolated_notices(tmp_path, monkeypatch):
    """Tests never read or write the creator's real notices (registry/notices/)."""
    from hive import notices
    monkeypatch.setattr(notices, "FILE", tmp_path / "notices.json")
    monkeypatch.setattr(notices, "HIVE_FILE", tmp_path / "notices-hive.json")


@pytest.fixture(autouse=True)
def _isolated_switches(tmp_path, monkeypatch):
    """Tests never read or write the creator's real council switches (registry/council/)."""
    from hive import switches
    monkeypatch.setattr(switches, "FILE", tmp_path / "switches.json")


@pytest.fixture(autouse=True)
def _no_internet_lookups(monkeypatch):
    """Tests never search the internet on the hive's behalf (hive/archive.py web_brief)."""
    monkeypatch.setenv("YOUEYE_NO_WEB", "1")
    from hive import archive
    monkeypatch.setattr(archive, "DOCS_ROOT", None)   # nor index the real repository's documents
