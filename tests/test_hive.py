"""Tests for the swarm pipeline. QA runs for real in headless Chromium; agents are scripted."""
import json
import sqlite3
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from hive import providers
from hive.drill import BROKEN, BUGGY, GOOD, REGRESSING, TESTS, scripted_team
from hive.providers import (
    Agent,
    Budget,
    BudgetExceeded,
    ProviderError,
    Reply,
    ScriptedProvider,
)
from hive.qa import regressions, run_qa
from hive.tasks import run_parallel
from hive.thinktank import valid_test

VALID_TESTS = [t for t in TESTS if valid_test(t)]


def _qa(tmp_path, html, name="g"):
    p = tmp_path / f"{name}.html"
    p.write_text(html)
    return run_qa(p, VALID_TESTS, tmp_path / name)


def _status(rep):
    return {c["name"]: c["status"] for c in rep.checks}


# ------------------------------------------------------------------ QA engine
def test_qa_passes_correct_game(tmp_path):
    rep = _qa(tmp_path, GOOD)
    assert rep.clean, rep.failed
    assert len(rep.passed) == 15
    assert Path(rep.screenshot).exists()


def test_qa_catches_planted_bugs(tmp_path):
    st = _status(_qa(tmp_path, BUGGY))
    assert st["acceptance: right moves player right"] == "failed"
    assert st["acceptance: game ends when lives run out"] == "failed"  # crash at game over
    assert st["acceptance: left moves player left"] == "passed"


def test_qa_catches_syntax_error(tmp_path):
    st = _status(_qa(tmp_path, BROKEN))
    assert st["test contract present"] == "failed"
    assert st["no runtime errors"] == "failed"


def test_qa_catches_nondeterminism_and_network(tmp_path):
    html = GOOD.replace("x: 20 + rng() * (W - 40)", "x: 20 + Math.random() * (W - 40)") \
               .replace("</body>", '<img src="https://example.com/x.png"></body>')
    st = _status(_qa(tmp_path, html))
    assert st["deterministic replay"] == "failed"
    assert st["self-contained"] == "failed"


def test_regression_detection(tmp_path):
    before, after = _qa(tmp_path, GOOD, "a"), _qa(tmp_path, REGRESSING, "b")
    assert regressions(before, after) == ["acceptance: left moves player left"]


def test_malformed_acceptance_tests_are_rejected():
    assert len(VALID_TESTS) == len(TESTS) - 1
    assert not valid_test({"name": "x", "steps": [{"step": 1}], "expect": [{"path": "a", "op": "~"}]})


# ------------------------------------------------------------------ tasks
def _agents(*names):
    return [Agent(n, ScriptedProvider(n, lambda *a: "")) for n in names]


def test_failed_task_is_reassigned_to_another_agent():
    def fn(agent, _):
        if agent.name == "a":
            raise RuntimeError("boom")
        return agent.name
    out = run_parallel({"job": None}, _agents("a", "b"), fn)["job"]
    assert out.ok and out.value == "b"
    assert out.attempts[0] == ("a", "RuntimeError: boom")


def test_stalled_task_is_reassigned():
    def fn(agent, _):
        if agent.name == "slow":
            time.sleep(2)
        return agent.name
    t0 = time.monotonic()
    out = run_parallel({"job": None}, _agents("slow", "fast"), fn, timeout=0.3)["job"]
    assert out.value == "fast" and "stalled" in out.attempts[0][1]
    assert time.monotonic() - t0 < 1.5


def test_job_fails_when_every_agent_fails():
    def fn(agent, _):
        raise RuntimeError(agent.name)
    out = run_parallel({"job": None}, _agents("a", "b"), fn)["job"]
    assert not out.ok and [a for a, _ in out.attempts] == ["a", "b"]


# ------------------------------------------------------------------ budget and parsing
def test_budget_stops_spending():
    b = Budget(max_usd=0.01)
    agent = Agent("x", ScriptedProvider("x", lambda *a: "hi"))
    agent.provider.model = "claude-opus-5-5"
    agent.provider.complete = lambda s, u, **k: Reply("hi", 1000, 1000, "claude-opus-5-5")  # $0.024
    agent.ask(b, "s", "u", role="r")
    assert b.spent_usd == pytest.approx(0.024)
    with pytest.raises(BudgetExceeded):
        agent.ask(b, "s", "u", role="r")


def test_refusal_and_truncation_are_failures():
    for stop in ("refusal", "max_tokens"):
        agent = Agent("x", ScriptedProvider("x", lambda *a: ""))
        agent.provider.complete = lambda s, u, stop=stop, **k: Reply("", 1, 1, "m", stop)
        with pytest.raises(ProviderError):
            agent.ask(Budget(), "s", "u", role="r")


def test_extractors():
    assert providers.extract_json('Sure!\n```json\n{"a": [1]}\n```') == {"a": [1]}
    assert providers.extract_json('prefix {"b": 2} suffix') == {"b": 2}
    assert providers.extract_html("```html\n<!DOCTYPE html><html></html>\n```") == "<!DOCTYPE html><html></html>"
    with pytest.raises(ProviderError):
        providers.extract_html("<div>no document</div>")


def test_anthropic_provider_request_shape():
    pytest.importorskip("anthropic")  # optional: only installed where Claude is used as a provider
    from hive.anthropic_provider import AnthropicProvider
    seen = {}

    class Stream:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get_final_message(self):
            return SimpleNamespace(content=[SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text="ok")],
                                   usage=SimpleNamespace(input_tokens=5, output_tokens=7),
                                   model="claude-opus-5-5", stop_reason="end_turn")

    def stream(**kw):
        seen.update(kw)
        return Stream()

    p = AnthropicProvider()
    p._client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(stream=stream)))
    r = p.complete("sys", "hello", max_tokens=32000)
    assert (r.text, r.input_tokens, r.output_tokens) == ("ok", 5, 7)
    assert seen["model"] == "claude-opus-5-5" and seen["fallbacks"] == "default"
    assert seen["output_config"] == {"effort": "high"} and "thinking" not in seen


# ------------------------------------------------------------------ whole pipeline
def test_drill_end_to_end(tmp_path):
    from hive.controller import create_game
    out = create_game("drill", scripted_team(), Budget(max_usd=None, max_tokens=None), tmp_path, log=lambda *a: None)
    assert out["status"] == "release candidate - awaiting creator approval"
    root = Path(out["project"])
    db = sqlite3.connect(root / "record.sqlite")
    kinds = [k for (k,) in db.execute("SELECT kind FROM events")]
    assert kinds.count("repair_rejected") == 1 and kinds.count("repair_accepted") == 1
    assert "minority_opinion" in kinds and "tests_rejected" in kinds
    rejected = json.loads(db.execute("SELECT data FROM events WHERE kind='repair_rejected'").fetchone()[0])
    assert "left moves player left" in rejected["reason"]
    assert (root / "release" / "index.html").read_text().strip() == GOOD.strip()
    report = (root / "RELEASE.md").read_text()
    assert "SIMULATED RUN" in report and "unresolved" in report
    assert json.loads((root / "release" / "qa-report.json").read_text())["summary"].endswith("0 failed, 0 unverified")


# ------------------------------------------------------------------ free providers
def test_free_models_run_on_zero_budget_paid_models_do_not():
    b = Budget(max_usd=0.0, max_tokens=None)
    free = Agent("f", ScriptedProvider("f", lambda *a: "ok"))
    free.provider.model = "gemini-2.5-flash"
    assert free.ask(b, "s", "u", role="r").text == "ok"
    paid = Agent("p", ScriptedProvider("p", lambda *a: "ok"))
    paid.provider.model = "claude-opus-5-5"
    with pytest.raises(BudgetExceeded):
        paid.ask(b, "s", "u", role="r")


def test_openai_compatible_adapter_retries_rate_limits(monkeypatch):
    import http.server
    import threading
    calls = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            calls.append((self.headers.get("Authorization"), body["model"]))
            if len(calls) == 1:
                self.send_response(429)
                self.send_header("Retry-After", "0")
                self.end_headers()
                return
            out = json.dumps({"choices": [{"message": {"content": "hello"}, "finish_reason": "stop"}],
                              "usage": {"prompt_tokens": 3, "completion_tokens": 2}}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    p = providers.make_provider("groq:test-model")
    p.base_url = f"http://127.0.0.1:{srv.server_port}"
    r = p.complete("s", "u")
    srv.shutdown()
    assert (r.text, r.input_tokens, r.output_tokens) == ("hello", 3, 2)
    assert len(calls) == 2 and calls[1] == ("Bearer injected-by-proxy", "test-model")


def test_unknown_provider_is_rejected():
    with pytest.raises(ProviderError):
        providers.make_provider("nonsense")
