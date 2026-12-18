"""What If's proof gate (creator, 2026-12-13: "all of its work has to be proven before they can even possibly add
anything ... I need this thing to be tight") and the three separate systems: entities (intelligence network),
experiments (proposals, simulations, physical results), knowledge repositories (facts, only through a proof)."""
import json
from pathlib import Path

import pytest

from hive import entities as E
from hive import whatif_knowledge as K
from hive import whatif_public as P
from hive.providers import ScriptedProvider

PROPOSAL = {"title": "Mud flow vs water content", "entities": ["Water", "Mud"], "interaction": "add water in steps",
            "reasoning": "more water lowers cohesion", "expected_outcome": "flow time drops",
            "alternative_outcomes": ["clay mud thickens first"], "materials": ["soil", "water", "cup"],
            "conditions_and_measurements": ["water content %", "time to flow 10 cm"],
            "cost_and_difficulty": "low cost, easy at home", "applications": ["drainage"],
            "unknowns_and_risks": ["soil type matters"], "missing_fields": []}
CLAIM = "Garden mud with 40 percent water flows 10 cm in about 3 seconds on a 30 degree slope"


@pytest.fixture
def store(tmp_path):
    E.seed(tmp_path)
    return tmp_path


def judge(name, verdict="supports"):
    def script(role, system, user):
        if "independent reviewer of a proposed" in system:
            return json.dumps({"verdict": verdict, "problems": [] if verdict == "pass" else ["unsafe heating"]})
        return json.dumps({"verdict": verdict, "why": "scripted"})
    return (name, ScriptedProvider(name, script))


TWO = lambda v="supports": [judge("groq:openai/gpt-oss-120b", v), judge("groq:qwen/qwen3.8-27b", v)]  # noqa: E731


def an_experiment(store, by="entities.talk"):
    return E.save_experiment({"kind": "ai", "entities": ["water", "mud"], "proposal": dict(PROPOSAL), "by": by,
                              "at": "t"}, store=store)


GOOD = "At 40 percent water the mud flowed ten centimetres in three seconds on our thirty degree board"


# ---- the knowledge repository ----------------------------------------------------------------------------------

def test_sourced_reference_values_are_known_and_nothing_is_invented(store):
    w = K.facts("water", store=store)
    assert any(f["id"] == "ref:water:density" and "998.2" in f["text"] and "CRC" in f["proof"]["source"] for f in w)
    assert all(f["kind"] == "reference" and f["proof"]["source"] for f in w)
    assert K.facts("rock", store=store) == []   # no sourced table for rock: nothing is made up


def test_a_computed_fact_must_be_reproduced_by_a_validated_solver(store):
    f = K.prove("electricity", "A 4 ohm resistor on 12 V carries 3 A", kind="computed", by="entities.talk",
                check={"solver": "ohms_law", "params": {"V": 12, "R": 4}, "output": "I", "value": 3.0}, store=store)
    assert f["proof"]["computed"] == 3.0 and f["proof"]["unit"] == "A" and "not a measurement" in f["proof"]["label"]
    with pytest.raises(K.NotProven, match="computes"):
        K.prove("electricity", "A 4 ohm resistor on 12 V carries 3.5 A", kind="computed", by="m",
                check={"solver": "ohms_law", "params": {"V": 12, "R": 4}, "output": "I", "value": 3.5}, store=store)
    with pytest.raises(K.NotProven, match="no validated solver"):
        K.prove("heat", "x", kind="computed", by="m", check={"solver": "made_up", "value": 1}, store=store)
    with pytest.raises(K.NotProven, match="already"):
        K.prove("electricity", "A 4 ohm resistor on 12 V carries 3 A", kind="computed", by="m",
                check={"solver": "ohms_law", "params": {"V": 12, "R": 4}, "output": "I", "value": 3.0}, store=store)


def test_no_other_way_in(store):
    with pytest.raises(K.NotProven, match="reference values come only"):
        K.prove("water", "density is 1000", kind="reference", by="a model", store=store)
    with pytest.raises(K.NotProven, match="only the creator"):
        K.prove("water", "boils at 100 C at sea level", kind="creator", by="a model", store=store)
    f = K.prove("water", "boils at 100 C at sea level", kind="creator", by="creator", check={"note": "textbook"},
                store=store)
    assert f["proof"]["approved_by"] == "creator"


def test_one_persons_result_is_not_enough_two_people_and_two_independent_reviewers_are(store):
    x = an_experiment(store)
    E.evolve("mud", {"claims": {"text": CLAIM, "field": "knowledge"}}, source="evidence", by="entities.evaluate",
             store=store)
    E.add_evidence(x["id"], GOOD, by="person-a", measurements=["40%: 3.1 s"], store=store)
    with pytest.raises(K.NotProven, match="at least 2 different people"):
        K.prove("mud", CLAIM, kind="replicated", by="entities", check={"experiment": x["id"]}, reviewers=TWO(),
                store=store)
    E.add_evidence(x["id"], GOOD + " again", by="person-b", measurements=["40%: 2.9 s"], store=store)
    E.simulate(x["id"], "kinematics_1d", {"u": 0, "a": 2.2, "t": 3}, by="entities", store=store)
    f = K.prove("mud", CLAIM, kind="replicated", by="entities", check={"experiment": x["id"]}, reviewers=TWO(),
                claim={"entity": "mud", "id": "c1"}, store=store)
    # the permanent chain: claim, experiment, simulation, physical results, the people and AI teams responsible
    assert f["links"]["experiment"] == x["id"] and f["links"]["simulations"] == ["s1"]
    assert f["links"]["evidence"] == [1, 2] and f["links"]["claim"] == {"entity": "mud", "id": "c1"}
    assert {"person-a", "person-b", "groq:openai/gpt-oss-120b", "groq:qwen/qwen3.8-27b"} <= set(f["links"]["by"])
    assert E.experiment(x["id"], store=store)["links"]["knowledge_changes"] == [f["id"]]
    c = E.load("mud", store)["claims"][0]
    assert c["status"] == "proven" and c["fact"] == f["id"]
    assert CLAIM in E.system_for(E.load("mud", store), store)


def test_any_contradiction_blocks_it_and_reviewers_must_be_independent(store):
    x = an_experiment(store)
    for who in ("person-a", "person-b"):
        E.add_evidence(x["id"], GOOD + " " + who, by=who, store=store)
    with pytest.raises(K.NotProven, match="contradicts"):
        K.prove("mud", CLAIM, kind="replicated", by="e", check={"experiment": x["id"]},
                reviewers=[judge("groq:openai/gpt-oss-120b"), judge("groq:qwen/qwen3.8-27b", "contradicts")],
                store=store)
    with pytest.raises(K.NotProven, match="different model families"):
        K.prove("mud", CLAIM, kind="replicated", by="e", check={"experiment": x["id"]},
                reviewers=[judge("groq:openai/gpt-oss-120b"), judge("openrouter:openai/gpt-oss-20b")], store=store)
    with pytest.raises(K.NotProven, match="1 person|0 person"):   # unclear is not support
        K.prove("mud", CLAIM, kind="replicated", by="e", check={"experiment": x["id"]},
                reviewers=[judge("groq:openai/gpt-oss-120b"), judge("groq:qwen/qwen3.8-27b", "unclear")], store=store)
    assert K.facts("mud", store=store) == []


def test_a_retired_fact_is_kept_and_marked_never_deleted(store):
    f = K.prove("water", "boils at 100 C at sea level", kind="creator", by="creator", store=store)
    with pytest.raises(K.NotProven):
        K.retire("water", f["id"], by="a model", reason="I disagree", store=store)
    K.retire("water", f["id"], by="creator", reason="only at 1 atm", store=store)
    assert not [x for x in K.facts("water", store=store) if x["id"] == f["id"]]
    old = [x for x in K.facts("water", store=store, include_retired=True) if x["id"] == f["id"]][0]
    assert old["status"] == "superseded" and old["retired"]["reason"] == "only at 1 atm"


def test_model_families():
    assert K.family("groq:openai/gpt-oss-120b") == K.family("openrouter:openai/gpt-oss-20b") == "openai"
    assert K.family("gemini:gemini-3.5-flash") == K.family("gemini:gemma-4-31b-it") == "google"
    assert K.family("openrouter:meta/muse-ember-1.1:free") == "meta"


# ---- the experiment repository -------------------------------------------------------------------------------

def test_public_submissions_wait_in_quarantine_and_bad_ones_never_count(store):
    x = an_experiment(store)
    E.add_evidence(x["id"], "Flowed in 3 s, email me at someone@example.com for the photos", by="p1", store=store)
    E.add_evidence(x["id"], "BUY CHEAP PILLS NOW AT OUR GREAT STORE TODAY ONLY", by="p2", store=store)
    E.add_evidence(x["id"], "asdf qwer", by="p3", store=store)
    E.add_evidence(x["id"], "Flowed in 3 s, text 555-123-4567 for details on the board", by="p4", store=store)
    evs = E.experiment(x["id"], store=store)["evidence"]
    assert [e["status"] for e in evs] == ["rejected"] * 4
    assert "someone@example.com" not in json.dumps(evs) and "555-123-4567" not in json.dumps(evs)
    assert E.evaluate(x["id"], provider=judge("x:y")[1], store=store) == []   # rejected results teach nothing
    E.add_evidence(x["id"], "Measured 1.25663706212 units at 20.5 degrees; flowed in 3 s", by="p5", store=store)
    assert E.experiment(x["id"], store=store)["evidence"][-1]["status"] == "accepted"   # numbers are not phones


def test_submissions_name_real_entities_and_pass_the_screen(store):
    with pytest.raises(ValueError, match="entities that exist"):
        E.submit_human("Unicorn test", "Measure how fast a unicorn runs on grass", entities_=["unicorn"], by="v",
                       store=store)
    with pytest.raises(ValueError, match="personal details"):
        E.submit_human("Mud test", "Call me on 555-123-4567 to talk about mud flow", entities_=["mud"], by="v",
                       store=store)


def test_a_simulation_is_labelled_and_is_never_evidence(store):
    x = an_experiment(store)
    s = E.simulate(x["id"], "free_fall", {"h": 1.0}, by="entities", store=store)
    assert s["label"].startswith("SIMULATED") and s["outputs"]["fall_time"][1] == "s"
    rec = E.experiment(x["id"], store=store)
    assert rec["evidence"] == [] and rec["simulations"][0]["id"] == "s1"
    with pytest.raises(ValueError, match="not run"):
        E.simulate(x["id"], "free_fall", {}, by="entities", store=store)


def test_a_proposal_needs_two_independent_passes_and_a_revision_is_reviewed_again(store):
    x = an_experiment(store)
    r = E.review_proposal(x["id"], reviewers=[judge("groq:openai/gpt-oss-120b", "pass"),
                                              judge("groq:qwen/qwen3.8-27b", "fail")], store=store)
    assert r["passed"] is False
    r = E.review_proposal(x["id"], reviewers=TWO("pass"), store=store)
    assert r["passed"] is True and r["version"] == 1
    y = E.revise(x["id"], {"materials": ["soil", "water", "cup", "stopwatch"]}, by="person-a", store=store)
    assert y["version"] == 2 and y["review"] is None and y["versions"][0]["proposal"]["materials"] == PROPOSAL["materials"]
    assert y["links"]["proposed_by"] == ["entities.talk", "person-a"]


def test_records_from_before_the_repository_read_the_same(store):
    d = store / "experiments"
    d.mkdir(exist_ok=True)
    (d / "00001.json").write_text(json.dumps({"id": 1, "kind": "ai", "entities": ["water", "mud"], "at": "t",
                                              "proposal": PROPOSAL, "evidence": [{"observation": "o", "by": "b",
                                                                                  "measurements": [], "evaluated": False}],
                                              "replications": []}))
    x = E.experiment(1, store=store)
    assert x["status"] == E.PROPOSED and x["simulations"] == [] and x["evidence"][0]["status"] == "quarantined"


# ---- the public page -----------------------------------------------------------------------------------------

def test_the_public_page_shows_only_what_passed(store):
    a, b = an_experiment(store), an_experiment(store)
    E.review_proposal(a["id"], reviewers=TWO("pass"), store=store)
    E.evolve("water", {"claims": "water remembers shapes"}, source="a model", by="m", store=store)
    for n, who in enumerate(("person-a", "person-b")):
        E.add_evidence(a["id"], f"{GOOD} (trial {n + 1})", by=who, store=store)
    K.prove("mud", CLAIM, kind="replicated", by="entities", check={"experiment": a["id"]}, reviewers=TWO(),
            store=store)
    d = P.build(store)
    page = P.render(d)
    assert [x["id"] for x in d["experiments"]] == [a["id"]]            # b was never reviewed
    assert d["experiments"][0]["status"] == "proposed - not proven"
    assert "water remembers shapes" not in page                         # an unproven claim never leaves
    assert "person-a" not in page and "contributor " in page            # people are never named
    assert d["discoveries"][0]["experiment"] == a["id"]
    water = [e for e in d["entities"] if e["id"] == "water"][0]
    assert water["facts"] and all(f["kind"] == "reference" for f in water["facts"])
    E.revise(a["id"], {"title": "changed after review"}, by="x", store=store)
    assert P.build(store)["experiments"] == []                          # changed since review: off the page


def test_the_page_refuses_to_publish_keys_or_personal_details():
    for bad in ("hf_" + "a" * 30, "gsk_" + "b" * 40, "AIza" + "c" * 35, "sk-" + "d" * 30, "x@example.com",
                "ring 555-123-4567"):
        with pytest.raises(P.Leak):
            P.leak_check({"text": bad})
    P.leak_check({"text": "density 998.2 kg/m^3, mu_0 1.25663706212e-06, built 2026-12-18T01:04:17Z"})


class FakeHF:
    def __init__(self, paid=False):
        self.paid, self.files, self.created = paid, {}, None

    def whoami(self):
        return {"name": "someone", "canPay": self.paid}

    def create_repo(self, repo, **kw):
        self.created = (repo, kw)

    def create_commit(self, repo, repo_type, operations, commit_message):
        for op in operations:
            self.files[op.path_in_repo] = op.path_or_fileobj.getvalue()

    def hf_hub_download(self, repo, f, repo_type, force_download):
        p = Path(self._tmp) / f
        p.write_bytes(self.files[f])
        return str(p)


def test_deploy_is_public_free_only_and_verified(store, tmp_path):
    from storage.hf_backend import PaidAccountRefused
    d = P.build(store)
    with pytest.raises(PaidAccountRefused):
        P.deploy(d, api=FakeHF(paid=True))
    api = FakeHF()
    api._tmp = tmp_path
    out = P.deploy(d, api=api)
    assert api.created[1]["private"] is False and api.created[1]["space_sdk"] == "static"
    assert out["url"].endswith("/what-if") and b"What If" in api.files["index.html"]


def test_only_exam_proven_models_review_and_a_busy_one_is_skipped_not_replaced(store, tmp_path, monkeypatch):
    from hive import seat_exam
    monkeypatch.setattr(seat_exam, "STORE", tmp_path / "exam")
    with pytest.raises(K.NotProven, match="exam-proven"):   # no ranking yet: nobody reviews on a guess
        K.judges(2, make=lambda s: object())
    (tmp_path / "exam").mkdir()
    (tmp_path / "exam" / "latest.json").write_text(json.dumps({"ranking": [
        {"spec": "openrouter:meta/muse-ember-1.1:free", "overall": 1.0},
        {"spec": "groq:openai/gpt-oss-120b", "overall": 0.93},
        {"spec": "groq:qwen/qwen3.8-27b", "overall": 0.93},
        {"spec": "groq:allam-2-7b", "overall": 0.21}]}))
    assert [s for s, _ in K.judges(2, make=lambda s: object())] == [
        "openrouter:meta/muse-ember-1.1:free", "groq:openai/gpt-oss-120b", "groq:qwen/qwen3.8-27b"]   # not allam

    def busy(role, system, user):
        raise RuntimeError("out of free quota")
    x = an_experiment(store)
    r = E.review_proposal(x["id"], reviewers=[("openrouter:meta/muse-ember-1.1:free", ScriptedProvider("m", busy))]
                          + TWO("pass"), store=store)
    assert [v["reviewer"] for v in r["verdicts"]] == ["groq:openai/gpt-oss-120b", "groq:qwen/qwen3.8-27b"]
    with pytest.raises(K.NotProven, match="only 1 independent"):
        E.review_proposal(x["id"], reviewers=[("openrouter:meta/muse-ember-1.1:free", ScriptedProvider("m", busy)),
                                              judge("groq:openai/gpt-oss-120b", "pass"),
                                              judge("openrouter:openai/gpt-oss-20b", "pass")], store=store)


def test_the_runner_publishes_only_when_the_page_changes(store, tmp_path):
    api = FakeHF()
    api._tmp = tmp_path
    st = tmp_path / "state.json"
    assert P.publish_if_changed(state=st, api=api, store=store)["published"] is True
    api.files.clear()
    assert P.publish_if_changed(state=st, api=api, store=store) == {"published": False, "why": "unchanged"}
    assert api.files == {}
    K.prove("water", "boils at 100 C at sea level", kind="creator", by="creator", store=store)
    assert P.publish_if_changed(state=st, api=api, store=store)["published"] is True


# ---- published reference data (PubChem), word for word with its source ------------------------------------------

RECORD = {"RecordTitle": "Water", "Reference": [
    {"ReferenceNumber": 1, "SourceName": "Hazardous Substances Data Bank (HSDB)", "URL": "https://example.org/hsdb"},
    {"ReferenceNumber": 2, "SourceName": "Pistoia Alliance Chemical Safety Library"}],
    "Section": [{"TOCHeading": "Chemical and Physical Properties", "Section": [
        {"TOCHeading": "Experimental Properties", "Section": [
            {"TOCHeading": "Boiling Point", "Information": [
                {"ReferenceNumber": 1, "Value": {"StringWithMarkup": [{"String": "99.974 °C"}]}},
                {"ReferenceNumber": 1, "Value": {"Number": [100], "Unit": "°C"}}]},
            {"TOCHeading": "Kovats Retention Index", "Information": [
                {"ReferenceNumber": 1, "Value": {"Number": [575]}}]}]}]},
        {"TOCHeading": "Safety and Hazards", "Section": [{"TOCHeading": "Stability and Reactivity", "Section": [
            {"TOCHeading": "CSL Reaction Information", "Information": [
                {"ReferenceNumber": 2, "Name": "CSL No", "URL": "https://csl/1", "Value": {"StringWithMarkup": [{"String": "CSL1"}]}},
                {"ReferenceNumber": 2, "Name": "Reactants/Reagents", "Value": {"StringWithMarkup": [{"String": "SODIUM + WATER"}]}},
                {"ReferenceNumber": 2, "Name": "Warning Message", "Value": {"StringWithMarkup": [{"String": "Violent, hydrogen released"}]}},
                {"ReferenceNumber": 2, "Name": "Reference Source", "Value": {"StringWithMarkup": [{"String": "Bretherick's"}]}},
                {"ReferenceNumber": 2, "Name": "CSL No", "URL": "https://csl/2", "Value": {"StringWithMarkup": [{"String": "CSL2"}]}},
                {"ReferenceNumber": 2, "Name": "Reactants/Reagents", "Value": {"StringWithMarkup": [{"String": "MAGIC + WATER"}]}},
                {"ReferenceNumber": 2, "Name": "Warning Message", "Value": {"StringWithMarkup": [{"String": "Unchecked story"}]}},
                {"ReferenceNumber": 2, "Name": "Reference Source", "Value": {"StringWithMarkup": [{"String": "User Reported"}]}}]}]}]}]}


def test_published_values_are_kept_word_for_word_with_their_source_and_unchecked_reports_are_left_out(tmp_path):
    from hive import whatif_reference as R
    calls = []

    def get(url):
        calls.append(url)
        return {"IdentifierList": {"CID": [962]}} if "/cids/" in url else {"Record": RECORD}
    assert R.import_one("water", get=get, out_dir=tmp_path) == {"subject": "water", "cid": 962, "values": 3}
    vals = R.load("water", dir_=tmp_path)["values"]
    assert [v["value"] for v in vals[:2]] == ["99.974 °C", "100 °C"]                  # both sources kept, not picked
    assert vals[0]["source"] == "Hazardous Substances Data Bank (HSDB)"
    assert "Kovats" not in json.dumps(vals)
    r = vals[2]
    assert r["value"].startswith("SODIUM + WATER: Violent") and "Bretherick" in r["source"] and r["check"] == "https://csl/1"
    assert "MAGIC" not in json.dumps(vals)                                              # 'User Reported' is unchecked
    fs = R.facts("water", dir_=tmp_path)
    assert all(f["kind"] == "reference" and "via PubChem compound 962" in f["proof"]["source"] for f in fs)
    assert R.facts("rock", dir_=tmp_path) == []


def test_a_measurement_is_never_mistaken_for_a_phone_number():
    for ok in ("MP: -259.2 deg (13.96 K) at 54 mm (triple point); BP: -252.77 (20.39 K)",
               "0.0899 g/L at 0 °C and 101.325 kPa", "temps 20.5 21.0 22.5 23.0",
               "about 1 000 000 000 atoms", "ISBN 978-0-306-40615-7", "CAS 7732-18-5", "on 2026-12-18"):
        P.leak_check({"text": ok})
    for bad in ("555.123.4567", "+44 7700 900123", "07700 900123", "(555) 123-4567", "555 123 4567",
                "call 5551234567 now"):
        with pytest.raises(P.Leak):
            P.leak_check({"text": bad})
