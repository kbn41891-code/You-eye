"""Apprentice lessons: rewards come from the members' reviews; good notes are imitated, better/worse pairs are built."""
from hive import apprentice
from memory.ledger import Ledger


def test_lessons_rewards_and_pairs(tmp_path):
    led = Ledger(tmp_path / "l.sqlite")
    q = led.add("evidence", "Hive question: Which game first?", data={"question": "Which game first? Full text."})
    led.contribution("member-a", q.id, used=True, seat="seat", detail="Make a runner.")
    led.contribution("good-obs", q.id, used=True, endorsed_by=["member-a", "member-b"], seat="observer",
                     detail="NOTE:\nTest touch input on a real phone.\n\nREVIEWS BY FULL MEMBERS:\n"
                            "- member-a: endorse - concrete check\n- member-b: endorse: good")
    led.contribution("weak-obs", q.id, used=False, seat="observer",
                     detail="NOTE:\nAdd blockchain.\n\nREVIEWS BY FULL MEMBERS:\n- member-a: reject - irrelevant\n- member-b: reject - no")
    ls = {l["author"]: l for l in apprentice.lessons(led)}
    assert ls["good-obs"]["reward"] == 2.0 and ls["weak-obs"]["reward"] == -1.0
    assert ls["good-obs"]["question"] == "Which game first? Full text." and ls["good-obs"]["answers"] == ["Make a runner."]
    assert ls["weak-obs"]["reasons"] == ["reject: irrelevant", "reject: no"]
    data = apprentice.training_data(led)
    assert [e["messages"][-1]["content"] for e in data["sft"]] == ["Test touch input on a real phone."]
    assert len(data["pairs"]) == 1 and data["pairs"][0]["chosen"].startswith("Test touch")
    assert "Make a runner." in data["sft"][0]["messages"][1]["content"]
