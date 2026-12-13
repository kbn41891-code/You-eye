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
            return {"ok": True, "task_id": f"t{sum('task.create' in c[1] for c in self.calls)}"}
        if "task.detail" in url:
            return {"ok": True, "task": {"status": "stopped", "credit_usage": 120}}
        return {"ok": True, "data": []}


FREE = {"total_credits": 3000, "refresh_credits": 300, "free_credits": 0, "event_credits": 0, "addon_credits": 0, "periodic_credits": 0}


@pytest.fixture
def mk(tmp_path, monkeypatch):
    monkeypatch.setattr(manus.time, "sleep", lambda s: None)
    return lambda fake: Manus(tmp_path / "m.sqlite", transport=fake)


def test_task_uses_lite_and_records_spend(mk):
    fake = FakeManus(FREE)
    out = mk(fake).run("hello")
    create = [c for c in fake.calls if "task.create" in c[1]][0]
    assert create[2]["agent_profile"] == "standard" and out["credits_used"] == 120


def test_no_other_endpoint_can_be_called(mk):
    fake = FakeManus(FREE)
    for path in ("/v2/billing.purchase", "/v2/credits.topup", "/v1/tasks", "/v2/task.create/../billing"):
        with pytest.raises(SpendingGuard):
            mk(fake).call(path, {})
    assert fake.calls == []


def test_refuses_at_zero_credits(mk):
    fake = FakeManus({"total_credits": 0})
    with pytest.raises(SpendingGuard, match="no credits"):
        mk(fake).run("hello")
    assert not any("task.create" in c[1] for c in fake.calls)


def test_pacing_spreads_credits_over_the_period():
    from hive.manus import allowance
    now = 1_000_000
    c = {"total_credits": 3300, "refresh_credits": 300, "current_period_end": str(now + 10 * 86400)}
    assert allowance(c, now) == 300 + 300  # today's refresh + 3000 spread over 10 days
    assert allowance({"total_credits": 50}, now) == 50 // 30


def test_daily_share_is_enforced(mk):
    fake = FakeManus({**FREE, "total_credits": 300})  # share today = 300
    m = mk(fake)
    m.run("a"); m.run("b")  # 240 used
    m.run("c")              # 360: today's share is used
    with pytest.raises(SpendingGuard, match="today's share"):
        m.run("d")


def test_only_known_profiles(mk):
    with pytest.raises(SpendingGuard, match="profile"):
        mk(FakeManus(FREE)).run("x", profile="ultra-unlimited")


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


def test_usable_from_council_worker_threads(mk):
    from concurrent.futures import ThreadPoolExecutor
    m = mk(FakeManus(FREE))
    with ThreadPoolExecutor(2) as ex:
        outs = list(ex.map(lambda p: m.run(p), ["a", "b"]))
    assert [o["credits_used"] for o in outs] == [120, 120] and m.spent_today() == 240


def test_provider_logs_from_worker_thread(tmp_path, monkeypatch):
    """Live bug: the answer was lost because the relay's ledger connection was used from a council thread."""
    from concurrent.futures import ThreadPoolExecutor
    from memory.ledger import Ledger
    monkeypatch.setattr(manus.time, "sleep", lambda s: None)
    path = tmp_path / "l.sqlite"
    monkeypatch.setattr("memory.ledger.default_ledger", lambda root=None: Ledger(path))
    p = manus.ManusProvider("max", ledger=Ledger(path))  # made in this thread, like the relay does
    fake = FakeManus(FREE)
    fake_answer = lambda method, url, body: ({"ok": True, "messages": [{"type": "assistant_message",
                                              "assistant_message": {"content": "Senior answer"}}]}
                                             if "listMessages" in url else fake(method, url, body))
    p.m = Manus(tmp_path / "m.sqlite", transport=fake_answer)
    with ThreadPoolExecutor(1) as ex:
        r = ex.submit(p.complete, "sys", "user").result()
    assert r.text == "Senior answer"
    assert any("Manus: task" in e.title for e in Ledger(path).entries("resource_use"))


def test_long_material_is_attached_whole_never_cut():
    import base64

    from hive.manus import TEXT_LIMIT, message_content
    assert message_content("short") == "short"
    long = "B1 " + "x" * 40_000 + " B8 end"
    parts = message_content(long)
    text, file = parts
    assert text["type"] == "text" and len(text["text"]) < TEXT_LIMIT and "material.md" in text["text"]
    assert file["type"] == "file" and file["filename"] == "material.md"
    assert base64.b64decode(file["file_data"].split(",", 1)[1]).decode() == long   # the whole thing, end included


def test_collect_counts_a_task_once_however_often_it_is_read(mk):
    """A waiter reads a finished task many times; the day's spend must count it once (2026-12-13: 99 credits read as 373)."""
    fake = FakeManus(FREE)
    m = mk(fake)
    for _ in range(5):
        m.collect("t-done")
    assert m.spent_today() == 120
    m.db.execute("INSERT INTO spend VALUES (?,?,?)", (manus.time.strftime("%Y-%m-%d", manus.time.gmtime()), "t-done", 120))
    assert m.spent_today() == 120          # old duplicate rows are not counted twice either


def test_spend_is_corrected_upward_never_down(mk):
    """Manus review #3: a task read while running (10, 40, 99) or before its bill settles must end at 99, not 10."""
    m = mk(FakeManus(FREE))
    for used in (10, 40, 99, 70):
        m._record_spend("run", used)
    assert m.spent_today() == 99
    for used in (10, 20, 30):     # tasks without an id are never merged
        m._record_spend(None, used)
    assert m.spent_today() == 99 + 60


def test_guard_refuses_once_corrected_spend_reaches_the_share(mk):
    fake = FakeManus({**FREE, "total_credits": 300})   # share today = 300
    m = mk(fake)
    m._record_spend("big", 10)
    assert m.available()
    m._record_spend("big", 300)                       # the same task, read again after it finished
    assert not m.available()
