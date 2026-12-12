"""Markdown experimental report. Every number traces to an input, a model and a check; nothing is presented as
measured unless it came from the experiment's `measured` block."""
from __future__ import annotations

from .engine import Result
from .models import MODELS

BANNER = ("> **SIMULATION ONLY - not physically validated.** Predictions below come from established models under "
          "the listed assumptions. They become evidence only when compared with a real measurement "
          "(see Verification).")


def _fmt(v: float) -> str:
    return f"{v:.4g}"


def render(spec: dict, res: Result, sweep_rows=None, opt=None, validation=None, review=None) -> str:
    L = [f"# Experiment: {spec.get('name', res.question)}", "", BANNER, ""]
    if spec.get("goal"):
        L += [f"**Question:** {spec['goal']}", ""]
    L += ["## Inputs", "", "| Input | Value | Std. unc. | Unit | Source |", "|---|---|---|---|---|"]
    for k, i in res.inputs.items():
        L.append(f"| {k} | {_fmt(i['value'])} | {_fmt(i['unc'])} | {i['given_unit']} | {i['source']} |")
    for k, v in res.text_inputs.items():
        L.append(f"| {k} | {v} | - | - | given |")
    if res.notes:
        L += ["", *[f"- Note: {n}" for n in res.notes]]

    L += ["", "## Models (competing hypotheses are all kept)", ""]
    for mr in res.models:
        m = MODELS[mr.model]
        tag = " **(preferred)**" if mr.model == res.best else ""
        L += [f"### {m.title}{tag}", "", f"- Equation: `{m.equations}`", f"- Source: {m.source}",
              f"- Assumptions: {'; '.join(m.assumptions)}"]
        if not mr.ran:
            L += [f"- **Not run.** " + (f"Missing inputs: {', '.join(mr.missing)}" if mr.missing else mr.error), ""]
            continue
        L += ["", "| Output | Prediction | Std. unc. (linear / Monte Carlo) | 95 % interval | Unit |",
              "|---|---|---|---|---|"]
        for o, d in mr.outputs.items():
            if "std" in d:
                L.append(f"| {o} | {_fmt(d['value'])} | {_fmt(d['std'])} / {_fmt(d['std_mc'])}"
                         f"{' (non-linear)' if d['nonlinear'] else ''} | {_fmt(d['p2_5'])} to {_fmt(d['p97_5'])} "
                         f"| {d['unit']} |")
            else:
                L.append(f"| {o} | {_fmt(d['value'])} | - | - | {d['unit']} |")
        L += ["", "Checks:"]
        for c in mr.checks:
            mark = {True: "PASS", False: "FAIL", None: "NOT CHECKABLE"}[c["ok"]]
            L.append(f"- [{mark}] ({c['kind']}) {c['name']}: {c['detail']}")
        main = next(iter(mr.outputs.values()))
        if main.get("shares"):
            shares = sorted(main["shares"].items(), key=lambda kv: -kv[1])
            L += ["", f"Sensitivity ({next(iter(mr.outputs))}): share of variance - "
                  + ", ".join(f"{k} {v * 100:.0f} %" for k, v in shares if v >= 0.005)]
        L.append("")

    if res.spread:
        L += ["## Model disagreement", ""]
        for o, s in res.spread.items():
            vals = ", ".join(f"{k} {_fmt(v)}" for k, v in s["by_model"].items())
            L.append(f"- {o}: {vals}; spread {s['relative'] * 100:.2f} %"
                     + (" - **larger than the input uncertainty: the choice of model matters here**"
                        if s["exceeds_uncertainty"] else " - within input uncertainty"))
        L.append("")

    if sweep_rows:
        keys = list(sweep_rows[0])
        L += ["## Alternative configurations", "", "| " + " | ".join(keys) + " |", "|" + "---|" * len(keys)]
        for r in sweep_rows:
            L.append("| " + " | ".join(_fmt(v) if isinstance(v, float) else str(v) for v in r.values()) + " |")
        L.append("")
    if opt:
        L += ["## Optimisation", "", f"- {opt['goal']} {opt['output']}: {opt['input']} = {_fmt(opt['optimum'])} "
              f"{opt['unit'] or ''} gives {_fmt(opt['value'])} (model {opt.get('model', '')}; golden-section search)",
              ""]

    L += ["## Missing experimental variables", ""]
    L += [f"- {v}" for v in res.missing_variables] or ["- none identified by the models' checks"]
    L += ["- anything outside the listed assumptions (e.g. wind, spin, temperature drift) is not modelled", ""]

    if validation:
        L += ["## Validation against measurement", "", "| Model | Output | Predicted | Measured | z | Verdict |",
              "|---|---|---|---|---|---|"]
        for v in validation:
            L.append(f"| {v['model']} | {v['output']} | {_fmt(v['predicted'])} ± {_fmt(v['pred_unc'])} | "
                     f"{_fmt(v['measured'])} ± {_fmt(v['meas_unc'])} | {v['z']:.2f} | {v['verdict']} |")
        L.append("")
    if review:
        L += ["## AI review (opinions, not evidence)", ""]
        for r in review:
            L += [f"**{r['reviewer']}** ({r['model']}):", "", r["text"].strip(), ""]

    L += ["## Verification procedure", ""]
    for i, step in enumerate(spec.get("verification") or [
            "Measure every input in the table with a stated uncertainty; replace handbook values with measured ones.",
            "Repeat the measurement of the predicted output at least 5 times; report mean and standard error.",
            "Record the result with `python -m lab validate <experiment> --measured name=value+-unc unit`.",
            "|z| < 2: consistent; 2-3: tension (re-check inputs); > 3: the model or the setup is wrong for this case.",
    ], 1):
        L.append(f"{i}. {step}")
    return "\n".join(L) + "\n"
