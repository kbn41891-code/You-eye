"""Pipeline drill: scripted agents (NOT AI) that exercise every stage of the controller.

The scripted team deliberately produces a buggy build, a broken build, a repair that causes a
regression and a correct repair, so the drill proves QA catches bugs, the regression guard
rejects bad fixes, and the record captures everything. Output is labelled SIMULATED.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path

from ..controller import Team
from ..providers import Agent, ScriptedProvider

GOOD = (Path(__file__).with_name("dodger.html")).read_text()


def _variant(*swaps: tuple[str, str]) -> str:
    html = GOOD
    for old, new in swaps:
        assert old in html, old
        html = html.replace(old, new)
    return html


# Two real bugs: right moves the wrong way; game over throws.
BUGGY = _variant(("if (keys.right) p.x += speed;", "if (keys.right) p.x -= speed;"),
                 ("if (S.lives <= 0) S.status = 'over';", "if (S.lives <= 0) { S.status = 'over'; S.player.sprite.flash(); }"))
BROKEN = _variant(("const W = 480, H = 640", "const W = = 480, H = 640"))
# A "fix" that repairs both bugs but breaks left movement: must be rejected as a regression.
REGRESSING = _variant(("if (keys.left) p.x -= speed;", "if (keys.left) p.x -= 0;"))

TESTS = [
    {"name": "right moves player right", "steps": [{"press": "right"}, {"step": 20}], "expect": [{"path": "player.x", "op": "increased"}]},
    {"name": "left moves player left", "steps": [{"press": "left"}, {"step": 20}], "expect": [{"path": "player.x", "op": "decreased"}]},
    {"name": "dodging scores points", "steps": [{"step": 900}], "expect": [{"path": "score", "op": ">", "value": 0}]},
    {"name": "game ends when lives run out", "steps": [{"step": 6000}], "expect": [{"path": "status", "op": "==", "value": "over"}]},
    {"name": "malformed test (should be rejected)", "steps": [{"jump": 3}], "expect": []},
]

DESIGN = {
    "title": "Block Dodger", "summary": "Dodge falling blocks; each block dodged scores 10. Three lives.",
    "core_loop": "move, dodge, survive as speed rises", "mechanics": ["falling blocks", "lives", "rising difficulty"],
    "controls": "left/right", "win_lose": "lose all three lives", "scoring": "+10 per dodged block",
    "visual_style": "flat shapes", "difficulty_curve": "spawn rate and fall speed rise over time",
    "state_fields": {"player.x": "player centre", "score": "points", "lives": "lives left", "status": "playing/over"},
    "decisions": [{"decision": "Single-screen dodger", "rationale": "smallest fun loop", "supported_by": ["atlas", "orion"]}],
    "minority_opinions": [{"agent": "juno", "opinion": "Add a dash ability on action for skill expression."}],
    "acceptance_tests": TESTS,
}


def scripted_team() -> Team:
    lock = threading.Lock()
    repairs = {"n": 0}

    def script_for(name):
        def script(role, system, user):
            if role == "propose":
                return json.dumps({"title": f"{name.title()}'s Dodger", "pitch": "dodge blocks", "core_loop": "dodge",
                                   "mechanics": [], "controls": "arrows", "win_lose": "lives", "scoring": "dodges",
                                   "visual_style": "flat", "difficulty_curve": "faster", "risks": [], "why_this_design": "simple"})
            if role == "critique":
                return json.dumps({"critiques": [], "preferred": "Atlas's Dodger", "ideas_to_merge": ["lives"]})
            if role == "synthesize":
                return "Here is the design:\n```json\n" + json.dumps(DESIGN) + "\n```"
            if role == "build":
                return "```html\n" + (BUGGY if name == "atlas" else BROKEN) + "\n```"
            if role == "repair":
                with lock:
                    repairs["n"] += 1
                    first = repairs["n"] == 1
                return REGRESSING if first else GOOD
            if role == "review":
                return json.dumps({"findings": [{"severity": "medium", "issue": "No sound or hit feedback",
                                                 "evidence": "no AudioContext or flash on hit", "fix": "add a hit flash"}],
                                   "overall": "solid"})
            if role == "verify":
                return json.dumps({"results": []})
            raise ValueError(role)
        return script

    agents = {n: Agent(n, ScriptedProvider(n, script_for(n)), persona=p) for n, p in
              [("atlas", "systems designer"), ("juno", "player-experience advocate"), ("orion", "QA-minded engineer")]}
    a = list(agents.values())
    return Team(designers=a, builders=[agents["atlas"], agents["juno"]], lead=agents["orion"], everyone=a)
