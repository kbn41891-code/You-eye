"""Manus's twice-daily audit of Claude's work (decision 52): gather, send, save, answer every point."""
import json

import pytest

from hive import claude_audit as CA
from hive import notices


@pytest.fixture(autouse=True)
def _tmp(tmp_path, monkeypatch):
    monkeypatch.setattr(CA, "AUDITS", tmp_path / "audits")
    monkeypatch.setattr(CA, "STATE", tmp_path / "state.json")
    monkeypatch.setattr(CA, "ROOT", CA.ROOT)          # material is read from the real repository (read-only)
    monkeypatch.setattr(notices, "FILE", tmp_path / "notices.json")
    monkeypatch.setattr(notices, "HIVE_FILE", tmp_path / "hive.json")


class FakeManus:
    def __init__(self, answers, available=True):
        self.answers, self._ok, self.sent = list(answers), available, []

    def available(self):
        return self._ok

    def start(self, prompt, profile="standard", files=None):
        self.sent.append((prompt, files))
        return {"task_id": f"a{len(self.sent)}"}

    def collect(self, tid):
        a = self.answers.pop(0)
        return None if a is None else {"answer": a, "credits_used": 40}


def _first_run_state():
    head = CA._git("rev-parse", "HEAD~3").strip()   # pretend the last audit covered everything up to 3 commits ago
    CA._save_state({"audited_head": head})


def test_everything_since_the_last_audit_goes_to_manus():
    _first_run_state()
    m = FakeManus([])
    out = CA.start(m)
    assert out["status"] == "sent to Manus" and out["commits"] >= 3
    prompt, files = m.sent[0]
    names = {f[0] for f in files}
    assert {"commits.txt", "changes.diff", "BACKLOG.md", "HIVE-DESIGN.md", "CLAUDE.md", "notices.json"} <= names
    assert "Completeness" in prompt and "FIX:" in prompt
    assert CA.start(m)["status"].startswith("an audit is already waiting")   # never two at once


def test_waits_when_manus_is_unavailable():
    _first_run_state()
    assert CA.start(FakeManus([], available=False))["status"].startswith("waiting")
    assert not json.loads(CA.STATE.read_text()).get("pending")


def test_audit_is_saved_with_every_point_open_then_answered():
    _first_run_state()
    m = FakeManus([None, "VERDICT: fixes needed\nFINDINGS:\nF1. [high] bug -- EVIDENCE: x -- FIX: y\n"
                         "F2. [low] typo -- EVIDENCE: x -- FIX: y\nNOT DONE: growth card"])
    CA.start(m)
    assert CA.collect(m)["status"] == "Manus is still auditing"
    out = CA.collect(m)
    assert out["points"] == ["F1", "F2"]
    text = (CA.ROOT / out["file"]).read_text() if not out["file"].startswith("/") else open(out["file"]).read()
    assert "- F1: (open)" in text and "growth card" in text
    st = json.loads(CA.STATE.read_text())
    assert st["pending"] is None and st["audited_head"] == CA._git("rev-parse", "HEAD").strip()


def test_answering_records_what_was_done_and_tells_the_creator(tmp_path):
    f = tmp_path / "audits" / "a.md"
    f.parent.mkdir(parents=True)
    f.write_text("# x\n\nVERDICT: fixes needed\n\n## What Claude did about each point\n\n- F1: (open)\n- F2: (open)\n")
    out = CA.answer(str(f), "F1: fixed in abc123, test added.")
    assert out["missing"] == ["F2"]
    assert "fixed in abc123" in f.read_text()
    n = notices.load()[0]
    assert "Manus audited" in n["title"] and "Not yet answered: F2" in n["summary"]


def test_an_unfinished_audit_is_sent_again():
    _first_run_state()
    m = FakeManus(["I ran out of time."])
    CA.start(m)
    assert "sent again" in CA.collect(m)["status"]
    assert CA.start(FakeManus([]))["status"] == "sent to Manus"
