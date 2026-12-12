"""The creator's council on/off switches (hive/switches.py): honoured everywhere members are picked."""
import time

from hive import council, inbox, relay, seats, switches
from memory.ledger import Ledger

SECRET = "ab" * 32


def fake_pool(monkeypatch):
    rows = [{"id": "gemini-3.8-flash", "provider": "gemini", "status": "passed", "capability": "text"},
            {"id": "gemini-3.6-flash", "provider": "gemini", "status": "passed", "capability": "text"},
            {"id": "groq:openai/gpt-oss-120b", "provider": "groq", "status": "passed", "capability": "text"},
            {"id": "groq:qwen/qwen3.8-27b", "provider": "groq", "status": "passed", "capability": "text"},
            {"id": "openrouter:nvidia/nemotron-3-ultra-550b-a55b:free", "provider": "openrouter",
             "status": "passed", "capability": "text"}]
    import hive.pool
    monkeypatch.setattr(hive.pool, "load", lambda *a, **k: rows)
    monkeypatch.setattr(council, "make_provider", lambda spec: spec, raising=False)
    import hive.providers
    monkeypatch.setattr(hive.providers, "make_provider", lambda spec: spec)


def test_switch_off_and_on_is_recorded_and_reversible(tmp_path):
    led = Ledger(tmp_path / "l.sqlite")
    assert switches.set_on("groq:openai/gpt-oss-120b", False, ledger=led)["on"] is False
    assert "groq:openai/gpt-oss-120b" in switches.off_set()
    switches.set_on("groq:openai/gpt-oss-120b", True, ledger=led)
    assert switches.off_set() == set()
    titles = [e.title for e in led.entries("decision")]
    assert any("OFF" in t for t in titles) and any("ON" in t for t in titles)
    assert all(e.actor == "creator" and e.actor_type == "human" for e in led.entries("decision"))
    led.close()


def test_switched_off_cloud_minds_are_never_picked(monkeypatch):
    fake_pool(monkeypatch)
    names = [n for n, _ in council.default_minds(4)]
    assert "groq:openai/gpt-oss-120b" in names
    switches.set_on("groq:openai/gpt-oss-120b", False)
    switches.set_on("gemini/gemini-3.8-flash", False)
    picked = council.default_minds(4)
    names = [n for n, _ in picked]
    assert "groq:openai/gpt-oss-120b" not in names and "groq:qwen/qwen3.8-27b" in names   # the next one steps in
    assert not any("gemini-3.8-flash" in n or "gemini-3.8-flash" in str(spec) for n, spec in picked)  # nor a fallback
    assert "openrouter:nvidia/nemotron-3-ultra-550b-a55b:free" not in [
        n for n, _ in council.default_minds(4, off={"openrouter:nvidia/nemotron-3-ultra-550b-a55b:free"})]


def test_switched_off_seat_members_and_observers_sit_out(tmp_path, monkeypatch):
    led = Ledger(tmp_path / "l.sqlite")
    led.grant_seat("org/seat-model", "seat", "test")
    led.grant_seat("org/watcher", "observer", "test")
    monkeypatch.setattr(seats, "model_path", lambda repo: tmp_path / f"{repo.replace('/', '_')}.gguf")
    monkeypatch.setattr(seats, "LocalModel", lambda repo, path, **kw: type("M", (), {"path": path, "opts": {}})())
    assert [n for n, _ in seats.local_members(led, "observer")] == ["org/watcher"]
    switches.set_on("org/watcher", False)
    assert seats.local_members(led, "observer") == []
    rows = {r["name"]: r for r in switches.roster(led)}
    assert rows["org/watcher"]["on"] is False and rows["org/watcher"]["role"] == "observer"
    assert rows["org/seat-model"]["on"] is True and rows["manus/max"]["role"] == "senior"
    led.close()


def test_phone_switch_requests_are_validated_queued_and_applied(tmp_path):
    w = relay.Worker(SECRET, handler=lambda r: {"ok": True}, state=tmp_path / "s.sqlite")
    base = {"type": "switch", "id": "abcdefghij", "ts": time.time() - 5 * 3600, "name": "org/watcher", "on": False}
    assert w.check(base) is None                                   # queued: hours later is fine
    assert "switch needs" in w.check({**base, "name": "../../etc; rm"})
    assert "switch needs" in w.check({**base, "on": "no"})
    ask = {"type": "ask", "id": "abcdefghik", "ts": time.time(), "question": "q", "mode": "hive"}
    assert w.check({**ask, "off": ["org/watcher", "gemini/gemini-3.8-flash"]}) is None
    assert "off must" in w.check({**ask, "off": "everything"})
    led = Ledger(tmp_path / "l.sqlite")
    assert inbox.handle(base, led) == {"ok": True, "name": "org/watcher", "on": False}
    assert switches.off_set() == {"org/watcher"}
    snap = inbox.snapshot(tmp_path / "w", led, reviews=tmp_path / "r")
    assert {"name": "org/watcher", "role": "not in the hive now", "on": False} in snap["council"]
    led.close()
