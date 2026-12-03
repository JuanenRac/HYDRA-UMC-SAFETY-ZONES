# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - tests/test_serve_startup_refusals.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""`serve` refuses to start, with exit code 2 and a reason, whenever a setting would leave the service open or half configured."""
from __future__ import annotations

import json
import socket
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from hydra_umc_safety_zones.api import SafetyZonesServer
from hydra_umc_safety_zones.main import main


def zones() -> dict[str, Any]:
    return {"zones": [{"id": "d", "level": "danger", "min": {"x": 0, "y": 0, "z": 0}, "max": {"x": 2, "y": 2, "z": 2}}],
            "calibration": {"version": "c", "source": "manual", "calibrated_at": datetime.now(timezone.utc).date().isoformat(), "max_age_days": 30}}


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


@pytest.fixture
def no_serving(monkeypatch: pytest.MonkeyPatch) -> None:
    def serve_forever(self: SafetyZonesServer, *args: Any, **kwargs: Any) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(SafetyZonesServer, "serve_forever", serve_forever)
    monkeypatch.setattr(SafetyZonesServer, "start_watcher", lambda self: None)


def serve(tmp_path: Path, *extra: str, block: dict[str, Any] | None = None, raw: str | None = None) -> int:
    path = tmp_path / "zones.json"
    path.write_text(raw if raw is not None else json.dumps({**zones(), **(block or {})}), encoding="utf-8")
    return main(["serve", "--port", str(free_port()), "--zones-file", str(path), *extra])


def test_without_a_zones_file_the_service_does_not_start_unless_the_test_setting_is_given(no_serving: None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    monkeypatch.delenv("SAFETY_ZONES_ALLOW_REQUEST_ZONES", raising=False)
    assert main(["serve", "--port", str(free_port())]) == 2
    assert "--zones-file is required" in capsys.readouterr().err
    assert main(["serve", "--port", str(free_port()), "--allow-request-zones"]) == 0
    assert "WARNING: zones and calibration come from each request" in capsys.readouterr().out
    monkeypatch.setenv("SAFETY_ZONES_ALLOW_REQUEST_ZONES", "1")
    assert main(["serve", "--port", str(free_port())]) == 0
    monkeypatch.setenv("SAFETY_ZONES_ALLOW_REQUEST_ZONES", "yes")
    assert main(["serve", "--port", str(free_port())]) == 2


def test_a_zones_file_that_is_missing_or_not_json_stops_the_start(no_serving: None, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert main(["serve", "--port", str(free_port()), "--zones-file", str(tmp_path / "none.json")]) == 2
    assert "could not load --zones-file" in capsys.readouterr().err
    assert serve(tmp_path, raw="{not json") == 2
    assert "could not load --zones-file" in capsys.readouterr().err


def test_a_signature_file_without_a_key_and_a_bad_signature_stop_the_start(no_serving: None, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert serve(tmp_path, "--zones-signature-file", str(tmp_path / "zones.json.sig")) == 2
    assert "--zones-signature-file needs --zones-key-file" in capsys.readouterr().err
    key = tmp_path / "zones.key"
    key.write_text("k" * 40, encoding="utf-8")
    assert serve(tmp_path, "--zones-key-file", str(key)) == 2  # there is no signature next to the file
    assert "--zones-key-file:" in capsys.readouterr().err


@pytest.mark.parametrize("value", ["nan", "inf", "-1", "3601", "-0.5"])
def test_the_age_of_the_state_must_be_between_zero_and_an_hour(no_serving: None, tmp_path: Path, capsys: pytest.CaptureFixture, value: str) -> None:
    assert serve(tmp_path, "--state-max-age-seconds", value) == 2
    assert "--state-max-age-seconds must be from 0 to 3600" in capsys.readouterr().err


def test_an_age_of_zero_is_allowed_with_a_warning_and_the_edge_of_an_hour_too(no_serving: None, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert serve(tmp_path, "--state-max-age-seconds", "0") == 0
    assert "WARNING: --state-max-age-seconds 0" in capsys.readouterr().out
    assert serve(tmp_path, "--state-max-age-seconds", "3600") == 0
    assert "WARNING: --state-max-age-seconds 0" not in capsys.readouterr().out


def test_an_address_that_is_not_loopback_needs_a_token_or_an_identity(no_serving: None, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert serve(tmp_path, "--addr", "0.0.0.0") == 2
    assert "is not loopback" in capsys.readouterr().err
    assert serve(tmp_path, "--addr", "::") == 2
    assert serve(tmp_path, "--addr", "0.0.0.0", "--token", "t" * 24) == 0
    assert "requires a bearer token" in capsys.readouterr().out
    for loopback in ("127.0.0.1", "localhost", "::1"):
        assert serve(tmp_path, "--addr", loopback) in (0, 2)  # whatever the system does with the socket, it is not refused for the address
    assert "is not loopback" not in capsys.readouterr().err


def test_the_observer_token_must_differ_from_the_token_of_the_service(no_serving: None, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert serve(tmp_path, "--token", "same-token-value", "--observer-token", "same-token-value") == 2
    assert "--observer-token must differ" in capsys.readouterr().err
    assert serve(tmp_path, "--token", "service-token-value", "--observer-token", "observer-token-value") == 0
    assert "observer token on" in capsys.readouterr().out


def test_a_hold_that_would_actuate_needs_the_can_bus(no_serving: None, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert serve(tmp_path, "--hold", "--hold-actuate") == 2
    assert "--hold-actuate needs --can-estop-config" in capsys.readouterr().err
    assert serve(tmp_path, "--hold") == 0
    assert "recorded only" in capsys.readouterr().out


def test_tool_arms_and_a_motion_limit_say_what_they_do(no_serving: None, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert serve(tmp_path, "--tool-arms", block={"motionLimit": {"enabled": True}}) == 0
    out = capsys.readouterr().out
    assert "tool arms on" in out and "motion limit:" in out and "250 mm/s" in out


def test_a_can_configuration_that_cannot_be_used_stops_the_start(no_serving: None, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    disabled = tmp_path / "can.json"
    disabled.write_text(json.dumps({"enabled": False}), encoding="utf-8")
    assert serve(tmp_path, "--can-estop-config", str(disabled)) == 2
    assert "--can-estop-config" in capsys.readouterr().err
    assert serve(tmp_path, "--can-estop-config", str(tmp_path / "none.json")) == 2


@pytest.mark.parametrize(
    ("block", "words"),
    [
        ("armorAlarm", "armorAlarm"),
        ("droidEstop", "droidEstop"),
        ("faultEvents", "faultEvents"),
        ("zoneOccupancy", "zoneOccupancy"),
        ("recordTrigger", "recordTrigger"),
        ("cellState", "cellState"),
        ("motionLimit", "motionLimit"),
    ],
)
def test_a_block_of_settings_that_is_not_an_object_stops_the_start_and_names_the_block(
    no_serving: None, tmp_path: Path, capsys: pytest.CaptureFixture, block: str, words: str
) -> None:
    assert serve(tmp_path, block={block: "on"}) == 2
    assert f"invalid {words} settings" in capsys.readouterr().err


def test_a_stateful_block_that_is_nonsense_stops_the_start(no_serving: None, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert serve(tmp_path, block={"stateful": "yes"}) == 2
    assert "invalid stateful settings" in capsys.readouterr().err
    for block in ({"enabled": "no"}, {"enabled": 1}, {"enabled": None}, {"enabled": True, "heartbeatTtlS": -1}, []):
        assert serve(tmp_path, block={"stateful": block}) == 2, block
        assert "invalid stateful settings" in capsys.readouterr().err
    assert serve(tmp_path, "--stateful", block={"stateful": {"enabled": True, "heartbeatTtlS": -1}}) == 2


def test_the_stateful_mode_is_on_only_when_asked_and_off_when_the_block_says_false(no_serving: None, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert serve(tmp_path, block={"stateful": {"enabled": False}}) == 0
    assert "STATEFUL" not in capsys.readouterr().out
    assert serve(tmp_path) == 0
    assert "STATEFUL" not in capsys.readouterr().out
    assert serve(tmp_path, block={"stateful": {"enabled": True}}) == 0
    assert "STATEFUL: the observer proves it is alive" in capsys.readouterr().out
    assert serve(tmp_path, "--stateful") == 0
    assert "STATEFUL" in capsys.readouterr().out


def test_the_port_that_is_taken_stops_the_start_with_a_reason(no_serving: None, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    path = tmp_path / "zones.json"
    path.write_text(json.dumps(zones()), encoding="utf-8")
    with socket.socket() as holder:
        holder.bind(("127.0.0.1", 0))
        holder.listen(1)
        port = holder.getsockname()[1]
        assert main(["serve", "--port", str(port), "--zones-file", str(path)]) == 2
    assert "could not start the HTTP API" in capsys.readouterr().err


def test_the_state_signing_key_must_be_usable(no_serving: None, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert serve(tmp_path, "--state-key-file", str(tmp_path / "none.key")) == 2
    assert "--state-key-file" in capsys.readouterr().err
    key = tmp_path / "state.key"
    key.write_text("s" * 40, encoding="utf-8")
    assert serve(tmp_path, "--state-key-file", str(key), "--state-key-id", "k1") == 0
    assert "every verdict is signed" in capsys.readouterr().out
    assert serve(tmp_path, "--state-key-file", str(key), "--state-signing-alg", "ed25519") == 2  # an HMAC key is not a private key


# -- a number that does not fit in a float ---------------------------------------------------------------------------------------------

HUGE = 10**400  # JSON allows an integer of any size


def test_an_integer_too_large_for_a_float_is_a_refusal_of_the_setting_not_an_overflow() -> None:
    from hydra_umc_safety_zones.config import ConfigError, _number, _radius, parse_tool_velocity
    from hydra_umc_safety_zones.motion_limit import parse_motion_limit

    with pytest.raises(ConfigError, match="toolVelocityMps"):
        parse_tool_velocity(HUGE)
    with pytest.raises(ConfigError, match="finite"):
        parse_motion_limit(HUGE)
    with pytest.raises(ConfigError, match="finite"):
        _number(HUGE, "a number")
    with pytest.raises(ValueError, match="radiusM"):
        _radius(HUGE)
    assert parse_tool_velocity(2) == 2.0 and parse_motion_limit(100) == 100.0


@pytest.mark.parametrize("field", ["toolVelocityMps", "motionLimitMmS"])
def test_a_check_with_such_a_number_is_refused_as_an_invalid_request_with_no_all_clear(field: str) -> None:
    import threading
    import urllib.error
    import urllib.request

    server = SafetyZonesServer(("127.0.0.1", 0), "test role")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    body = {"zones": zones(), "detections": {"objects": [{"id": "p", "position": {"x": 50, "y": 50, "z": 50}}]},
            "observation": {"active": True, "observedAt": datetime.now(timezone.utc).isoformat(), "maxAgeSeconds": 3600, "error": None}, field: HUGE}
    request = urllib.request.Request(f"http://127.0.0.1:{server.server_address[1]}/check", data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json"})
    try:
        with pytest.raises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=10)  # noqa: S310 - loopback test server
        answer = json.loads(caught.value.read())
        assert caught.value.code == 400 and "internal error" not in json.dumps(answer)
        assert answer.get("state") != "ready"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
