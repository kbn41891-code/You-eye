import json

from hive import inbox, relay, work
from memory.ledger import Ledger

SECRET = "ab" * 32


def finished(store, led, title="Guide"):
    t = work.add(title, "write it", "writing", ledger=led, store=store)
    t.update(state="awaiting_approval", author="a", final="the work", final_by="a", round=1,
             reviews=[{"reviewer": "b", "stage": "peers", "round": 1, "verdict": "approve", "notes": "good"}])
    work.save(t, store)
    return t


def test_snapshot_shows_work_reviews_and_missing_final_review(tmp_path):
    led = Ledger(tmp_path / "l.sqlite")
    finished(tmp_path / "w", led)
    snap = inbox.snapshot(tmp_path / "w", led, reviews=tmp_path / "r")
    [p] = snap["pending"]
    assert p["work"] == "the work" and p["reviews"][0]["verdict"] == "approve"
    assert p["final_review"]["checked"] is False and "not checked" in p["final_review"]["text"]
    led.close()


def test_creator_decisions_are_final_and_recorded_as_human(tmp_path):
    led = Ledger(tmp_path / "l.sqlite")
    a = finished(tmp_path / "w", led, "A")
    b = finished(tmp_path / "w", led, "B")
    c = finished(tmp_path / "w", led, "C")
    req = {"type": "decide", "id": "x" * 10, "decision": "approve", "task": a["id"], "note": "looks right"}
    out = inbox.handle(req, led, store=tmp_path / "w", reviews=tmp_path / "r")
    assert out["state"] == "approved"                       # no Claude/Manus review needed for the creator
    ta = work.load(a["id"], tmp_path / "w")
    assert ta["decided_by"] == "creator" and "not cleared" in ta["final_review"]["claude_manus"]
    appr = led.entries("approval")[0]
    assert appr.actor == "creator" and appr.actor_type == "human"
    inbox.handle({**req, "decision": "deny", "task": b["id"]}, led, store=tmp_path / "w", reviews=tmp_path / "r")
    assert work.load(b["id"], tmp_path / "w")["state"] == "denied"
    inbox.handle({**req, "decision": "send_back", "task": c["id"], "note": "add sources"}, led, store=tmp_path / "w")
    tc = work.load(c["id"], tmp_path / "w")
    assert tc["state"] == "open" and tc["feedback"] == ["add sources"]
    n = inbox.handle({"type": "note", "id": "y" * 10, "text": "focus on storage next"}, led)
    assert led.get(n["entry"]).actor == "creator"
    led.close()


def test_relay_accepts_queued_decisions_hours_later_but_validates_them(tmp_path):
    import time
    w = relay.Worker(SECRET, handler=lambda r: {"ok": True}, state=tmp_path / "s.sqlite")
    base = {"type": "decide", "id": "abcdefghij", "ts": time.time() - 5 * 3600, "task": 1, "decision": "approve",
            "note": "ok"}
    assert w.check(base) is None                            # 5 hours old is fine for a queued decision
    assert "too old" in w.check({**base, "ts": time.time() - 30 * 3600})
    assert "decision" in w.check({**base, "decision": "delete everything"})
    assert "note" in w.check({**base, "note": " "})
    assert "too old" in w.check({"type": "ask", "id": "abcdefghij", "ts": time.time() - 3600, "question": "q",
                                 "mode": "hive"})          # live questions keep the 15-minute window


class FakeApi:
    def __init__(self):
        self.uploads = []

    def space_info(self, space):
        return type("I", (), {"private": True})()

    def upload_file(self, **kw):
        self.uploads.append(kw)


def test_publish_seals_uploads_only_changes_and_notifies_new_items(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr(relay, "publish", lambda topic, body, headers=None: sent.append((topic, body, headers)))
    api, st = FakeApi(), tmp_path / "st.json"
    snap = {"type": "inbox", "ts": 1, "pending": [{"id": 2, "title": "secret title"}]}
    r1 = inbox.publish(SECRET, snap, api=api, state=st)
    assert r1 == {"changed": True, "notified": True}
    blob = api.uploads[0]["path_or_fileobj"].getvalue().decode()
    assert "secret title" not in blob                       # sealed
    assert relay.unseal(relay.derive(SECRET), blob)["pending"][0]["title"] == "secret title"
    assert sent[0][1] == "1 decision waiting for you" and "secret" not in json.dumps(sent)
    r2 = inbox.publish(SECRET, {**snap, "ts": 2}, api=api, state=st)
    assert r2 == {"changed": False, "notified": False} and len(api.uploads) == 1 and len(sent) == 1


def test_count_drop_is_published_quietly(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr(relay, "publish", lambda topic, body, headers=None: sent.append((body, headers)))
    api, st = FakeApi(), tmp_path / "st.json"
    inbox.publish(SECRET, {"type": "inbox", "ts": 1, "pending": [{"id": 2}]}, api=api, state=st)
    inbox.publish(SECRET, {"type": "inbox", "ts": 2, "pending": []}, api=api, state=st)
    assert sent[0][1]["Priority"] == "4" and sent[1] == ("No decisions waiting", sent[1][1])
    assert sent[1][1]["Priority"] == "1"


def test_colour_alerts_and_notice_carry_counts_only(tmp_path, monkeypatch):
    from memory.ledger import Ledger
    led = Ledger(tmp_path / "l.db")
    led.add("failure", "secret failure title", body="secret body", division="qa")
    led.add("approval", "approved thing", body="", division="qa")
    led.add("decision", "hive chose X", body="", division="qa")
    led.add("decision", "hive chose Y", body="", division="qa")
    items = [{"id": 4, "title": "t", "final_review": {"text": "not checked"}}]
    a = inbox.alerts(items, led)
    assert [len(a[c]) for c in ("red", "yellow", "green", "blue")] == [1, 1, 1, 2]
    assert a["red"][0] == {"title": "#4 t", "summary": "not checked"}
    text = inbox.notice_text({"pending": items, "alerts": a})
    assert text == "1 decision waiting for you · 1 problem · 1 done · 2 updates" and "secret" not in text
    sent = []
    monkeypatch.setattr(relay, "publish", lambda topic, body, headers=None: sent.append((body, headers)))
    api, st = FakeApi(), tmp_path / "st.json"
    snap = {"type": "inbox", "ts": 1, "pending": items, "alerts": a}
    inbox.publish(SECRET, snap, api=api, state=st)
    a2 = {**a, "yellow": [], "counts": {**a["counts"], "yellow": 0}}   # a problem cleared: counts change, no new decision -> quiet notice
    inbox.publish(SECRET, {**snap, "alerts": a2}, api=api, state=st)
    assert sent[1][0].startswith("1 decision waiting for you · 0 problems") and sent[1][1]["Priority"] == "1"


def test_widget_gets_true_totals_not_the_capped_lists(tmp_path):
    """The app shows at most 9 items per colour, but the widget's numbers are the real totals."""
    led = Ledger(tmp_path / "l.db")
    for i in range(12):
        led.add("failure", f"problem {i}", body="", division="qa")
    items = [{"id": i, "title": f"t{i}"} for i in range(11)]
    a = inbox.alerts(items, led)
    assert len(a["yellow"]) == inbox.ALERT_MAX and len(a["red"]) == inbox.ALERT_MAX
    assert a["counts"]["yellow"] == 12 and a["counts"]["red"] == 11
    text = inbox.notice_text({"pending": items, "alerts": a})
    assert text.startswith("11 decisions waiting for you · 12 problems")


def test_refresh_never_breaks_the_work_that_called_it(monkeypatch):
    monkeypatch.setattr(inbox, "sync", lambda led: (_ for _ in ()).throw(RuntimeError("offline")))
    assert "offline" in inbox.refresh()["error"]


def test_game_job_from_the_phone_becomes_a_work_task(tmp_path):
    led, store = Ledger(tmp_path / "l.db"), tmp_path / "work"
    out = inbox.handle({"type": "note", "id": "abcdefgh1", "job": "game", "text": "a bee that collects honey"}, led, store=store)
    t = [x for x in work.tasks(store) if x["id"] == out["task"]][0]
    assert t["division"] == "reasoning" and t["priority"] == 8 and "bee that collects honey" in t["brief"]
    pic = inbox.handle({"type": "note", "id": "abcdefgh2", "job": "picture", "text": "a skull"}, led, store=store)
    assert "task" not in pic and [e for e in led.entries("note") if e.id == pic["entry"]][0].data["job"] == "picture"
    odd = inbox.handle({"type": "note", "id": "abcdefgh3", "job": "../evil", "text": "x"}, led, store=store)
    assert "task" not in odd


def test_notice_tells_the_widget_the_newest_app_version():
    snap = {"pending": [], "app_version": "1.16"}
    assert inbox.notice_text(snap).endswith(" · app 1.16")
    assert "app" not in inbox.notice_text({"pending": []})
