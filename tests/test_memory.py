"""Memory tests (spec 02 §19): save/retrieve, semantic retrieval, cross-agent retrieval, source
attribution, conflict preservation, version recovery, index rebuilding, large knowledge bases."""
import time
import zlib

import numpy as np
import pytest

from memory import AccessDenied, Memory, chunk_text, extract_text
from memory.embed import Embedder, normalize


class HashEmbedder(Embedder):
    """TEST DOUBLE: hashed bag of words. Fast and deterministic; not a semantic model."""
    name, dim = "test:hash", 256

    def embed(self, texts, *, query=False):
        m = np.zeros((len(texts), self.dim), np.float32)
        for i, t in enumerate(texts):
            for w in t.lower().split():
                m[i, zlib.crc32(w.encode()) % self.dim] += 1
        return normalize(m)


@pytest.fixture
def mem(tmp_path):
    return Memory(tmp_path / "m", HashEmbedder())


def test_save_and_retrieve_original(mem):
    mem.remember("notes/a.md", "The lander has three fuel tanks.", agent="atlas")
    assert mem.get("notes/a.md") == "The lander has three fuel tanks."
    assert mem.search("fuel tanks")[0].name == "notes/a.md"


def test_source_attribution(mem):
    mem.remember("research/gravity.md", "Lunar gravity is 1.62 m/s2.", kind="research", agent="juno",
                 source="https://example.org/moon", provenance={"task": "physics-research"})
    h = mem.search("lunar gravity")[0]
    assert (h.agent, h.source, h.kind, h.version) == ("juno", "https://example.org/moon", "research", 1)
    assert h.provenance == {"task": "physics-research"} and h.created > 0


def test_version_recovery_and_history(mem):
    mem.remember("design.md", "Player has 3 lives.")
    mem.remember("design.md", "Player has 5 lives.")
    mem.remember("design.md", "Player has 5 lives.")  # unchanged: no new version
    assert [v["version"] for v in mem.versions("design.md")] == [1, 2]
    assert mem.get("design.md", 1) == "Player has 3 lives."
    assert all(h.version == 2 for h in mem.search("lives"))  # current only by default
    assert {h.version for h in mem.search("lives", include_history=True)} == {1, 2}


def test_conflicts_are_preserved_and_surfaced(mem):
    mem.remember("a.md", "Enemies should respawn every 30 seconds.", agent="atlas")
    mem.remember("b.md", "Enemies must never respawn; it cheapens combat.", agent="juno")
    mem.link("b.md", "a.md", "contradicts", note="respawn policy", agent="orion")
    hits = mem.search("enemies respawn")
    assert {h.name for h in hits} == {"a.md", "b.md"}
    assert all(h.conflicts and h.conflicts[0]["note"] == "respawn policy" for h in hits)
    with pytest.raises(Exception):
        mem.link("a.md", "b.md", "is-better-than")


def test_cross_agent_retrieval_and_permissions(mem):
    writer = mem.handle("researcher", write=True)
    reader = mem.handle("builder")
    writer.remember("findings.md", "Use a fixed timestep of one sixtieth of a second.")
    assert reader.search("fixed timestep")[0].agent == "researcher"
    with pytest.raises(AccessDenied):
        reader.remember("x.md", "nope")


def test_game_domain_is_isolated_from_development(mem):
    mem.remember("secrets/plan.md", "Boss weakness is the left eye.", domain="development")
    npc = mem.handle("npc-guard", domain="game", write=True)
    npc.remember("guard-memory.md", "The player stole bread from the market.")
    assert all(h.name != "secrets/plan.md" for h in npc.search("boss weakness eye"))
    with pytest.raises(AccessDenied):
        npc.search("boss weakness", domain="development")
    assert all(h.name != "guard-memory.md" for h in mem.search("stole bread"))  # dev search does not see game memories by default
    assert mem.search("stole bread", domain="game")[0].name == "guard-memory.md"


def test_index_rebuild_from_originals(mem):
    for i in range(20):
        mem.remember(f"doc{i}.md", f"Document {i} discusses topic{i} in depth.")
    before = [(h.name, h.chunk) for h in mem.search("topic7 depth")]
    mem.db.executescript("DELETE FROM vectors; DELETE FROM chunks; INSERT INTO chunks_fts(chunks_fts) VALUES('delete-all');")
    assert mem.search("topic7") == []  # index destroyed
    stats = mem.rebuild_index()
    assert stats["chunks"] == 20 and stats["vectors"] == 20
    assert [(h.name, h.chunk) for h in mem.search("topic7 depth")] == before


def test_memory_survives_restart(tmp_path):
    m1 = Memory(tmp_path / "m", HashEmbedder())
    m1.remember("keep.md", "Persistent fact about anchors.")
    m1.db.close()
    m2 = Memory(tmp_path / "m", HashEmbedder())
    assert m2.search("anchors")[0].name == "keep.md"


def test_keyword_only_when_no_embedder(tmp_path):
    m = Memory(tmp_path / "m")
    m.remember("a.md", "Grappling hook mechanics.")
    hits = m.search("grappling hook")
    assert hits[0].matched_by == ["keyword"] and m.stats()["semantic"].startswith("unavailable")


def test_large_knowledge_base_search(tmp_path):
    m = Memory(tmp_path / "m", HashEmbedder())
    t0 = time.time()
    for i in range(3000):
        m.remember(f"kb/{i}.md", f"Entry {i}: creature{i % 97} lives in biome{i % 13} and eats plant{i % 31}.")
    ingest = time.time() - t0
    t0 = time.time()
    hits = m.search("creature42 biome3", k=5)
    took = time.time() - t0
    assert hits and all("creature42" in h.text or "biome3" in h.text for h in hits)
    assert took < 1.0, f"search took {took:.2f}s"
    print(f"3000 docs ingested in {ingest:.1f}s, hybrid search {took * 1000:.0f} ms")


def test_text_extraction_and_chunking():
    assert "Hello world" in extract_text("p.html", b"<html><style>x{}</style><p>Hello <b>world</b></p></html>")
    assert "x{}" not in extract_text("p.html", b"<style>x{}</style><p>a</p>")
    assert extract_text("img.png", b"\x89PNG\xff\xfe") == ""
    chunks = chunk_text("para one\n\n" + "y" * 3000, size=1200, overlap=150)
    assert chunks[0] == "para one" and all(len(c) <= 1200 for c in chunks)


@pytest.mark.skipif(not __import__("memory.embed", fromlist=["x"]).DEFAULT_MODEL.exists(),
                    reason="local embedding model not downloaded")
def test_real_semantic_retrieval(tmp_path):
    """Uses the real local model: finds meaning, not shared words."""
    pytest.importorskip("llama_cpp")  # optional: the local model library
    from memory import LocalEmbedder
    m = Memory(tmp_path / "m", LocalEmbedder())
    m.remember("a.md", "Wolves hunt in packs and track prey across long distances.")
    m.remember("b.md", "The save file is written atomically to avoid corruption.")
    m.remember("c.md", "Rainfall feeds rivers that flood the lowland farms each spring.")
    hits = m.search("predators cooperating to chase animals", k=1, mode="semantic")
    assert hits[0].name == "a.md"
    hits = m.search("protecting player progress from data loss", k=1, mode="semantic")
    assert hits[0].name == "b.md"
