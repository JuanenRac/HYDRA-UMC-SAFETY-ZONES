# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - tests/test_api.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
# =============================================================================
"""Real end-to-end HTTP tests: a real SafetyZonesServer (ThreadingHTTPServer)
hit with real urllib requests - same convention and fixture shapes as this
repo's own tests/test_cli.py."""
from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone

from hydra_umc_safety_zones.api import SafetyZonesServer


def _today_str():
    return datetime.now(timezone.utc).date().isoformat()


def _zones(calibration="valid"):
    payload = {
        "zones": [
            {"id": "warn1", "level": "warning", "min": {"x": 0, "y": 0, "z": 0}, "max": {"x": 10, "y": 10, "z": 10}},
            {"id": "danger1", "level": "danger", "min": {"x": 0, "y": 0, "z": 0}, "max": {"x": 2, "y": 2, "z": 2}},
        ]
    }
    if calibration == "valid":
        payload["calibration"] = {"version": "cal-1", "source": "manual", "calibrated_at": _today_str(), "max_age_days": 30}
    elif calibration == "expired":
        payload["calibration"] = {"version": "cal-0", "source": "manual", "calibrated_at": "2020-01-01", "max_age_days": 30}
    elif calibration != "missing":
        raise ValueError(f"unknown calibration fixture kind: {calibration!r}")
    return payload


def _detections(x, y, z):
    return {"objects": [{"id": "op1", "position": {"x": x, "y": y, "z": z}}]}


def _observation(*, active=True, fresh=True, error=None):
    # real evidence that `detections` was actually produced by an
    # active, recently-updated observer - see observation.py's own doc
    # comment. `fresh=True` uses the real current instant (never "today
    # at midnight", which could already be hours stale by the time a
    # test actually runs); `fresh=False` uses a real, unambiguously old
    # timestamp instead.
    observed_at = datetime.now(timezone.utc).isoformat() if fresh else "2020-01-01T00:00:00+00:00"
    return {
        "active": active,
        "observedAt": observed_at,
        "maxAgeSeconds": 3600,
        "error": error,
    }


def _post(url: str, body: dict) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def _get(url: str) -> tuple[int, dict]:
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


@contextmanager
def running_server() -> Iterator[str]:
    server = SafetyZonesServer(("127.0.0.1", 0), "test role")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_check_no_breach_is_ready(tmp_path) -> None:
    with running_server() as base:
        status, body = _post(f"{base}/check", {"zones": _zones(), "detections": _detections(50, 50, 50), "observation": _observation()})
        assert status == 200
        assert body["state"] == "ready"
        assert body["breaches"] == []
        # Real HYDRA-UMC-SDK-conformant field (F05) - the one a real
        # consumer like VISUAL-SERVOING-API's authorize_correction()
        # actually reads, distinct from this module's own lowercase
        # `state` above.
        assert body["sdkSafetyState"]["state"] == "READY"


def test_check_warning_breach(tmp_path) -> None:
    with running_server() as base:
        status, body = _post(f"{base}/check", {"zones": _zones(), "detections": _detections(5, 5, 5), "observation": _observation()})
        assert status == 200
        assert body["state"] == "warning"
        assert len(body["breaches"]) == 1
        assert body["breaches"][0]["zone_id"] == "warn1"
        assert body["estopRequests"] == []
        # Conservative real mapping (see to_sdk_safety_state's own header
        # comment) - a warning breach must not authorize a vision-driven
        # correction even though it doesn't e-stop the physical cell.
        assert body["sdkSafetyState"]["state"] == "INHIBITED"


def test_check_danger_breach_requests_estop(tmp_path) -> None:
    with running_server() as base:
        status, body = _post(f"{base}/check", {"zones": _zones(), "detections": _detections(1, 1, 1), "observation": _observation()})
        assert status == 200
        assert body["state"] == "danger"
        assert len(body["breaches"]) >= 1
        assert len(body["estopRequests"]) >= 1
        assert body["sdkSafetyState"]["state"] == "SAFE_STOP"


# --- observer health must gate READY over real HTTP too ---


def test_check_no_observation_field_inhibits_even_with_no_breach(tmp_path) -> None:
    # The exact real anti-pattern this fix closes: a caller not yet
    # updated to send "observation" at all (an old integration) must
    # never silently get "ready" back just because the field is absent.
    with running_server() as base:
        status, body = _post(f"{base}/check", {"zones": _zones(), "detections": _detections(50, 50, 50)})
        assert status == 200
        assert body["state"] == "inhibited"
        assert body["sdkSafetyState"]["state"] == "INHIBITED"


def test_check_disabled_observer_inhibits_even_with_empty_detections(tmp_path) -> None:
    # this project's own literal acceptance test over real HTTP: removing/never
    # sending detections while the observer itself is disabled must not
    # read as a confirmed-clear zone.
    with running_server() as base:
        status, body = _post(
            f"{base}/check",
            {"zones": _zones(), "detections": {"objects": []}, "observation": _observation(active=False)},
        )
        assert status == 200
        assert body["state"] == "inhibited"
        assert "disabled" in body["reason"]


def test_check_stale_observation_inhibits(tmp_path) -> None:
    with running_server() as base:
        status, body = _post(
            f"{base}/check",
            {"zones": _zones(), "detections": {"objects": []}, "observation": _observation(fresh=False)},
        )
        assert status == 200
        assert body["state"] == "inhibited"


def test_check_observer_internal_error_inhibits(tmp_path) -> None:
    with running_server() as base:
        status, body = _post(
            f"{base}/check",
            {"zones": _zones(), "detections": {"objects": []}, "observation": _observation(error="camera driver disconnected")},
        )
        assert status == 200
        assert body["state"] == "inhibited"
        assert "camera driver disconnected" in body["reason"]


def test_check_malformed_observation_returns_400(tmp_path) -> None:
    with running_server() as base:
        status, body = _post(
            f"{base}/check",
            {"zones": _zones(), "detections": _detections(50, 50, 50), "observation": {"active": "not-a-boolean"}},
        )
        assert status == 400


def test_check_missing_calibration_inhibits(tmp_path) -> None:
    with running_server() as base:
        status, body = _post(f"{base}/check", {"zones": _zones(calibration="missing"), "detections": _detections(500, 500, 500)})
        assert status == 200
        assert body["state"] == "inhibited"
        assert body["breaches"] == []
        assert body["sdkSafetyState"]["state"] == "INHIBITED"


def test_check_expired_calibration_inhibits_even_inside_danger_zone(tmp_path) -> None:
    with running_server() as base:
        status, body = _post(f"{base}/check", {"zones": _zones(calibration="expired"), "detections": _detections(1, 1, 1)})
        assert status == 200
        assert body["state"] == "inhibited"
        assert body["breaches"] == []
        assert body["sdkSafetyState"]["state"] == "INHIBITED"


def test_check_invalid_coordinate_returns_400(tmp_path) -> None:
    with running_server() as base:
        status, body = _post(f"{base}/check", {"zones": _zones(), "detections": _detections("NaN", 1, 1)})
        assert status == 400


def test_check_missing_field(tmp_path) -> None:
    with running_server() as base:
        status, body = _post(f"{base}/check", {"zones": _zones()})
        assert status == 400


# --- toolVelocityMps: real, bounded, fail-safe envelope scaling over HTTP ---


def test_check_omitted_velocity_matches_static_behavior(tmp_path) -> None:
    # Just outside the static danger zone (max corner (2,2,2)) but inside
    # the wider warning zone - no `toolVelocityMps` field at all must stay
    # exactly the pre-existing static outcome.
    with running_server() as base:
        status, body = _post(
            f"{base}/check",
            {"zones": _zones(), "detections": _detections(2.1, 1, 1), "observation": _observation()},
        )
        assert status == 200
        assert body["state"] == "warning"


def test_check_real_velocity_grows_the_danger_zone_over_http(tmp_path) -> None:
    # Same position as above - a real, non-zero toolVelocityMps now grows
    # the danger envelope enough to actually reach it.
    with running_server() as base:
        status, body = _post(
            f"{base}/check",
            {
                "zones": _zones(),
                "detections": _detections(2.1, 1, 1),
                "observation": _observation(),
                "toolVelocityMps": 2.0,
            },
        )
        assert status == 200
        assert body["state"] == "danger"
        assert any(b["zone_id"] == "danger1" for b in body["breaches"])


def test_check_zero_velocity_matches_omitted_velocity(tmp_path) -> None:
    with running_server() as base:
        status, body = _post(
            f"{base}/check",
            {
                "zones": _zones(),
                "detections": _detections(2.1, 1, 1),
                "observation": _observation(),
                "toolVelocityMps": 0,
            },
        )
        assert status == 200
        assert body["state"] == "warning"


def test_check_negative_velocity_returns_400(tmp_path) -> None:
    with running_server() as base:
        status, body = _post(
            f"{base}/check",
            {
                "zones": _zones(),
                "detections": _detections(50, 50, 50),
                "observation": _observation(),
                "toolVelocityMps": -1,
            },
        )
        assert status == 400


def test_check_non_numeric_velocity_returns_400(tmp_path) -> None:
    with running_server() as base:
        status, body = _post(
            f"{base}/check",
            {
                "zones": _zones(),
                "detections": _detections(50, 50, 50),
                "observation": _observation(),
                "toolVelocityMps": "fast",
            },
        )
        assert status == 400


def test_stats() -> None:
    with running_server() as base:
        status, body = _get(f"{base}/stats")
        assert status == 200
        assert body == {"role": "test role", "estopTransport": "none"}


def test_not_found() -> None:
    with running_server() as base:
        status, body = _get(f"{base}/nope")
        assert status == 404


def test_oversized_json_request_is_rejected_before_parsing() -> None:
    # Found while auditing the code: this
    # endpoint used to read Content-Length bytes with no upper bound
    # before parsing - an oversized/malformed header let a caller force
    # unbounded memory buffering. Confirmed real against a live server,
    # not just the helper function in isolation.
    from hydra_umc_safety_zones.api import MAX_BODY_BYTES

    with running_server() as base:
        raw = b"{" + b"x" * MAX_BODY_BYTES
        request = urllib.request.Request(
            f"{base}/check",
            data=raw,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            urllib.request.urlopen(request, timeout=5)
            raise AssertionError("expected an HTTPError for an oversized body")
        except urllib.error.HTTPError as error:
            assert error.code == 400
            assert str(MAX_BODY_BYTES) in json.loads(error.read())["error"]


# --- the extent of an object over real HTTP ---


def test_check_an_object_with_a_radius_that_reaches_a_zone_breaches_it(tmp_path) -> None:
    far = {"objects": [{"id": "op1", "position": {"x": 50, "y": 50, "z": 50}, "radiusM": 100}]}
    with running_server() as base:
        status, body = _post(f"{base}/check", {"zones": _zones(), "detections": far, "observation": _observation()})
        assert status == 200
        assert body["state"] == "danger"
        assert len(body["estopRequests"]) >= 1
        # the same position as a single point is far from every zone
        status, body = _post(f"{base}/check", {"zones": _zones(), "detections": _detections(50, 50, 50), "observation": _observation()})
        assert body["state"] != "danger"


def test_check_a_bad_radius_is_a_400_not_a_silent_point(tmp_path) -> None:
    with running_server() as base:
        for bad in (-1, "wide", True):
            payload = {"objects": [{"id": "op1", "position": {"x": 1, "y": 1, "z": 1}, "radiusM": bad}]}
            status, _ = _post(f"{base}/check", {"zones": _zones(), "detections": payload, "observation": _observation()})
            assert status == 400, bad


def test_the_decision_log_gets_one_line_per_verdict_and_is_off_by_default(tmp_path) -> None:
    log = tmp_path / "decisions.jsonl"
    server = SafetyZonesServer(("127.0.0.1", 0), "test role", decision_log=str(log))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}"
        _post(f"{base}/check", {"zones": _zones(), "detections": _detections(50, 50, 50), "observation": _observation()})
        _post(f"{base}/check", {"zones": _zones(), "detections": _detections(50, 50, 50)})
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
    lines = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert [line["state"] for line in lines] == ["ready", "inhibited"]
    assert all({"at", "reason", "sdkSafetyState", "breaches", "estopRequests"} <= set(line) for line in lines)
    with running_server() as base:
        _post(f"{base}/check", {"zones": _zones(), "detections": _detections(50, 50, 50), "observation": _observation()})
    assert len(log.read_text(encoding="utf-8").splitlines()) == 2


def test_state_has_no_verdict_before_the_first_check() -> None:
    with running_server() as base:
        status, body = _get(f"{base}/state")
        assert status == 404
        assert "state" not in body


def test_state_returns_the_last_verdict_with_the_time_it_was_reached() -> None:
    with running_server() as base:
        _post(f"{base}/check", {"zones": _zones(), "detections": _detections(50, 50, 50), "observation": _observation()})
        status, body = _get(f"{base}/state")
        assert status == 200
        assert body["sdkSafetyState"]["state"] == "READY"
        assert body["sdkSafetyState"]["timestamp_utc"]
        _post(f"{base}/check", {"zones": _zones(), "detections": _detections(1, 1, 1), "observation": _observation()})
        status, body = _get(f"{base}/state")
        assert status == 200
        assert body["sdkSafetyState"]["state"] != "READY"


def test_state_needs_the_token_when_one_is_configured() -> None:
    server = SafetyZonesServer(("127.0.0.1", 0), "test role", token="s3cret-token")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}/state"
        assert _get(url)[0] == 401
        req = urllib.request.Request(url, headers={"Authorization": "Bearer s3cret-token"})
        try:
            urllib.request.urlopen(req, timeout=5)
        except urllib.error.HTTPError as e:
            assert e.code == 404  # authorised, but no verdict yet
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_state_lists_the_zones_the_objects_are_in_and_how_many_stops_were_asked() -> None:
    with running_server() as base:
        _post(f"{base}/check", {"zones": _zones(), "detections": _detections(50, 50, 50), "observation": _observation()})
        status, body = _get(f"{base}/state")
        assert status == 200
        assert body["breaches"] == [] and body["breachCount"] == 0 and body["estopRequestCount"] == 0
        _post(f"{base}/check", {"zones": _zones(), "detections": _detections(1, 1, 1), "observation": _observation()})
        status, body = _get(f"{base}/state")
        assert status == 200
        assert body["breachCount"] == len(body["breaches"]) >= 1
        first = body["breaches"][0]
        assert set(first) == {"zone_id", "level", "object_id"}
        assert first["level"] in ("warning", "danger")
        assert "position" not in json.dumps(body["breaches"])
