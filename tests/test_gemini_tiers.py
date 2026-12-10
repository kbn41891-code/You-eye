"""Gemini memory tiers against an in-process fake of the google-genai client, plus an opt-in
live test (YOUEYE_LIVE_GEMINI=1 and GEMINI_API_KEY set) that talks to the real API."""
import datetime as dt
import itertools
import os
from types import SimpleNamespace as NS

import pytest

from memory import Memory
from memory.gemini_tiers import GeminiMemory


class FakeGemini:
    """Just enough of google.genai.Client for the tiers. The fake model answers with the text of
    every file or store document it was given, so tests can see what it could read."""

    def __init__(self):
        self.ids = itertools.count(1)
        self.blobs, self.stores, self.docs, self.calls = {}, {}, {}, []
        c = self
        self.files = NS(upload=self._upload, delete=self._fdelete, list=lambda: list(self.blobs.values()))
        self.file_search_stores = NS(
            create=self._screate, list=lambda: list(self.stores.values()),
            upload_to_file_search_store=self._index,
            documents=NS(list=lambda parent: [d for d in c.docs.values() if d.name.startswith(parent)],
                         delete=lambda name, config=None: c.docs.pop(name)))
        self.operations = NS(get=lambda op: op)
        self.models = NS(generate_content=self._generate)

    def _upload(self, file, config):
        n = f"files/f{next(self.ids)}"
        f = NS(name=n, uri=f"https://fake/{n}", display_name=config.display_name, mime_type=config.mime_type,
               size_bytes=0, expiration_time=dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=48),
               text=file.read().decode())
        self.blobs[n] = f
        return f

    def _fdelete(self, name):
        self.blobs.pop(name)

    def _screate(self, config):
        s = NS(name=f"fileSearchStores/s{next(self.ids)}", display_name=config["display_name"])
        self.stores[s.name] = s
        return s

    def _index(self, file_search_store_name, file, config):
        d = NS(name=f"{file_search_store_name}/documents/d{next(self.ids)}", display_name=config["display_name"],
               size_bytes=0, text=file.read().decode(),
               custom_metadata=[NS(key=m["key"], string_value=m.get("string_value"),
                                   numeric_value=m.get("numeric_value")) for m in config["custom_metadata"]])
        self.docs[d.name] = d
        return NS(done=True, error=None, response=NS(document_name=d.name))

    def _generate(self, model, contents, config=None):
        self.calls.append(model)
        seen = []
        if config and config.tools:
            for store in config.tools[0].file_search.file_search_store_names:
                seen += [d for d in self.docs.values() if d.name.startswith(store)]
            chunks = [NS(retrieved_context=NS(title=d.display_name, text=d.text)) for d in seen]
            text = " | ".join(d.text for d in seen)
            return NS(text=text, candidates=[NS(grounding_metadata=NS(grounding_chunks=chunks))])
        for p in contents:
            uri = getattr(getattr(p, "file_data", None), "file_uri", None)
            if uri:
                seen.append(self.blobs[uri.removeprefix("https://fake/")].text)
        return NS(text=" | ".join(seen), candidates=[])


@pytest.fixture
def mem(tmp_path):
    m = Memory(tmp_path / "mem")
    m.remember("design.md", "Player has 3 lives.")
    m.remember("lore.md", "The guard is called Osric.", domain="game")
    return m


def test_long_term_sync_only_sends_changes_and_replaces_old_versions(mem):
    fake = FakeGemini()
    gm = GeminiMemory(mem, client=fake)
    assert gm.sync() == {"sent": 1, "unchanged": 0, "no_text": 0, "failed": {}}
    assert gm.sync()["sent"] == 0
    mem.remember("design.md", "Player has 5 lives.")
    assert gm.sync()["sent"] == 1
    ans = gm.ask("How many lives?")
    assert ans.text == "Player has 5 lives." and ans.sources[0] == {"name": "design.md", "version": 2,
                                                                    "snippet": "Player has 5 lives."}
    assert len(fake.docs) == 1  # version 1's document was removed


def test_domains_are_separate_stores(mem):
    gm = GeminiMemory(mem, client=FakeGemini())
    gm.sync("development"), gm.sync("game")
    assert "Osric" not in gm.ask("guard?", "development").text
    assert gm.ask("guard?", "game").text == "The guard is called Osric."
    with pytest.raises(ValueError):
        gm.long.store("secret")


def test_short_term_stage_reuse_and_reupload_after_expiry(mem):
    fake = FakeGemini()
    gm = GeminiMemory(mem, client=fake)
    first = gm.stage(["design.md"])[0]
    assert gm.stage(["design.md"])[0]["file_name"] == first["file_name"]  # still fresh: reused
    gm.short.s.q("UPDATE staged SET expires=0")  # simulate Google's 48 h deletion
    fake.blobs.clear()
    assert gm.ask("lives?", names=["design.md"]).text == "Player has 3 lives."  # re-sent from the original
    with pytest.raises(KeyError):
        gm.stage(["missing.md"])


def test_state_is_rebuilt_from_gemini_listing(mem, tmp_path):
    fake = FakeGemini()
    GeminiMemory(mem, client=fake).sync()
    GeminiMemory(mem, client=fake).stage(["design.md"])
    (tmp_path / "mem" / "gemini-state.sqlite").unlink()  # new machine
    gm = GeminiMemory(mem, client=fake)
    assert gm.long.reconcile("development") == 1 and gm.short.reconcile() == 1
    assert gm.sync()["sent"] == 0 and len(fake.stores) == 1  # found the existing store, nothing re-sent
    assert gm.short.is_live("design.md", "development")


@pytest.mark.skipif(not (os.environ.get("YOUEYE_LIVE_GEMINI") and os.environ.get("GEMINI_API_KEY")),
                    reason="live Gemini test: set YOUEYE_LIVE_GEMINI=1")
def test_live_round_trip(tmp_path):
    m = Memory(tmp_path / "mem")
    m.remember("probe.md", "You-eye live probe. The release codename is KESTREL.")
    gm = GeminiMemory(m, prefix=f"youeye-test-{os.getpid()}")
    try:
        assert gm.sync()["sent"] == 1
        assert "KESTREL" in gm.ask("What is the release codename? One word.").text.upper()
        assert "KESTREL" in gm.ask("What is the release codename? One word.", names=["probe.md"]).text.upper()
    finally:
        gm.short.forget("probe.md", "development")
        store = gm.long.status().get("development", {}).get("store")
        if store:
            gm.long.c.file_search_stores.delete(name=store, config={"force": True})


def test_provider_moves_to_next_model_when_daily_quota_is_spent(monkeypatch):
    from google.genai import errors
    from hive import gemini_provider as gp
    monkeypatch.setattr(gp, "_benched", {})
    daily = {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message":
             "Quota exceeded: GenerateRequestsPerDayPerProjectPerModel-FreeTier. Please retry in 3h9m55.2s."}}
    calls = []

    def generate_content(model, contents, config=None):
        calls.append(model)
        if model == "big":
            raise errors.ClientError(429, daily)
        return NS(text="ok", candidates=[], usage_metadata=None)

    p = gp.GeminiProvider(["big", "small"], client_=NS(models=NS(generate_content=generate_content)))
    assert p.complete("s", "u").model == "small"
    assert p.complete("s", "u").model == "small" and calls == ["big", "small", "small"]  # big stays benched
    assert not gp.available("big") and gp.available("small")
