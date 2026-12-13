"""The creator's question pipeline (docs/hive/HIVE-DESIGN.md), with scripted models:
seats debate to stagnation (observers silent) -> observer moment -> useful input reopens the debate -> loop until
nothing new -> final draft -> seats discuss and vote on observer input that was used -> council case (Claude + Manus)
-> agree: settled; split: escalated to the creator."""
import pytest

from hive import council_cases as CC
from hive import notices
from hive.council import Council
from hive.providers import ScriptedProvider
from memory.ledger import Ledger


@pytest.fixture
def led(tmp_path):
    lg = Ledger(tmp_path / "l.sqlite")
    yield lg
    lg.close()


@pytest.fixture(autouse=True)
def _own_notices(tmp_path, monkeypatch):
    monkeypatch.setattr(notices, "FILE", tmp_path / "notices.json")
    monkeypatch.setattr(notices, "HIVE_FILE", tmp_path / "hive.json")


def seat(name, prompts, endorse=True, move_on_note=True, vote=("seat", "seat")):
    def script(role, system, user):
        prompts.append((name, system, user))
        if "earned a full seat" in system:
            return f"{name}: it caught a real risk.\nVOTE: {vote[1] if 'OTHER SEATS' in user else vote[0]}"
        if "debate between independent minds" in system:
            if "--- O1 ---" in user and "DEBATE ROUND 1." in user:
                verdict = "endorse" if endorse else "reject"
                moved = "yes" if move_on_note and endorse else "no"
                return f"{name} weighs the observer's point.\nO1: {verdict} - checked it\nCHANGED: {moved}\nVERDICT: agree"
            return f"{name} holds its view.\nCHANGED: no\nVERDICT: agree"
        return f"{name} says: ship the 2D version first."
    return (name, ScriptedProvider(name, script))


def observer(name, notes, prompts):
    said = list(notes)
    def script(role, system, user):
        prompts.append((name, system, user))
        return said.pop(0) if said else "NOTHING TO ADD"
    return (name, ScriptedProvider(name, script))


SYNTH = ScriptedProvider("synth", lambda r, s, u: "We recommend 2D, and check the frame rate on old phones before "
                                                   "choosing the engine.\nUSED: Mind 1, O1")


def ask(led, prompts, *, endorse=True, move=True, vote=("seat", "seat"), council=("claude", "manus"),
        obs_notes=("Check the frame rate on old phones before choosing the engine.",)):
    led.grant_seat("trainee", "observer", "test")
    c = Council([seat("a", prompts, endorse, move, vote), seat("b", prompts, endorse, move, vote)], SYNTH,
                debate_rounds=3, observers=[observer("trainee", obs_notes, prompts), observer("quiet", (), prompts)],
                ledger=led, staged=True, council=council)
    return c.ask("2D or 3D?")


def test_observers_are_silent_until_the_debate_stagnates_then_reopen_it(led):
    prompts = []
    t = ask(led, prompts)
    first_debate = [u for n, s, u in prompts if "debate between" in s and "OBSERVER NOTES" not in u]
    assert first_debate, "the seats debated first, without any observer input"
    order = [("obs" if n in ("trainee", "quiet") else "debate") for n, s, u in prompts
             if "earned a full seat" not in s and ("debate between" in s or n in ("trainee", "quiet"))]
    assert order[:2] == ["debate", "debate"] and order[2] == "obs"        # observers only after the first debate
    seen = next(u for n, s, u in prompts if n == "trainee")
    assert "observer moment" in seen and "holds its view" in seen          # they see the seats' current positions
    stages = [s["stage"] for s in t.stages]
    assert stages[:3] == ["seats debate", "observer moment 1", "observer moment 2"]
    assert t.stages[1]["useful"] == ["O1"] and t.stages[1]["reopened"] is True
    assert t.stages[2]["notes"] == 0                                         # nothing new: the draft is final


def test_used_observer_input_goes_to_a_seat_discussion_and_vote(led):
    prompts = []
    t = ask(led, prompts, vote=("observer", "seat"))   # first views say no, the discussion changes their minds
    pv = t.observers["trainee"]["promotion"]
    assert pv["votes"] == {"a": "seat", "b": "seat"} and pv["result"] == "seat"
    assert set(pv["first_views"]) == {"a", "b"} and all("VOTE: observer" in v for v in pv["first_views"].values())
    discussion = [u for n, s, u in prompts if "earned a full seat" in s and "OTHER SEATS' VIEWS" in u]
    assert len(discussion) == 2                                              # they saw each other's views
    assert led.seats()["trainee"] == "seat"
    vote = [e for e in led.entries("decision") if (e.data or {}).get("seat_vote") == "trainee"][0]
    assert "2-0" in vote.title and vote.id in [int(x) for x in __import__("re").findall(r"#(\d+)", led.entries("permission")[0].body)]


def test_a_vote_against_keeps_the_observer_where_it_is(led):
    t = ask(led, [], vote=("observer", "observer"))
    assert t.observers["trainee"]["promotion"]["result"] == "observer"
    assert led.seats()["trainee"] == "observer"


def test_rejected_input_does_not_reopen_or_reach_a_vote(led):
    t = ask(led, [], endorse=False, move=False)
    assert t.stages[1]["useful"] == [] and t.stages[1]["reopened"] is False
    assert len(t.stages) == 2                                                # the loop ended: nothing useful
    assert "promotion" not in t.observers["trainee"]
    assert led.seats()["trainee"] == "observer"


def test_counting_alone_never_promotes(led):
    from hive import seats
    led.grant_seat("t", "observer", "x")
    q = [led.add("evidence", f"q{i}") for i in range(4)]
    for e in q:
        led.contribution("t", e.id, used=True, endorsed_by=["a", "b"], seat="observer")
    r = seats.evaluate(led, "t")
    assert r["strong_record"] is True and r["promoted"] is False and led.seats()["t"] == "observer"


def test_the_council_case_carries_every_finding(led):
    t = ask(led, [])
    assert t.case
    st = CC.state(led, t.case)
    assert st["state"] == "waiting_for_claude" and st["council"] == ["claude", "manus"]
    m = st["material"]
    for piece in ("THE SEATS' FINAL DRAFT", "FIRST ANSWER", "DEBATE ROUND", "observer trainee", "SEATS' REVIEWS",
                  "SEAT VOTE", "observer moment 1"):
        assert piece in m, piece


def test_no_council_selected_means_no_case(led):
    assert ask(led, [], council=()).case is None


class FakeManus:
    def __init__(self, replies, available=True):
        self.replies, self._available, self.started, self.collects = list(replies), available, [], 0

    def available(self):
        return self._available

    def start(self, prompt, profile="standard", files=None):
        self.started.append(prompt)
        return {"task_id": f"m{len(self.started)}"}

    def collect(self, tid):
        self.collects += 1
        if self.collects % 2 == 1:
            return None                       # still working the first time it is looked at
        return {"answer": self.replies.pop(0), "quota_limit": False}


def test_council_agrees_and_the_creator_gets_every_finding(led):
    cid = ask(led, []).case
    CC.review(led, cid, "claude", "approve", "The draft is right; the frame-rate check is the key point.")
    assert CC.state(led, cid)["state"] == "waiting_for_manus"
    fm = FakeManus(["VERDICT: approve\nNOTES: Agreed; I checked the frame-rate claim."])
    assert CC.manus_step(led, fm, off=set())[0]["status"] == "Manus started"
    assert "CLAUDE'S REVIEW" in fm.started[0] and "THE CASE" in fm.started[0]   # Manus checks Claude's work too
    assert CC.manus_step(led, fm, off=set())[0]["status"] == "Manus still working"
    CC.manus_step(led, fm, off=set())
    st = CC.state(led, cid)
    assert st["state"] == "settled"
    final = [e for e in led.entries("decision") if (e.data or {}).get("council_case_ref") == cid][0]
    assert "frame-rate check is the key point" in final.body and "I checked the frame-rate claim" in final.body
    CC.notify(led)
    n = [x for x in notices.load() if x.get("key") == f"council-case-{cid}"][0]
    assert n["kind"] == "update" and "Claude approved; Manus approved" in n["summary"]


def test_split_council_goes_to_the_creator_after_a_second_round(led):
    cid = ask(led, []).case
    with pytest.raises(ValueError, match="propose the answer"):
        CC.review(led, cid, "claude", "changes", "Needs a caveat.")
    CC.review(led, cid, "claude", "changes", "Needs a caveat.", answer="2D, with a frame-rate caveat.")
    fm = FakeManus(["VERDICT: changes\nNOTES: 3D is fine on modern phones.", "VERDICT: deny\nNOTES: Still disagree."])
    for _ in range(3):   # start, still working, answer
        CC.manus_step(led, fm, off=set())
    st = CC.state(led, cid)
    assert st["state"] == "waiting_for_claude" and st["round"] == 2           # Claude answers Manus's points
    CC.review(led, cid, "claude", "approve", "Kept 2D: old phones are most of the audience.", answer="2D first.")
    for _ in range(3):
        CC.manus_step(led, fm, off=set())
    st = CC.state(led, cid)
    assert st["state"] == "escalated"
    CC.notify(led)
    n = [x for x in notices.load() if x.get("key") == f"council-case-{cid}"][0]
    assert n["kind"] == "action" and "your call" in n["title"] and not n.get("resolved")
    CC.decide(led, cid, "Go with 2D.")
    CC.notify(led)
    n = [x for x in notices.load() if x.get("key") == f"council-case-{cid}"][0]
    assert n.get("resolved")


def test_without_manus_the_case_waits_and_is_never_decided(led):
    cid = ask(led, []).case
    CC.review(led, cid, "claude", "approve", "Looks right.")
    out = CC.manus_step(led, FakeManus([], available=False), off=set())
    assert "waiting" in out[0]["status"] and CC.state(led, cid)["state"] == "waiting_for_manus"
    out = CC.manus_step(led, FakeManus(["VERDICT: approve\nNOTES: x"]), off={"manus/max"})
    assert "switched off" in out[0]["status"] and CC.state(led, cid)["state"] == "waiting_for_manus"


def test_unclear_manus_reply_is_asked_again_not_counted(led):
    cid = ask(led, []).case
    CC.review(led, cid, "claude", "approve", "Looks right.")
    fm = FakeManus(["I could not finish.", "VERDICT: approve\nNOTES: fine"])
    for _ in range(3):
        CC.manus_step(led, fm, off=set())
    assert CC.state(led, cid)["state"] == "waiting_for_manus"
    for _ in range(3):
        CC.manus_step(led, fm, off=set())
    assert CC.state(led, cid)["state"] == "settled" and len(fm.started) == 2


def test_a_council_of_one_settles_on_its_own_review(led):
    cid = ask(led, [], council=("manus",)).case
    assert CC.state(led, cid)["state"] == "waiting_for_manus"
    fm = FakeManus(["VERDICT: changes\nNOTES: add a caveat"])
    for _ in range(3):
        CC.manus_step(led, fm, off=set())
    st = CC.state(led, cid)
    assert st["state"] == "settled" and "add a caveat" in CC.findings(st)


# ---- Manus review #4 -------------------------------------------------------------------------------------------

def test_an_observer_that_speaks_at_two_moments_still_lands_and_reaches_the_vote(led):
    """The most diligent observers must not be penalised: a note spanning two moments is judged without its markers."""
    prompts = []
    led.grant_seat("trainee", "observer", "test")
    synth = ScriptedProvider("synth", lambda r, s, u: "We recommend 2D. Check the frame rate on old phones before "
                             "choosing the engine, and measure battery drain during long play sessions.\nUSED: Mind 1, O1")
    c = Council([seat("a", prompts), seat("b", prompts)], synth, debate_rounds=3,
                observers=[observer("trainee", ("Check the frame rate on old phones before choosing the engine.",
                                                 "Measure battery drain during long play sessions."), prompts)],
                ledger=led, staged=True, council=("claude",))
    t = c.ask("2D or 3D?")
    info = t.observers["trainee"]
    assert info["moments"] == [1, 2] and "[observer moment 2]" in info["note"]
    assert info["promotion"]["result"] == "seat"


def test_the_observer_loop_bound_is_recorded_never_silent(led):
    prompts = []
    led.grant_seat("trainee", "observer", "test")
    c = Council([seat("a", prompts), seat("b", prompts)], SYNTH, debate_rounds=3,
                observers=[observer("trainee", [f"New risk number {i}: check the cache on old phones." for i in range(9)],
                                    prompts)], ledger=led, staged=True, council=("claude",), observer_cycles=2)
    t = c.ask("2D or 3D?")
    assert t.stages[-2]["stage"] == "observer moments stopped" or any(
        s["stage"] == "observer moments stopped" for s in t.stages)
    assert "observer moments stopped" in CC.state(led, t.case)["material"]


def test_a_note_that_moved_no_seat_is_not_described_as_reopening_the_debate(led):
    prompts = []
    ask(led, prompts, move=False)
    vote_prompts = [u for n, s, u in prompts if "earned a full seat" in s]
    assert vote_prompts and all("did NOT move any seat" in u for u in vote_prompts)


def test_a_tank_sized_case_keeps_the_findings_and_says_what_was_cut(led):
    """Findings, reviews and the seat vote come before the long transcript, so a cut never takes them."""
    long = "x" * 9000
    prompts = []
    led.grant_seat("trainee", "observer", "test")

    def big(name):
        def script(role, system, user):
            prompts.append((name, system, user))
            if "earned a full seat" in system:
                return "VOTE: seat"
            if "debate between independent minds" in system:
                if "--- O1 ---" in user and "DEBATE ROUND 1." in user:
                    return f"{long}\nO1: endorse - real\nCHANGED: yes\nVERDICT: agree"
                return f"{long}\nCHANGED: yes\nVERDICT: disagree"
            return f"{name}: {long}"
        return (name, ScriptedProvider(name, script))
    c = Council([big(n) for n in "abcd"], SYNTH, debate_rounds=5,
                observers=[observer("trainee", ("Check the frame rate on old phones before choosing the engine.",),
                                    prompts)], ledger=led, staged=True, council=("claude",))
    t = c.ask("2D or 3D?")
    st = CC.state(led, t.case)
    assert len(st["material"]) < CC.MAX_MATERIAL + 400
    for piece in ("observer trainee", "SEATS' REVIEWS", "SEAT VOTE", "USED"):
        assert piece in st["material"], piece
    assert "is cut here" in st["material"] and len(st["full_material"]) > CC.MAX_MATERIAL
    assert st["full_material"].count("DEBATE ROUND") > st["material"].count("DEBATE ROUND")


def test_a_case_whose_settling_was_never_written_is_recovered_and_reaches_the_phone(led):
    cid = ask(led, [], council=("claude",)).case
    led.add("note", f"Council case #{cid}: claude round 1: approve", body="Fine.", division="think_tank",
            actor="claude", actor_type="ai", refs=[cid],
            data={"council_case_ref": cid, "step": "review", "who": "claude", "round": 1, "verdict": "approve"})
    assert CC.state(led, cid)["state"] == "ready_to_settle"   # the review landed, the settling did not
    CC.notify(led)
    assert CC.state(led, cid)["state"] == "settled"
    assert [x for x in notices.load() if x.get("key") == f"council-case-{cid}"]


def test_a_one_member_council_never_claims_an_agreement(led):
    cid = ask(led, [], council=("claude",)).case
    CC.review(led, cid, "claude", "approve", "Looks right.")
    CC.notify(led)
    CC.notify(led)                                              # twice: still one notice
    ns = [x for x in notices.load() if x.get("key") == f"council-case-{cid}"]
    assert len(ns) == 1
    assert "agreed" not in ns[0]["summary"] and "Claude approved" in ns[0]["summary"]
    assert "Manus" not in ns[0]["summary"]
