"""Always-on runner: lets the hive keep working between development sessions (GitHub Actions, free minutes).

The creator approved a scheduled GitHub Actions job (2026-12-10). Each run:

1. Checks its own monthly minute budget (`registry/runner/usage.json`) and stops early if the month's
   budget is used. GitHub's free private-repository allowance is 2,000 minutes a month; this runner keeps
   under BUDGET_MINUTES whatever the account's billing settings are.
2. Takes the shared lock (a small file in the private Hugging Face backup dataset). Only one writer may
   change the hive's databases at a time: the ledger is a hash chain, and two copies written at once would
   fork it. A development session holds the same lock while it works (`python -m hive.runner lock`), so
   the runner skips its turn while Claude is working, and the reverse.
3. Restores `.memory` from the newest verified backups (a fresh runner starts with nothing).
4. Probes resources and records warnings; runs the work queue within the free limits (cloud models only:
   local GGUF models are not on the runner).
5. Backs everything up again with restore checks (`hive.resources.continuity`), then releases the lock.
   The workflow then commits changed registry files to the working branch.

Nothing here approves work. Approval still needs Claude and Manus (final review); the runner only does
the hive's own work and leaves it `awaiting_approval`.

  python -m hive.runner once [--minutes 15]
  python -m hive.runner lock --holder claude-session [--minutes 240]   # at the start of a session
  python -m hive.runner unlock --holder claude-session                  # at the end, after a backup
  python -m hive.runner restore                                         # pull the newest .memory
  python -m hive.runner status
"""
from __future__ import annotations

import argparse
import contextlib
import json
import signal
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USAGE = ROOT / "registry" / "runner" / "usage.json"
LOCK_KEY = "locks/writer.json"
BUDGET_MINUTES = 1250          # of the 2,000 free minutes a month for private repositories (about 250 left for the backup guard)
RUN_COST_MINUTES = 20          # the workflow's timeout: the most one run can use
SAVE_RESERVE_S = 240           # kept free at the end of a pass for the parts that SAVE (memory, inbox, code copy, backup)
WORK_SHARE = 0.35              # the most of a pass the work queue may use, so the steps after it get their turn


class OutOfTime(Exception):
    """A step ran into the time this pass can give it. Between 13 and 17 Dec 2026 half the passes were cut off by
    GitHub's 20-minute limit while an optional step waited on a slow free model; the steps after it never ran."""


@contextlib.contextmanager
def time_limit(seconds: float, what: str = "this step"):
    """Stop the step inside after `seconds` (raises OutOfTime, which the step's own `except` records), so a slow model
    can never cost the rest of the pass. Main thread only (signals); elsewhere it only refuses a step with no time."""
    if seconds <= 0:
        raise OutOfTime(f"skipped: no time left in this pass for {what}")
    if threading.current_thread() is not threading.main_thread() or not hasattr(signal, "SIGALRM"):
        yield
        return
    def _stop(*_):
        raise OutOfTime(f"stopped after {seconds:.0f}s: out of time in this pass for {what}")
    old = signal.signal(signal.SIGALRM, _stop)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def _say(t0: float, what: str) -> None:
    """One progress line per step in the workflow log, so a slow step is visible (the log was empty for 20 minutes)."""
    print(f"[runner +{time.time() - t0:5.0f}s] {what}", file=sys.stderr, flush=True)


class Busy(RuntimeError):
    """Someone else holds the writer lock."""


def _month(t: float | None = None) -> str:
    return time.strftime("%Y-%m", time.gmtime(t or time.time()))


# ---- minute budget -------------------------------------------------------------------------------
def usage(path: Path | None = None) -> dict:
    path = path or USAGE
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


SHARED_CAP_MINUTES = 1800   # runner + hive tests together (registry/evals/usage.json), under the 2,000 free minutes


def budget_left(path: Path | None = None, now: float | None = None) -> float:
    own = usage(path).get(_month(now), {}).get("minutes", 0)
    tests = 0.0
    if path is None:   # the real budget also counts the hive tests' minutes
        try:
            tests = json.loads((ROOT / "registry" / "evals" / "usage.json").read_text()).get(_month(now), {}).get("minutes", 0)
        except (OSError, ValueError):
            tests = 0.0
    return min(BUDGET_MINUTES - own, SHARED_CAP_MINUTES - own - tests)


def record_minutes(minutes: float, outcome: str, path: Path | None = None, now: float | None = None) -> dict:
    path = path or USAGE
    u = usage(path)
    m = u.setdefault(_month(now), {"minutes": 0, "runs": 0, "last": None})
    # Actions bills each job rounded up to the whole minute.
    m["minutes"] = round(m["minutes"] + max(1, -(-minutes // 1)), 1)
    m["runs"] += 1
    m["last"] = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now or time.time())), "outcome": outcome}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(u, indent=1) + "\n")
    return m


# ---- writer lock ---------------------------------------------------------------------------------
def _backend():
    from storage.hf_backend import HFDatasetBackend
    return HFDatasetBackend(name="huggingface-backups", repo="youeye-backups")


def read_lock(backend) -> dict | None:
    from storage.backends import ObjectNotFound
    try:
        return json.loads(backend.get(LOCK_KEY))
    except ObjectNotFound:
        return None


def acquire(holder: str, minutes: float, backend=None, now: float | None = None) -> dict:
    backend = backend or _backend()
    now = now or time.time()
    cur = read_lock(backend)
    if cur and cur.get("holder") != holder and cur.get("until", 0) > now:
        raise Busy(f"{cur['holder']} holds the writer lock until "
                   f"{time.strftime('%H:%M UTC', time.gmtime(cur['until']))}")
    lock = {"holder": holder, "since": now, "until": now + minutes * 60}
    backend.put(LOCK_KEY, json.dumps(lock).encode())
    return lock


def release(holder: str, backend=None) -> bool:
    backend = backend or _backend()
    cur = read_lock(backend)
    if cur and cur.get("holder") == holder:
        backend.put(LOCK_KEY, json.dumps({"holder": None, "since": time.time(), "until": 0}).encode())
        return True
    return False


# ---- state -----------------------------------------------------------------------------------------
def _entries(fp: dict | None) -> int:
    return ((fp or {}).get("tables") or {}).get("entries", -1)


def restore_all(root: Path = ROOT, store=None) -> dict:
    """Bring `.memory` up to date from the backups without ever going backwards.

    A missing file is restored. Existing files are replaced only when the backed-up ledger holds more
    entries than the local one (someone else, e.g. the runner, worked since); then every database is
    replaced together, so they stay consistent, and the old files are moved aside, never deleted."""
    from memory import backup
    from storage.backends import LocalBackend
    from storage.store import ObjectStore
    mem = root / ".memory"
    mem.mkdir(parents=True, exist_ok=True)
    manifest = mem / "backups.sqlite"
    own = store is None
    if own:
        # Always start from the NEWEST backup index on any back end: another writer (the runner, or a
        # session in another container) may have backed up since this copy's index was written.
        newest = mem / "backups.newest.sqlite"
        ObjectStore.recover(newest, [LocalBackend("backup-local", mem / "backups"), _backend()]).close()
        if manifest.exists():
            manifest.rename(mem / f"backups.sqlite.before-sync-{time.strftime('%Y%m%dT%H%M%S')}")
        newest.rename(manifest)
        store = backup.backup_store(root)
    try:
        names = [n for (n,) in store.db.execute("SELECT DISTINCT name FROM records ORDER BY name")]
        latest = store.record(backup.PREFIX + ".memory/ledger.sqlite")
    finally:
        if own:
            store.close()
    local_ledger = mem / "ledger.sqlite"
    remote_n = _entries((latest.provenance or {}).get("fingerprint")) if latest else -1
    local_n = _entries(backup.fingerprint(backup.snapshot(local_ledger))) if local_ledger.exists() else -1
    newer = remote_n > local_n
    out = {"remote_ledger_entries": remote_n, "local_ledger_entries": local_n, "replaced": newer, "restored": []}
    import shutil
    import sqlite3
    import tempfile
    from memory.ledger import Ledger, graft
    tmp = Path(tempfile.mkdtemp(prefix="ledger-sync-"))
    mine = None
    if newer and local_ledger.exists():   # keep this machine's ledger to join back anything only it has
        mine = tmp / "mine.sqlite"
        src = sqlite3.connect(local_ledger)
        dst = sqlite3.connect(mine)
        src.backup(dst)
        src.close()
        dst.close()
    for name in names:
        rel = name[len(backup.PREFIX):]
        if not rel.startswith(".memory/") or rel.endswith("backups.sqlite"):
            continue   # projects and the apprentice's files are not needed to run the queue
        if (root / rel).exists() and not newer:
            continue
        backup.restore(rel, root=root)
        out["restored"].append(rel)
    # Two writers (the runner and a session) may have extended the ledger separately. Whichever copy is kept,
    # entries only the other copy has are joined onto it (memory/ledger.py graft), so neither line is lost.
    try:
        other = mine
        if other is None and remote_n > 0 and local_ledger.exists():
            other = backup.restore(".memory/ledger.sqlite", to=tmp / "remote.sqlite", root=root)
        if other is not None and local_ledger.exists():
            a, b = Ledger(local_ledger), Ledger(other)
            try:
                out["joined_from_other_copy"] = len(graft(a, b, note="joined after a sync: written by another "
                                                               "machine while this copy was elsewhere"))
            finally:
                a.close()
                b.close()
    except Exception as e:  # noqa: BLE001 - recorded; the other copy stays in the backups either way
        out["join_error"] = f"{type(e).__name__}: {str(e)[:200]}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


# ---- one run ---------------------------------------------------------------------------------------
def once(minutes: float = 15, *, holder: str = "github-actions", root: Path = ROOT, backend=None) -> dict:
    t0 = time.time()
    rep = {"holder": holder, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0))}
    left = budget_left()
    if left < RUN_COST_MINUTES:
        rep["outcome"] = f"skipped: monthly budget used ({BUDGET_MINUTES - left:.0f}/{BUDGET_MINUTES} min)"
        return rep
    backend = backend or _backend()
    try:
        acquire(holder, minutes + 10, backend)
    except Busy as e:
        rep["outcome"] = f"skipped: {e}"
        record_minutes((time.time() - t0) / 60, rep["outcome"])
        return rep
    def left(cap: float | None = None) -> float:   # seconds an optional step may use, keeping the save reserve
        s = minutes * 60 - (time.time() - t0) - SAVE_RESERVE_S
        return min(s, cap) if cap is not None else s

    try:
        _say(t0, "restore")
        rep["restored"] = restore_all(root)
        from hive import resources, work
        from memory.ledger import default_ledger
        led = default_ledger(root / ".memory")
        try:
            rows = resources.load()
            rep["probe"] = {k: ("error" if "error" in v else "ok") for k, v in
                            resources.probe(rows, ledger=led).items() if isinstance(v, dict)}
            resources.save(rows)
            rep["warnings"] = resources.warnings(rows)
            secret = None
            try:   # the creator's decisions and notes from the phone come first: a send-back reopens work
                from hive import inbox, relay
                secret = relay.pairing_secret()
                rep["phone_requests_applied"] = inbox.process(secret, led)
            except Exception as e:  # noqa: BLE001 - recorded; the run continues
                rep["phone_requests_applied"] = f"failed: {type(e).__name__}: {str(e)[:200]}"
            try:   # never let the queue run dry: top it up with the most important work first (hive/feeder.py)
                from hive import feeder
                rep["fed"] = feeder.top_up(ledger=led)["added"]
            except Exception as e:   # noqa: BLE001
                rep["fed"] = f"failed: {type(e).__name__}: {str(e)[:200]}"
            try:   # keep finding invite programs where both people get a bonus (weekly; confirmed from official pages)
                from hive import referrals
                d = referrals.load()
                rep["referrals"] = {k: v for k, v in referrals.discover(d, ledger=led).items() if k != "programs"}
                referrals.save(d)
            except Exception as e:   # noqa: BLE001
                rep["referrals"] = f"failed: {type(e).__name__}: {str(e)[:200]}"
            try:   # one bad task must not stop the pass (13 Dec 2026: a lost ledger entry stopped every pass)
                _say(t0, "work")
                # Work may use at most WORK_SHARE of the pass: on 18 Dec it used all of it and every later step
                # (council cases, What If, the scout) was skipped. Its own deadline stops it between steps; the
                # time limit is the backstop for one slow model call.
                work_s = max(60, min(minutes * 60 * WORK_SHARE, left() - 240))
                with time_limit(work_s + 60, "work tasks"):
                    done = work.run(ledger=led, max_tasks=8, max_seconds=work_s)
                rep["work"] = [{"id": t["id"], "state": t["state"]} for t in done]
            except Exception as e:   # noqa: BLE001
                done, rep["work"] = [], f"failed: {type(e).__name__}: {str(e)[:200]}"
            try:   # finished hive tests (hive/evals.py) into the permanent ledger; their problems become tasks
                from hive import evals
                rep["tests_recorded"] = evals.sync_ledger(led)
            except Exception as e:   # noqa: BLE001
                rep["tests_recorded"] = f"failed: {type(e).__name__}: {str(e)[:200]}"
            try:   # once a day the two teachers (hive/teachers.py) give every member lessons in its weakest areas
                from hive import teachers
                if teachers.lessons_due():
                    _say(t0, "lessons")
                    with time_limit(left(420), "lessons"):
                        rep["lessons"] = teachers.daily_lessons(deadline_s=max(30, min(360, left() - 30)))
            except Exception as e:   # noqa: BLE001
                rep["lessons"] = f"failed: {type(e).__name__}: {str(e)[:200]}"
            try:   # the two compute coordinators: what computing is left, and once a day what to do better
                from hive import dispatch
                _say(t0, "compute coordinators")
                with time_limit(left(300), "the compute coordinators"):
                    rep["compute"] = dispatch.daily_review()
                    retest = dispatch.retest_if_due(ledger=led)   # weekly: coordinators keep the job only by passing
                if retest:
                    rep["coordinators"] = retest["coordinators"]
            except Exception as e:   # noqa: BLE001
                rep["compute"] = f"failed: {type(e).__name__}: {str(e)[:200]}"
            try:   # the AI lab (hive/lab.py): collect a finished Kaggle trial job or start the next one; never waits
                from hive import lab
                _say(t0, "AI lab")
                with time_limit(left(180), "the AI lab"):
                    rep["lab"] = lab.step()
            except Exception as e:   # noqa: BLE001
                rep["lab"] = f"failed: {type(e).__name__}: {str(e)[:200]}"
            try:   # Manus on its own (hive/manus_duty.py): weekly independent audit, reviews with verified checkers
                from hive import manus_duty
                _say(t0, "Manus")
                with time_limit(left(), "Manus"):
                    rep["manus_duty"] = manus_duty.step(   # its checker test gets only the time this pass has left
                        ledger=led, qualify_seconds=min(manus_duty.QUALIFY_SECONDS, left() - 30))
            except Exception as e:   # noqa: BLE001
                rep["manus_duty"] = f"failed: {type(e).__name__}: {str(e)[:200]}"
            rep["council_cases"] = {}   # the council's review of the creator's questions (hive/council_cases.py)
            for part in ("seat", "manus", "notified"):   # separately: one failure must not hold back the others
                try:
                    from hive import council_cases
                    _say(t0, f"council cases: {part}")
                    with time_limit(left(240), f"council cases ({part})"):
                        rep["council_cases"][part] = {"seat": council_cases.seat_step, "manus": council_cases.manus_step,
                                                      "notified": lambda l: council_cases.notify(l, owner="hive")}[part](led)
                except Exception as e:   # noqa: BLE001
                    rep["council_cases"][part] = f"failed: {type(e).__name__}: {str(e)[:200]}"
            # What If and the scout each need a few minutes; when a pass cannot fit both, they take turns going
            # first (alternate passes), so neither is starved.
            def _whatif():
                try:   # What If's entity world (hive/entities.py, spec 06): entities pick their own next investigation
                    from hive import entities
                    _say(t0, "What If entities")
                    with time_limit(left(240), "What If's entities"):
                        entities.seed()
                        rep["entities"] = [{"experiment": x.get("id"), "entities": x["entities"],
                                            "title": (x.get("proposal") or {}).get("title") or x.get("refused")}
                                           for x in entities.research(1)]
                except Exception as e:   # noqa: BLE001 - one free model being busy must not stop the pass
                    rep["entities"] = f"failed: {type(e).__name__}: {str(e)[:200]}"
                try:   # What If's public page (hive/whatif_public.py): only proven facts and reviewed proposals
                    from hive import whatif_public
                    _say(t0, "What If public page")
                    with time_limit(left(120), "What If's public page"):
                        rep["whatif_public"] = whatif_public.publish_if_changed()
                except Exception as e:   # noqa: BLE001
                    rep["whatif_public"] = f"failed: {type(e).__name__}: {str(e)[:200]}"

            def _scout():
                try:   # the scout (hive/scout.py): new research screened every pass; 🔭 alerts for real finds
                    from hive import scout
                    from hive.relay import derive
                    _say(t0, "scout")
                    with time_limit(left(270), "the scout"):
                        rep["scout"] = scout.step(deadline_s=max(30, min(240, left() - 30)),
                                                  notify_topic=derive(secret)["notify"] if secret else None)
                except Exception as e:   # noqa: BLE001
                    rep["scout"] = f"failed: {type(e).__name__}: {str(e)[:200]}"

            for _step in ((_whatif, _scout) if int(t0 // (4 * 3600)) % 2 == 0 else (_scout, _whatif)):
                _step()
            _say(t0, "health, notices, memory, inbox, code copy, backup (the saving part)")
            try:   # the hive audits itself (hive/health.py) and the phone hears about it (hive/notices.py)
                from hive import health, notices
                rep["health"] = health.run(led, rep.get("probe"), rep["lab"] if isinstance(rep.get("lab"), dict) else None)
                rep["notices"] = notices.sync(led, rep.get("probe"))
            except Exception as e:   # noqa: BLE001
                rep["health"] = f"failed: {type(e).__name__}: {str(e)[:200]}"
            from hive import team_memory   # the creator's daily audit of all the hive's work
            rep["team_memory"] = team_memory.safe_update(led)
            try:   # the permanent memory (hive/archive.py): search index up to date; the phone's copy, sealed
                from hive import archive
                rep["memory"] = {"indexed": archive.refresh(led)}
                if secret:
                    rep["memory"]["published"] = archive.publish_memory(secret, led)
            except Exception as e:   # noqa: BLE001
                rep["memory"] = f"failed: {type(e).__name__}: {str(e)[:200]}"
            if secret:
                try:
                    rep["inbox"] = inbox.publish(secret, inbox.snapshot(ledger=led))
                except Exception as e:  # noqa: BLE001
                    rep["inbox"] = f"failed: {type(e).__name__}: {str(e)[:200]}"
            led.add("evidence", f"Runner ({holder}): {len(done)} work tasks", body=json.dumps(rep, indent=1)[:20000],
                    division="infrastructure", actor="runner", actor_type="system", status="executed")
            try:   # the code itself, with full history, copied outside GitHub and restore-checked (hive/mirror.py)
                from hive import mirror
                m = mirror.run(root, ledger=led)
                rep["code_copy"] = "unchanged" if m.get("unchanged") else ("ok" if m["ok"] else f"problem: {m['restore_checks']}")
            except Exception as e:   # noqa: BLE001
                rep["code_copy"] = f"failed: {type(e).__name__}: {str(e)[:200]}"
            cont = resources.continuity(ledger=led, root=root)
            rep["at_risk"] = [r for r in cont["at_risk"] if "git" not in r]  # the workflow commits after this
            from memory import backup
            backup.run(root)   # one more copy so the continuity entry itself is not lost (no new entry if unchanged)
        finally:
            led.close()
        rep["outcome"] = "ok" if not rep["at_risk"] else "ok with risks"
    except Exception as e:  # noqa: BLE001 - the run's outcome is recorded either way
        rep["outcome"] = f"failed: {type(e).__name__}: {str(e)[:300]}"
        if isinstance(rep.get("restored"), dict):
            # The workflow still commits this pass's files; save the ledger they point to as well, or the next pass
            # restores a ledger without those entries (13 Dec 2026). Only after a successful restore, so a broken
            # start can never overwrite the saved ledger with a smaller one.
            try:
                from memory import backup
                rep["saved_after_failure"] = bool(backup.run(root))
            except Exception as e2:  # noqa: BLE001
                rep["saved_after_failure"] = f"failed: {type(e2).__name__}: {str(e2)[:200]}"
    finally:
        release(holder, backend)
        record_minutes((time.time() - t0) / 60, rep["outcome"])
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m hive.runner")
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("once"); o.add_argument("--minutes", type=float, default=15)
    lk = sub.add_parser("lock"); lk.add_argument("--holder", default="claude-session")
    lk.add_argument("--minutes", type=float, default=240)
    ul = sub.add_parser("unlock"); ul.add_argument("--holder", default="claude-session")
    sub.add_parser("restore"); sub.add_parser("status")
    a = ap.parse_args(argv)
    if a.cmd == "once":
        rep = once(a.minutes)
        print(json.dumps(rep, indent=1))
        return 1 if rep["outcome"].startswith("failed") else 0
    if a.cmd == "lock":
        try:
            print(json.dumps(acquire(a.holder, a.minutes)))
            print(json.dumps(restore_all(), indent=1))   # pick up whatever the runner did since
        except Busy as e:
            print("BUSY:", e)
            return 2
        return 0
    if a.cmd == "unlock":
        print("released" if release(a.holder) else "not held by " + a.holder)
        return 0
    if a.cmd == "restore":
        print(json.dumps(restore_all(), indent=1))
        return 0
    if a.cmd == "status":
        print(json.dumps({"lock": read_lock(_backend()), "budget_left_minutes": budget_left(),
                          "month": usage().get(_month())}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
