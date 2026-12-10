"""Manus spending guard: only allowed endpoints, lite profile, free credits only, purchase tripwire."""
import pytest

from hive import manus
from hive.manus import Manus, SpendingGuard


class FakeManus:
    def __init__(self, credits):
        self.credits, self.calls = dict(credits), []

    def __call__(self, method, url, body):
        self.calls.append((method, url, body))
        if "availableCredits" in url:
            return {"ok": True, **self.credits}
        if "task.create" in url:
            return {"ok": True, "task_id": "t1"}
        if "task.detail" in url:
            return {"ok": True, "task": {"status": "stopped", "credit_usage": 120}}
        return {"ok": True, "data": []}


FREE = {"refresh_credits": 300, "free_credits": 0, "event_credits": 0, "addon_credits": 0, "periodic_credits": 0}


@pytest.fixture
def mk(tmp_path, monkeypatch):
    monkeypatch.setattr(manus.time, "sleep", lambda s: None)
    return lambda fake: Manus(tmp_path / "m.sqlite", transport=fake)


def test_task_uses_lite_and_records_spend(mk):
    fake = FakeManus(FREE)
    out = mk(fake).run("hello")
    create = [c for c in fake.calls if "task.create" in c[1]][0]
    assert create[2]["agent_profile"] == "lite" and out["credits_used"] == 120


def test_no_other_endpoint_can_be_called(mk):
    fake = FakeManus(FREE)
    for path in ("/v2/billing.purchase", "/v2/credits.topup", "/v1/tasks", "/v2/task.create/../billing"):
        with pytest.raises(SpendingGuard):
            mk(fake).call(path, {})
    assert fake.calls == []


def test_refuses_without_enough_free_credits_even_if_paid_credits_exist(mk):
    fake = FakeManus({**FREE, "refresh_credits": 100, "addon_credits": 5000, "periodic_credits": 4000})
    with pytest.raises(SpendingGuard, match="free credits"):
        mk(fake).run("hello")
    assert not any("task.create" in c[1] for c in fake.calls)


def test_daily_cap(mk):
    fake = FakeManus(FREE)
    m = mk(fake)
    m.run("a"); m.run("b")  # 240 used
    m.run("c")              # 360: the cap stops the next one
    with pytest.raises(SpendingGuard, match="daily cap"):
        m.run("d")


def test_purchase_tripwire_locks_until_creator_unlocks(mk):
    fake = FakeManus(FREE)
    m = mk(fake)
    m.credits()
    fake.credits["addon_credits"] = 1000  # someone bought a credit pack / auto top-up fired
    with pytest.raises(SpendingGuard, match="purchase"):
        m.credits()
    with pytest.raises(SpendingGuard, match="locked"):
        m.run("hello")


def test_omitted_zero_fields(mk):
    fake = FakeManus({"refresh_credits": 297, "free_credits": 466})  # Manus leaves out fields that are 0
    m = mk(fake)
    m.credits(); m.credits()
    fake.credits["addon_credits"] = 50
    with pytest.raises(SpendingGuard, match="purchase"):
        m.credits()
