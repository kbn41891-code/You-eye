"""Onboarding: a service counts as connected only after its key works live and (for AI) a real request passes."""
from hive import onboard, pool


def test_connect_enables_only_verified_services(tmp_path, monkeypatch):
    monkeypatch.setattr(onboard, "STATE", tmp_path / "onboarding.json")
    monkeypatch.setattr(onboard, "_authorized", lambda s: (s.id in ("groq", "huggingface"), "no key yet"))
    monkeypatch.setattr(onboard, "_storage_roundtrip", lambda sid: sid == "huggingface")
    monkeypatch.setattr(onboard, "check", lambda ids: [pool.Result(i, i, "text", "passed") for i in ids])
    monkeypatch.setattr(onboard, "save", lambda res: None)
    monkeypatch.setattr(onboard, "load", lambda: [{"id": "groq:m", "provider": "groq", "status": "passed"}])
    rows = {r["id"]: r for r in onboard.connect()}
    assert rows["groq"]["connected_at"] and rows["huggingface"]["connected_at"]
    assert rows["openrouter"]["key"] == "no key yet" and not rows["openrouter"]["connected_at"]
    assert onboard.next_steps(list(rows.values())).startswith("Next: OpenRouter")


def test_one_time_credit_services_are_never_suggested(monkeypatch):
    from dataclasses import replace
    assert not onboard.suggestable(next(s for s in onboard.CATALOG if s.id == "cerebras"))  # asked for a card
    trial = replace(onboard.CATALOG[0], id="trialco", name="TrialCo", free="one_time_credit")
    monkeypatch.setattr(onboard, "CATALOG", [trial])
    rows = [{"id": "trialco", "key": "no key yet"}]
    assert "TrialCo" not in onboard.next_steps(rows)
