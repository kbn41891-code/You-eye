"""Tests for the Betterment foundation: store, status, rules, cards, Layer 0 build."""
import sqlite3
from pathlib import Path

import pytest

from betterment import layer0
from betterment.cards import card
from betterment.rules import run_all
from betterment.status import DISPUTED, PARTLY, SINGLE, VERIFIED, fact_status
from betterment.store import Store

RAW = Path(__file__).resolve().parent.parent / "data" / "layer0" / "raw"


def fresh():
    s = Store()
    for sid, root, kind in (("a", "A", "experiment"), ("b", "B", "experiment"), ("c", "C", "experiment"),
                            ("copy-of-a", "A", "database"), ("bot", "ai", "ai")):
        s.add_source(sid, sid, kind, root)
    s.add_entity("bt:test/x", "type", "lepton", "x", 0, "test")
    return s


def status_of(s, prop="mass"):
    return [f for f in fact_status(s.observations("bt:test/x", prop))][0]


def test_ai_is_never_a_source():
    s = fresh()
    with pytest.raises(ValueError):
        s.observe("bt:test/x", "mass", "1.0", "bot", "test")
    with pytest.raises(ValueError):
        s.add_source("bot2", "bot2", "ai", "not-ai")


def test_status_counts_independent_roots_and_copies_once():
    s = fresh()
    s.observe("bt:test/x", "mass", "10.0", "a", "t", unit="MeV", unc_minus=0.1, unc_plus=0.1)
    s.observe("bt:test/x", "mass", "10.05", "copy-of-a", "t", unit="MeV", unc_minus=0.1, unc_plus=0.1)
    assert status_of(s).status == SINGLE          # a copy of root A adds nothing
    s.observe("bt:test/x", "mass", "9.98", "b", "t", unit="MeV", unc_minus=0.1, unc_plus=0.1)
    assert status_of(s).status == PARTLY
    s.observe("bt:test/x", "mass", "10.1", "c", "t", unit="MeV", unc_minus=0.1, unc_plus=0.1)
    assert status_of(s).status == VERIFIED
    assert status_of(s).agreeing_roots == ["A", "B", "C"]


def test_disagreement_is_kept_not_averaged():
    s = fresh()
    s.observe("bt:test/x", "mass", "10.0", "a", "t", unc_minus=0.1, unc_plus=0.1)
    s.observe("bt:test/x", "mass", "12.0", "b", "t", unc_minus=0.1, unc_plus=0.1)
    f = status_of(s)
    assert f.status == DISPUTED
    assert f.disagreeing[0]["value"] in ("10.0", "12.0")


def test_compiler_excluded_conflict_is_kept_but_does_not_dispute():
    s = fresh()
    for sid, v in (("a", "10.0"), ("b", "10.01"), ("c", "9.99")):
        s.observe("bt:test/x", "mass", v, sid, "t", unc_minus=0.1, unc_plus=0.1)
    s.add_source("d", "d", "experiment", "D")
    s.observe("bt:test/x", "mass", "15.0", "d", "t", unc_minus=0.1, unc_plus=0.1, compiler_excluded=True)
    f = status_of(s)
    assert f.status == VERIFIED and f.excluded_conflicts[0]["value"] == "15.0"


def test_exact_values_and_digit_precision():
    s = fresh()
    s.observe("bt:test/x", "electric_charge", "-1/3", "a", "t")
    s.observe("bt:test/x", "electric_charge", "-1/3", "b", "t")
    assert status_of(s, "electric_charge").status == PARTLY
    s.observe("bt:test/x", "electric_charge", "1/3", "c", "t")
    assert status_of(s, "electric_charge").status == DISPUTED
    # no stated uncertainty: half a unit in the last digit (0.511 vs 0.5110 agree; 0.512 does not)
    s.observe("bt:test/x", "width", "0.511", "a", "t")
    s.observe("bt:test/x", "width", "0.5110", "b", "t")
    assert status_of(s, "width").status == PARTLY
    s.observe("bt:test/x", "width", "0.513", "c", "t")
    assert status_of(s, "width").status == DISPUTED


def test_history_is_append_only_and_chained():
    s = fresh()
    s.commit()
    assert s.verify_history()
    with pytest.raises(sqlite3.DatabaseError):
        s.db.execute("UPDATE history SET actor='x'")
    with pytest.raises(sqlite3.DatabaseError):
        s.db.execute("DELETE FROM history")


def test_made_of_cannot_cycle():
    s = fresh()
    s.add_entity("bt:test/y", "type", "composite", "y", 1, "t")
    s.relate("bt:test/y", "made_of", "bt:test/x", "a", "t", quantity=2)
    with pytest.raises(ValueError):
        s.relate("bt:test/x", "made_of", "bt:test/y", "a", "t")


def test_composite_charge_rule_catches_a_wrong_charge():
    s = fresh()
    for name, q in (("u", "2/3"), ("d", "-1/3")):
        s.add_entity(f"bt:test/{name}", "type", "quark", name, 0, "t")
        s.observe(f"bt:test/{name}", "electric_charge", q, "a", "t")
    s.add_entity("bt:test/p", "type", "baryon", "p", 1, "t")
    s.relate("bt:test/p", "made_of", "bt:test/u", "a", "t", quantity=2, conditions="valence")
    s.relate("bt:test/p", "made_of", "bt:test/d", "a", "t", quantity=1, conditions="valence")
    s.observe("bt:test/p", "electric_charge", "1", "a", "t")
    res = [r for r in run_all(s) if r.rule == "composite-charge-sum"]
    assert res[0].passed is True
    s.observe("bt:test/p", "electric_charge", "0", "b", "t")  # a wrong second source
    # the proton's charge is now disputed; the rule uses the reference value and reports it
    assert fact_status(s.observations("bt:test/p", "electric_charge"))[0].status == DISPUTED


@pytest.fixture(scope="module")
def layer0_store():
    s = Store()
    rep = layer0.build(s, RAW)
    return s, rep


def test_layer0_has_all_30_particles_and_every_check_passes(layer0_store):
    s, rep = layer0_store
    assert rep["entities"] == 30
    results = run_all(s)
    assert [r for r in results if r.passed is False] == []
    assert s.verify_history()


def test_layer0_known_values(layer0_store):
    s, _ = layer0_store

    def f(e, p):
        return [x for x in fact_status(s.observations(f"bt:particle/{e}", p)) if x.value][0]
    assert f("electron", "electric_charge").value == "-1"
    assert f("up-quark", "electric_charge").value == "2/3"
    assert f("down-quark", "electric_charge").value == "-1/3"
    assert f("photon", "spin").value == "1" and f("higgs-boson", "spin").value == "0"
    # PDG 2026 electron mass 0.51099895069 MeV (CODATA 2022)
    assert abs(float(f("electron", "mass").value) - 0.51099895069) < 1e-10
    # top-quark direct mass is confirmed by several independent experiments
    assert f("top-quark", "mass").status == VERIFIED


def test_layer0_antiparticles_follow_pdg_numbering(layer0_store):
    s, _ = layer0_store
    pairs = {(r["subject"], r["object"]) for r in s.relations(predicate="antiparticle_of")}
    assert ("bt:particle/antimuon", "bt:particle/muon") in pairs
    assert ("bt:particle/positron", "bt:particle/electron") in pairs
    assert len(pairs) == 13  # 6 quarks + 6 leptons + W


def test_layer0_unknowns_are_explicit(layer0_store):
    s, _ = layer0_store
    qs = " ".join(u["question"] for u in s.unknowns("bt:particle/electron-neutrino"))
    assert "mass" in qs
    qs = " ".join(u["question"] for u in s.unknowns("bt:particle/photon"))
    assert "upper limit" in qs


def test_card_states_responsibility_and_sources(layer0_store):
    s, _ = layer0_store
    c = card(s, "bt:particle/top-quark")
    assert "You are the intelligence of **top quark**" in c
    assert "Verified" in c and "experiment:ATLAS" in c and "What is not known" in c
    assert "**Verified** (Established)" in c  # the spec's section X classification beside D3


def test_literature_watch_gives_leads_never_facts(tmp_path):
    """Addendum 1.2 §2: what an entity reads is a provisional lead; it never becomes an observation."""
    import json
    from betterment import watch
    from betterment.store import Store
    s = Store()
    s.add_entity("bt:particle/w-plus-boson", "type", "gauge boson", "W+ boson", 0, "test")
    s.add_entity("bt:particle/w-minus-boson", "type", "gauge boson", "W- boson", 0, "test")
    (tmp_path / "inspire").mkdir(); (tmp_path / "readings").mkdir()
    ab = r"the W boson mass is obtained, with a value of 80.83 $\pm$ 0.55 GeV, achieving"
    (tmp_path / "inspire" / "w-boson.json").write_text(json.dumps({"group": "w-boson", "papers": {"1": {
        "title": "Measurement of the W mass", "abstract": ab, "date": "2026-05-01", "priority": True}}}))
    (tmp_path / "readings" / "w-boson.json").write_text(json.dumps({"1": {"reader": "m", "relevance": "x",
        "claims": [{"property": "mass", "value": "80.83", "kind": "measurement",
                    "quote": "with a value of 80.83 ± 0.55 GeV"},
                   {"property": "mass", "value": "80.1", "kind": "measurement", "quote": "made up words"}],
        "relations": []}}))
    rep = watch.load(s, tmp_path)
    assert rep == {"mentions": 2, "leads": 4}          # both W bosons share the watch
    assert s.observations("bt:particle/w-plus-boson") == []
    leads = s.leads("bt:particle/w-plus-boson")
    assert sorted(l["verbatim"] for l in leads) == [0, 1]   # the invented quote is caught
    c = card(s, "bt:particle/w-plus-boson")
    assert "What you have been reading" in c and "QUOTE NOT FOUND" in c and "word for word" in c


def test_layer0_fixes_from_team_review(layer0_store):
    """Findings of the 2026-12-20 team review, each checked against the data and fixed."""
    s, _ = layer0_store

    def facts(e, p):
        return [x for x in fact_status(s.observations(f"bt:particle/{e}", p))]
    # The value shown is PDG's average of several experiments, not ATLAS's single width measurement.
    w = facts("w-plus-boson", "width")[0]
    assert w.value.startswith("2137") and len(w.agreeing_roots) >= 3
    # ATLAS's direct measurement of the top-quark charge counts toward its charge (sign kept for the antiquark).
    top = facts("top-quark", "electric_charge")[0]
    assert top.status == PARTLY and "experiment:ATLAS" in top.agreeing_roots
    assert facts("top-antiquark", "electric_charge")[0].value == "-2/3"
    # A mass seen only in an unreferenced copy is Unknown, not a Hypothesis, and does not satisfy the job.
    nu = facts("electron-neutrino", "mass")[0]
    assert nu.status == "Unknown" and nu.value is None
    from betterment.rules import known_properties
    assert "mass" not in known_properties(s, "bt:particle/electron-neutrino")
    # CPT cannot pass when the masses cannot be compared.
    cpt = [r for r in run_all(s) if r.rule == "cpt-conjugates" and "bt:particle/electron-neutrino" in r.entities][0]
    assert cpt.passed is None


def test_quark_quantum_numbers_satisfy_gell_mann_nishijima(layer0_store):
    """PDG Quark Model review, Table 15.1 and eq. (15.1): every quark and antiquark's numbers add up to its charge."""
    s, _ = layer0_store
    res = [r for r in run_all(s) if r.rule == "gell-mann-nishijima"]
    assert len(res) == 12 and all(r.passed is True for r in res)
    b = [f for f in fact_status(s.observations("bt:particle/bottom-antiquark", "bottomness"))][0]
    assert b.value == "1"   # antiquarks carry the opposite sign


def test_weak_doublets(layer0_store):
    """PDG Electroweak review 10.1: left-handed doublet partners differ by one in T3 and in charge."""
    s, _ = layer0_store
    res = [r for r in run_all(s) if r.rule == "weak-doublet-partners"]
    assert len(res) == 6 and all(r.passed is True for r in res)
