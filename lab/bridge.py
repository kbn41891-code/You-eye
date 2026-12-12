"""What-If -> lab: when a What-If question maps onto a lab question, run every competing lab model with its
assumption, conservation and convergence checks, so the What-If report shows where the quick textbook formula
stops matching reality (large swing angles, air drag, non-ideal gases) and what is still missing.

Only parameters the What-If parse actually extracted are used. Nothing is invented: a model whose inputs are
missing is reported as "not run: needs ...", which becomes the list of variables worth measuring.
"""
from __future__ import annotations

import math

from . import engine


def _f(p, k):
    v = p.get(k)
    return None if v is None else float(v)


def _air(raw: dict) -> None:
    raw.setdefault("fluid_density", {"material": "air", "property": "density"})
    raw.setdefault("fluid_viscosity", {"material": "air", "property": "viscosity"})


def to_lab(solver: str, p: dict) -> tuple[str, dict] | None:
    g = {"constant": "g_n"} if p.get("g") is None else _f(p, "g")
    if solver == "pendulum" and p.get("L") is not None:
        amp = _f(p, "amplitude_deg") if p.get("amplitude_deg") is not None else None
        raw = {"length": _f(p, "L"), "g": g}
        if amp is not None:
            raw["amplitude"] = {"value": amp, "unc": 0.0, "unit": "deg"}
        return "pendulum_period", raw
    if solver == "projectile" and p.get("v0") is not None and p.get("angle_deg") is not None:
        raw = {"speed": _f(p, "v0"), "angle": {"value": _f(p, "angle_deg"), "unc": 0.0, "unit": "deg"},
               "height": _f(p, "h0") or 0.0, "g": g}
        if p.get("m") is not None:
            raw["mass"] = _f(p, "m")
        if p.get("radius") is not None or p.get("diameter") is not None:
            raw["radius"] = _f(p, "radius") if p.get("radius") is not None else _f(p, "diameter") / 2
        raw["drag_coefficient"] = {"value": _f(p, "Cd") or 0.47, "unc": 0.05,
                                   "source": "given" if p.get("Cd") else "smooth sphere Cd ~0.47 (assumed)"}
        _air(raw)
        return "projectile", raw
    if solver == "ideal_gas" and all(p.get(k) is not None for k in ("n", "V", "T")):
        raw = {"moles": _f(p, "n"), "volume": _f(p, "V"), "temperature": _f(p, "T")}
        if p.get("gas"):
            raw["gas"] = str(p["gas"])
        return "gas_pressure", raw
    return None


def check(parsed: dict) -> dict | None:
    m = to_lab(parsed.get("solver") or "", parsed.get("params") or {})
    if not m:
        return None
    question, raw = m
    try:
        res = engine.run(question, raw, mc=True)
    except Exception as e:  # noqa: BLE001 - reported, the What-If still answers
        return {"error": f"{type(e).__name__}: {e}"}
    out = {"question": question, "best": res.best, "models": [], "missing": res.missing_variables,
           "notes": res.notes}
    for mr in res.models:
        out["models"].append({"model": mr.model, "title": mr.title, "ran": mr.ran, "needs": mr.missing,
                              "outputs": {k: {"value": v["value"], "unit": v["unit"], "std": v.get("std_mc")}
                                          for k, v in mr.outputs.items()},
                              "checks": mr.checks, "valid": mr.valid})
    return out


def render(lab: dict) -> list[str]:
    L = ["## Lab check: competing models and their limits", ""]
    if lab.get("error"):
        return L + [f"(lab check failed: {lab['error']})", ""]
    for m in lab["models"]:
        star = " (preferred)" if m["model"] == lab["best"] else ""
        if not m["ran"]:
            L.append(f"- **{m['title']}**: not run, needs {', '.join(m['needs'])}")
            continue
        outs = "; ".join(f"{k} {v['value']:.4g} {v['unit']}" + (f" ± {v['std']:.2g}" if v.get("std") else "")
                         for k, v in m["outputs"].items())
        L.append(f"- **{m['title']}**{star}: {outs}")
        for c in m["checks"]:
            mark = {True: "✅", False: "⚠️", None: "❔"}[c["ok"]]
            L.append(f"  - {mark} {c['name']}: {c['detail']}")
    if lab["missing"]:
        L += ["", "Worth measuring or stating: " + "; ".join(lab["missing"])]
    return L + [""]
