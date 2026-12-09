"""Command line.

  python -m hive create "a space shooter where you protect a moon base" [--providers gemini,groq] [--builders 2]
  python -m hive drill          # offline pipeline drill with scripted agents (no AI, no cost)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .controller import Team, create_game
from .providers import Agent, Budget

PERSONAS = [
    ("atlas", "Systems designer: tight core loops, clear rules, satisfying progression."),
    ("juno", "Player-experience advocate: feel, feedback, juice, readability, fairness."),
    ("orion", "Engineering lead: robustness, determinism, performance, testability."),
]


def auto_specs(n: int) -> list[str]:
    """`--providers auto`: every text model that passed its last live check (python -m hive.pool check).
    Each agent starts on a different model so opinions stay independent, and falls back along the rest."""
    from .gemini_provider import DEFAULT_CHAIN
    from .pool import verified
    specs = verified("text")
    gem = next((s.split(":", 1)[1].split(",") for s in specs if s.startswith("gemini:")), [])
    gem = [m for m in DEFAULT_CHAIN if m in gem] + [m for m in gem if m not in DEFAULT_CHAIN]
    others = [s for s in specs if not s.startswith("gemini:")]
    out = []
    for i in range(n):
        if others and i % 2 == 1:  # mix in a non-Gemini model (e.g. local Qwen) when one is verified
            out.append(others[(i // 2) % len(others)])
        elif gem:
            k = i % len(gem)
            out.append("gemini:" + ",".join(gem[k:] + gem[:k]))
    if not out:
        raise SystemExit("no verified text model: run `python -m hive.pool check` first")
    return out


def ai_team(specs: list[str], builders: int) -> Team:
    """One agent per persona; providers are assigned round-robin, so different models mix."""
    from .providers import make_provider
    if specs == ["auto"]:
        specs = auto_specs(len(PERSONAS))
    agents = []
    for i, (n, p) in enumerate(PERSONAS):
        prov = make_provider(specs[i % len(specs)])
        agents.append(Agent(f"{n}@{prov.name}", prov, persona=p))
    return Team(designers=agents, builders=agents[:builders], lead=agents[2], everyone=agents)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="hive")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create", help="create a game from a request with AI agents")
    c.add_argument("request")
    c.add_argument("--providers", default="gemini",
                   help="'auto' (every model verified by `python -m hive.pool check`), or comma-separated, "
                        "e.g. 'gemini,groq,openrouter' or 'ollama:qwen2.5-coder:7b' "
                        "(free by default; 'anthropic' is paid and only used if named)")
    c.add_argument("--builders", type=int, default=2, choices=[1, 2, 3])
    c.add_argument("--budget", type=float, default=0.0,
                   help="hard USD limit for paid models (default 0: free providers only)")
    c.add_argument("--projects", default="projects")
    d = sub.add_parser("drill", help="offline pipeline drill with scripted agents")
    d.add_argument("--projects", default="projects")
    args = ap.parse_args(argv)

    if args.cmd == "drill":
        from .drill import scripted_team
        print("SIMULATED DRILL: scripted agents, no AI calls, no cost.")
        out = create_game("Block dodger drill", scripted_team(), Budget(max_usd=None, max_tokens=None),
                          Path(args.projects))
    else:
        out = create_game(args.request, ai_team(args.providers.split(','), args.builders), Budget(max_usd=args.budget, max_tokens=None),
                          Path(args.projects))
    print(json.dumps({k: v for k, v in out.items() if k != "budget"}, indent=2))
    print(f"cost: ${out['budget']['spent_usd']} in {out['budget']['calls']} calls")
    return 0 if out["status"].startswith("release candidate") else 1


if __name__ == "__main__":
    sys.exit(main())
