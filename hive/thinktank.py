"""Think tank (master concept §7): independent proposals -> cross-critique -> synthesis.

Proposals are made independently (no agent sees another's before writing its own). Every
proposal, critique, decision and minority opinion goes into the permanent project record.
"""
from __future__ import annotations

import json

from . import prompts
from .providers import Agent, Budget, ProviderError, extract_json
from .tasks import run_parallel

KEYS = {"left", "right", "up", "down", "action"}
OPS = {"==", "!=", ">", ">=", "<", "<=", "increased", "decreased", "changed", "unchanged"}


def valid_test(t) -> bool:
    try:
        steps_ok = all(
            (("press" in s or "release" in s) and (s.get("press") or s.get("release")) in KEYS)
            or ("step" in s and isinstance(s["step"], int) and 0 <= s["step"] <= 20000)
            for s in t["steps"])
        exp_ok = all(isinstance(e["path"], str) and e["op"] in OPS for e in t["expect"])
        return bool(t["name"]) and steps_ok and exp_ok and len(t["expect"]) > 0
    except (KeyError, TypeError):
        return False


def deliberate(request: str, agents: list[Agent], lead: Agent, budget: Budget, record) -> dict:
    record.log("request", "creator", request)

    def propose(agent, _):
        reply = agent.ask(budget, prompts.PROPOSE, f"Creator's request:\n{request}", role="propose", max_tokens=4000)
        return extract_json(reply.text)

    outs = run_parallel({a.name: None for a in agents}, agents, propose,
                        first_agent={a.name: a for a in agents}, log=record.log)
    proposals = {}
    for name, o in outs.items():
        if o.ok:
            proposals[o.agent] = o.value
            record.log("proposal", o.agent, o.value.get("title", ""), proposal=o.value)
    if not proposals:
        raise ProviderError("no agent produced a usable design proposal")

    def critique(agent, _):
        others = {k: v for k, v in proposals.items() if k != agent.name}
        if not others:
            return {"critiques": [], "preferred": "", "ideas_to_merge": []}
        user = f"Creator's request:\n{request}\n\nProposals by other designers:\n{json.dumps(others, indent=1)}"
        return extract_json(agent.ask(budget, prompts.CRITIQUE, user, role="critique", max_tokens=4000).text)

    critics = [a for a in agents if a.name in proposals]
    outs = run_parallel({a.name: None for a in critics}, critics, critique,
                        first_agent={a.name: a for a in critics}, log=record.log)
    critiques = {}
    for o in outs.values():
        if o.ok:
            critiques[o.agent] = o.value
            record.log("critique", o.agent, o.value.get("preferred", ""), critique=o.value)

    user = (f"Creator's request:\n{request}\n\nProposals (by author):\n{json.dumps(proposals, indent=1)}"
            f"\n\nCritiques (by critic):\n{json.dumps(critiques, indent=1)}")
    design = extract_json(lead.ask(budget, prompts.SYNTHESIZE, user, role="synthesize", max_tokens=8000).text)
    tests = design.get("acceptance_tests") or []
    design["acceptance_tests"] = [t for t in tests if valid_test(t)]
    rejected = [t for t in tests if not valid_test(t)]
    for d in design.get("decisions", []):
        record.log("decision", lead.name, d.get("decision", ""), **d)
    for m in design.get("minority_opinions", []):
        record.log("minority_opinion", m.get("agent", "?"), m.get("opinion", ""))
    if rejected:
        record.log("tests_rejected", lead.name, f"{len(rejected)} malformed acceptance tests", tests=rejected)
    record.save("design.json", json.dumps(design, indent=2), lead.name, role="synthesis")
    record.log("design", lead.name, design.get("title", ""), proposals=len(proposals), critiques=len(critiques))
    return design
