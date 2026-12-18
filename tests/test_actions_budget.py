"""GitHub's free minutes, measured from GitHub's own run records and shared evenly over the rest of the month
(18 Dec 2026: they would have run out on about the 21st; the runner's own counter showed a third of the real use)."""
import datetime as dt
import re

from hive import actions_budget as B

NOW = dt.datetime(2026, 12, 18, 12, 0, tzinfo=dt.UTC)


def run(name, start, minutes, status="completed"):
    a = dt.datetime.fromisoformat(start + "+00:00")
    return {"name": name, "status": status, "run_started_at": start + "Z",
            "updated_at": (a + dt.timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")}


def fake(runs):
    pages = [runs[i:i + 100] for i in range(0, len(runs), 100)] or [[]]

    def get(path):
        page = int(re.search(r"[?&]page=(\d+)", path).group(1))
        assert "created=%3E%3D2026-12-01" in path
        return {"workflow_runs": pages[page - 1] if page <= len(pages) else []}
    return get


def test_every_workflow_counts_rounded_up_like_github_bills_it():
    runs = [run("hive-runner", "2026-12-05T01:00:00", 19.2)] * 150 + [run("hive-evals", "2026-12-18T04:00:00", 0.3)]
    st = B.status(NOW, get=fake(runs))
    assert st["used"] == 150 * 20 + 1 and st["by_workflow"] == {"hive-runner": 3000, "hive-evals": 1}
    assert st["used_today"] == 1 and st["days_left"] == 14


def test_the_minutes_left_are_shared_evenly_and_the_runner_comes_first():
    runs = [run("hive-runner", "2026-12-10T01:00:00", 1500)]     # 1,500 used before today
    st = B.status(NOW, get=fake(runs))
    assert st["today_share"] == round((2000 - 100 - 1500) / 14, 1)   # 28.6 a day
    assert B.check("runner", 17, st)[0] is True
    ok, why = B.check("evals", 20, st)                                # would leave no room for the runner's passes
    assert ok is False and "today's share" in why


def test_once_todays_share_is_used_scheduled_jobs_wait_but_a_pass_started_by_hand_may_run():
    runs = [run("hive-runner", "2026-12-10T01:00:00", 1500), run("hive-runner", "2026-12-18T05:47:00", 16)]
    st = B.status(NOW, get=fake(runs))
    assert B.check("runner", 17, st)[0] is False
    assert B.check("urgent", 17, st)[0] is True


def test_the_reserve_is_never_spent_even_by_hand():
    runs = [run("hive-runner", "2026-12-10T01:00:00", 1890)]
    st = B.status(NOW, get=fake(runs))
    ok, why = B.check("urgent", 17, st)
    assert ok is False and "kept for emergencies" in why


def test_a_run_still_going_counts_its_time_so_far():
    st = B.status(NOW, get=fake([run("hive-runner", "2026-12-18T11:50:00", 0, status="in_progress")]))
    assert st["used"] == 10


def test_github_unreachable_never_stops_the_hive(monkeypatch, capsys):
    def boom(*a, **k):
        raise OSError("no network")
    monkeypatch.setattr(B, "status", boom)
    assert B.main(["check", "--job", "runner", "--cost", "17"]) == 0
    assert "could not read" in capsys.readouterr().out
