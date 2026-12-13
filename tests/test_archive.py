import base64
import json
import time
import zlib

import pytest

from hive import archive, relay
from memory.ledger import Ledger

SECRET = "cd" * 32


@pytest.fixture
def led(tmp_path):
    L = Ledger(tmp_path / "mem" / "ledger.sqlite")
    yield L
    L.close()


def turn(i="turn0001", q="How heavy is mercury?", a="About 13.5 grams per cubic centimetre.", **kw):
    return {"id": i, "q": q, "a": a, "mode": "tank", "project": "Energy", "at": 1765500000000,
            "minds": {"Gemini 3.8 Flash": "13.5 g/cm3", "Llama": "13.53"}, **kw}


def test_recall_finds_any_entry_skips_bookkeeping_and_follows_the_ledger(led):
    led.add("decision", "Use galinstan instead of mercury", body="Mercury is toxic; galinstan is the safer liquid metal.")
    led.add("evidence", "Runner (github-actions): 3 work tasks", body="mercury mercury mercury", actor="runner",
            actor_type="system")
    led.add("note", "Unrelated", body="The app icon will change.")
    hits = archive.recall("is mercury safe?", ledger=led)
    assert [h["title"] for h in hits] == ["Use galinstan instead of mercury"]   # the runner's own log is left out
    assert "toxic" in hits[0]["text"] and hits[0]["kind"] == "decision"
    assert archive.path_for(led).parent == led.path.parent                       # beside its own ledger
    e = led.add("note", "Nitinol in mercury", body="Nitinol particles sink in mercury? No: they float.")
    assert e.id in [h["id"] for h in archive.recall("nitinol mercury", ledger=led)]   # new entries are indexed
    assert archive.recall("the and what", ledger=led) == []                     # nothing worth searching for


def test_index_is_rebuilt_when_it_does_not_match_the_ledger(tmp_path):
    a = Ledger(tmp_path / "ledger.sqlite")
    a.add("note", "Tesla coil", body="resonant transformer")
    assert archive.recall("tesla", ledger=a)
    a.close()
    (tmp_path / "ledger.sqlite").unlink()
    b = Ledger(tmp_path / "ledger.sqlite")      # a different ledger at the same place
    b.add("note", "Schumann resonance", body="7.83 Hz")
    assert archive.recall("tesla", ledger=b) == []
    assert archive.recall("schumann", ledger=b)[0]["title"] == "Schumann resonance"
    b.close()


def test_phone_turns_are_recorded_once_with_everything(led):
    r = archive.handle_log({"type": "log", "turns": [turn(), turn()]}, led)
    assert r["recorded"] == 1 and r["quiet"]
    assert archive.handle_log({"type": "log", "turns": [turn()]}, led)["recorded"] == 0   # sent again: kept once
    e = led.entries("note", actor=archive.CHAT_ACTOR)[0]
    assert e.title.startswith("Chat 2025-12-12: How heavy is mercury?")
    assert "13.5 grams" in e.body and "--- Llama, own answer ---\n13.53" in e.body
    assert e.data["turn"] == "turn0001" and e.data["project"] == "Energy" and e.data["minds"] == ["Gemini 3.8 Flash", "Llama"]
    assert archive.recall("mercury heavy", ledger=led)[0]["id"] == e.id
    s = archive.status(led, state=led.path.parent / "st.json")
    assert s["turns"] == 1 and s["recent"] == ["turn0001"]


def _parts(obj, enc="deflate-raw+b64", size=40):
    raw = json.dumps(obj).encode()
    if enc == "deflate-raw+b64":
        c = zlib.compressobj(9, zlib.DEFLATED, -15)
        raw = c.compress(raw) + c.flush()
    data = base64.b64encode(raw).decode()
    chunks = [data[i:i + size] for i in range(0, len(data), size)]
    return [{"turn": obj["id"], "i": i, "n": len(chunks), "enc": enc, "data": d} for i, d in enumerate(chunks)]


@pytest.mark.parametrize("enc", archive.ENCODINGS)
def test_a_long_turn_arrives_in_parts_in_any_order(led, enc):
    t = turn("longturn1", a="A long answer. " * 50, sources=[{"title": "Mercury - Wikipedia", "url": "https://en.wikipedia.org/wiki/Mercury_(element)"}])
    parts = _parts(t, enc)
    assert len(parts) > 2
    for p in reversed(parts[1:]):
        r = archive.handle_log({"type": "log", "part": p}, led)
        assert "waiting" in r and r["quiet"]
    assert archive.handle_log({"type": "log", "part": parts[0]}, led)["recorded"] == 1
    e = led.entries("note", actor=archive.CHAT_ACTOR)[0]
    assert e.body.count("A long answer.") == 50 and "LOOKED UP ON THE INTERNET" in e.body
    assert e.data["sources"][0]["title"] == "Mercury - Wikipedia"


def test_unreadable_parts_are_refused_not_recorded(led):
    p = {"turn": "badturn1", "i": 0, "n": 1, "enc": "deflate-raw+b64", "data": base64.b64encode(b"not deflate").decode()}
    assert "could not be read" in archive.handle_log({"type": "log", "part": p}, led)["error"]
    assert led.entries("note") == []


@pytest.mark.parametrize("bad,why", [
    ({}, "turns or a part"),
    ({"turns": []}, "1-30"),
    ({"turns": [{"id": "x", "q": "q"}]}, "id"),
    ({"turns": [{"id": "goodid12", "q": 5}]}, "text"),
    ({"part": {"turn": "goodid12", "i": 2, "n": 2, "enc": "b64", "data": "QUJD"}}, "0 <= i < n"),
    ({"part": {"turn": "goodid12", "i": 0, "n": 1, "enc": "gzip", "data": "QUJD"}}, "encoding"),
    ({"part": {"turn": "goodid12", "i": 0, "n": 1, "enc": "b64", "data": "<script>"}}, "bad part data"),
])
def test_log_requests_are_validated(bad, why):
    assert why in archive.check_log(bad)


def test_relay_takes_many_log_messages_without_the_hourly_limit_and_answers_none(tmp_path, monkeypatch):
    w = relay.Worker(SECRET, handler=lambda req: {"ok": True, "quiet": True}, state=tmp_path / "r.sqlite")
    keys = w.keys
    msgs = [{"id": f"m{i}", "time": 0, "body": relay.seal(keys, {"id": f"logmsg{i:04d}", "ts": time.time(), "type": "log",
                                                                  "turns": [turn(f"turn{i:04d}")]})}
            for i in range(relay.MAX_PER_HOUR + 5)]
    sent = []
    monkeypatch.setattr(relay, "poll", lambda topic, since="15m": msgs)
    monkeypatch.setattr(relay, "publish", lambda topic, body, headers=None: sent.append(body))
    assert w.run_once() == 0 and sent == []          # handled, but nothing published back (the inbox confirms)
    handled = w.db.execute("SELECT COUNT(*) FROM seen WHERE id LIKE 'logmsg%'").fetchone()[0]
    assert handled == relay.MAX_PER_HOUR + 5
    ask = {"id": "askask123", "ts": time.time(), "type": "ask", "question": "hi", "mode": "hive"}
    assert w.check(ask) is None                       # the archive did not use up the creator's question allowance


def test_web_lookups_are_remembered_with_their_sources(led):
    fake = {"web": lambda: [{"source": "Web", "title": "Schumann resonances", "url": "https://x.org/s", "snippet": "7.83 Hz"}],
            "wiki": lambda: [{"source": "Wikipedia", "title": "Schumann resonances", "url": "https://x.org/s", "snippet": "dup"}],
            "scholar": lambda: (_ for _ in ()).throw(OSError("down"))}
    r = archive.web_brief("What is the Schumann resonance frequency?", led, searches=fake)
    assert [s["url"] for s in r["sources"]] == ["https://x.org/s"]        # duplicates dropped, a dead source skipped
    e = led.get(r["entry"])
    assert e.actor == archive.WEB_ACTOR and "7.83 Hz" in e.body and e.data["sources"][0]["via"] == "web"
    assert archive.recall("schumann frequency", ledger=led)[0]["id"] == e.id   # learned: found again later
    off = archive.web_brief("anything", led)        # the test suite switches real lookups off
    assert off["sources"] == [] and off["entry"] is None


class FakeApi:
    def __init__(self, private=True):
        self.commits, self.private = [], private

    def space_info(self, space):
        return type("I", (), {"private": self.private})()

    def create_commit(self, **kw):
        self.commits.append(kw)


def test_memory_for_the_phone_is_sealed_by_month_and_throttled(led, tmp_path):
    led.add("note", "Old month", body="from November", ts="2026-11-02T10:00:00Z")
    led.add("decision", "This month", body="from December", ts="2026-12-12T10:00:00Z")
    led.add("backup", "bookkeeping", body="x", actor="backup", actor_type="system", ts="2026-12-12T11:00:00Z")
    api, st, now = FakeApi(), tmp_path / "st.json", time.mktime((2026, 12, 13, 12, 0, 0, 0, 0, 0))
    r = archive.publish_memory(SECRET, led, api=api, state=st, now=now)
    assert r["months"] == ["2026-11", "2026-12"]
    ops = {op.path_in_repo: op.path_or_fileobj.getvalue().decode() for op in api.commits[0]["operations"]}
    assert set(ops) == {"memory-2026-11.json", "memory-2026-12.json"} and "December" not in ops["memory-2026-12.json"]
    dec = relay.unseal(relay.derive(SECRET), ops["memory-2026-12.json"])
    assert [r[4] for r in dec["records"]] == ["This month"]                      # bookkeeping left out
    assert set(archive.status(led, state=st)["shards"]) == {"2026-11", "2026-12"}
    led.add("note", "Later today", body="new", ts="2026-12-13T12:30:00Z")
    assert archive.publish_memory(SECRET, led, api=api, state=st, now=now + 3600) == {"changed": 0}   # throttled
    assert archive.publish_memory(SECRET, led, api=api, state=st, now=now + 21 * 3600)["months"] == ["2026-12"]
    with pytest.raises(RuntimeError):
        led.add("note", "x", body="y", ts="2026-12-14T12:30:00Z")
        archive.publish_memory(SECRET, led, api=FakeApi(private=False), state=st, now=now + 50 * 3600)


def test_council_and_work_tasks_get_the_permanent_memory(led):
    from hive.council import Council
    from hive.work import known
    led.add("decision", "Ferrofluid sloshing ruled out", body="Below the rigid ceiling at realistic loss.")
    c = Council([], None, archive.LedgerMemory(led))
    ctx = c._context("ferrofluid sloshing")
    assert "Ferrofluid sloshing ruled out" in ctx and " v" not in ctx.split("]")[0]
    task = {"title": "Test ferrofluid sloshing again", "brief": "Is ferrofluid sloshing worth it?", "ledger_id": None}
    text = known(task, led)
    assert "WHAT THE HIVE ALREADY KNOWS" in text and "ruled out" in text and "FROM THE INTERNET" not in text
    led.add("decision", "Ferrofluid sloshing again", body="later")
    assert known(task, led) == text                    # looked up once per task, the same for every round


def test_the_search_index_is_not_backed_up_because_it_is_rebuilt(tmp_path):
    from memory import backup
    (tmp_path / ".memory").mkdir()
    for n in ("ledger.sqlite", "archive.sqlite"):
        (tmp_path / ".memory" / n).write_bytes(b"x")
    assert [p.name for p in backup.targets(tmp_path)] == ["ledger.sqlite"]
