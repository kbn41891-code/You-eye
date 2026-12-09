"""Python side of automated QA: runs qa_runner.cjs (headless Chromium) and scores results."""
from __future__ import annotations

import json
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

RUNNER = Path(__file__).with_name("qa_runner.cjs")
WEIGHT = {"critical": 100, "major": 10, "minor": 1}


@dataclass
class QAReport:
    checks: list
    metrics: dict = field(default_factory=dict)
    screenshot: str | None = None
    fatal: str | None = None

    def by_status(self, status: str) -> list:
        return [c for c in self.checks if c["status"] == status]

    @property
    def passed(self) -> list:
        return self.by_status("passed")

    @property
    def failed(self) -> list:
        return self.by_status("failed")

    @property
    def score(self) -> int:
        return sum(WEIGHT.get(c["severity"], 1) for c in self.passed)

    @property
    def clean(self) -> bool:
        return not self.fatal and not self.failed and bool(self.checks)

    def summary(self) -> str:
        return (f"{len(self.passed)} passed, {len(self.failed)} failed, "
                f"{len(self.by_status('unverified'))} unverified")

    def to_dict(self) -> dict:
        return {"checks": self.checks, "metrics": self.metrics, "screenshot": self.screenshot,
                "fatal": self.fatal, "summary": self.summary()}


def run_qa(html_path: Path, tests: list, out_dir: Path | None = None, timeout: float = 180) -> QAReport:
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(tests, f)
        tests_path = f.name
    try:
        proc = subprocess.run(["node", str(RUNNER), str(html_path), tests_path, str(out_dir or "")],
                              capture_output=True, text=True, timeout=timeout)
        data = json.loads(proc.stdout or "{}")
    except subprocess.TimeoutExpired:
        return QAReport([{"name": "qa finished", "status": "failed", "severity": "critical",
                          "detail": f"QA run exceeded {timeout}s (game may hang)"}], fatal="timeout")
    except json.JSONDecodeError:
        return QAReport([], fatal=f"runner output unreadable: {proc.stderr[-500:]}")
    finally:
        Path(tests_path).unlink(missing_ok=True)
    return QAReport(data.get("checks", []), data.get("metrics", {}), data.get("screenshot"), data.get("fatal"))


def regressions(before: QAReport, after: QAReport) -> list[str]:
    """Checks that passed before a change and do not pass after it."""
    now = {c["name"]: c["status"] for c in after.checks}
    return [c["name"] for c in before.passed if now.get(c["name"]) != "passed"]
