"""Model-free tests for the security task force (prompts, listing, pattern check, notebook)."""
import ast
import json
import pathlib

from security import task_force as tf

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "security" / "samples" / "vulnerable_app.py"


def test_number_lines():
    out = tf.number_lines("a.py", "x = 1\ny = 2")
    assert out.splitlines() == ["=== FILE: a.py (2 lines) ===", "1 | x = 1", "2 | y = 2"]


def test_quick_scan_finds_planted_flaws():
    hits = tf.quick_scan(tf.number_lines("app.py", SAMPLE.read_text()))
    assert "app.py:10: possible hardcoded secret" in hits
    assert "app.py:17: SQL built from strings" in hits
    assert "app.py:24: subprocess with shell=True" in hits
    assert "app.py:36: unsafe deserialization" in hits


def test_quick_scan_quiet_on_safe_code():
    safe = 'import subprocess\nsubprocess.run(["ls"], check=True)\nkey = os.environ["API_KEY"]\n'
    assert tf.quick_scan(tf.number_lines("ok.py", safe)) == ""


def test_report_contains_sections():
    r = tf.report({"plan": "P", "findings": "F", "notes": "N"}, ["a.py"], "m.gguf")
    assert "N" in r and "Architect's plan" in r and "m.gguf" in r


def test_notebook_matches_script_and_compiles():
    nb = json.loads((ROOT / "notebooks" / "security_task_force.ipynb").read_text())
    code = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    script = (ROOT / "security" / "task_force.py").read_text()
    assert any(c == "%%writefile task_force.py\n" + script for c in code), \
        "notebook is stale: run python -m security.build_notebook"
    for c in code:
        ast.parse(c.split("\n", 1)[1] if c.startswith("%%") else c)


def test_dedupe_table_drops_repeats():
    notes = """## Security notes
| ID | Verdict | Severity | Lines | Issue | Fix |
|----|---------|----------|-------|-------|-----|
| F1 | CONFIRMED | High | 17 | SQL Injection | params |
| F2 | CONFIRMED | High | 24 | Command Injection | list args |
| F3 | UNVERIFIED | Medium | 17 | SQL Injection | params |
| F4 | DUPLICATE | Low | 9 | Other | x |

**Summary:** s"""
    out, dropped = tf.dedupe_table(notes)
    assert dropped == 2
    assert "F1" in out and "F2" in out and "F3" not in out and "F4" not in out
    assert "| ID |" in out and "Summary" in out
