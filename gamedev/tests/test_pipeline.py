"""Everything that needs no installed tool. Run: python -m pytest gamedev/tests"""
import json
from pathlib import Path

import pytest
from fakes import fake_meshy, tiny_glb

from gdp import glb
from gdp.adapters.ai import AI, clean_prop
from gdp.adapters.base import Adapter, Result
from gdp.adapters.comfyui import fill
from gdp.adapters.meshy import Meshy
from gdp.adapters.unity import Unity
from gdp.config import Config
from gdp.content import catalogue
from gdp.errors import BadAsset, NeedsApproval, NotReady, NotSupported, PipelineError, Temporary
from gdp.registry import Registry
from gdp.run import Runner

LIMITS = {"max_triangles": 100, "max_bones": 75, "max_texture": 2048, "max_influences": 4}


# ---- config
def test_settings_stack_up(place):
    (place / "pipeline.local.json").write_text('{"adapters": {"blender": {"program": "/x/blender"}}}')
    c = Config.load(place, env={"GDP_MESHY_ALLOW_PAID": "true", "GDP_BLENDER_TIMEOUT": "5", "GDP_AI_PROVIDERS": "ollama,groq"})
    assert c.adapter("blender") == {"program": "/x/blender", "timeout": 5}
    assert c.adapter("meshy")["allow_paid"] is True and c.adapter("ai")["providers"] == ["ollama", "groq"]


def test_nothing_paid_by_default(place):
    c = Config.load(place, env={})
    assert not c.adapter("meshy")["allow_paid"] and not c.adapter("ai")["allow_paid"]


# ---- file checks
def test_good_file(tmp_path):
    f = tmp_path / "a.glb"
    f.write_bytes(tiny_glb(6, 2))
    r = glb.check(f, "prop", LIMITS)
    assert r["triangles"] == 6 and r["size"][1] == 2 and not r["problems"]


@pytest.mark.parametrize("raw", [b"", b"hello, this is not a model at all", tiny_glb(cut=5), tiny_glb(bad_index=True)])
def test_broken_files_are_caught(tmp_path, raw):
    f = tmp_path / "a.glb"
    f.write_bytes(raw)
    with pytest.raises(BadAsset):
        glb.check(f, "prop", LIMITS)


def test_too_heavy_and_not_a_person(tmp_path):
    f = tmp_path / "a.glb"
    f.write_bytes(tiny_glb(101))
    assert "101 triangles" in glb.check(f, "prop", LIMITS)["problems"][0]
    assert any("missing bones" in p for p in glb.check(f, "character", LIMITS)["problems"])


# ---- asset list
def test_versions_and_changes(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("one")
    r = Registry(tmp_path / "r.json", tmp_path)
    add = lambda: r.add("a", {"f": f}, kind="prop", tool="t", recipe={}, licence="CC0-1.0")
    assert add()["version"] == 1 and add()["version"] == 1
    f.write_text("two")
    assert r.verify() == {"a": "changed"}
    assert add()["version"] == 2 and Registry(r.path, tmp_path).verify() == {"a": "ok"}
    f.unlink()
    assert r.verify() == {"a": "missing"}
    f.write_text("x")
    with pytest.raises(BadAsset):
        r.add("a", {"f": f}, kind="prop", tool="t", recipe={}, licence="")
    with pytest.raises(BadAsset):
        r.add("../a", {"f": f}, kind="prop", tool="t", recipe={}, licence="CC0-1.0")


# ---- content packs
def test_packs(place):
    kinds = {"room": "environment", "ana": "character", "leo": "character", "crate": "prop", "table": "prop", "stool": "prop", "lantern": "prop", "mia": "character", "sam": "character", "radio": "prop", "computer": "prop"}
    c = catalogue(place / "content", kinds)
    assert c["packs"] == ["starter"] and sum(i["player"] for i in c["items"]) == 1
    extra = place / "content/extra"
    extra.mkdir()
    (extra / "pack.json").write_text('{"needs": ["starter"], "items": [{"id": "c2", "kind": "prop", "asset": "crate"}]}')
    assert len(catalogue(place / "content", kinds)["items"]) == len(c["items"]) + 1
    (extra / "pack.json").write_text('{"needs": ["gone"], "items": [{"id": "crate", "kind": "prop", "asset": "crate"}, {"id": "z", "kind": "prop", "asset": "nope", "actions": ["fly"]}]}')
    with pytest.raises(BadAsset) as e:
        catalogue(place / "content", kinds)
    for word in ("gone", "already used", "nope", "fly"):
        assert word in str(e.value)
    (extra / "pack.json").write_text('{"enabled": false, "items": [{"id": "crate"}]}')
    assert catalogue(place / "content", kinds) == c


# ---- the runner
class Toy(Adapter):
    name = "toy"
    ops = {"make": "", "use": ""}

    def __init__(self, errors=()):
        super().__init__({}, Path("."))
        self.errors, self.calls = list(errors), 0

    def status(self):
        return {"ready": True, "detail": "", "fix": ""}

    def run(self, op, params, out):
        self.calls += 1
        if self.errors:
            e = self.errors.pop(0)
            if e:
                raise e
        out.mkdir(parents=True, exist_ok=True)
        f = out / "m.glb"
        f.write_bytes(tiny_glb(params.get("faces", 2)))
        return Result({"glb": f}, {"n": 3, "seen": params}, "prop", "CC0-1.0")


def runner(place, **tools):
    return Runner(Config.load(place, env={}), tools, sleep=lambda s: None, say=lambda s: None)


STEP = {"id": "a", "tool": "toy", "op": "make", "params": {}}


def test_busy_tools_are_tried_again_and_results_kept(place):
    toy = Toy([Temporary("busy"), Temporary("busy")])
    plan = {"name": "p", "steps": [STEP, {"id": "b", "tool": "toy", "op": "use", "params": {"file": "${a.glb}", "n": "${a.data.n}"}}]}
    assert runner(place, toy=toy).run(plan)["ok"] and toy.calls == 4
    r = runner(place, toy=toy).run(plan)
    assert [s["state"] for s in r["steps"]] == ["kept", "kept"] and toy.calls == 4
    (place / "out/p/a/m.glb").write_bytes(tiny_glb(3))  # a changed file is made again
    runner(place, toy=toy).run(plan)
    assert toy.calls == 5  # a again; b's input came back the same, so b is kept
    assert Runner(Config.load(place, env={}), {}).registry.items["b"]["parents"] == ["a"]


def test_fallback_and_optional(place):
    plan = {"name": "p", "steps": [{**STEP, "tool": "missing", "fallback": [{"tool": "gone", "op": "x"}, {"tool": "toy", "op": "make"}]},
                                   {"id": "c", "tool": "missing", "op": "x", "optional": True},
                                   {"id": "d", "tool": "toy", "op": "use", "params": {"x": "${c.glb?}"}},
                                   {"id": "e", "tool": "toy", "op": "use", "params": {"x": "${c.glb}"}, "fallback": {"tool": "toy", "op": "make"}}]}
    r = runner(place, toy=Toy()).run(plan)
    assert r["ok"] and [s["state"] for s in r["steps"]] == ["made by the fallback", "skipped", "made", "made by the fallback"]
    assert len(r["steps"][0]["problems"]) == 2


def test_failure_stops_the_plan_and_a_later_run_carries_on(place):
    plan = {"name": "p", "steps": [STEP, {"id": "b", "tool": "toy", "op": "make", "params": {"faces": 3}}, {"id": "c", "tool": "toy", "op": "make", "params": {"faces": 4}}]}
    toy = Toy([None, BadAsset("broken", "fix it")])
    r = runner(place, toy=toy).run(plan)
    assert not r["ok"] and len(r["steps"]) == 2 and r["steps"][1]["problems"][0]["do"] == "fix it"
    assert json.loads((place / "out/p/report.json").read_text()) == r
    r = runner(place, toy=toy).run(plan)
    assert r["ok"] and [s["state"] for s in r["steps"]] == ["kept", "made", "made"]


def test_unfit_models_never_get_through(place):
    r = runner(place, toy=Toy()).run({"name": "p", "steps": [{**STEP, "params": {"faces": 9000}}]})
    assert not r["ok"] and "9000 triangles" in r["steps"][0]["problems"][0]["why"]


# ---- Meshy, against the stand-in
@pytest.fixture
def meshy(place):
    state = {}
    s = fake_meshy(state)
    conf = {**Config.load(place, env={}).adapter("meshy"), "url": s.url, "allow_paid": True}
    make = lambda key="good-key", **k: Meshy({**conf, **k}, place, env={"MESHY_API_KEY": key}, sleep=lambda t: None)
    yield state, make
    s.close()


def test_meshy_makes_a_model(meshy, tmp_path):
    state, make = meshy
    state["polls"] = 2
    m = make()
    r = m.run("text_to_3d", {"prompt": "a lamp", "ai_model": "meshy-t2"}, tmp_path)
    assert glb.inspect(r.files["glb"])["triangles"] == 4 and m.spent == 20 and "Meshy" in r.licence
    assert state["posts"] == [("/v2/text-to-3d", {"prompt": "a lamp", "ai_model": "meshy-t2", "texture_model": "meshy-7"})]
    pic = tmp_path / "p.png"
    pic.write_bytes(b"\x89PNG")
    m.run("image_to_3d", {"file": str(pic), "texture": False}, tmp_path / "2")
    assert state["posts"][1][1]["image_url"].startswith("data:image/png;base64,") and state["posts"][1][1]["should_texture"] is False
    assert "1200 credits" in m.status()["detail"]


def test_meshy_asks_before_spending(meshy, tmp_path):
    state, make = meshy
    with pytest.raises(NeedsApproval):
        make(allow_paid=False).run("text_to_3d", {"prompt": "x"}, tmp_path)
    with pytest.raises(NeedsApproval):
        make(max_credits=0).run("text_to_3d", {"prompt": "x"}, tmp_path)
    with pytest.raises(NotReady):
        make("").run("text_to_3d", {"prompt": "x"}, tmp_path)
    with pytest.raises(NotReady) as e:
        make("wrong-secret").run("text_to_3d", {"prompt": "x"}, tmp_path)
    assert "wrong-secret" not in str(e.value) and "posts" not in state


def test_meshy_never_pays_twice(meshy, tmp_path):
    state, make = meshy
    state["polls"] = 1
    with pytest.raises(PipelineError):
        make(timeout=-1).run("text_to_3d", {"prompt": "x"}, tmp_path)  # stopped while it was still working
    make().run("text_to_3d", {"prompt": "x"}, tmp_path)
    assert len(state["posts"]) == 1
    state["fault"] = True
    with pytest.raises(PipelineError) as e:
        make().run("text_to_3d", {"prompt": "y"}, tmp_path)
    assert not isinstance(e.value, Temporary)  # an order without an answer is not sent again by itself


def test_meshy_refusals_and_faults(meshy, tmp_path):
    state, make = meshy
    state["busy"] = 1
    with pytest.raises(Temporary):
        make().run("text_to_3d", {"prompt": "x"}, tmp_path)
    state["fail"] = {"type": "server_error", "message": "try later"}
    with pytest.raises(Temporary):
        make().run("text_to_3d", {"prompt": "x"}, tmp_path)
    state["fail"] = {"type": "invalid_input", "message": "no"}
    with pytest.raises(NotSupported):
        make().run("text_to_3d", {"prompt": "x"}, tmp_path)
    state["reject"] = "not allowed"
    with pytest.raises(NotSupported):
        make().run("text_to_3d", {"prompt": "x"}, tmp_path)


# ---- AI providers can be swapped, and their answers are not trusted
def ai(place, replies, **k):
    from hive.providers import ProviderError, ScriptedProvider

    def make(spec):
        def say(role, system, user):
            if isinstance(replies[spec], Exception):
                raise ProviderError(str(replies[spec]))
            return replies[spec]
        return ScriptedProvider(spec, say)
    return AI({**Config.load(place, env={}).adapter("ai"), "providers": list(replies), **k}, place, make=make)


def test_what_counts_as_free(place):
    a = AI(Config.load(place, env={}).adapter("ai"), place)
    assert [a._free(x) for x in ("groq", "ollama:any", "openrouter", "openrouter:x/y:free", "openrouter:x/y", "mistral", "anthropic", "new")] == [True] * 4 + [False] * 4


def test_next_provider_takes_over(place, tmp_path):
    good = '```json\n{"kind":"table","size":[1.4,0.75,0.8],"colour":"#a87b4f"}\n```'
    a = ai(place, {"anthropic": good, "groq": RuntimeError("down"), "gemini": "I'd rather chat", "ollama": good})
    r = a.run("design_prop", {"prompt": "a table"}, tmp_path)
    assert r.data["provider"] == "ollama" and r.data["spec"]["kind"] == "table"  # anthropic costs money and that is off
    r = ai(place, {"anthropic": good}, allow_paid=True).run("design_prop", {"prompt": "a table"}, tmp_path)
    assert r.data["provider"] == "anthropic"
    with pytest.raises(NotReady):
        ai(place, {"groq": "no"}).run("design_prop", {"prompt": "a table"}, tmp_path)


@pytest.mark.parametrize("d", [{}, [], {"kind": "gun"}, {"kind": "table", "size": [1, 2]}, {"kind": "table", "size": [1, 2, 9999]},
                               {"kind": "table", "size": [1, float("nan"), 1]}, {"kind": "table", "size": [1, 1, 1], "colour": "red; import os"}])
def test_bad_recipes_are_refused(d):
    with pytest.raises(BadAsset):
        clean_prop(d)


# ---- ComfyUI recipes, Unity delivery, and the plans that ship
def test_workflow_values_keep_their_type():
    assert fill({"a": "{{n}}", "b": ["{{s}}", 0]}, {"n": 5, "s": "hi"}) == {"a": 5, "b": ["hi", 0]}
    with pytest.raises(PipelineError):
        fill("{{gone}}", {})


def test_unity_delivery(place):
    f = place / "x.fbx"
    f.write_bytes(b"fbx")
    (place / "content/starter/pack.json").write_text('{"items": [{"id": "c", "kind": "prop", "asset": "crate", "actions": ["look"]}]}')
    u = Unity(Config.load(place, env={}).adapter("unity"), place)
    a = {"id": "crate", "kind": "prop", "fbx": str(f), "facts": {"clips": {"walk": 1}}, "speeds": {"walk": 1.4}}
    r = u.run("deliver", {"assets": [a]}, place / "o")
    assert json.loads(r.files["assets"].read_text())["assets"][0] == {"id": "crate", "kind": "prop", "clips": ["walk"], "walk": 1.4, "run": 0}
    with pytest.raises(NotReady):
        u.run("build", {}, place / "o")
    with pytest.raises(BadAsset):
        u.run("deliver", {"assets": [{**a, "fbx": ""}]}, place / "o")


def test_shipped_plans_name_real_tools(place):
    r = Runner(Config.load(place, env={}))
    flows, known = r.tools["comfyui"].workflows(), r.tools["comfyui"].models()
    for flow in flows.values():
        assert all(m in known and known[m]["licence"] for m in flow["models"])
    for f in (place / "plans").glob("*.json"):
        for s in json.loads(f.read_text())["steps"]:
            back = s.get("fallback", [])
            for x in [s, *(back if isinstance(back, list) else [back])]:
                assert x["op"] in r.tools[x["tool"]].ops, (f.name, s["id"])
                assert x["tool"] != "comfyui" or x["params"]["workflow"] in flows
