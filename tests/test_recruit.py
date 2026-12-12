from types import SimpleNamespace as NS

from hive import recruit


class FakeHub:
    def __init__(self, models, infos):
        self.models, self.infos = models, infos

    def list_models(self, author=None, search=None, sort=None, limit=None):
        want = recruit._norm(search or "")
        return [NS(id=i, pipeline_tag=t) for i, t in self.models
                if (author is None or i.split("/")[0] == author) and want[:4] in recruit._norm(i)][:limit]

    def model_info(self, repo, files_metadata=False):
        return self.infos[repo]


def info(lic="apache-2.0", gated=False, params=3e9, files=(("model.safetensors", 6e9),)):
    return NS(card_data={"license": lic}, tags=[], gated=gated, siblings=[NS(rfilename=f, size=s) for f, s in files],
              safetensors=NS(total=params), pipeline_tag="text-generation", last_modified="2026-11-01", downloads=10)


def test_class_a_needs_ungated_permissive_weights():
    hub = FakeHub([("acme/Tiny-3B", "text-generation"), ("acme/Tiny-3B-GGUF", "text-generation")],
                  {"acme/Tiny-3B": info()})
    m = recruit.check_model(hub, "Tiny", "reasoning", "acme", "Tiny-3B")
    assert m["class"] == "A" and m["repo"] == "acme/Tiny-3B" and m["reasons"] == []
    assert m["hardware"].startswith("cpu here")


def test_gated_or_restrictive_is_class_b_with_reasons():
    hub = FakeHub([("acme/Gate-1B", "text-generation")], {"acme/Gate-1B": info(lic="cc-by-nc-4.0", gated="manual")})
    m = recruit.check_model(hub, "Gate", "reasoning", "acme", "Gate-1B")
    assert m["class"] == "B" and any("gated" in r for r in m["reasons"]) and any("cc-by-nc" in r for r in m["reasons"])


def test_loose_search_match_is_rejected():
    # The hub's fuzzy search returns a different model; it must not be taken as the candidate.
    hub = FakeHub([("acme/Phi-3-mini-4k", "text-generation")], {})
    m = recruit.check_model(hub, "Phi-4", "reasoning", "acme", "phi-4")
    assert m["class"] == "B" and "not found" in m["reasons"][0]


def test_wrong_kind_of_model_is_skipped():
    hub = FakeHub([("acme/Sana-Robot", "robotics"), ("acme/Sana-1024px", "text-to-image")], {"acme/Sana-1024px": info()})
    assert recruit.check_model(hub, "Sana", "image", "acme", "Sana")["repo"] == "acme/Sana-1024px"


def test_gguf_only_from_trusted_publishers_with_matching_name():
    hub = FakeHub([("someone/Phi-4-Uncensored-GGUF", None), ("philbert/Qwen-Cyber-GGUF", None),
                   ("bartowski/phi-4-GGUF", None), ("microsoft/phi-4-gguf", None)], {})
    hub.list_models = lambda **kw: [NS(id=i, pipeline_tag=None) for i, _ in hub.models]
    assert recruit.find_gguf(hub, "microsoft/phi-4") == "microsoft/phi-4-gguf"  # publisher's own build first
    hub.models = hub.models[:2]
    assert recruit.find_gguf(hub, "microsoft/phi-4") is None  # untrusted uploads are never picked


def test_hardware_estimates():
    assert recruit.hardware("reasoning", 3.0, 6).startswith("cpu here")
    assert recruit.hardware("reasoning", 24.0, 48).startswith("high-VRAM")
    assert recruit.hardware("image", None, 12).startswith("GPU")


def test_discover_spreads_across_publishers_checks_and_records(tmp_path, monkeypatch):
    out = tmp_path / "recruits.json"
    out.write_text('{"models": [{"repo": "acme/Known-1B"}]}')
    monkeypatch.setattr(recruit, "OUT", out)
    monkeypatch.setattr(recruit, "MODELS", [("A", "reasoning", "acme", "x"), ("B", "reasoning", "beta", "y")])
    listed = {"acme": [("acme/Known-1B", "text-generation"), ("acme/New-1B", "text-generation"), ("acme/New-2B", "text-generation"),
                       ("acme/New-3B", "text-generation"), ("acme/New-1B-GGUF", "text-generation"), ("acme/Robot", "robotics")],
              "beta": [("beta/Fresh-1B", "text-generation")]}

    class Hub:
        def list_models(self, author=None, search=None, sort=None, limit=None):
            rows = listed.get(author, []) if author else []
            if search:
                rows = [r for r in rows if recruit._norm(search) in recruit._norm(r[0])]
            return [NS(id=i, pipeline_tag=t) for i, t in rows]

        def model_info(self, repo, files_metadata=False):
            return info(lic="mit" if repo != "acme/New-2B" else "cc-by-nc-4.0")
    monkeypatch.setattr(recruit, "_api", lambda: Hub())
    import memory.ledger as L
    monkeypatch.setattr(L, "default_ledger", lambda root=None: L.Ledger(tmp_path / "led.sqlite"))
    r = recruit.discover(max_new=4, activate_n=0)
    found = {d["repo"]: d["class"] for d in recruit.load()["discovered"]}
    assert "beta/Fresh-1B" in found                       # the second publisher is reached, not starved
    assert "acme/Known-1B" not in found and "acme/Robot" not in found and "acme/New-1B-GGUF" not in found
    assert r["new"] == len(found) <= 4
    led = L.Ledger(tmp_path / "led.sqlite")
    assert led.entries("evidence")[0].title.startswith("Recruiter discovery")
    led.close()


def test_split_gguf_is_one_build_and_opens_part_one():
    from types import SimpleNamespace as F
    from hive.recruit import gguf_builds
    files = [F(rfilename="m-q4_k_m-00002-of-00002.gguf", size=3), F(rfilename="m-q4_k_m-00001-of-00002.gguf", size=4),
             F(rfilename="m-q8_0.gguf", size=9), F(rfilename="m-q4_k_m.gguf", size=7)]
    b = gguf_builds(files)
    assert set(b) == {"m-q4_k_m.gguf (split)", "m-q8_0.gguf", "m-q4_k_m.gguf"}  # single and split kept apart
    assert [f.rfilename for f in b["m-q4_k_m.gguf (split)"]] == ["m-q4_k_m-00001-of-00002.gguf", "m-q4_k_m-00002-of-00002.gguf"]


def test_failure_reason_names_the_cause():
    from hive.recruit import failure_reason
    assert failure_reason(-9, "llama_context: setting yarn\n") == "killed by signal 9 (likely out of memory); last log line: llama_context: setting yarn"
    assert failure_reason(1, "x\nValueError: Failed to load model\nmore noise\n") == "ValueError: Failed to load model (exit code 1)"


def test_pick_build_never_takes_a_crude_version():
    from hive.recruit import pick_build
    names = ["phi-4-TQ1_0.gguf", "phi-4-Q2_K.gguf", "phi-4-Q4_K.gguf", "phi-4-Q4_K_S.gguf", "phi-4-Q8_0.gguf"]
    assert pick_build({n: [n] for n in names})[0] == "phi-4-Q4_K.gguf"
    b = {"m-Q4_K_M.gguf (split)": ["a", "b"], "m-Q4_K_M.gguf": ["c"]}
    assert pick_build(b)[0] == "m-Q4_K_M.gguf"
    import pytest
    with pytest.raises(SystemExit):
        pick_build({"m-TQ1_0.gguf": ["x"], "m-Q2_K.gguf": ["y"]})


def test_failed_model_gets_the_other_route_and_routes_are_scored(tmp_path, monkeypatch):
    import json

    from hive import recruit_queue as rq
    monkeypatch.setattr(rq, "QUEUE", tmp_path / "q.json")
    monkeypatch.setattr(rq, "ROUTES", tmp_path / "routes.json")
    monkeypatch.setattr(rq, "_find_gguf", lambda repo: "pub/M-GGUF")
    it = {"repo": "org/M", "kind": "text"}
    rq.QUEUE.write_text(json.dumps({"items": [it]}))
    alt = rq.other_route(it)                                  # standard route failed -> GGUF route queued
    assert alt["route"] == "gguf" and alt["gguf"] == "pub/M-GGUF"
    q = json.loads(rq.QUEUE.read_text())
    q["items"][0]["attempted"] = "x"                          # the GGUF retry also failed
    rq.QUEUE.write_text(json.dumps(q))
    assert rq.other_route(q["items"][0]) is None              # both routes tried: no endless retries
    for _ in range(3):
        rq.learn_route("gguf", "passed", True)
        rq.learn_route("transformers", "too_big", False)
    assert rq.better_route() == "gguf"
    assert rq.failure_kind({"summary": "load or run failed: CUDA out of memory"}) == "too_big"


def test_picture_models_get_their_second_way_once(tmp_path, monkeypatch):
    import json

    from hive import recruit_queue as rq
    monkeypatch.setattr(rq, "QUEUE", tmp_path / "q.json")
    monkeypatch.setattr(rq, "_find_gguf", lambda repo: (_ for _ in ()).throw(AssertionError("no GGUF for pictures")))
    for kind, route, opt in (("vision", "vision-fp16", {"precision": "fp16"}),
                             ("image", "image-sequential", {"offload": "sequential"})):
        it = {"repo": f"org/{kind}", "kind": kind}
        rq.QUEUE.write_text(json.dumps({"items": [it]}))
        alt = rq.other_route(it)
        assert alt["route"] == route and alt["options"] == opt and alt["kind"] == kind
        q = json.loads(rq.QUEUE.read_text())
        q["items"][0]["attempted"] = "x"
        rq.QUEUE.write_text(json.dumps(q))
        assert rq.other_route(q["items"][0]) is None
