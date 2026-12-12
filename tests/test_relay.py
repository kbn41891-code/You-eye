import json
import time

import pytest

from hive import relay

SECRET = "ab" * 32


@pytest.fixture
def worker(tmp_path):
    calls = []
    w = relay.Worker(SECRET, handler=lambda req: calls.append(req) or {"answer": "42"}, state=tmp_path / "r.sqlite")
    w.calls = calls
    return w


def req(**kw):
    return {"id": "abcdefgh12", "ts": time.time(), "type": "ask", "question": "hi", "mode": "hive", **kw}


def test_seal_roundtrip_and_tamper_detection():
    k = relay.derive(SECRET)
    msg = relay.seal(k, {"x": 1})
    assert relay.unseal(k, msg) == {"x": 1}
    env = json.loads(msg); env["ct"] = env["ct"][:-4] + ("AAAA" if not env["ct"].endswith("AAAA") else "BBBB")
    assert relay.unseal(k, json.dumps(env)) is None                # altered in transit
    assert relay.unseal(relay.derive("cd" * 32), msg) is None       # wrong secret
    assert "hi" not in msg and k["req"] != k["resp"] and k["req"].startswith("yeh-")


def test_valid_request_answered_once(worker):
    k = worker.keys
    r = worker.handle(relay.seal(k, req()))
    assert r["answer"] == "42" and r["id"] == "abcdefgh12"
    assert worker.handle(relay.seal(k, req()))["error"] == "replayed id"
    assert len(worker.calls) == 1


def test_forgery_gets_no_answer_at_all(worker):
    forged = relay.seal(relay.derive("cd" * 32), req())
    assert worker.handle(forged) is None and worker.calls == []


@pytest.mark.parametrize("bad, why", [
    ({"type": "shell", "cmd": "rm -rf /"}, "type not allowed"),
    ({"ts": time.time() - 3600}, "too old"),
    ({"question": "x" * 5000}, "too long"),
    ({"mode": "unlimited"}, "ask needs"),
    ({"id": "../../etc"}, "bad id"),
])
def test_permission_boundary(worker, bad, why):
    r = worker.handle(relay.seal(worker.keys, req(**bad)))
    assert why in r["error"] and worker.calls == []


def test_rate_limit(worker):
    for i in range(relay.MAX_PER_HOUR):
        assert "answer" in worker.handle(relay.seal(worker.keys, req(id=f"request{i:04d}")))
    assert "rate limit" in worker.handle(relay.seal(worker.keys, req(id="request9999")))["error"]


def test_run_once_handles_each_relay_message_once(worker, monkeypatch):
    sent = []
    inbox = [{"id": "m1", "time": 0, "body": relay.seal(worker.keys, req())}]
    monkeypatch.setattr(relay, "poll", lambda topic, since="15m": inbox if topic == worker.keys["req"] else [])
    monkeypatch.setattr(relay, "publish", lambda topic, body: sent.append((topic, body)))
    assert worker.run_once() == 1 and worker.run_once() == 0
    assert sent[0][0] == worker.keys["resp"] and relay.unseal(worker.keys, sent[0][1])["answer"] == "42"
