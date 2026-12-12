"""Kaggle runner guard: no jobs if paid scaling is on or free GPU time is short."""
import pytest

from hive import kaggle_gpu as k


def fake_quota(pay, used_s):
    return lambda method, path, body=None, raw=False: {
        "quotaRefreshTime": "2026-12-12T00:00:00Z",
        "gpuQuota": {"isPayToScaleEnabled": pay, "totalTimeAllowed": {"seconds": 108000}, "timeUsed": {"seconds": used_s},
                     "timeReserved": {"seconds": 0}}}


def test_refuses_when_pay_to_scale_is_on(monkeypatch):
    monkeypatch.setattr(k, "_req", fake_quota(True, 0))
    with pytest.raises(k.KaggleGuard, match="pay to scale"):
        k.check(1)


def test_refuses_when_free_hours_are_short(monkeypatch):
    monkeypatch.setattr(k, "_req", fake_quota(False, 107000))
    with pytest.raises(k.KaggleGuard, match="free GPU hours"):
        k.check(1)


def test_allows_free_job(monkeypatch):
    monkeypatch.setattr(k, "_req", fake_quota(False, 3600))
    assert k.check(2)["gpu_hours_left"] == 29.0
