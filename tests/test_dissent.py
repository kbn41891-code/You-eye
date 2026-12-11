"""Creator's rule: models may disagree and keep their opinion; outcomes over time decide whose judgement counts."""
from hive import dissent


def test_positions_are_kept_and_never_overwritten(tmp_path):
    q = dissent.record("s", "review", {"a": "approve", "b": "reject"}, store=tmp_path)
    assert q["disagreement"]
    q = dissent.record("s", "review", {"a": "reject", "c": "approve"}, store=tmp_path)   # a cannot be rewritten
    assert q["positions"]["a"]["position"] == "approve" and q["positions"]["c"]["position"] == "approve"


def test_outcomes_score_each_side_and_unsettled_positions_stay_unscored(tmp_path):
    dissent.record("s", "council", {"a": "X", "b": "reject_all", "c": "Y"}, store=tmp_path)
    q = dissent.resolve("s", correct={"reject_all"}, wrong={"X"}, outcome="X denied", by="creator", store=tmp_path)
    assert {m: p["result"] for m, p in q["positions"].items()} == {"a": "wrong", "b": "right", "c": "unscored"}
    tr = dissent.track_record(tmp_path)["council"]
    assert tr["b"] == {"right": 1, "wrong": 0, "disagreements_won": 1, "n": 1, "score": 0.667}
    assert "c" not in tr


def test_work_decision_scores_reviewers_of_the_final_round(tmp_path):
    task = {"id": 7, "round": 2, "division": "writing", "title": "t", "reviews": [
        {"reviewer": "a", "verdict": "approve", "round": 2}, {"reviewer": "b", "verdict": "changes", "round": 2},
        {"reviewer": "c", "verdict": "approve", "round": 1}, {"reviewer": "d", "verdict": "error", "round": 2}]}
    q = dissent.from_work_decision(task, False, "creator", store=tmp_path)
    assert {m: p["result"] for m, p in q["positions"].items()} == {"a": "wrong", "b": "right"}


def test_track_record_steers_the_planner(tmp_path, monkeypatch):
    from hive import planner
    for i in range(4):   # b keeps being proved right against a
        dissent.settle(f"q{i}", "review:writing", {"a": "approve", "b": "changes"}, correct={"changes"},
                       wrong={"approve"}, outcome="denied", by="creator", store=tmp_path)
    monkeypatch.setattr(dissent, "STORE", tmp_path)
    perf = planner.record(tmp_path / "no-bade")
    assert perf["review"]["b"]["score"] > perf["review"]["a"]["score"]
    monkeypatch.setattr(planner, "_pool_index", dict)
    p = planner.plan("review job", ["a", "b"], {"reviewer": 1}, category="review", input_tokens=100,
                     status={}, perf=perf, explore=0, save=False)
    assert p["assignments"]["reviewer"] == ["b"]
