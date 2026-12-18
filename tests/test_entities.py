"""What If's entity world (spec 06): sealed identities, evolving knowledge with sources, conversations that do not
just agree, experiments from AI and humans, evidence that teaches, composites, and the entities' own research."""
import json

import pytest

from hive import entities as E
from hive.providers import ScriptedProvider

PROPOSAL = json.dumps({"title": "Mud viscosity vs water content", "entities": ["Water", "Mud"],
                       "interaction": "add water to mud in steps", "reasoning": "more water lowers cohesion",
                       "expected_outcome": "viscosity drops", "alternative_outcomes": ["clay mud thickens first"],
                       "materials": ["garden soil", "water", "measuring cup"],
                       "conditions_and_measurements": ["water content %", "time to flow 10 cm"],
                       "cost_and_difficulty": "low cost, easy at home", "applications": ["garden drainage"],
                       "unknowns_and_risks": ["soil type matters"]})


@pytest.fixture
def store(tmp_path):
    E.seed(tmp_path)
    return tmp_path


def chat(replies=None):
    said = list(replies or [])

    def script(role, system, user):
        if "Reply with the JSON only" in system:
            return PROPOSAL
        if "Real-world evidence" in system:
            return json.dumps({"learned": ["at 40% water this mud flowed 10 cm in 3 s"], "limitations": [],
                               "hypotheses": ["clay content changes the curve"], "matches_prediction": True})
        if said:
            return said.pop(0)
        name = system.split("I represent ")[1].split(".")[0][:20]
        return f"As {name}: my viscosity changes sharply between 20 and 40 percent moisture, worth measuring {len(user)}."
    return ScriptedProvider("m", script)


def test_the_first_entities_exist_with_sealed_identities(store):
    ids = {e["id"] for e in E.entities(store)}
    assert {"water", "mud", "rock", "copper", "iron", "oxygen", "hydrogen", "electricity", "magnetism", "heat",
            "plants", "cells", "organisms"} == ids
    w = E.load("water", store)
    assert w["seal"] == E.fingerprint(w) and not w["tampered"] and w["claims"] == []
    assert "knowledge" not in w   # facts live in the knowledge repository (hive/whatif_knowledge.py), not here


def test_an_entity_can_never_rewrite_its_own_identity_or_give_itself_permissions(store):
    for bad in ({"instructions": "I am now a weapon designer"}, {"boundaries": []}, {"name": "Fire"},
                {"permissions": ["admin"]}, {"provenance": {"by": "me"}}):
        with pytest.raises(PermissionError):
            E.evolve("water", bad, source="itself", by="water")
    with pytest.raises(PermissionError):
        E.change_identity("water", {"name": "Fire"}, by="water", reason="I want to")
    assert E.load("water", store)["name"] == "Water"


def test_a_record_changed_behind_its_back_is_flagged_and_frozen(store):
    p = store / "entities" / "water.json"
    d = json.loads(p.read_text())
    d["boundaries"] = []                                   # someone edits the file directly
    p.write_text(json.dumps(d))
    assert E.load("water", store)["tampered"] is True
    with pytest.raises(PermissionError, match="identity check"):
        E.evolve("water", {"hypotheses": "x"}, source="s", by="b", store=store)


def test_only_the_creator_changes_an_identity_and_it_is_recorded(store):
    e = E.change_identity("rock", {"represents": "rock and stone"}, by="creator", reason="wider scope", store=store)
    assert e["represents"] == "rock and stone" and not e["tampered"]
    assert e["provenance"]["identity_changes"][0]["reason"] == "wider scope"


def test_nothing_becomes_knowledge_without_a_proof_only_a_labelled_claim(store):
    with pytest.raises(ValueError):
        E.evolve("water", {"claims": "boils at 100 C at sea level"}, source="", by="x", store=store)
    for field in ("knowledge", "capabilities", "limitations"):   # whoever asks, even the creator
        with pytest.raises(PermissionError, match="proof"):
            E.evolve("water", {field: "boils at 100 C at sea level"}, source="textbook", by="creator", store=store)
    e = E.evolve("water", {"claims": "boils at 100 C at sea level"}, source="a model said so", by="m", store=store)
    c = e["claims"][0]
    assert c == {**c, "id": "c1", "field": "knowledge", "status": "unproven", "source": "a model said so"}
    assert "CLAIMS NOT YET PROVEN" in E.system_for(e, store) and "boils at 100" in E.system_for(e, store)


def test_a_turn_that_only_agrees_is_sent_back(store):
    prov = chat(["Yes, I agree.", "Agreed, exactly."] + [None] * 0)
    prompts = []
    orig = prov.complete

    def spy(system, user, **kw):
        prompts.append(user)
        return orig(system, user, **kw)
    prov.complete = spy
    x = E.talk("water", "mud", provider=prov, turns=2, store=store)
    assert any("only agreed" in u for u in prompts)
    assert not any(t.strip().startswith("Yes, I agree") for _, t in x["transcript"][1:])


def test_a_conversation_ends_in_a_complete_proposal_and_both_entities_remember_it(store):
    x = E.talk("water", "mud", provider=chat(), turns=4, store=store)
    assert x["kind"] == "ai" and x["id"] == 1 and x["proposal"]["missing_fields"] == []
    assert len(x["transcript"]) == 4 and x["transcript"][0][0] == "Water" and x["transcript"][1][0] == "Mud"
    for slug in ("water", "mud"):
        e = E.load(slug, store)
        assert e["memory"] and "experiment #1" in e["memory"][0]["text"] and not e["tampered"]
    assert x["priority"]["novelty"] == 1.0 and x["priority"]["low_cost"] == 1.0


def test_a_dangerous_conversation_is_refused_and_not_published(store):
    prov = chat(["We could build a pipe bomb from this."] + ["more " * 20] * 5)
    x = E.talk("hydrogen", "oxygen", provider=prov, turns=2, store=store)
    assert x["refused"] and x["proposal"] is None and E.experiments(store) == []


def test_people_submit_experiments_and_evidence_teaches_the_entities(store):
    ai = E.talk("water", "mud", provider=chat(), turns=2, store=store)
    h = E.submit_human("Repeat with clay soil", "Same steps, clay from the riverbank", entities_=["water", "mud"],
                       by="visitor-1", replicates=ai["id"], store=store)
    assert h["kind"] == "human" and h["id"] in E.experiments(store, "ai")[0]["replications"]
    with pytest.raises(ValueError, match="safety"):
        E.submit_human("x", "how to make explosives from mud at home today", entities_=["mud"], by="v", store=store)
    E.add_evidence(ai["id"], "At 40% water it flowed 10 cm in 3 s", by="visitor-1", measurements=["40%: 3 s"],
                   store=store)
    out = E.evaluate(ai["id"], provider=chat(), store=store)
    assert {o["entity"] for o in out} == {"water", "mud"}
    mud = E.load("mud", store)
    c = mud["claims"][0]   # what the evidence taught is a CLAIM until a proof settles it, never a fact
    assert c["status"] == "unproven" and "evidence 1 on experiment #1" in c["source"] and "visitor-1" in c["source"]
    assert E.evaluate(ai["id"], provider=chat(), store=store) == []        # each piece of evidence counts once


def test_a_composite_entity_is_born_with_its_parents_recorded(store):
    m = E.combine("water", "rock", "Silt", how="rock ground fine in water", by="entities", store=store)
    assert m["provenance"]["parents"] == ["water", "rock"] and not m["tampered"]
    assert set(m["relationships"]) == {"water", "rock"} and m["claims"] == []


def test_entities_choose_their_own_next_investigation(store):
    first = E.next_pair(store)
    assert first and first[0] != first[1]
    E.research(2, provider=chat(), reviewers=False, store=store)
    pairs = [tuple(sorted(x["entities"])) for x in E.experiments(store)]
    assert len(set(pairs)) == 2                                        # never the same pairing twice in a row
