"""Kaggle batch review: picks unreviewed debates, records judged notes as observer contributions, skips unfinished ones."""
from hive import apprentice, kaggle_review
from hive.providers import Reply
from memory.ledger import Ledger


class Judge:
    def __init__(self, verdict):
        self.verdict = verdict

    def complete(self, system, user, max_tokens=300):
        assert "OBSERVER NOTE (O1)" in user
        return Reply(f"O1: {self.verdict} - checked against the final answer", 1, 1, "j")


def test_batch_review_records_judged_notes(tmp_path, monkeypatch):
    led = Ledger(tmp_path / "l.sqlite")
    q1 = led.add("evidence", "Hive question: A?", body="Final A", data={"question": "Question A in full"})
    q2 = led.add("evidence", "Hive question: B?", body="Final B", data={"question": "Question B in full"})
    q3 = led.add("evidence", "Hive question: C?", body="Final C", data={"question": "Question C in full"})
    for q in (q1, q2, q3):
        led.contribution("member", q.id, used=True, seat="seat", detail=f"answer to {q.id}")
    led.contribution("big/model", q1.id, used=False, seat="observer", detail="NOTE:\nold\n\nREVIEWS BY FULL MEMBERS:\n")
    items = kaggle_review.pending(led, "big/model")
    assert [i["question_id"] for i in items] == [q3.id, q2.id]  # newest first, already-reviewed q1 skipped
    assert items[0]["question"] == "Question C in full" and items[0]["answers"] == [f"answer to {q3.id}"]
    sent = {}

    def fake_run(name, code, gpu, max_hours, ledger):
        sent["code"] = code
        # the shape kaggle_gpu.run really returns: the job's result.json under "result"
        return {"status": "complete", "job": "youeye-review-model", "result": {"notes": [
            {"question_id": q3.id, "note": "Cap the frame rate at 30 fps."}, {"question_id": q2.id, "note": ""}]}}
    monkeypatch.setattr(kaggle_review.kaggle_gpu, "run", fake_run)
    out = kaggle_review.run("big/model", led, judges=[("m1", Judge("endorse")), ("m2", Judge("reject"))])
    assert "Question C in full" in sent["code"] and "OBSERVER seat" in sent["code"]
    assert out["reviewed"] == 1 and out["unfinished"] == 1 and out["endorsed"] == 1
    c = led.get(out["entries"][0])
    assert c.actor == "big/model" and c.data["seat"] == "observer" and c.data["endorsed_by"] == ["m1"] and c.data["counted"]
    lesson = [l for l in apprentice.lessons(led) if l["ledger_entry"] == c.id][0]
    assert lesson["note"] == "Cap the frame rate at 30 fps." and lesson["reward"] == 0.0  # +0.5 endorse, -0.5 reject
    assert led.entries("experiment")[-1].title == "Kaggle batch review by big/model"
    assert led.verify()["ok"]
