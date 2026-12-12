"""Experiment engine: inputs with units and uncertainty -> competing models -> checks -> uncertainty -> report data.

    run(question_or_model, inputs)       every competing model, assumption/conservation/numerical checks,
                                         linear + Monte Carlo uncertainty, sensitivity shares, model spread,
                                         missing variables
    sweep(...)                           configuration exploration over one input
    optimize(...)                        design optimisation of one output over one input (golden section)
    compare(result, measured)            validation against a real measurement (z-score)

Inputs: {name: {"value": v, "unc": u, "unit": "cm", "source": "..."}} or {"material": "water", "property":
"density"} or {"constant": "g_n"} or a plain number (taken as exact and flagged as "no uncertainty given").
Text inputs (e.g. gas: CO2) are passed through.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field

from . import units
from .constants import CONSTANTS, MATERIALS
from .models import MODELS, POSITIVE_INPUTS, Check, Model, by_question
from .solvers import golden_max
from .uncertainty import Propagated, propagate

POSITIVE = {"length", "mass", "radius", "speed", "resistance", "capacitance", "density", "sphere_density",
            "fluid_density", "fluid_viscosity", "specific_heat", "conductivity", "h", "moles", "volume",
            "temperature", "t_initial", "t_ambient", "g", "drag_coefficient", "time", "v0"}


@dataclass
class Input:
    value: float
    unc: float
    source: str
    given_unit: str = ""
    flagged: str = ""   # e.g. "no uncertainty given"


@dataclass
class ModelResult:
    model: str
    title: str
    ran: bool
    missing: list[str] = field(default_factory=list)
    error: str = ""
    outputs: dict[str, dict] = field(default_factory=dict)  # name -> {value, unit, std, std_mc, p2_5, p97_5, ...}
    checks: list[dict] = field(default_factory=list)
    valid: bool = False   # every checkable assumption holds


@dataclass
class Result:
    question: str
    inputs: dict[str, dict]
    text_inputs: dict[str, str]
    models: list[ModelResult]
    best: str | None
    spread: dict[str, dict]           # output -> {values by model, relative spread, exceeds_uncertainty}
    missing_variables: list[str]
    notes: list[str]

    def as_dict(self) -> dict:
        return asdict(self)


def resolve_inputs(raw: dict) -> tuple[dict[str, Input], dict[str, str]]:
    out, text = {}, {}
    for name, spec in raw.items():
        if isinstance(spec, str):
            text[name] = spec
            continue
        if isinstance(spec, (int, float)):
            out[name] = Input(float(spec), 0.0, "given", flagged="no uncertainty given: treated as exact")
            continue
        if "constant" in spec:
            c = CONSTANTS[spec["constant"]]
            out[name] = Input(c.value, c.unc, c.source, c.unit)
            continue
        if "material" in spec:
            mat = spec["material"].lower()
            if mat not in MATERIALS or spec["property"] not in MATERIALS[mat]:
                raise KeyError(f"no handbook value for {spec['material']} {spec['property']}")
            v = MATERIALS[mat][spec["property"]]
            out[name] = Input(v.value, v.unc, f"{mat} {spec['property']}: {v.source}", v.unit)
            continue
        unc = spec.get("unc")
        flagged = "" if unc is not None else "no uncertainty given: treated as exact"
        out[name] = Input(float(spec["value"]), float(unc or 0.0), spec.get("source", "given"),
                          spec.get("unit", ""), flagged)
    return out, text


def _to_model_si(model: Model, inp: dict[str, Input]) -> tuple[dict[str, float], dict[str, float]]:
    vals, uncs = {}, {}
    for name, (si, _) in model.inputs.items():
        if name not in inp:
            continue
        i = inp[name]
        if i.given_unit and i.given_unit in units.UNITS and si in units.UNITS:
            vals[name], uncs[name] = units.to_si(i.value, i.unc, i.given_unit, si)
        else:
            vals[name], uncs[name] = i.value, i.unc
    return vals, uncs


def _models_for(target: str) -> list[Model]:
    if target in MODELS:
        return [MODELS[target]]
    ms = by_question(target)
    if not ms:
        raise KeyError(f"no model or question {target!r}; questions: {sorted({m.question for m in MODELS.values()})}")
    return ms


def run_model(m: Model, inp: dict[str, Input], text: dict[str, str], *, mc: bool = True) -> ModelResult:
    res = ModelResult(m.key, m.title, False)
    missing = [k for k in m.inputs if k not in inp]
    missing += [k for k in m.params.get("text_inputs", []) if k not in text]
    if missing:
        res.missing = missing
        return res
    vals, uncs = _to_model_si(m, inp)
    extra_vals = {}
    for k in m.params.get("also_needs", []):  # inputs used only by checks, converted like any other
        si = next((mm.inputs[k][0] for mm in MODELS.values() if k in mm.inputs), "")
        if k in inp:
            i = inp[k]
            extra_vals[k] = (units.to_si(i.value, i.unc, i.given_unit, si)[0]
                             if i.given_unit in units.UNITS and si in units.UNITS else i.value)
    fn = lambda x: m.compute({**x, **text})
    try:
        y = fn(vals)
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        res.error = f"{type(e).__name__}: {e}"
        return res
    res.ran = True
    numeric = m.cost == "numerical"
    if mc:
        prop = propagate(fn, vals, uncs, POSITIVE | POSITIVE_INPUTS, batch=50 if numeric else 400,
                         max_batches=6 if numeric else 25, std_rtol=0.06 if numeric else 0.015)
    else:
        prop = {}
    for o, unit in m.outputs.items():
        p: Propagated | None = prop.get(o)
        res.outputs[o] = {"value": y[o], "unit": unit} | ({
            "std": p.std_linear, "std_mc": p.std_mc, "p2_5": p.p2_5, "p97_5": p.p97_5, "samples": p.samples,
            "nonlinear": p.nonlinear, "shares": p.shares, "coefficients": p.coefficients,
            "mc_failures": p.failures} if p else {})
    try:
        checks = m.checks({**vals, **extra_vals, **text}, y)
    except (KeyError, ValueError, ZeroDivisionError) as e:
        checks = [Check("checks", None, f"could not evaluate: {type(e).__name__}: {e}", "numerical")]
    res.checks = [asdict(c) for c in checks]
    res.valid = all(c.ok is not False for c in checks)
    return res


def run(target: str, raw_inputs: dict, *, mc: bool = True) -> Result:
    inp, text = resolve_inputs(raw_inputs)
    models = _models_for(target)
    results = [run_model(m, inp, text, mc=mc) for m in models]
    ran = [r for r in results if r.ran]
    # best: valid models first; among them the one with the fewest idealisations (most inputs = most physics)
    valid = [r for r in ran if r.valid]
    pool = valid or ran
    best = max(pool, key=lambda r: (len(MODELS[r.model].inputs), r.model)).model if pool else None

    spread = {}
    if len(ran) > 1:
        common = set.intersection(*(set(r.outputs) for r in ran))
        for o in sorted(common):
            vals = {r.model: r.outputs[o]["value"] for r in ran}
            lo, hi = min(vals.values()), max(vals.values())
            ref = max(abs(hi), abs(lo), 1e-300)
            stds = [r.outputs[o].get("std_mc") or r.outputs[o].get("std") or 0 for r in ran]
            comb = math.sqrt(sum(s * s for s in stds))
            spread[o] = {"by_model": vals, "relative": (hi - lo) / ref,
                         "exceeds_uncertainty": (hi - lo) > 2 * comb}

    missing_vars = sorted({k for r in results for k in r.missing})
    for r in ran:
        for c in r.checks:
            if c["ok"] is None:
                missing_vars.append(f"{c['name']} ({r.model}): {c['detail']}")
    notes = [f"{k}: {i.flagged}" for k, i in inp.items() if i.flagged]
    notes += [f"{k}: handbook value, not a measurement of the actual sample" for k, i in inp.items()
              if "handbook" in i.source]
    question = models[0].question
    return Result(question, {k: asdict(v) for k, v in inp.items()}, text, results, best, spread,
                  list(dict.fromkeys(missing_vars)), notes)


def _set(raw: dict, name: str, value: float, unit: str | None) -> dict:
    new = dict(raw)
    old = raw.get(name)
    spec = dict(old) if isinstance(old, dict) else {}
    spec.pop("material", None), spec.pop("constant", None)
    spec.update({"value": value, "unc": spec.get("unc", 0.0) if "value" in spec else 0.0})
    if unit:
        spec["unit"] = unit
    new[name] = spec
    return new


def sweep(model: str, raw: dict, name: str, values: list[float], unit: str | None = None,
          outputs: list[str] | None = None) -> list[dict]:
    m = MODELS[model]
    inp, text = resolve_inputs(raw)
    rows = []
    for v in values:
        r = run_model(m, *resolve_inputs(_set(raw, name, v, unit)), mc=False)
        rows.append({name: v} | {o: r.outputs[o]["value"] for o in (outputs or m.outputs) if r.ran}
                    | {"valid": r.valid})
    return rows


def optimize(model: str, raw: dict, name: str, output: str, lo: float, hi: float, unit: str | None = None,
             goal: str = "max", tol: float = 1e-6) -> dict:
    """Find the input value that maximises (or minimises) an output; returns the optimum and the value there."""
    m = MODELS[model]
    sign = 1 if goal == "max" else -1

    def f(v):
        r = run_model(m, *resolve_inputs(_set(raw, name, v, unit)), mc=False)
        return sign * r.outputs[output]["value"]

    x, fx = golden_max(f, lo, hi, tol)
    return {"input": name, "unit": unit, "optimum": x, "output": output, "value": sign * fx, "goal": goal}


def compare(result: Result, measured: dict) -> list[dict]:
    """Validation: z = (prediction - measurement) / combined standard uncertainty, per output, best model."""
    out = []
    for mr in result.models:
        if not mr.ran:
            continue
        for name, spec in measured.items():
            if name not in mr.outputs:
                continue
            o = mr.outputs[name]
            si = MODELS[mr.model].outputs[name]
            mv, mu = (units.to_si(spec["value"], spec.get("unc", 0.0), spec["unit"], si)
                      if spec.get("unit") and spec["unit"] in units.UNITS and si in units.UNITS
                      else (spec["value"], spec.get("unc", 0.0)))
            pu = o.get("std_mc") or o.get("std") or 0.0
            comb = math.hypot(pu, mu)
            z = (o["value"] - mv) / comb if comb else float("inf") * (1 if o["value"] != mv else 0)
            verdict = ("consistent" if abs(z) < 2 else "tension" if abs(z) < 3 else "contradiction")
            out.append({"model": mr.model, "output": name, "predicted": o["value"], "pred_unc": pu, "measured": mv,
                        "meas_unc": mu, "z": z, "verdict": verdict, "model_valid": mr.valid,
                        "source": spec.get("source", "")})
    return out
