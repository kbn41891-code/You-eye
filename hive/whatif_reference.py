"""Sourced reference data for What If's entities: what is already known, word for word, with its source.

The creator (2026-12-13): "The system is taking into consideration all known properties of said materials or organisms
right" and "knowing every fact about it and every reaction it has in combination with any other organism or material".
Today an entity knows only what is in the knowledge repository. This imports what published databases already hold,
so every entity starts with it - without any AI retyping, summarising or "improving" a value:

  PubChem (US National Library of Medicine, free, public): each compound's Experimental Properties (boiling point,
  density, solubility, ...) and Stability and Reactivity (reactivity profile, air and water reactions, and the
  reaction records with other chemicals), each value kept exactly as published with the database it came from and a
  link to check it.

Only substances with a PubChem compound record are covered (water, copper, iron, oxygen, hydrogen). Mixtures (mud,
rock), forces and energy (electricity, magnetism, heat) and living things (cells, plants, organisms) have no such
record: they say so instead of borrowing someone else's values. Different sources sometimes disagree (212 F, 100 C,
99.974 C); every one is kept with its source rather than one picked.

Writer: Claude sessions run the import (python -m hive.whatif_reference import) and commit lab/reference/pubchem/;
the runner only reads it.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "lab" / "reference" / "pubchem"
API = "https://pubchem.ncbi.nlm.nih.gov/rest"
COMPOUNDS = {"water": "water", "copper": "copper", "iron": "iron", "oxygen": "oxygen", "hydrogen": "hydrogen"}
SECTIONS = ("Experimental Properties", "Stability and Reactivity")
SKIP = ("Kovats Retention Index", "LogP")   # laboratory method data, not properties a person would ask about


def _get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "youeye-whatif/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def _value(info: dict) -> str:
    v = info.get("Value") or {}
    parts = [m.get("String", "") for m in v.get("StringWithMarkup") or []]
    if not parts and v.get("Number") is not None:
        parts = [" ".join(str(n) for n in v["Number"]) + (f" {v['Unit']}" if v.get("Unit") else "")]
    return " ".join(p.strip() for p in parts if p and p.strip())


META = ("Modified Date", "Create Date", "CSL No")


def _reactions(infos: list[dict], refs: dict, cid: int) -> list[dict]:
    """The Chemical Safety Library lists each reaction as several fields (reactants, warning, hazard class, where the
    report came from). Put each back together; keep only reports with a published reference - a report marked
    'User-Reported' has not been checked by anyone, so it is left out."""
    out, cur = [], None
    for info in infos + [{"Name": "CSL No"}]:
        if info.get("Name") == "CSL No":
            if cur and cur.get("Reactants/Reagents") and cur.get("Reference Source", "").lower().replace("-", " ").strip() != "user reported":
                ref = refs.get(cur["_ref"]) or {}
                out.append({"heading": "Stability and Reactivity / Reactions with other substances",
                            "value": f"{cur['Reactants/Reagents']}: {cur.get('Warning Message', '')}"
                                     + (f" (hazard: {cur['GHS Category']})" if cur.get("GHS Category") else "")
                                     + (f" [{cur['DOI Link']}]" if cur.get("DOI Link") else ""),
                            "source": f"{ref.get('SourceName') or 'Chemical Safety Library'}, "
                                      f"reported by {cur.get('Reference Source')}",
                            "source_record": cur.get("_url", ""),
                            "check": cur.get("_url") or f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}"})
            if info.get("Value") is None and "ReferenceNumber" not in info:
                break
            cur = {"_ref": info.get("ReferenceNumber"), "_url": info.get("URL", "")}
        elif cur is not None:
            cur[info.get("Name", "")] = _value(info)
    return out


def parse(record: dict, cid: int) -> list[dict]:
    """Every value under the wanted sections, exactly as published, with its source database and a link."""
    refs = {r.get("ReferenceNumber"): r for r in record.get("Reference") or []}
    out = []

    def walk(sec, path):
        h = sec.get("TOCHeading")
        path = path + [h] if h else path
        top = next((i for i, x in enumerate(path) if x in SECTIONS), None)
        if top is not None and not any(s in path for s in SKIP):
            shown = path[top:]
            infos = sec.get("Information") or []
            if any(i.get("Name") == "CSL No" for i in infos):
                out.extend(_reactions(infos, refs, cid))
                infos = []
            for info in infos:
                text = _value(info)
                if not text or info.get("Name") in META:
                    continue
                ref = refs.get(info.get("ReferenceNumber")) or {}
                out.append({"heading": " / ".join(shown), "value": text[:1500],
                            "source": ref.get("SourceName") or "PubChem",
                            "source_record": ref.get("URL") or "",
                            "check": f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}#section="
                                     + urllib.parse.quote(shown[-1].replace(" ", "-"))})
        for s in sec.get("Section") or []:
            walk(s, path)

    for s in record.get("Section") or []:
        walk(s, [])
    return out


def import_one(subject: str, *, get=_get, out_dir: Path = DIR) -> dict:
    name = COMPOUNDS[subject]
    cid = get(f"{API}/pug/compound/name/{urllib.parse.quote(name)}/cids/JSON")["IdentifierList"]["CID"][0]
    record = get(f"{API}/pug_view/data/compound/{cid}/JSON")["Record"]
    rows = parse(record, cid)
    data = {"subject": subject, "database": "PubChem (US National Library of Medicine)", "cid": cid,
            "title": record.get("RecordTitle"), "fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "page": f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}", "values": rows}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{subject}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    return {"subject": subject, "cid": cid, "values": len(rows)}


def load(subject: str, *, dir_: Path = DIR) -> dict | None:
    p = dir_ / f"{subject}.json"
    return json.loads(p.read_text()) if p.exists() else None


def facts(subject: str, *, dir_: Path = DIR) -> list[dict]:
    """The imported values as reference facts for the knowledge repository (hive/whatif_knowledge.py)."""
    d = load(subject, dir_=dir_)
    if not d:
        return []
    return [{"id": f"pubchem:{d['cid']}:{i + 1}", "subject": subject, "field": "knowledge", "kind": "reference",
             "heading": v["heading"], "text": f"{v['heading'].split(' / ')[-1]}: {v['value']}",
             "proof": {"source": f"{v['source']}, via PubChem compound {d['cid']} (fetched {d['fetched'][:10]})",
                       "check": v["check"], "source_record": v["source_record"]},
             "links": {"by": ["PubChem"]}, "status": "current"} for i, v in enumerate(d["values"])]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m hive.whatif_reference")
    ap.add_argument("cmd", choices=["import", "show"])
    ap.add_argument("subjects", nargs="*")
    a = ap.parse_args(argv)
    subs = a.subjects or list(COMPOUNDS)
    if a.cmd == "import":
        for s in subs:
            print(json.dumps(import_one(s)))
            time.sleep(1)   # PubChem asks for at most 5 requests a second
    else:
        for s in subs:
            d = load(s)
            print(s, "none" if not d else f"{len(d['values'])} values from PubChem compound {d['cid']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
