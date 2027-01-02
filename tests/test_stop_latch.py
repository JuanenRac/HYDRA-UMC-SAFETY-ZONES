# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - tests/test_stop_latch.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The optional latch of the stop (`--stop-latch`), and where a stop request goes as `GET /stats` says it. Simulated clock."""
from __future__ import annotations

import pytest

from hydra_umc_safety_zones.estop import NullEStopRequester
from hydra_umc_safety_zones.stop_latch import StopLatch
from hydra_umc_safety_zones.zone_occupancy import ZoneOccupancyConfigError, ZoneOccupancyEmitter, ZoneOccupancySettings, parse_zone_occupancy_settings

from test_droid_estop import FakeClock, _call, _check_body, _server


def _state(base: str) -> str:
    return _call(base, "GET", "/state")[1]["sdkSafetyState"]["state"]


def test_without_the_latch_a_clear_check_is_ready_again_and_there_is_no_rearm_route() -> None:
    with _server(None, FakeClock()) as (base, _):
        _call(base, "POST", "/check", _check_body(x=0.5))
        assert _call(base, "POST", "/check", _check_body())[1]["state"] == "ready"
        assert _call(base, "POST", "/rearm", {"confirm": True})[0] == 404


def test_with_the_latch_a_danger_stays_a_stop_until_a_rearm_after_a_clear_time() -> None:
    clock = FakeClock()
    with _server(None, clock) as (base, server):
        server.stop_latch = StopLatch(2.0)
        assert _call(base, "POST", "/check", _check_body(x=0.5))[1]["state"] == "danger"
        held = _call(base, "POST", "/check", _check_body())[1]
        assert held["state"] == "danger" and held["stopLatched"] is True and held["sdkSafetyState"]["state"] == "SAFE_STOP"
        assert _state(base) == "SAFE_STOP"
        clock.now += 60  # an old verdict stays the latched stop, it does not soften into "not confirmed"
        assert _state(base) == "SAFE_STOP"
        # the clear verdict is old now: no rearm on the word of a minute ago
        assert _call(base, "POST", "/rearm", {"confirm": True})[0] == 409
        _call(base, "POST", "/check", _check_body())
        assert _call(base, "POST", "/rearm", {"confirm": True}, token=None)[0] == 401
        assert _call(base, "POST", "/rearm", {})[0] == 400
        assert _call(base, "POST", "/rearm", {"confirm": True}) == (200, {"stopLatched": False})
        assert _call(base, "POST", "/check", _check_body())[1]["state"] == "ready"


def test_a_rearm_is_refused_before_the_minimum_clear_time_and_while_the_cell_is_not_clear() -> None:
    latch = StopLatch(2.0)
    latch.apply({"sdkSafetyState": {"state": "SAFE_STOP"}}, 0.0)
    assert latch.rearm(0.0, 5.0) == "the last check is not clear"
    latch.apply({"sdkSafetyState": {"state": "READY"}}, 1.0)
    assert "2 s" in str(latch.rearm(2.0, 5.0)) and latch.latched
    latch.apply({"sdkSafetyState": {"state": "INHIBITED"}}, 2.5)  # the clear time starts again
    latch.apply({"sdkSafetyState": {"state": "READY"}}, 3.0)
    assert latch.rearm(4.0, 5.0) is not None
    latch.apply({"sdkSafetyState": {"state": "READY"}}, 5.0)
    assert latch.rearm(5.0, 5.0) is None and not latch.latched


def test_a_latched_stop_drops_the_marks_that_would_keep_the_heartbeat_alive() -> None:
    latch = StopLatch(0.0)
    latch.apply({"sdkSafetyState": {"state": "SAFE_STOP"}}, 0.0)
    response = {"state": "inhibited", "sdkSafetyState": {"state": "INHIBITED"}, "armorInhibitOnly": True, "droidInhibitOnly": True}
    latch.apply(response, 1.0)
    assert "armorInhibitOnly" not in response and "droidInhibitOnly" not in response
    assert response["sdkSafetyState"]["state"] == "SAFE_STOP"


@pytest.mark.parametrize("bad", [-1.0, float("nan"), 4000.0])
def test_a_wrong_minimum_clear_time_is_refused(bad: float) -> None:
    with pytest.raises(ValueError):
        StopLatch(bad)


def test_stats_says_whether_a_stop_request_goes_anywhere() -> None:
    with _server(None, FakeClock()) as (base, server):
        assert _call(base, "GET", "/stats")[1]["estopTransport"] == "none"
        server.estop_requester = NullEStopRequester()
        assert _call(base, "GET", "/stats")[1]["estopTransport"] == "can"


def test_an_unknown_occupancy_is_said_only_when_it_is_switched_on() -> None:
    sent: list[bytes] = []

    def publish(topic: str, payload: bytes, retain: bool) -> None:
        sent.append(payload)

    unread = {"breaches": [], "sdkSafetyState": {"state": "INHIBITED"}}
    ZoneOccupancyEmitter(ZoneOccupancySettings(enabled=True), publish).observe(unread)
    assert sent == []
    settings = parse_zone_occupancy_settings({"enabled": True, "publishUnknown": True})
    emitter = ZoneOccupancyEmitter(settings, publish, lambda: 0.0, lambda: 5.0)
    emitter.observe(unread)
    emitter.observe({"breaches": [], "sdkSafetyState": {"state": "READY"}})
    assert sent == [b'{"known": false, "observed_at": 5, "occupied": []}', b'{"observed_at": 5, "occupied": []}']
    with pytest.raises(ZoneOccupancyConfigError):
        parse_zone_occupancy_settings({"publishUnknown": "yes"})
