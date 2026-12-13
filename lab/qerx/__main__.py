"""python -m lab.qerx run [--budget N] [--configs a,b] [--scenarios x,y] [--wide 1] [--name f.json]
                                         run the Stage 2 comparison (--wide: the extended search ranges)
python -m lab.qerx table [--name f.json]   print the results table
python -m lab.qerx materials [--budget N] [--variant free|fair-loss|realistic]  materials study (liquid fills; solids)
python -m lab.qerx nested                  nested steel resonator vs one tuned resonator, two loss laws
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from . import studies

OUT = Path(__file__).resolve().parent.parent.parent / "docs" / "lab" / "research" / "qer-x" / "results"


def table(data: dict) -> str:
    base = {b["scenario"]: b for b in data["baselines"]}
    lines = []
    for scen in dict.fromkeys(r["scenario"] for r in data["results"]):
        b = base[scen]
        ref = b["single_conventional_w"]
        lines += [f"\n### {scen}", "", "| Configuration | Mean harvested | vs conventional single | % of adaptive ideal "
                  "| DE / random search | checks |", "|---|---|---|---|---|---|",
                  f"| single, conventional (tuned to 50 Hz, matched load) | {ref * 1e6:.1f} uW | 1.00 x | "
                  f"{100 * ref / b['adaptive_ideal_w']:.0f} % | - | - |"]
        rows = [r for r in data["results"] if r["scenario"] == scen]
        for r in sorted(rows, key=lambda r: -r["score_w"]):
            adv = r.get("adversarial", {})
            ind = adv.get("independent_solver", {})
            checks = []
            if adv.get("step_change") is not None:
                checks.append(f"step/length {100 * adv['step_change']:.2f} %")
            if ind:
                checks.append(f"solver {100 * ind['difference']:.2f} %")
            if "sweep_up" in adv:
                checks.append(f"sweep up/down {adv['sweep_up'] * 1e6:.1f}/{adv['sweep_down'] * 1e6:.1f} uW")
            lines.append(f"| {r['config']} | {r['score_w'] * 1e6:.1f} uW | {r['score_w'] / ref:.2f} x | "
                         f"{100 * r['score_w'] / b['adaptive_ideal_w']:.0f} % | {r['de_w'] * 1e6:.1f} / "
                         f"{r['random_search_w'] * 1e6:.1f} | {'; '.join(checks)} |")
        lines.append(f"| adaptive single, ideal (free retuning) | {b['adaptive_ideal_w'] * 1e6:.1f} uW | "
                     f"{b['adaptive_ideal_w'] / ref:.2f} x | 100 % | - | ceiling for mass-proportional loss |")
    return "\n".join(lines)


def main(argv=None) -> int:
    a = sys.argv[1:] if argv is None else argv
    if not a or a[0] not in ("run", "table", "materials", "nested"):
        print(__doc__)
        return 2
    opt = dict(zip(a[1::2], a[2::2]))
    if a[0] == "nested":
        from . import materials
        data = materials.nested_check(OUT)
        print(json.dumps(data, indent=1))
        return 0
    if a[0] == "materials":
        from . import materials
        data = materials.run_all(OUT, budget=int(opt.get("--budget", 25)), variant=opt.get("--variant", "free"))
        for s in data["solids"]:
            print(f"solid {s['material']:9s} {s['scenario']:13s} {s['law']:10s} {s['mass_g']:6.1f} g  {s['score_w'] * 1e6:8.1f} uW")
        for r in data["filled"]:
            print(f"fill  {r['fluid']:10s} {r['scenario']:13s} {r['law']:10s} {r['mass_g']:6.1f} g  {r['score_w'] * 1e6:8.1f} uW"
                  f"  (rigid ceiling {r['rigid_ceiling_w'] * 1e6:.1f}, full {r['full_ceiling_w'] * 1e6:.1f}; DE/RS "
                  f"{r['de_w'] * 1e6:.1f}/{r['random_search_w'] * 1e6:.1f}; above full ceiling "
                  f"{r['ceiling_check']['above_full_ceiling']} of {r['ceiling_check']['evaluated']}; at bound {r['at_bound']})")
        print(f"wall time {data['wall_seconds']} s; results: {OUT / ('materials-' + data['variant'] + '.json')}")
        return 0
    name = opt.get("--name", "stage2-comparison.json")
    if a[0] == "table":
        print(table(json.loads((OUT / name).read_text())))
        return 0
    data = studies.run_all(OUT, budget=int(opt.get("--budget", 16)),
                           configs=opt["--configs"].split(",") if "--configs" in opt else None,
                           scenarios=opt["--scenarios"].split(",") if "--scenarios" in opt else None,
                           wide=opt.get("--wide", "0") not in ("0", "", "no"), name=name)
    print(table(data))
    print(f"\nwall time {data['wall_seconds']} s; results: {OUT / name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
