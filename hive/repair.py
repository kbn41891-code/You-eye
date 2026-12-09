"""Repair engine and adversarial review (master concept §11, §13).

Rules enforced here:
- The author of a build never repairs or reviews it.
- Every repair is re-tested with the FULL QA suite. A repair is accepted only if it fixes at
  least one failure and breaks nothing that passed before (no regressions). Rejected repairs
  are kept in the record with the reason.
- Review findings are verified by the reviewer, not by the engineer who fixed them.
"""
from __future__ import annotations

import json

from . import prompts
from .providers import Agent, Budget, ProviderError, extract_html, extract_json
from .qa import QAReport, regressions, run_qa


def _failures_text(report: QAReport) -> str:
    return "\n".join(f"- [{c['severity']}] {c['name']}: {c['detail']}" for c in report.failed)


def repair_loop(html: str, report: QAReport, authors: set[str], team: list[Agent], design: dict, ws, record,
                budget: Budget, label: str, *, max_rounds: int = 3, extra_issues: str = "") -> tuple[str, QAReport]:
    """Repair until QA is clean or rounds run out. Returns the best accepted (html, report)."""
    tests = design.get("acceptance_tests", [])
    tried = set()
    for rnd in range(1, max_rounds + 1):
        if report.clean and not extra_issues:
            break
        fixer = next((a for a in team if a.name not in authors and a.name not in tried), None) \
            or next((a for a in team if a.name not in authors), None)
        if fixer is None:
            record.log("repair_skipped", "controller", label, reason="no agent other than the author is available")
            break
        tried.add(fixer.name)
        user = (f"DESIGN:\n{json.dumps(design, indent=1)}\n\nQA FAILURES:\n{_failures_text(report) or '(none)'}\n"
                + (f"\nREVIEW FINDINGS TO FIX:\n{extra_issues}\n" if extra_issues else "")
                + f"\nCURRENT CODE:\n{html}")
        try:
            candidate = extract_html(fixer.ask(budget, prompts.REPAIR, user, role="repair", max_tokens=32000).text)
        except ProviderError as e:
            record.log("repair_failed", fixer.name, label, round=rnd, error=str(e))
            continue
        cand_path = ws.write(f"builds/{label}/candidate.html", candidate)
        new = run_qa(cand_path, tests, ws.root / "builds" / label / "qa-candidate")
        broke = regressions(report, new)
        improved = len(new.failed) < len(report.failed) or (extra_issues and not broke)
        record.save(f"builds/{label}/repair-{rnd}.html", candidate, fixer.name, round=rnd, qa=new.summary())
        if broke or not improved:
            reason = f"regressions: {', '.join(broke)}" if broke else "no QA failure fixed"
            record.log("repair_rejected", fixer.name, label, round=rnd, reason=reason, qa=new.summary())
            cand_path.unlink()
            continue
        fixed = sorted({c["name"] for c in report.failed} - {c["name"] for c in new.failed})
        html, report, extra_issues = candidate, new, ""
        cand_path.rename(ws.root / "builds" / label / "index.html")
        ws.commit(fixer.name, f"Repair {label} (round {rnd}): fixed {', '.join(fixed) or 'review findings'}")
        authors = authors | {fixer.name}
        record.log("repair_accepted", fixer.name, label, round=rnd, fixed=fixed, qa=new.summary())
    return html, report


def review(html: str, design: dict, reviewer: Agent, budget: Budget, record) -> list[dict]:
    user = f"DESIGN:\n{json.dumps(design, indent=1)}\n\nCODE:\n{html}"
    data = extract_json(reviewer.ask(budget, prompts.REVIEW, user, role="review", max_tokens=6000).text)
    findings = [f for f in data.get("findings", []) if isinstance(f, dict) and f.get("issue")]
    for f in findings:
        record.log("review_finding", reviewer.name, f["issue"], **f)
    return findings


def verify_fixes(html: str, findings: list[dict], reviewer: Agent, budget: Budget, record) -> dict[str, bool]:
    user = f"YOUR EARLIER FINDINGS:\n{json.dumps(findings, indent=1)}\n\nNEW CODE:\n{html}"
    data = extract_json(reviewer.ask(budget, prompts.VERIFY, user, role="verify", max_tokens=4000).text)
    out = {r.get("issue", ""): bool(r.get("fixed")) for r in data.get("results", [])}
    for f in findings:
        record.log("finding_verified", reviewer.name, f["issue"], fixed=out.get(f["issue"], False))
    return out
