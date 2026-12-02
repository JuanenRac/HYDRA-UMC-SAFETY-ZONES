# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - tests/test_motion_limit.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The limit of the tool speed of a motion request as the tool speed of the zones: off by default, a value that is not known is never safe. Evidence: simulator."""
from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone

import pytest

from hydra_umc_safety_zones.api import SafetyZonesServer
from hydra_umc_safety_zones.config import ConfigError
from hydra_umc_safety_zones.motion_limit import (
    HARD_TCP_SPEED_MM_S,
    MotionLimitConfigError,
    MotionLimitSettings,
    effective_tool_velocity_mps,
    parse_motion_limit,
    parse_motion_limit_settings,
)

ON = MotionLimitSettings(enabled=True)
OFF = MotionLimitSettings()


def test_the_settings_are_off_unless_the_file_turns_them_on() -> None:
    assert parse_motion_limit_settings(None) == OFF
    assert parse_motion_limit_settings({}) == OFF
    assert parse_motion_limit_settings({"enabled": True}) == ON
    for bad in ("yes", [], {"enabled": "true"}, {"enabled": 1}, {"enabled": True, "extra": 1}):
        with pytest.raises(MotionLimitConfigError):
            parse_motion_limit_settings(bad)


def test_a_limit_that_is_not_known_is_refused_never_repaired() -> None:
    for bad in (0, -1, 250.01, 1000, float("nan"), float("inf"), "50", True, None, [50], {"v": 50}):
        with pytest.raises(ConfigError):
            parse_motion_limit(bad)
    assert parse_motion_limit(1) == 1.0
    assert parse_motion_limit(250) == HARD_TCP_SPEED_MM_S


def test_with_the_option_off_nothing_changes_and_a_limit_is_refused() -> None:
    assert effective_tool_velocity_mps(None, None, OFF) is None
    assert effective_tool_velocity_mps(0.4, None, OFF) == 0.4
    with pytest.raises(ConfigError):
        effective_tool_velocity_mps(None, 50, OFF)


def test_with_the_option_on_the_larger_of_the_limit_and_the_measured_speed_is_used() -> None:
    assert effective_tool_velocity_mps(None, 50, ON) == pytest.approx(0.05)
    assert effective_tool_velocity_mps(0.01, 50, ON) == pytest.approx(0.05)
    assert effective_tool_velocity_mps(0.3, 50, ON) == pytest.approx(0.3)


def test_with_the_option_on_an_unknown_speed_is_the_ceiling_never_zero() -> None:
    assert effective_tool_velocity_mps(None, None, ON) == pytest.approx(HARD_TCP_SPEED_MM_S / 1000)
    assert effective_tool_velocity_mps(None, None, ON) > 0


def _today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _zones() -> dict:
    return {
        "zones": [
            {"id": "warn1", "level": "warning", "min": {"x": 0, "y": 0, "z": 0}, "max": {"x": 10, "y": 10, "z": 10}},
            {"id": "danger1", "level": "danger", "min": {"x": 0, "y": 0, "z": 0}, "max": {"x": 2, "y": 2, "z": 2}},
        ],
        "calibration": {"version": "cal-1", "source": "manual", "calibrated_at": _today(), "max_age_days": 30},
    }


def _check(base: str, x: float, **extra) -> tuple[int, dict]:
    body = {
        "zones": _zones(),
        "detections": {"objects": [{"id": "op1", "position": {"x": x, "y": 1, "z": 1}}]},
        "observation": {"active": True, "observedAt": datetime.now(timezone.utc).isoformat(), "maxAgeSeconds": 3600, "error": None},
        **extra,
    }
    request = urllib.request.Request(f"{base}/check", data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


@contextmanager
def running_server(settings: MotionLimitSettings) -> Iterator[str]:
    server = SafetyZonesServer(("127.0.0.1", 0), "test role")
    server.motion_limit = settings
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_over_http_the_option_off_keeps_the_verdict_and_refuses_the_field() -> None:
    with running_server(OFF) as base:
        status, body = _check(base, 2.01)
        assert (status, body["state"]) == (200, "warning")
        status, body = _check(base, 2.01, motionLimitMmS=250)
        assert status == 400


def test_over_http_the_limit_grows_the_zones_and_an_unknown_speed_is_the_ceiling() -> None:
    with running_server(ON) as base:
        # 250 mm/s is 0.0375 m of margin, 50 mm/s is 0.0075 m: the danger zone ends at 2
        assert _check(base, 2.01, motionLimitMmS=250)[1]["state"] == "danger"
        assert _check(base, 2.01, motionLimitMmS=50)[1]["state"] == "warning"
        assert _check(base, 2.005, motionLimitMmS=50)[1]["state"] == "danger"
        assert _check(base, 2.01)[1]["state"] == "danger"  # nothing said: the ceiling, never zero
        for bad in (0, -5, 251, "50", True):
            status, _body = _check(base, 50, motionLimitMmS=bad)
            assert status == 400, bad
