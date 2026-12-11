import time

import pytest

from hive import resources as rs
from memory.ledger import Ledger


def rows():
    return [dict(e) for e in rs.SEED]


def test_seed_has_every_registry_field_and_no_guessed_values():
    for e in rs.SEED:
        assert set(rs.FIELDS) <= set(e)
        assert e["status"] in rs.STAGES and e["category"] in rs.CATEGORIES
        assert e["sources"], f"{e['id']} must say where its facts come from"


def test_probe_records_measurements_and_failures(tmp_path):
    led = Ledger(tmp_path / "l.sqlite")
    r = rows()

    def broken():
        raise ConnectionError("down")
    rep = rs.probe(r, probes={"container": rs.probe_container, "kaggle-gpu": broken}, ledger=led)
    assert rep["container"]["capacity"]["cpus"] >= 1
    assert rs.find(r, "container")["measured_at"] != rs.UNKNOWN
    assert "down" in rep["kaggle-gpu"]["error"] and "probe failed" in rs.find(r, "kaggle-gpu")["notes"]
    assert led.entries("evidence")[0].title == "Resource probe"
    led.close()


def test_warnings_for_expiry_low_quota_and_missing_replacement():
    r = rows()
    soon = time.time() + 3600
    k = rs.find(r, "kaggle-gpu")
    k["expires_at"], k["capacity"] = rs._ts(soon), {"gpu_hours_left": 1.0}
    rs.find(r, "manus-credits")["replacement"] = rs.UNKNOWN
    ws = "\n".join(rs.warnings(r))
    assert "kaggle-gpu: resets or expires in" in ws and "only 1.0 GPU hours" in ws
    assert "manus-credits: temporary resource with no replacement" in ws


def test_plan_skips_exhausted_resources():
    r = rows()
    assert rs.plan("text_reasoning", r)["use"] == "gemini-free"
    rs.find(r, "kaggle-gpu")["capacity"] = {"gpu_hours_left": 0}
    p = rs.plan("gpu_large_model", r)
    assert p["use"] is None and "no GPU hours" in p["skipped"][0][1]
    with pytest.raises(ValueError):
        rs.plan("mining", r)


def test_free_only_rules_on_intake_and_pipeline_needs_evidence(tmp_path):
    led = Ledger(tmp_path / "l.sqlite")
    r = rows()
    with pytest.raises(rs.Refused):
        rs.propose(r, name="X GPU", provider="X", category="compute_gpu", claim="free", source="https://x",
                   needs_card=True)
    with pytest.raises(rs.Refused):
        rs.propose(r, name="Y credits", provider="Y", category="credits", claim="$300", source="https://y", renews=False)
    with pytest.raises(rs.Refused):
        rs.propose(r, name="Z", provider="Z", category="storage", claim="10 GB", source="trust me")
    e = rs.propose(r, name="Z Storage", provider="Z", category="storage", claim="10 GB free", source="https://z",
                   renews=True, ledger=led)
    assert e["status"] == "proposed" and "unverified" in e["notes"]
    with pytest.raises(ValueError):
        rs.advance(r, e["id"], "tested", "skipped a step")
    rs.advance(r, e["id"], "exists_verified", "official page checked")
    rs.advance(r, e["id"], "tested", "round trip ok")
    rs.advance(r, e["id"], "measured", "9.8 GB usable")
    with pytest.raises(ValueError):
        rs.advance(r, e["id"], "integrated", "looks good")  # no measured benefit
    rs.advance(r, e["id"], "integrated", "added as third replica", measured_benefit="+9.8 GB durable storage")
    assert rs.find(r, e["id"])["status"] == "integrated"
    led.close()


def test_continuity_reports_what_is_still_at_risk(tmp_path):
    led = Ledger(tmp_path / "l.sqlite")
    fake = {"backed_up": {"a": {}}, "unchanged": [], "problems": [], "backends": ["backup-local"]}
    rep = rs.continuity(ledger=led, root=tmp_path, backup_run=lambda **k: fake,
                        scrub=lambda root: {"under_replicated": 3, "lost": 0})
    risks = "\n".join(rep["at_risk"])
    assert "only on this container's disk" in risks and "not fully replicated" in risks
    assert led.entries("evidence")[0].title.startswith("Continuity check:")
    ok = {"backed_up": {}, "unchanged": ["a"], "problems": [], "backends": ["backup-local", "huggingface-backups"]}
    rep2 = rs.continuity(ledger=led, root=tmp_path, backup_run=lambda **k: ok,
                         scrub=lambda root: {"under_replicated": 0, "lost": 0},)
    # tmp_path is not a git repository, so git reports nothing uncommitted here
    assert rep2["at_risk"] == []
    assert led.entries("evidence")[0].title == "Continuity check: nothing at risk"
    led.close()


def test_storage_total_counts_only_safe_places_and_shortages_rank_lowest_first():
    from hive import resources
    rows = [
        {"id": "hf", "name": "HF", "category": "storage", "temporary": False, "status": "integrated",
         "capacity": {"safe_gb": 100, "used_gb": 10}},
        {"id": "gh", "name": "GH", "category": "storage", "temporary": False, "status": "integrated",
         "capacity": {"safe_gb": 1, "used_gb": 0.5}},
        {"id": "box", "name": "Box", "category": "compute_cpu", "temporary": True, "status": "integrated",
         "capacity": {"disk_free_gb": 5, "disk_total_gb": 100}},
        {"id": "m", "name": "Manus", "category": "agent", "temporary": False, "status": "integrated",
         "capacity": {"total_credits": 500, "today_allowance": 300, "spent_today": 150}},
    ]
    st = resources.storage_total(rows)
    assert st["safe_gb"] == 101 and st["used_gb"] == 10.5 and st["free_gb"] == 90.5   # the work disk is not safe storage
    short = resources.shortages(rows, resting={})
    assert [s["id"] for s in short] == ["box", "gh", "m", "hf"] and short[0]["left"] == 0.05


def test_orange_notice_counts_resources_under_half(monkeypatch):
    from hive import inbox, resources
    rows = [{"id": "box", "name": "Box", "category": "compute_cpu", "temporary": True, "status": "integrated",
             "capacity": {"disk_free_gb": 5, "disk_total_gb": 100}}]
    low = inbox.low_resources(rows, resting={})
    assert len(low["orange"]) == 1 and low["storage"]["safe_gb"] == 0
    snap = {"pending": [], "alerts": {"yellow": [], "green": [], "blue": []}, "resources": low}
    assert inbox.notice_text(snap).endswith("· 1 running low")
    assert resources.shortages([], resting={"a": "x", "b": "y"})[0]["title"] == "2 models resting at a free limit"
