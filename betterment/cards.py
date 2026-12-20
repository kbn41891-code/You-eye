"""Each entity's intelligence: an instruction card generated from the store, plus on-demand reasoning.

Spec IV (individual entity intelligence), V (composition intelligence), XIII-2 (identity and
responsibility separate from the model that reasons), XVII-18 (no continuous compute).
Creator directive: each next part knows the steps that built the parts beneath it, so a
composite's card carries its constituents' summaries and build history.

The card is regenerated from the store every time; nothing in it is remembered.
"""
from __future__ import annotations

import json
from collections import Counter

from .rules import JOBS, RULES, run_all
from .status import fact_status

STATUS_MEANING = ("Verified = 3+ independent roots agree; Partly verified = 2; Single source = 1; "
                  "Disputed = sources disagree (all values kept); Unknown = no counting source has a value; "
                  "Hypothesis = a proposal, never a fact; "
                  "Bound only = only an upper or lower limit is known. In brackets, the specification's "
                  "classification (section X): Established = strong converging evidence (Verified); "
                  "Observed = directly measured, not yet confirmed three times; Disputed; Hypothesis; "
                  "Unknown = only a limit is known.")


def _round(v: str, s: float | None) -> str:
    """Round a value to the precision of its uncertainty (two significant digits of sigma)."""
    if s is None or s <= 0 or "/" in v:
        return v
    import math
    try:
        x = float(v)
    except ValueError:
        return v
    digits = max(0, 1 - int(math.floor(math.log10(s))))
    out = f"{x:.{digits}f}"
    return out if len(out) <= len(v) else v


def _fmt(v, unit, s):
    u = f" {unit}" if unit else ""
    if s is None:
        return f"{v}{u}"
    st = f"{s:.2g}"
    if "e" in st and 1e-3 <= s < 1e6:
        st = f"{float(st):f}".rstrip("0").rstrip(".")
    return f"{_round(v, s)} ± {st}{u}"


def summary_line(store, entity_id: str) -> str:
    e = store.entity(entity_id)
    facts = fact_status(store.observations(entity_id))
    parts = [f"{f.property}{'[' + f.conditions + ']' if f.conditions else ''}="
             f"{_fmt(f.value, f.unit, f.sigma) if f.value else 'bound only'} ({f.status}; {f.classification})" for f in facts]
    return f"{e['name']} ({entity_id}, {e['category']}): " + "; ".join(parts)


def _why_excluded(note: str) -> str:
    """The sentences of a PDG footnote that say why a result is left out, else its start."""
    import re
    sents = re.split(r"(?<=\.)\s+", note)
    why = [x for x in sents if re.search(r"not used|not included|exclud|ill-suited|supersed|not averaged|omitted", x, re.I)]
    return (" ".join(why) or note)[:250]


def card(store, entity_id: str, results=None, compact: bool = False) -> str:
    """compact=True drops the per-source list and the decay table (for reviewers with small
    input allowances); it never drops a status, a disagreement or an unknown."""
    e = store.entity(entity_id)
    if e is None:
        raise KeyError(entity_id)
    results = results if results is not None else run_all(store)
    facts = fact_status(store.observations(entity_id))
    L = [f"# {e['name']} — intelligence card", "",
         f"`{entity_id}` · kind: {e['kind']} · category: {e['category']} · layer {e['layer']}"
         + (f" · symbol {e['symbol']}" if e["symbol"] else ""), ""]
    if e["description"]:
        L += [e["description"], ""]

    L += ["## Your responsibility", "",
          f"You are the intelligence of **{e['name']}**. You are responsible for knowing everything relevant "
          "to yourself — not everything in existence.",
          "- State only the facts below, with their status. Never present a Hypothesis, a Single-source value "
          "or a Bound as established.",
          "- Anything not listed here is unknown to you: say so. Never fill a gap from memory.",
          "- Check what your connected entities report about you, and report any mismatch; never fix it silently.",
          "- Keep every disagreement; do not average it away.",
          "- Learn from every new paper that names you (see \"What you have been reading\"). What you read is a lead "
          "to verify, never a fact, until it is checked against its paper and counted like any other source.", ""]

    need = JOBS.get(e["category"], [])
    have = {f.property for f in facts if f.status != "Unknown"}
    L += ["## Job", "", f"Required on record for a {e['category']}: " + (", ".join(need) or "nothing defined yet")]
    missing = [p for p in need if p not in have]
    L += [f"Missing (no counted value or limit yet; each is listed under What is not known): {', '.join(missing)}"
          if missing else "Nothing missing.", ""]

    def table(title, rows):
        L.extend([title, "", "| Property | Conditions | Value | Status | Independent roots that agree | Notes |",
                  "|---|---|---|---|---|---|"])
        for f in rows:
            row(f)
        L.append("")

    def row(f):
        notes = []
        for d in f.disagreeing:
            notes.append(f"DISAGREES: {d['value']} ({', '.join(d['roots'])}; {d['locator'] or d['source']})")
        for lim in f.limits:
            notes.append(f"{lim['kind'].replace('_', ' ')}: {lim['value']} {lim['unit'] or ''} ({lim['source']})")
        for d in f.excluded_conflicts:
            pdg_note = (d.get("locator") or "").split(" — PDG note: ", 1)
            notes.append(f"EXCLUDED BY COMPILER, UNDER INVESTIGATION: {d['value']} ({', '.join(d['roots'])})"
                         + (f"; PDG's note: {_why_excluded(pdg_note[1])}" if len(pdg_note) > 1 else "; PDG gives no reason"))
        for n in f.noncounting_conflicts:
            why = (n.get("locator") or "").split(" — ", 1)
            notes.append(f"not counted, differs: {n['value']} ({n['source']}"
                         + (f"; {why[1].split(' — PDG note: ')[0]}" if len(why) > 1 else "") + ")")
        val = _fmt(f.value, f.unit, f.sigma) if f.value else (
            "; ".join(("< " if lim["kind"] == "upper_limit" else "> ") + f"{lim['value']} {lim['unit'] or ''}".strip()
                      for lim in f.limits[:1]) or "—")
        roots = ", ".join(f.agreeing_roots[:8]) + (f" (+{len(f.agreeing_roots) - 8} more)" if len(f.agreeing_roots) > 8 else "")
        L.append(f"| {f.property} | {f.conditions or '—'} | {val} | **{f.status}** ({f.classification}) | {roots or '—'} | {'; '.join(notes) or ''} |")

    L += ["## Properties", "", STATUS_MEANING, ""]
    core = [f for f in facts if not f.property.startswith("decay: ")]
    # A row with only uncounted copies is noise when the same property has a counted row (team review,
    # 2026-12-20: quark masses appeared "twice"). The copies are listed below the table instead.
    copies = [f for f in core if f.status == "Unknown"
              and any(g.property == f.property and g.status != "Unknown" for g in core)]
    core = [f for f in core if f not in copies]
    if compact and len(core) > 30:
        keep = [f for f in core if f.property in need or f.disagreeing or f.excluded_conflicts]
        rest = [f for f in core if f not in keep]
        table("### Core and measured properties", keep + rest[:25])
        L.append(f"(+{len(rest) - 25} more measured properties not shown in this compact card)\n")
    else:
        table("### Core and measured properties", core)
    for f in copies:
        L.append(f"Not counted ({f.property}, {f.conditions or 'no condition'}): "
                 + "; ".join(f"{n['value']} from {n['source']}" for n in f.noncounting_conflicts)
                 + ". Copies of a source that is read directly.")
    if copies:
        L.append("")
    decays = [f for f in facts if f.property.startswith("decay: ")]
    if decays and compact:
        st = Counter(f.status for f in decays)
        L += [f"### Decay modes: {len(decays)} on record ({dict(st)}); full table in the full card", ""]
    elif decays:
        table(f"### Decay modes ({len(decays)}; products are linked once their layer is built)", decays)

    if compact:
        L += ["## Sources behind each value", "", "(omitted in the compact card)", ""]
    L += [] if compact else ["## Sources behind each value", ""]
    from .status import agree as _agree
    refs = {(f.property, f.conditions): f for f in facts}
    hidden = 0
    for o in ([] if compact else store.observations(entity_id)):
        if o["value_kind"] == "value":
            f = refs.get((o["property"], o["conditions"]))
            ref = {"value_text": f.value, "unc_minus": f.sigma, "unc_plus": f.sigma} if f and f.value else None
            if not o["counts_toward_status"] and (ref is None or _agree(o, ref)):
                hidden += 1  # superseded or non-counting and in agreement: kept in the store, not listed
                continue
            roots = json.loads(o["roots"]) if o["roots"] else [o["root"]]
            flag = "" if o["counts_toward_status"] else " (shown, does not count)"
            L.append(f"- {o['property']}: {o['value_text']} {o['unit'] or ''} — {o['source_name']}"
                     f"{', ' + o['locator'] if o['locator'] else ''}; roots: {', '.join(roots)}{flag}")
    if hidden:
        L.append(f"- (+{hidden} superseded or non-counting values that agree, kept in the store)")
    if not compact:
        L.append("")

    rels = store.relations(subject=entity_id) + store.relations(obj=entity_id)
    if rels:
        L += ["## Relationships", ""]
        for r in rels:
            q = f" ×{r['quantity']:g}" if r["quantity"] else ""
            cond = f" [{r['conditions']}]" if r["conditions"] else ""
            L.append(f"- `{r['subject']}` **{r['predicate']}**{q}{cond} `{r['object']}` (source: {r['source_id']})")
        L.append("")

    parts = store.relations(subject=entity_id, predicate="made_of")
    if parts:
        L += ["## What you are built from (their own cards, summarised)", ""]
        for obj in dict.fromkeys(r["object"] for r in parts):
            L.append(f"- {summary_line(store, obj)}")
            built = Counter(h["action"] for h in store.history(obj))
            L.append(f"  - how it was built: {dict(built)}")
        L.append("")

    mine = [r for r in results if entity_id in r.entities]
    if mine:
        rule_text = {r.id: r for r in RULES}
        L += ["## Checks you must satisfy (re-run from scratch)", ""]
        for r in mine:
            mark = {True: "PASS", False: "FAIL", None: "NOT EVALUATED"}[r.passed]
            L.append(f"- **{mark}** `{r.rule}` — {rule_text[r.rule].statement} → {r.detail}"
                     + (f" (inputs disputed: {', '.join(r.inputs_disputed)})" if r.inputs_disputed else ""))
            L.append(f"  - physics: {rule_text[r.rule].citation}")
        L.append("")

    ments = store.mentions(entity_id)
    L += ["## What you have been reading (literature watch)", ""]
    if ments:
        leads = store.leads(entity_id)
        read = [m for m in ments if m["read_by"]]
        L.append(f"{len(ments)} papers that name you (INSPIRE-HEP, since {min(m['date'] or '9' for m in ments)}); "
                 f"{len(read)} read so far, {sum(1 for m in ments if m['priority'])} about your properties by title. "
                 "Notes below are leads to verify, not facts; \"word for word\" means the quoted words were found in "
                 "the abstract.")
        cl = [l for l in leads if l["kind"] == "claim"]
        rel = [l for l in leads if l["kind"] == "relation"]
        lim = 6 if compact else 25
        def ref(l):
            return f"arXiv:{l['arxiv']}" if l["arxiv"] else (f"doi:{l['doi']}" if l["doi"] else f"INSPIRE {l['record_id']}")
        if cl:
            L += ["", f"### Values and limits reported about you ({len(cl)})", ""]
            for l in cl[:lim]:
                d = json.loads(l["detail"])
                L.append(f"- {'**DIFFERS from your record** · ' if l['differs'] else ''}{d.get('property', '?')} "
                         f"({d.get('kind', '?')}): \"{d.get('quote', '')[:200]}\" "
                         f"[{'word for word' if l['verbatim'] else 'QUOTE NOT FOUND, unreliable'}] — {l['title'][:90]} "
                         f"({l['date']}, {ref(l)})")
        if rel:
            L += ["", f"### Relationships reported ({len(rel)})", ""]
            for l in rel[:lim]:
                d = json.loads(l["detail"])
                L.append(f"- {d.get('relation', '?')} {d.get('other', '')} "
                         f"({'word for word' if l['verbatim'] else 'quote not found'}) — {l['title'][:90]} ({ref(l)})")
        if not compact:
            L += ["", "### Latest papers that name you", ""]
            for m in ments[:10]:
                L.append(f"- {m['date']} · {m['title'][:120]}" + (f" — {m['relevance']}" if m["relevance"] else ""))
    else:
        L.append("- No literature watch has run for you yet.")
    L.append("")

    unk = store.unknowns(entity_id)
    L += ["## What is not known", ""]
    if unk:
        for u in unk:
            L.append(f"- {u['question']}" + (f" — would be resolved by: {u['would_resolve']}" if u["would_resolve"] else ""))
            for h in json.loads(u["hypotheses"]):
                L.append(f"  - hypothesis (not a fact) from {h['proposer']}: {h['text']}")
    else:
        L.append("- No unknowns recorded yet. That is itself unverified: reviewers should look for gaps.")
    L.append("")

    hist = store.history(entity_id)
    L += ["## How you were built", "", f"{len(hist)} recorded steps. First: {hist[0]['time']} by {hist[0]['actor']}." if hist else "No history.", ""]
    for actor, n in Counter(h["actor"] for h in hist).items():
        L.append(f"- {actor}: {n} steps")
    L.append("")
    return "\n".join(L)


def consult(store, entity_id: str, question: str, member: str) -> dict:
    """Ask a team model to reason *as* this entity, using only its card. The answer is logged in
    history; it is never stored as an observation (an AI is never a source)."""
    from team.members import ask  # the build team's connections
    prompt = (card(store, entity_id) + "\n\n---\nAnswer as this entity, using only the card above. "
              "If the card does not establish the answer, say it is unknown.\n\nQuestion: " + question)
    r = ask(member, prompt, max_tokens=1500)
    store.log(member, "consult", entity_id, {"question": question, "answer": r["text"], "error": r["error"]})
    store.commit()
    return r
