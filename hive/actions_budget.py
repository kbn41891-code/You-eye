"""GitHub Actions free minutes: measured from GitHub itself, shared out evenly over the rest of the month.

Found 18 Dec 2026: the month had already used about 1,540 of the 2,000 free minutes a private repository gets, at
about 155 minutes a day, so they would have run out around 21 Dec and the hive's scheduled jobs would have stopped
until 1 January. The runner's own counter (registry/runner/usage.json) showed 571: it never counted the passes GitHub
cut off at 20 minutes, nor the tests, teachers or phone-app builds.

So every scheduled job asks this first. It adds up the real run times of EVERY workflow this month from GitHub's own
records, keeps a reserve, and splits what is left evenly over the days left. A job runs only if it fits in today's
share; the runner (the hive's heartbeat) comes first, tests and teachers only when the runner's next passes still fit.
Free only: nothing here can spend money; when the minutes are gone, jobs simply wait for the 1st.

  python -m hive.actions_budget check --job runner --cost 17     # exit 0: go ahead; exit 1: skip (reason printed)
  python -m hive.actions_budget show
"""
from __future__ import annotations

import argparse
import calendar
import datetime as dt
import json
import math
import os
import sys
import urllib.request

REPO = "kbn41891-code/You-eye"
FREE_MINUTES = 2000      # GitHub Free, private repositories, per month
RESERVE = 100            # never planned: phone-app builds after a fix, a manual run, rounding
RUNNER_PASS = 17         # what one runner pass costs (15 minutes of work plus setup), kept free for the runner
PRIORITY = {"runner": 0, "evals": 2, "teachers": 2}   # how many runner passes must still fit after a lower job
# "urgent" = a pass someone started by hand (the creator, or a Claude session for something urgent): it skips the daily
# share but never touches the monthly reserve


def _get(path: str) -> dict:
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    req = urllib.request.Request(f"https://api.github.com/{path}",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "youeye-hive",
                                          **({"Authorization": f"Bearer {tok}"} if tok else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def runs_this_month(now: dt.datetime, *, get=_get) -> list[dict]:
    start = now.strftime("%Y-%m-01")
    out = []
    for page in range(1, 30):
        rs = get(f"repos/{REPO}/actions/runs?per_page=100&page={page}&created=%3E%3D{start}").get("workflow_runs", [])
        out += rs
        if len(rs) < 100:
            break
    return out


def minutes(run: dict, now: dt.datetime) -> int:
    """GitHub bills each job rounded UP to the whole minute; one job per workflow here. A run still going counts
    the time so far."""
    if not run.get("run_started_at"):
        return 0
    a = dt.datetime.fromisoformat(run["run_started_at"].replace("Z", "+00:00"))
    b = now if run.get("status") != "completed" else dt.datetime.fromisoformat(run["updated_at"].replace("Z", "+00:00"))
    return max(1, math.ceil((b - a).total_seconds() / 60))


def status(now: dt.datetime | None = None, *, get=_get, free: int = FREE_MINUTES, reserve: int = RESERVE) -> dict:
    now = now or dt.datetime.now(dt.UTC)
    rs = runs_this_month(now, get=get)
    today = now.strftime("%Y-%m-%d")
    used = sum(minutes(r, now) for r in rs)
    used_today = sum(minutes(r, now) for r in rs if (r.get("run_started_at") or "").startswith(today))
    days_left = calendar.monthrange(now.year, now.month)[1] - now.day + 1          # today included
    share = max(0.0, (free - reserve - (used - used_today)) / days_left)
    by: dict = {}
    for r in rs:
        by[r.get("name", "?")] = by.get(r.get("name", "?"), 0) + minutes(r, now)
    return {"month": now.strftime("%Y-%m"), "used": used, "free": free, "left": free - used, "used_today": used_today,
            "today_share": round(share, 1), "days_left": days_left, "by_workflow": by}


def check(job: str, cost: float, st: dict) -> tuple[bool, str]:
    """May this job run now? It must fit in today's share, with room left for the runner's next passes when the job
    is a lower priority one."""
    need = cost + PRIORITY.get(job, 2) * RUNNER_PASS
    room = st["today_share"] - st["used_today"]
    if st["left"] - RESERVE < cost:
        return False, f"skipped: only {st['left']} of {st['free']} free minutes left this month (kept for emergencies)"
    if job == "urgent":
        return True, f"ok: started by hand; {st['left']} free minutes left this month"
    if room < need:
        return False, (f"skipped: today's share of the free minutes is {st['today_share']:.0f} and {st['used_today']} "
                       f"are used; {job} needs {need:.0f} (the month has {st['left']} left over {st['days_left']} days)")
    return True, f"ok: {room:.0f} of today's {st['today_share']:.0f} minutes left"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m hive.actions_budget")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--job", required=True)
    c.add_argument("--cost", type=float, required=True)
    sub.add_parser("show")
    a = ap.parse_args(argv)
    try:
        st = status()
    except Exception as e:   # noqa: BLE001 - GitHub's records unreachable: do not stop the hive over it
        print(f"ok: could not read GitHub's run records ({type(e).__name__}); running")
        return 0
    if a.cmd == "show":
        print(json.dumps(st, indent=1))
        return 0
    ok, why = check(a.job, a.cost, st)
    print(why)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
