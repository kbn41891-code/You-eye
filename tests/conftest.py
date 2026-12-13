"""Shared test guards."""
from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _isolate_observer_records(tmp_path, monkeypatch):
    """No test may write the hive's real observer records (registry/retention).

    Tests such as test_seats run real council debates with fake observers; without this guard their "memories"
    would be written into the live hive's records (found 2026-12-13).
    """
    from hive import retention
    monkeypatch.setattr(retention, "STORE", tmp_path / "retention-isolated")
