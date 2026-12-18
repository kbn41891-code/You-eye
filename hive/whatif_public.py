"""What If's public page: its own public Hugging Face Space, separate from the private hive app.

The creator (2026-12-13): "set up the address for the public on its own Hugging Face thing but I would also like all
of its work to have to be proven before they can even possibly add anything ... I need this thing to be tight."

What the page shows, and nothing else:
  Entity World       each entity's identity and ONLY its proven facts (reference values with their source, computed
                     results labelled as calculations, replicated physical results, the creator's approvals);
  Experiment Exchange proposals that two independent reviewers from different model families both passed, each
                     labelled "proposed - not proven"; their simulations labelled SIMULATED; physical results only
                     after screening; people's names never shown (a contributor number instead);
  Discovery Network  knowledge that changed because of an experiment, with the permanent chain behind it.
Unproven claims, unreviewed or failed proposals, quarantined or rejected submissions are never exported.
Before anything leaves, a leak check refuses keys, tokens, email addresses and phone numbers.

  python -m hive.whatif_public build      # writes the page to scratch and prints what it holds
  python -m hive.whatif_public deploy     # publishes to the public Space (free account only)
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPACE = "Kory9366/what-if"
LEAKS = {
    "a Hugging Face token": re.compile(r"\bhf_[A-Za-z0-9]{20,}"),
    "an API key": re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|gsk_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|"
                             r"ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|xox[abp]-[A-Za-z0-9-]{10,})"),
}


def _personal():
    from .entities import EMAIL, PHONE
    return {"an email address": EMAIL, "a phone number": PHONE}
SYSTEM_AUTHORS = ("entities.", "creator", "lab/constants.py")


class Leak(Exception):
    pass


def leak_check(obj) -> None:
    text = json.dumps(obj, ensure_ascii=False) if not isinstance(obj, str) else obj
    for what, rx in {**LEAKS, **_personal()}.items():
        m = rx.search(text)
        if m:
            raise Leak(f"refused: the page would publish {what} (at …{text[max(0, m.start() - 30):m.start()]}…)")


def contributor(by: str) -> str:
    """People are never named on the public page; the hive's own parts and models are."""
    by = str(by or "")
    if by.startswith(SYSTEM_AUTHORS) or re.match(r"^[a-z]+:[\w./~:-]+$", by):
        return by
    return "contributor " + hashlib.sha256(by.encode()).hexdigest()[:6]


def build(store: Path | None = None) -> dict:
    from . import entities as E
    from . import whatif_knowledge as K
    store = store or E.STORE
    ents, discoveries, withheld = [], [], 0
    for e in E.entities(store):
        if e["tampered"]:
            continue   # a record that failed its identity check is never shown
        fs = []
        for f in K.facts(e["id"], store=store):
            if f["kind"] not in K.KINDS or f["status"] != "current":
                continue
            try:
                leak_check(f)
            except Leak:
                withheld += 1   # one value that trips the check is left out; the rest of the page still goes
                continue
            fs.append(f)
        ents.append({"id": e["id"], "name": e["name"], "represents": e["represents"],
                     "parents": e["provenance"].get("parents") or [],
                     "facts": [{"id": f["id"], "field": f["field"], "text": f["text"], "kind": f["kind"],
                                "group": _group(f), "proof": _public_proof(f)} for f in fs]})
        for f in fs:
            if (f.get("links") or {}).get("experiment"):
                discoveries.append({"fact": f["id"], "entity": e["name"], "text": f["text"], "kind": f["kind"],
                                    "experiment": f["links"]["experiment"],
                                    "chain": {k: v for k, v in f["links"].items() if k != "by"},
                                    "by": [contributor(b) for b in f["links"].get("by") or []]})
    exps = []
    for x in E.experiments(store):
        r = x.get("review")
        if not (isinstance(r, dict) and r.get("passed") and r.get("version") == x["version"]) or not x.get("proposal"):
            continue   # unreviewed, failed, or changed since it was reviewed: not public
        exps.append({"id": x["id"], "kind": x["kind"], "status": E.PROPOSED, "entities": x["entities"],
                     "version": x["version"], "proposal": {k: v for k, v in x["proposal"].items()
                                                           if k != "missing_fields"},
                     "reviewed_by": [v["reviewer"] for v in r["verdicts"]],
                     "simulations": [{"label": s["label"], "solver": s["solver"], "outputs": s["outputs"],
                                      "assumptions": s.get("assumptions", [])} for s in x["simulations"]],
                     "physical_results": [{"by": contributor(ev["by"]), "observation": ev["observation"],
                                           "measurements": ev["measurements"], "conditions": ev.get("conditions", "")}
                                          for ev in x["evidence"] if ev.get("status") == "accepted"],
                     "replications": x["replications"], "knowledge_changes": x["links"]["knowledge_changes"],
                     "proposed_by": [contributor(b) for b in x["links"]["proposed_by"]],
                     "priority": x.get("priority")})
    out = {"built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "entities": ents, "experiments": exps,
           "discoveries": discoveries, "withheld": withheld,
           "rules": ["A proposed experiment is not a scientific fact, and a simulation is not a physical observation.",
                     "An entity's facts come only from sourced reference values, validated calculations, physical "
                     "results reproduced by at least two different people and checked by two independent reviewers, "
                     "or the creator's approval.",
                     "Proposals appear only after two independent reviewers from different model families pass them.",
                     "People's names, emails and phone numbers are never shown.",
                     "Sending in your own experiments and results is not open yet; it will open with the same checks."]}
    leak_check(out)
    return out


def _group(f: dict) -> str:
    h = f.get("heading") or ""
    if f["kind"] != "reference":
        return "Proven by the hive"
    if h.startswith("Experimental Properties"):
        return "Published properties"
    if h.startswith("Stability and Reactivity"):
        return "Published reactivity and reactions"
    return "Handbook values"


def _public_proof(f: dict) -> dict:
    p = f.get("proof") or {}
    if f["kind"] == "reference":
        return {"source": p.get("source"), "check": p.get("check", "")}
    if f["kind"] == "computed":
        return {k: p.get(k) for k in ("label", "solver", "params", "output", "computed", "unit", "equation")}
    if f["kind"] == "replicated":
        return {"experiment": p.get("experiment"), "independent_results": len(p.get("submitters") or []),
                "reviewers": sorted({v["reviewer"] for r in p.get("reviews") or [] for v in r["verdicts"]})}
    return {"approved_by": "creator"}


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>What If - entities, experiments, discoveries</title><style>
:root{--bg:#0f1115;--card:#171a21;--ink:#e8eaf0;--mute:#9aa3b2;--line:#262b36;--acc:#7cc4ff;--warn:#f5c26b;--ok:#7bd88f}
@media (prefers-color-scheme:light){:root{--bg:#f7f8fa;--card:#fff;--ink:#14171f;--mute:#5b6473;--line:#e3e6ec;--acc:#0a66c2;--warn:#9a6400;--ok:#1b7f3a}}
*{box-sizing:border-box}body{margin:0;font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink)}
header{padding:24px 20px 8px;max-width:880px;margin:auto}h1{margin:0 0 4px;font-size:26px}header p{margin:0;color:var(--mute)}
nav{display:flex;gap:8px;max-width:880px;margin:12px auto 0;padding:0 20px;flex-wrap:wrap}
nav button{border:1px solid var(--line);background:var(--card);color:var(--ink);padding:8px 14px;border-radius:999px;font:inherit;cursor:pointer}
nav button[aria-selected=true]{border-color:var(--acc);color:var(--acc)}
main{max-width:880px;margin:auto;padding:12px 20px 40px}.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;margin:12px 0}
.tag{display:inline-block;font-size:12px;padding:2px 8px;border-radius:999px;border:1px solid var(--line);color:var(--mute);margin-right:6px}
.proposed{color:var(--warn);border-color:var(--warn)}.sim{color:var(--acc);border-color:var(--acc)}.proven{color:var(--ok);border-color:var(--ok)}
ul{padding-left:20px}small,.mute{color:var(--mute)}.rules{font-size:14px;color:var(--mute)}details{margin:8px 0}summary{cursor:pointer;padding:6px 0}a{color:var(--acc)}h2{font-size:19px;margin:0 0 6px}h3{font-size:15px;margin:12px 0 4px}
</style></head><body><header><h1>What If</h1><p>Entities that represent matter and life, the experiments they propose, and only what has been proven.</p></header>
<nav role="tablist"><button data-t="world" aria-selected="true">Entity World</button><button data-t="exchange">Experiment Exchange</button><button data-t="network">Discovery Network</button></nav>
<main id="m"></main><footer style="max-width:880px;margin:auto;padding:0 20px 30px" class="rules" id="r"></footer>
<script id="data" type="application/json">__DATA__</script><script>
const D=JSON.parse(document.getElementById('data').textContent),m=document.getElementById('m');
const e=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const li=a=>(a&&a.length)?'<ul>'+a.map(x=>'<li>'+e(typeof x==='object'?JSON.stringify(x):x)+'</li>').join('')+'</ul>':'<p class="mute">none</p>';
const kind={reference:'published source',computed:'calculation (a model, not a measurement)',replicated:'reproduced by two people',creator:"approved by the creator"};
function world(){return D.entities.map(x=>{const g={};x.facts.forEach(f=>{(g[f.group]=g[f.group]||[]).push(f)});const ks=Object.keys(g);return `<div class="card"><h2>${e(x.name)}</h2><p class="mute">${e(x.represents)}</p>${x.parents.length?'<p><small>formed from '+e(x.parents.join(' + '))+'</small></p>':''}${ks.length?ks.map(k=>`<details><summary><b>${e(k)}</b> <span class="mute">(${g[k].length})</span></summary><ul>${g[k].map(f=>`<li>${e(f.text)} <span class="tag proven">${e(kind[f.kind])}</span><br><small>${e(f.proof.source||'')}${f.proof.check?' · <a href="'+e(f.proof.check)+'" target="_blank" rel="noopener">check it</a>':''}</small></li>`).join('')}</ul></details>`).join(''):'<p class="mute">Nothing proven yet, and no published reference data for this one. Claims stay off this page until they are proven.</p>'}</div>`}).join('')}
function exchange(){if(!D.experiments.length)return '<div class="card"><p>No proposal has passed independent review yet.</p></div>';return D.experiments.map(x=>{const p=x.proposal;return `<div class="card"><span class="tag proposed">proposed - not proven</span><span class="tag">#${x.id} · ${e(x.kind==='ai'?'AI proposal':'human proposal')} · v${x.version}</span><h2>${e(p.title)}</h2><p class="mute">${e((x.entities||[]).join(' + '))}</p>${p.reasoning?'<h3>Reasoning</h3><p>'+e(p.reasoning)+'</p>':''}${p.description?'<p>'+e(p.description)+'</p>':''}${p.expected_outcome?'<h3>Expected (a prediction)</h3><p>'+e(p.expected_outcome)+'</p>':''}${p.alternative_outcomes?'<h3>Alternative outcomes</h3>'+li(p.alternative_outcomes):''}${p.materials?'<h3>Materials</h3>'+li(p.materials):''}${p.conditions_and_measurements?'<h3>What to measure</h3>'+li(p.conditions_and_measurements):''}${p.unknowns_and_risks?'<h3>Unknowns and risks</h3>'+li(p.unknowns_and_risks):''}${x.simulations.length?'<h3><span class="tag sim">simulated</span>Model predictions</h3>'+li(x.simulations.map(s=>s.solver+': '+JSON.stringify(s.outputs))):''}<h3>Physical results</h3>${li(x.physical_results.map(r=>r.by+': '+r.observation))}<p><small>Reviewed by ${e(x.reviewed_by.join(', '))}. Replications: ${x.replications.length}.</small></p></div>`}).join('')}
function network(){if(!D.discoveries.length)return '<div class="card"><p>No knowledge has changed from an experiment yet. When it does, the full chain appears here: proposal, simulations, physical results, replications, and who was responsible.</p></div>';return D.discoveries.map(d=>`<div class="card"><span class="tag proven">${e(kind[d.kind])}</span><h2>${e(d.entity)}: ${e(d.text)}</h2><p><small>From experiment #${d.experiment}. Chain: ${e(JSON.stringify(d.chain))}. By: ${e(d.by.join(', '))}</small></p></div>`).join('')}
const T={world,exchange,network};function show(t){m.innerHTML=T[t]();document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-selected',b.dataset.t===t))}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>show(b.dataset.t));show('world');
document.getElementById('r').innerHTML=D.rules.map(x=>'<p>'+e(x)+'</p>').join('')+'<p>Updated '+e(D.built)+'. Free to use.</p>';
</script></body></html>
"""

README = """---
title: What If
emoji: 🔬
colorFrom: blue
colorTo: green
sdk: static
pinned: false
---
What If: entities that represent matter and life, the experiments they propose, and only what has been proven.
"""


def render(data: dict) -> str:
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    page = PAGE.replace("__DATA__", blob)
    leak_check(page)
    return page


def deploy(data: dict | None = None, *, api=None) -> dict:
    """Publish to the public Space. Refuses a billable account, and anything the leak check stops."""
    import io
    import os
    os.environ.setdefault("HF_TOKEN", "proxy-injected")   # the proxy supplies the real token
    from huggingface_hub import CommitOperationAdd, HfApi
    from storage.hf_backend import check_free_account
    data = data or build()
    page = render(data)
    api = api or HfApi()
    check_free_account(api)
    api.create_repo(SPACE, repo_type="space", space_sdk="static", private=False, exist_ok=True)
    ops = [CommitOperationAdd("index.html", io.BytesIO(page.encode())),
           CommitOperationAdd("README.md", io.BytesIO(README.encode()))]
    api.create_commit(SPACE, repo_type="space", operations=ops, commit_message=f"What If page {data['built']}")
    got = Path(api.hf_hub_download(SPACE, "index.html", repo_type="space", force_download=True)).read_text()
    if got != page:
        raise RuntimeError("verify failed: the Space does not serve what was sent")
    return {"space": SPACE, "url": f"https://huggingface.co/spaces/{SPACE}", "entities": len(data["entities"]),
            "facts": sum(len(x["facts"]) for x in data["entities"]), "experiments": len(data["experiments"]),
            "discoveries": len(data["discoveries"])}


def fingerprint(data: dict) -> str:
    return hashlib.sha256(json.dumps({k: v for k, v in data.items() if k != "built"}, sort_keys=True,
                                     ensure_ascii=False).encode()).hexdigest()[:16]


def publish_if_changed(*, state: Path | None = None, api=None, store: Path | None = None) -> dict:
    """The runner's step: rebuild the page and publish it only when what it shows has changed."""
    from . import entities as E
    state = state or (store or E.STORE) / "public" / "state.json"   # saved (top-level files are not)
    data = build(store)
    fp = fingerprint(data)
    last = json.loads(state.read_text()) if state.exists() else {}
    if last.get("fingerprint") == fp:
        return {"published": False, "why": "unchanged"}
    out = deploy(data, api=api)
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps({"fingerprint": fp, "published": data["built"], **out}, indent=1) + "\n")
    return {"published": True, **out}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m hive.whatif_public")
    ap.add_argument("cmd", choices=["build", "deploy"])
    a = ap.parse_args(argv)
    if a.cmd == "build":
        d = build()
        print(json.dumps({"entities": len(d["entities"]), "facts": sum(len(x["facts"]) for x in d["entities"]),
                          "experiments": len(d["experiments"]), "discoveries": len(d["discoveries"])}))
        out = ROOT / ".memory" / "whatif-public.html"
        out.parent.mkdir(exist_ok=True)
        out.write_text(render(d))
        print(f"page: {out}")
    else:
        print(json.dumps(deploy(), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
