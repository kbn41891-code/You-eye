"""The runner's per-step time limits and the phone-alert header fix (18 Dec 2026).

Half the runner's passes from 13 to 17 Dec were cut off by GitHub's 20-minute limit while an optional step waited on a
slow free model; and every scout step crashed on the 🔭 in its alert title.
"""
import base64
import time

import pytest

from hive import relay, runner

_REAL_PUBLISH = relay.publish   # taken before conftest swaps it for a refusal; _http is faked below


def test_a_slow_step_is_stopped_and_the_pass_goes_on():
    t0 = time.time()
    with pytest.raises(runner.OutOfTime):
        with runner.time_limit(0.3, "a slow model"):
            time.sleep(5)
    assert time.time() - t0 < 2


def test_a_step_with_no_time_left_is_skipped_not_started():
    ran = []
    with pytest.raises(runner.OutOfTime, match="no time left"):
        with runner.time_limit(0, "the scout"):
            ran.append(1)
    assert ran == []


def test_a_quick_step_is_untouched_and_the_alarm_is_cleared():
    with runner.time_limit(2, "quick"):
        x = 1 + 1
    assert x == 2
    time.sleep(2.2)   # an alarm left armed would fire here and fail the test


def test_out_of_time_is_caught_like_any_step_failure():
    # every runner step catches Exception and records it, so a stopped step never stops the pass
    assert issubclass(runner.OutOfTime, Exception)


def test_emoji_titles_are_encoded_for_the_phone():
    v = relay.header_value("🔭 Hive discovery")
    v.encode("latin-1")   # sendable
    assert v.startswith("=?UTF-8?B?") and v.endswith("?=")
    assert base64.b64decode(v[10:-2]).decode() == "🔭 Hive discovery"
    assert relay.header_value("plain title") == "plain title"
    assert relay.header_value(4) == "4"


def test_publish_sends_encoded_headers(monkeypatch):
    seen = {}
    monkeypatch.setattr(relay, "_http", lambda m, url, data=None, headers=None: seen.update(headers or {}) or b"")
    _REAL_PUBLISH("t", "body", {"Title": "🔭 Hive discovery", "Priority": "4"})
    for v in seen.values():
        v.encode("latin-1")
    assert seen["Priority"] == "4"
