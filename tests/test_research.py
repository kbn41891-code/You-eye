"""Observer research: tool parsing, the sandbox, and research inside a debate (scripted, no network)."""
from hive import research
from hive.council import Council
from hive.providers import ScriptedProvider
from memory.ledger import Ledger
from tests.test_seats import mind, synth


def test_parse_tools():
    assert research.parse("SEARCH: canvas performance") == ("SEARCH", "canvas performance")
    assert research.parse("RUN_JS:\n```js\nconsole.log(1)\n```") == ("RUN_JS", "console.log(1)")
    assert research.parse("Just my thoughts") == ("NOTE", "Just my thoughts")


def test_run_js_sandbox():
    assert research.run_js("console.log(2 + 2)") == "4"
    assert "ERROR" in research.run_js('require("fs").writeFileSync("/tmp/youeye-x", "y")')
    assert "timed out" in research.run_js("while (true) {}", timeout=2)


def test_open_refuses_other_sites():
    assert research.open_page("https://example.com/").startswith("refused")


def test_researching_observer_in_debate(tmp_path, monkeypatch):
    monkeypatch.setattr(research, "search", lambda q, n=3: [{"source": "MDN", "title": "rAF", "url": "https://developer.mozilla.org/x",
                                                             "snippet": "called before repaint"}])
    steps = iter(["SEARCH: requestAnimationFrame timing", "RUN_JS: console.log(1000/60)",
                  "NOTE: rAF runs before repaint (MDN); a 60 fps frame is 16.7 ms (tested), so cap work per frame."])
    apprentice = ScriptedProvider("apprentice", lambda r, s, u: next(steps))
    apprentice.researcher = True
    led = Ledger(tmp_path / "l.sqlite")
    t = Council([mind("a"), mind("b")], synth("Mind 1, O1"), debate_rounds=1, observers=[("apprentice", apprentice)],
                ledger=led).ask("Smooth on old phones?")
    info = t.observers["apprentice"]
    assert info["note"].startswith("rAF runs before repaint")
    assert [s["tool"] for s in info["research"]] == ["SEARCH", "RUN_JS"] and info["research"][1]["result"] == "16.666666666666668"
    body = [e for e in led.entries("contribution") if e.actor == "apprentice"][0].body
    assert "RESEARCH:" in body and "RUN_JS" in body
    from hive.apprentice import parse_reviews
    assert parse_reviews(body)[0].startswith("rAF runs before repaint")
