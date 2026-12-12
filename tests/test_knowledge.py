"""Knowledge base: every source lands in the shared memory, labelled by author and training use, scrubbed of secrets."""
import json

from memory import Memory
from memory import knowledge
from memory.ledger import Ledger


def _transcript(dirpath):
    d = dirpath / "proj"
    d.mkdir(parents=True)
    lines = [
        {"type": "user", "timestamp": "t1", "message": {"role": "user", "content":
            "<system-reminder>internal note person@example.com</system-reminder>Build the relay please"}},
        {"type": "assistant", "timestamp": "t2", "message": {"role": "assistant", "content": [
            {"type": "text", "text": "Building it now."},
            {"type": "tool_use", "name": "Bash", "input": {"command": "pytest -q", "description": "Run tests"}}]}},
        {"type": "user", "timestamp": "t3", "message": {"role": "user", "content": [
            {"type": "tool_result", "content": "12 passed; token hf_abcdefghijklmnopqrstuvwxyz123 used"}]}},
    ]
    (d / "s1.jsonl").write_text("\n".join(json.dumps(x) for x in lines))
    return dirpath


def test_sync_brings_every_source_with_labels(tmp_path, monkeypatch):
    mem = Memory(tmp_path / "mem", None)
    led = Ledger(tmp_path / "l.sqlite")
    q = led.add("evidence", "Hive question: which game?", body="Tap Climb", data={"question": "which game?"})
    led.contribution("manus/max", q.id, used=True, seat="seat", detail="Manus says Tap Climb")
    led.contribution("HuggingFaceTB/SmolLM3-3B", q.id, used=False, seat="observer", detail="NOTE:\nTest on a phone.")
    monkeypatch.setattr(knowledge, "council_docs", lambda: iter(()))
    out = knowledge.sync(mem, led, sources=("ledger", "sessions"), transcripts=_transcript(tmp_path / "t"))
    assert out["sources"]["ledger"]["documents"] == 3 and out["sources"]["sessions"]["documents"] == 1

    docs = {r[0]: (r[1], json.loads(r[2])) for r in mem.db.execute("SELECT name, agent, tags FROM documents")}
    manus = next(n for n, (a, _) in docs.items() if a == "manus/max")
    smol = next(n for n, (a, _) in docs.items() if a.startswith("HuggingFaceTB"))
    assert "training:read-only" in docs[manus][1] and "training:allowed" in docs[smol][1]
    assert docs["sessions/s1.md"] == ("claude", ["training:read-only", "from:sessions"])

    text = mem.get("sessions/s1.md")
    assert "Build the relay please" in text and "Building it now." in text and "pytest -q" in text and "12 passed" in text
    assert "person@example.com" not in text and "internal note" not in text and "hf_abcdef" not in text
    assert "[REDACTED-SECRET]" in text
    assert any("Manus says Tap Climb" in h.text for h in mem.search("Manus Tap Climb", mode="keyword"))

    again = knowledge.sync(mem, led, sources=("ledger", "sessions"), transcripts=tmp_path / "t")
    assert again["sources"]["ledger"]["new_or_changed"] == 0  # unchanged: nothing stored twice


def test_labels():
    assert knowledge.label("claude") == knowledge.label("manus/max") == knowledge.label("gemini/gemini-3.8-flash") \
        == "training:read-only"
    for a in ("groq:openai/gpt-oss-120b", "Qwen/Qwen3-4B", "creator", "hive.council", "youeye-apprentice"):
        assert knowledge.label(a) == "training:allowed"
    assert knowledge.training_allowed('["training:allowed"]') and not knowledge.training_allowed(["training:read-only"])
