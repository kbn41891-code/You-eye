"""Fetch NIST CODATA constants and Wikidata particle statements; save them unchanged.

CODATA: NIST, "Fundamental Physical Constants", CODATA recommended values (current
adjustment), https://physics.nist.gov/cuu/Constants/Table/allascii.txt (public domain, NIST).
Wikidata: https://query.wikidata.org (CC0). Every statement is saved with the references it
cites ("stated in", "reference URL"), so copies can be traced to their original.

Usage: python3 -m betterment.sources.other_fetch data/layer0/raw
"""
from __future__ import annotations

import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

UA = {"User-Agent": "betterment-research/0.1 (research bot)"}
CODATA_URL = "https://physics.nist.gov/cuu/Constants/Table/allascii.txt"
CODATA_WANTED = [
    "electron mass energy equivalent in MeV", "muon mass energy equivalent in MeV",
    "tau mass energy equivalent in MeV", "elementary charge", "electron mass",
    "muon mass", "tau mass", "W to Z mass ratio",
]

# English labels tried for each PDG name (first one that resolves wins; all are saved).
WIKIDATA_LABELS = {
    "u": ["up quark"], "d": ["down quark"], "c": ["charm quark"], "s": ["strange quark"],
    "t": ["top quark"], "b": ["bottom quark"],
    "e-": ["electron"], "mu-": ["muon"], "tau-": ["tau", "tau lepton"],
    "nu_e": ["electron neutrino"], "nu_mu": ["muon neutrino"], "nu_tau": ["tau neutrino"],
    "gamma": ["photon"], "g": ["gluon"], "W+": ["W boson"], "W-": ["W boson"], "Z0": ["Z boson"],
    "H0": ["Higgs boson"],
    "ubar": ["up antiquark"], "dbar": ["down antiquark"], "cbar": ["charm antiquark"],
    "sbar": ["strange antiquark"], "tbar": ["top antiquark"], "bbar": ["bottom antiquark"],
    "e+": ["positron"], "mu+": ["antimuon"], "tau+": ["antitau"],
    "nubar_e": ["electron antineutrino"], "nubar_mu": ["muon antineutrino"], "nubar_tau": ["tau antineutrino"],
}
WIKIDATA_PROPS = {"P2067": "mass", "P2200": "electric_charge", "P1122": "spin", "P2645": "mean_lifetime"}


def _get(url: str, accept: str = "*/*") -> bytes:
    req = urllib.request.Request(url, headers={**UA, "Accept": accept})
    with urllib.request.urlopen(req, timeout=120) as f:
        return f.read()


def fetch_codata() -> dict:
    text = _get(CODATA_URL).decode("utf-8", "replace")
    header = "\n".join(text.splitlines()[:12])
    rows = {}
    for line in text.splitlines():
        name = line[:60].strip()
        if name in CODATA_WANTED:
            rest = line[60:]
            parts = re.split(r"\s{2,}", rest.strip())
            rows[name] = {"raw_line": line, "value": parts[0].replace(" ", ""),
                          "uncertainty": parts[1].replace(" ", "") if len(parts) > 1 else None,
                          "unit": parts[2] if len(parts) > 2 else ""}
    return {"source": "NIST CODATA recommended values", "url": CODATA_URL, "header": header, "quantities": rows}


def _api(**params) -> dict:
    """Polite: one call every 2 s; on 429 wait as long as Wikidata asks (Retry-After), up to 8 tries."""
    import time
    import urllib.error
    params = {**params, "format": "json", "maxlag": "5"}
    url = "https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode(params)
    for attempt in range(8):
        time.sleep(2)
        try:
            return json.loads(_get(url, "application/json"))
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 7:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 60) + 5)


def _amount(dv: dict) -> dict:
    v = dv["value"]
    return {"amount": v["amount"], "unit": v.get("unit", "1").rsplit("/", 1)[-1],
            "lower": v.get("lowerBound"), "upper": v.get("upperBound")}


def fetch_wikidata() -> dict:
    """Uses the Wikidata entity API (the SPARQL service may be throttled during outages)."""
    labels = sorted({l for ls in WIKIDATA_LABELS.values() for l in ls})
    by_label: dict[str, list] = {}
    for label in labels:
        res = _api(action="wbsearchentities", search=label, language="en", type="item", limit=5)
        exact = [r for r in res.get("search", []) if r.get("label", "").lower() == label.lower()]
        by_label[label] = [{"item": r["id"], "description": r.get("description")} for r in exact]
    qids = sorted({e["item"] for es in by_label.values() for e in es})
    entities: dict = {}
    for i in range(0, len(qids), 50):
        entities.update(_api(action="wbgetentities", ids="|".join(qids[i:i + 50]),
                             props="claims|labels|descriptions", languages="en")["entities"])
    statements, cited = [], set()
    for qid, ent in entities.items():
        for pid, name in WIKIDATA_PROPS.items():
            for c in ent.get("claims", {}).get(pid, []):
                snak = c["mainsnak"]
                if snak.get("snaktype") != "value":
                    continue
                refs = []
                for r in c.get("references", []):
                    sn = r.get("snaks", {})
                    stated = [x["datavalue"]["value"]["id"] for x in sn.get("P248", []) if "datavalue" in x]
                    urls = [x["datavalue"]["value"] for x in sn.get("P854", []) if "datavalue" in x]
                    refs.append({"stated_in": stated[0] if stated else None, "url": urls[0] if urls else None})
                    cited.update(stated)
                statements.append({"item": qid, "property": name, "rank": c.get("rank"),
                                   "statement_id": c.get("id"), **_amount(snak["datavalue"]), "references": refs})
    units = sorted({s["unit"] for s in statements if s["unit"] != "1"})
    names = {}
    for chunk in [sorted(cited | set(units))[i:i + 50] for i in range(0, len(cited | set(units)), 50)]:
        for q, e in _api(action="wbgetentities", ids="|".join(chunk), props="labels", languages="en")["entities"].items():
            names[q] = e.get("labels", {}).get("en", {}).get("value")
    for s in statements:
        s["unit_label"] = names.get(s["unit"], "dimensionless" if s["unit"] == "1" else None)
        for r in s["references"]:
            r["stated_in_label"] = names.get(r["stated_in"])
    item_labels = {q: e.get("labels", {}).get("en", {}).get("value") for q, e in entities.items()}
    return {"source": "Wikidata", "url": "https://www.wikidata.org/w/api.php", "license": "CC0",
            "labels": WIKIDATA_LABELS, "items_by_label": by_label, "item_labels": item_labels,
            "statements": statements}


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    c = fetch_codata()
    (out / "codata.json").write_text(json.dumps(c, indent=1, sort_keys=True))
    print("CODATA:", len(c["quantities"]), "quantities")
    w = fetch_wikidata()
    (out / "wikidata.json").write_text(json.dumps(w, indent=1, sort_keys=True))
    print("Wikidata:", len(w["items_by_label"]), "labels,", len(w["statements"]), "statements")
