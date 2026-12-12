import json

from hive import team_memory as tm
from memory.ledger import Ledger


def _work(store, tid=1, **kw):
    t = {"id": tid, "title": "Write a parser", "brief": "Parse a=1;b=2", "division": "code", "files": [],
         "state": "awaiting_approval", "added_by": "hive:feeder", "created": "2026-12-11T10:00:00Z",
         "attempts": [{"member": "m1", "ok": True, "error": None, "ts": "2026-12-12T01:00:00Z"}],
         "reviews": [{"reviewer": "gemini/r1", "stage": "peers", "round": 1, "verdict": "approve", "notes": "fine"}],
         "history": [], "author": "m1", "work": "def parse(s):\n    ```tricky```\n    return {}", **kw}
    store.mkdir(parents=True, exist_ok=True)
    (store / f"{tid:04d}.json").write_text(json.dumps(t))


def test_builds_indexed_copyable_folder(tmp_path):
    _work(tmp_path / "registry" / "work")
    led = Ledger(tmp_path / "l.sqlite")
    q = led.add("evidence", "Hive question: why?", body="Because.", actor="hive.council", actor_type="system",
                data={"question": "why?", "minds": {"a": "x"}, "used": ["a"], "rounds": 2, "stop": "agreed"})
    led.contribution("a", q.id, used=True, seat="seat", detail="My reasoning")
    led.contribution("obs", q.id, used=False, seat="observer", detail="A note")
    out = tmp_path / "team-memory"
    res = tm.update(led, root=tmp_path, out=out)
    assert res["records"] == 2
    day = q.ts[:10]
    for f in ("README.md", "INDEX.md", "MEMBERS.md", f"{day}/00-DAILY-AUDIT.md", f"{day}/ALL.md"):
        assert (out / f).exists(), f
    work = (out / "2026-12-11" / "work-0001-write-a-parser.md").read_text()
    assert "````\ndef parse" in work            # a fence that survives the ``` inside the code
    assert "| r1 | peer reviewer |" in work     # one name per member
    council = next((out / day).glob("council-*.md")).read_text()
    assert "My reasoning" in council and "(observer)" in council and "the combined council" in council
    # the work started on the 11th but changed on the 12th: the 12th's audit lists it too
    assert "work-0001" in (out / "2026-12-12" / "00-DAILY-AUDIT.md").read_text()
    assert "obs" in (out / "MEMBERS.md").read_text()
    # running again changes nothing
    assert tm.update(led, root=tmp_path, out=out)["files_written"] == 0


def test_test_ledgers_never_touch_the_real_folder(tmp_path):
    assert not tm.is_real_ledger(Ledger(tmp_path / "l.sqlite"))
