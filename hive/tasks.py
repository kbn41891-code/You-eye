"""Parallel task execution with failure and stall reassignment (master concept §6, §10).

Each job runs on one agent. If it fails or stalls past the timeout, it is reassigned to a
different agent that has not tried it yet. Python threads cannot be killed, so a stalled
attempt is abandoned (its late result is ignored) rather than stopped.
"""
from __future__ import annotations

import concurrent.futures as cf
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from .providers import BudgetExceeded


@dataclass
class Outcome:
    job: str
    ok: bool
    value: Any = None
    agent: str | None = None
    attempts: list = field(default_factory=list)  # [(agent, "ok" | error)]


def run_parallel(jobs: dict[str, Any], agents: list, fn: Callable, *, timeout: float = 900,
                 log: Callable | None = None, first_agent: dict | None = None) -> dict[str, Outcome]:
    """jobs: {job_id: payload}. fn(agent, payload) -> value. Returns {job_id: Outcome}."""
    first_agent = first_agent or {}
    results = {j: Outcome(j, False) for j in jobs}
    pool = cf.ThreadPoolExecutor(max_workers=max(1, len(jobs)) * 2)
    tried = {j: set() for j in jobs}

    def pick(job):
        preferred = first_agent.get(job)
        order = ([preferred] if preferred else []) + agents
        for a in order:
            if a.name not in tried[job]:
                return a
        return None

    running, started = {}, {}

    def launch(job, agent):
        tried[job].add(agent.name)
        fut = pool.submit(fn, agent, jobs[job])
        running[fut], started[fut] = (job, agent), time.monotonic()

    for i, job in enumerate(jobs):
        launch(job, first_agent.get(job) or agents[i % len(agents)])
    try:
        while running:
            nearest = min(started[f] for f in running) + timeout
            done, _ = cf.wait(running, timeout=max(0.0, nearest - time.monotonic()),
                              return_when=cf.FIRST_COMPLETED)
            now = time.monotonic()
            expired = {f for f in running if f not in done and now >= started[f] + timeout}
            for fut in list(done) + list(expired):
                job, agent = running.pop(fut)
                if fut in expired:
                    err = f"stalled after {timeout}s"
                else:
                    try:
                        results[job] = Outcome(job, True, fut.result(), agent.name,
                                               results[job].attempts + [(agent.name, "ok")])
                        continue
                    except BudgetExceeded:
                        raise
                    except Exception as e:  # noqa: BLE001 - any failure triggers reassignment
                        err = f"{type(e).__name__}: {e}"
                results[job].attempts.append((agent.name, err))
                if log:
                    log("task_failed", agent.name, job, error=err)
                nxt = pick(job)
                if nxt:
                    if log:
                        log("task_reassigned", nxt.name, job, previous=agent.name)
                    launch(job, nxt)
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return results
