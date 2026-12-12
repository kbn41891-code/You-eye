"""AI module pool: capability sorting and selecting only live-verified models."""
import json

from hive import pool


def test_capability_sorting():
    c = pool.gemini_capability
    assert c("gemini-embedding-001", ["embedContent"]) == "embedding"
    assert c("gemini-3.8-flash-tts", ["generateContent"]) == "speech"
    assert c("lyria-3.5", ["generateContent"]) == "music"
    assert c("gemini-nano-banana-3", ["generateContent"]) == "image"
    assert c("gemini-4-live", ["bidiGenerateContent"]) == "realtime"
    assert c("deep-research-preview-04-2026", ["generateContent"]) == "agent"
    assert c("gemma-4-31b-it", ["generateContent"]) == "text"


def test_quota_detail_tells_not_free_from_spent():
    free0 = "metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: 0, model: x, description: Generate content requests per day limit exceeded on Free Tier."
    spent = "metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: 20, model: x, description: Generate content requests per day limit exceeded on Free Tier. Please retry in 2h46m21.5s."
    assert "limit 0" in pool._quota_detail(free0)
    assert "(limit 20)" in pool._quota_detail(spent) and "2h46m21" in pool._quota_detail(spent)


def test_only_passed_models_are_used(tmp_path, monkeypatch):
    f = tmp_path / "pool.json"
    pool.save([pool.Result("gemini-a", "gemini", "text", "passed"), pool.Result("gemini-b", "gemini", "text", "quota"),
               pool.Result("local-llamacpp", "local", "text", "passed"),
               pool.Result("gemini-e", "gemini", "embedding", "passed")], f)
    monkeypatch.setattr(pool, "RESULTS", f)
    monkeypatch.setattr(pool, "load", lambda path=f: json.loads(f.read_text())["results"])
    assert pool.verified("text") == ["gemini:gemini-a", "llamacpp"]
    pool.save([pool.Result("gemini-b", "gemini", "text", "passed")], f)  # later check updates, keeps the rest
    assert pool.verified("text") == ["gemini:gemini-a,gemini-b", "llamacpp"]
