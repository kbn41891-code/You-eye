"""Swarm controller (master concept §6): request -> think tank -> competing builds -> QA ->
selection -> repair -> adversarial review -> release candidate awaiting creator approval.

Nothing is released without the creator: the output is a release CANDIDATE plus an honest
report of what passed, what is unresolved and what was never verified.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

from . import prompts
from .providers import Agent, Budget, BudgetExceeded, ProviderError, extract_html
from .qa import run_qa
from .record import ProjectRecord
from .repair import repair_loop, review, verify_fixes
from .tasks import run_parallel
from .thinktank import deliberate
from .workspace import Workspace, slugify


@dataclass
class Team:
    designers: list[Agent]
    builders: list[Agent]
    lead: Agent
    everyone: list[Agent]

    @property
    def simulated(self) -> bool:
        return any(a.provider.simulated for a in self.everyone)


def create_game(request: str, team: Team, budget: Budget, projects_dir: Path, *, repair_rounds: int = 3,
                log=print) -> dict:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    root = Path(projects_dir) / f"{slugify(request)}-{stamp}"
    ws = Workspace(root)
    record = ProjectRecord(root, root.name)
    record.log("run_started", "controller", request, simulated=team.simulated,
               agents={a.name: a.provider.model for a in team.everyone})
    outcome = {"project": str(root), "status": "incomplete", "simulated": team.simulated}
    try:
        _run(request, team, budget, ws, record, repair_rounds, log, outcome)
    except BudgetExceeded as e:
        record.log("budget_stop", "controller", str(e))
        outcome["status"] = f"stopped: {e}"
        log(f"Stopped: {e}")
    except ProviderError as e:
        record.log("run_failed", "controller", str(e))
        outcome["status"] = f"failed: {e}"
        log(f"Failed: {e}")
    finally:
        outcome["budget"] = budget.summary()
        record.log("run_finished", "controller", outcome["status"], budget=outcome["budget"])
        (root / "run.json").write_text(json.dumps(outcome, indent=2))
        ws.commit("controller", f"Run finished: {outcome['status']}")
    return outcome


def _run(request, team, budget, ws, record, repair_rounds, log, outcome):
    log("Think tank: independent proposals, cross-critique, synthesis...")
    design = deliberate(request, team.designers, team.lead, budget, record)
    ws.write("design.json", json.dumps(design, indent=2))
    ws.commit(team.lead.name, f"Design: {design.get('title', 'untitled')}")
    tests = design.get("acceptance_tests", [])
    log(f"  design: {design.get('title')} ({len(tests)} acceptance tests, "
        f"{len(design.get('minority_opinions', []))} minority opinions recorded)")

    log(f"Building {len(team.builders)} competing versions in parallel...")
    user = f"DESIGN:\n{json.dumps(design, indent=1)}"

    def build(agent, _):
        return extract_html(agent.ask(budget, prompts.BUILD, user, role="build", max_tokens=32000).text)

    outs = run_parallel({f"build-{i + 1}": None for i in range(len(team.builders))}, team.builders, build,
                        log=record.log, first_agent={f"build-{i + 1}": a for i, a in enumerate(team.builders)})
    builds = {}
    for job, o in outs.items():
        if not o.ok:
            record.log("build_failed", "controller", job, attempts=o.attempts)
            continue
        label = o.agent
        ws.write(f"builds/{label}/index.html", o.value)
        ws.commit(o.agent, f"Build by {o.agent} ({job})")
        record.save(f"builds/{label}/index.html", o.value, o.agent, job=job)
        builds[label] = {"html": o.value, "author": o.agent}
    if not builds:
        raise ProviderError("every build attempt failed")

    for label, b in builds.items():
        rep = run_qa(ws.root / "builds" / label / "index.html", tests, ws.root / "builds" / label / "qa")
        b["qa"] = rep
        ws.write(f"builds/{label}/qa/report.json", json.dumps(rep.to_dict(), indent=2))
        record.log("qa", "qa-engine", label, summary=rep.summary(), score=rep.score,
                   failed=[c["name"] for c in rep.failed])
        log(f"  QA {label}: {rep.summary()} (score {rep.score})")

    ranked = sorted(builds, key=lambda k: builds[k]["qa"].score, reverse=True)
    chosen = ranked[0]
    record.log("selection", "controller", chosen, scores={k: builds[k]["qa"].score for k in ranked},
               rule="highest weighted QA score (critical 100, major 10, minor 1)")
    for other in ranked[1:]:
        record.log("minority_build", builds[other]["author"], other,
                   note="not selected; kept in builds/ for comparison", score=builds[other]["qa"].score)
    log(f"Selected build by {chosen}.")

    b = builds[chosen]
    html, rep = b["html"], b["qa"]
    authors = {b["author"]}
    if not rep.clean:
        log(f"Repairing {len(rep.failed)} QA failure(s) with a different engineer...")
        html, rep = repair_loop(html, rep, authors, team.everyone, design, ws, record, budget, chosen,
                                max_rounds=repair_rounds)
        log(f"  after repair: {rep.summary()}")

    # Adversarial review by someone who neither wrote nor repaired the code.
    involved = {e["agent"] for e in record.events("repair_accepted")} | authors
    reviewer = next((a for a in team.everyone if a.name not in involved), None)
    findings, verified = [], {}
    if reviewer is None:
        record.log("review_skipped", "controller", chosen, reason="no uninvolved agent available")
    else:
        log(f"Adversarial review by {reviewer.name}...")
        findings = review(html, design, reviewer, budget, record)
        high = [f for f in findings if f.get("severity") == "high"]
        if high:
            issues = "\n".join(f"- {f['issue']} ({f.get('evidence', '')}) fix: {f.get('fix', '')}" for f in high)
            fixers = [a for a in team.everyone if a.name != reviewer.name]
            html, rep = repair_loop(html, rep, involved, fixers, design, ws, record, budget, chosen,
                                    max_rounds=1, extra_issues=issues)
            verified = verify_fixes(html, high, reviewer, budget, record)
        log(f"  findings: {len(findings)} ({len(high)} high)")

    _release(request, design, html, rep, findings, verified, chosen, builds, ws, record, team, budget, outcome)


def _release(request, design, html, rep, findings, verified, chosen, builds, ws, record, team, budget, outcome):
    rel = ws.root / "release"
    rel.mkdir(exist_ok=True)
    (rel / "index.html").write_text(html)
    final = run_qa(rel / "index.html", design.get("acceptance_tests", []), rel)  # independent final check
    (rel / "qa-report.json").write_text(json.dumps(final.to_dict(), indent=2))
    blocking = [c for c in final.failed if c["severity"] in ("critical", "major")]
    unresolved_findings = [f for f in findings if not verified.get(f["issue"], False)]
    status = "release candidate - awaiting creator approval" if not blocking and not final.fatal \
        else "not releasable - unresolved QA failures"
    outcome.update(status=status, release=str(rel / "index.html"), qa=final.summary(),
                   title=design.get("title"), chosen_build=chosen)

    lines = [f"# {design.get('title', 'Untitled')} - release report", ""]
    if team.simulated:
        lines += ["> **SIMULATED RUN.** Agents were scripted test doubles, not AI models. This run checks the",
                  "> pipeline mechanics only; it is not evidence of AI capability.", ""]
    lines += [f"**Status:** {status}", f"**Request:** {request}", "",
              f"{design.get('summary', '')}", "",
              "## Automated QA (final, independent run)", "", "| Check | Status | Detail |", "|---|---|---|"]
    lines += [f"| {c['name']} | {c['status']} | {c['detail'].replace('|', '/')[:160]} |" for c in final.checks]
    lines += ["", "## Review findings", ""]
    if not findings:
        lines.append("None reported." if record.events("review_finding") == [] and not record.events("review_skipped")
                     else "Review skipped (no uninvolved agent).")
    for f in findings:
        st = "passed (fix verified by reviewer)" if verified.get(f["issue"]) else "unresolved"
        lines.append(f"- **{f.get('severity')}** {f['issue']} - {st}")
    lines += ["", "## How it was made", "",
              f"- Designers: {', '.join(a.name for a in team.designers)}; lead: {team.lead.name}",
              f"- Competing builds: " + ", ".join(f"{k} (QA score {v['qa'].score})" for k, v in builds.items()),
              f"- Selected: {chosen}",
              f"- Repairs accepted: {len(record.events('repair_accepted'))}, "
              f"rejected: {len(record.events('repair_rejected'))}",
              f"- Minority opinions: " + ("; ".join(f"{m.get('agent')}: {m.get('opinion')}"
                                                  for m in design.get("minority_opinions", [])) or "none"),
              f"- Cost: ${budget.spent_usd:.4f} over {budget.calls} model calls, {budget.tokens} tokens",
              "", "## Not verified", "",
              "- Fun, feel and difficulty balance: only a human playtest can judge these.",
              "- Mobile/touch input, audio, and browsers other than Chromium were not tested.",
              f"- Unresolved review findings: {len(unresolved_findings)}", "",
              "Open `release/index.html` in a browser to play."]
    (ws.root / "RELEASE.md").write_text("\n".join(lines) + "\n")
    ws.commit("controller", f"Release candidate: {status}")
    record.log("release", "controller", status, qa=final.summary(), unresolved_findings=len(unresolved_findings))
