# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - tests/test_observer_feed_and_fault_event_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Refusals and edges of the observer feed, of its settings and of the fault events, with no network and no broker: every
test that touches an address uses one that is refused before any connection, or a file."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from hydra_umc_safety_zones import observer as obs
from hydra_umc_safety_zones.fault_events import (
    FaultEventEmitter,
    FaultEventSettings,
    FaultEventsConfigError,
    MqttFaultPublisher,
    build_fault_event,
    parse_fault_event_settings,
)

NOW = datetime(2026, 1, 8, 12, 0, 0, tzinfo=timezone.utc)
PERSON = {"id": "p1", "position": {"x": 1.0, "y": 1.0, "z": 1.0}, "radiusM": 0.2}


def feed(**overrides: Any) -> bytes:
    data: dict[str, Any] = {"evidence": "camera", "observedAt": "2026-01-08T12:00:00Z", "objects": [PERSON]}
    data.update(overrides)
    return json.dumps({k: v for k, v in data.items() if v is not ...}).encode("utf-8")


# --- check_address -------------------------------------------------------------


@pytest.mark.parametrize("address", ["https://tracker.example/feed", "https://10.1.2.3:8443/", "http://127.0.0.1:9000", "http://localhost:9000/x/", "http://[::1]:9000"])
def test_check_address_accepts_https_anywhere_and_http_on_this_machine(address: str) -> None:
    assert obs.check_address(address, "the feed") == address.rstrip("/")


@pytest.mark.parametrize("address", ["http://10.1.2.3:9000", "http://tracker.example", "ftp://127.0.0.1", "file:///etc/passwd", "127.0.0.1:9000", "https://", "http://", ""])
def test_check_address_refuses_clear_text_off_this_machine_and_other_schemes(address: str) -> None:
    with pytest.raises(obs.ObserverError, match="the feed must be an https address"):
        obs.check_address(address, "the feed")


# --- parse_feed ----------------------------------------------------------------


def test_parse_feed_accepts_a_good_answer_with_a_byte_order_mark_and_a_small_future_skew() -> None:
    observed, objects = obs.parse_feed(b"\xef\xbb\xbf" + feed(), NOW, 1.0)
    assert observed == NOW and objects == [PERSON]
    ahead = (NOW + timedelta(seconds=obs.CLOCK_SKEW_TOLERANCE_S / 2)).isoformat()
    assert obs.parse_feed(feed(observedAt=ahead), NOW, 1.0)[0] > NOW


def test_parse_feed_age_limit_is_inclusive() -> None:
    edge = (NOW - timedelta(seconds=1.0)).isoformat()
    assert obs.parse_feed(feed(observedAt=edge), NOW, 1.0)[0] == NOW - timedelta(seconds=1.0)
    older = (NOW - timedelta(seconds=1.001)).isoformat()
    with pytest.raises(obs.FeedError, match="old"):
        obs.parse_feed(feed(observedAt=older), NOW, 1.0)


@pytest.mark.parametrize(
    "raw, fragment",
    [
        pytest.param(b"x" * (obs.MAX_FEED_BYTES + 1), "too large", id="oversize"),
        (b"\xff\xfe\x00bad", "not JSON"),
        (b"{not json", "not JSON"),
        pytest.param(b"[" * 100_000, "not JSON", id="deeply-nested"),
        (b"[1, 2]", "not a JSON object"),
        (b'"text"', "not a JSON object"),
        (b"null", "not a JSON object"),
        (feed(error="camera unplugged"), "the tracker reports: camera unplugged"),
        pytest.param(feed(error="e" * 500), "the tracker reports: " + "e" * 200, id="long-error"),
        (feed(evidence=...), "does not say where its data comes from"),
        (feed(evidence="lidar"), "does not say where its data comes from"),
        (feed(evidence="simulator"), "is a simulation"),
        (feed(observedAt=...), "no observedAt"),
        (feed(observedAt=12345), "no observedAt"),
        (feed(observedAt="yesterday"), "not an ISO 8601 time"),
        (feed(observedAt="2026-01-08T12:00:00"), "no time zone"),
        (feed(observedAt="2026-01-08T11:00:00Z"), "old"),
        (feed(observedAt="2026-01-08T13:00:00Z"), "in the future"),
        (feed(objects=...), "no objects"),
        (feed(objects="nobody"), "invalid objects"),
        (feed(objects=[{"id": "p1"}]), "invalid objects"),
    ],
)
def test_parse_feed_refuses(raw: bytes, fragment: str) -> None:
    with pytest.raises(obs.FeedError) as caught:
        obs.parse_feed(raw, NOW, 1.0)
    assert fragment in str(caught.value)


def test_parse_feed_error_text_is_cut_and_a_falsy_error_does_not_count() -> None:
    with pytest.raises(obs.FeedError) as caught:
        obs.parse_feed(feed(error="e" * 5000), NOW, 1.0)
    assert len(str(caught.value)) < 260
    # an empty error text is not an error: the rest of the answer decides
    assert obs.parse_feed(feed(error=""), NOW, 1.0)[1] == [PERSON]


def test_parse_feed_simulator_needs_the_bench_switch_and_an_empty_cell_is_a_real_answer() -> None:
    assert obs.parse_feed(feed(evidence="simulator"), NOW, 1.0, accept_simulated=True)[1] == [PERSON]
    assert obs.parse_feed(feed(objects=[]), NOW, 1.0)[1] == []


# --- Feed ----------------------------------------------------------------------


def test_feed_reads_a_file_and_names_a_missing_one_without_the_path(tmp_path: Path) -> None:
    good = tmp_path / "feed.json"
    good.write_bytes(feed(observedAt=NOW.isoformat()))
    assert obs.Feed(str(good), 1.0).read(NOW)[1] == [PERSON]
    with pytest.raises(obs.FeedError) as caught:
        obs.Feed(str(tmp_path / "none.json"), 1.0).read(NOW)
    assert "cannot be read" in str(caught.value) and str(tmp_path) not in str(caught.value)
    with pytest.raises(obs.FeedError, match="cannot be read"):
        obs.Feed(str(tmp_path), 1.0).read(NOW)  # a directory


def test_feed_refuses_an_oversize_file_and_a_clear_text_remote_address(tmp_path: Path) -> None:
    big = tmp_path / "big.json"
    big.write_bytes(b" " * (obs.MAX_FEED_BYTES + 10))
    with pytest.raises(obs.FeedError, match="too large"):
        obs.Feed(str(big), 1.0).read(NOW)
    with pytest.raises(obs.ObserverError):
        obs.Feed("http://tracker.example/feed", 1.0)


def test_feed_keeps_its_address_without_the_trailing_slash_and_has_no_path_for_an_address() -> None:
    source = obs.Feed("http://127.0.0.1:9/feed/", 2.5, accept_simulated=True)
    assert (source.address, source.path, source.max_age_s, source.accept_simulated) == ("http://127.0.0.1:9/feed", None, 2.5, True)


def test_no_feed_always_says_what_is_missing() -> None:
    with pytest.raises(obs.FeedError, match=obs.FEED_ENV):
        obs.NoFeed().read(NOW)


# --- Simulator -----------------------------------------------------------------


def _scenario(tmp_path: Path, frames: Any) -> str:
    path = tmp_path / "scenario.json"
    path.write_text(json.dumps({"frames": frames}), encoding="utf-8")
    return str(path)


@pytest.mark.parametrize(
    "frames",
    [
        [],
        [{"seconds": 0, "objects": []}],
        [{"seconds": -1, "objects": []}],
        [{"seconds": "x", "objects": []}],
        [{"seconds": float("nan"), "objects": []}],
        [{"seconds": 1}],
        [{"objects": []}],
        [{"seconds": 1, "objects": [{"id": "p"}]}],
        ["not a frame"],
        None,
    ],
)
def test_simulator_refuses_an_unusable_scenario(tmp_path: Path, frames: Any) -> None:
    with pytest.raises(obs.ObserverError, match="the scenario cannot be used"):
        obs.Simulator(_scenario(tmp_path, frames))


def test_simulator_refuses_a_missing_file_a_broken_file_and_a_scenario_without_frames(tmp_path: Path) -> None:
    with pytest.raises(obs.ObserverError, match="the scenario cannot be used"):
        obs.Simulator(str(tmp_path / "none.json"))
    broken = tmp_path / "broken.json"
    broken.write_text("{", encoding="utf-8")
    with pytest.raises(obs.ObserverError, match="the scenario cannot be used"):
        obs.Simulator(str(broken))
    other = tmp_path / "other.json"
    other.write_text("[]", encoding="utf-8")
    with pytest.raises(obs.ObserverError, match="the scenario cannot be used"):
        obs.Simulator(str(other))


def test_simulator_replays_its_frames_in_a_loop_and_an_error_frame_fails_the_look(tmp_path: Path) -> None:
    clock = {"t": 0.0}
    sim = obs.Simulator(_scenario(tmp_path, [{"seconds": 2, "objects": [PERSON]}, {"seconds": 1, "error": "camera lost"}]), clock=lambda: clock["t"])
    for at, expect_error in ((0.0, False), (1.999, False), (2.0, True), (2.999, True), (3.0, False), (5.5, True), (6.0, False)):
        clock["t"] = at
        if expect_error:
            with pytest.raises(obs.FeedError, match="the scenario says: camera lost"):
                sim.read(NOW)
        else:
            observed, objects = sim.read(NOW)
            assert objects == [PERSON] and observed == NOW - timedelta(milliseconds=1)


# --- build_observer ---------------------------------------------------------------


def _args(**kw: Any) -> argparse.Namespace:
    base: dict[str, Any] = dict(url="", feed="", token_file="", period=None, max_age=None, simulate="", accept_simulated_feed=False, count=0)
    base.update(kw)
    return argparse.Namespace(**base)


GOOD_ENV = {obs.TOKEN_ENV: "tok-0123456789"}


def test_build_observer_defaults_come_from_the_constants() -> None:
    observer = obs.build_observer(_args(), dict(GOOD_ENV))
    assert isinstance(observer.source, obs.NoFeed)
    assert observer.url == obs.DEFAULT_URL
    assert observer.period_s == obs.DEFAULT_PERIOD_S and observer.max_age_s == obs.DEFAULT_MAX_AGE_S


def test_build_observer_reads_the_environment_and_the_arguments_win() -> None:
    env = {**GOOD_ENV, obs.PERIOD_ENV: " 2 ", obs.MAX_AGE_ENV: "5", obs.URL_ENV: "http://localhost:1234/", obs.FEED_ENV: "/tmp/feed.json"}
    observer = obs.build_observer(_args(), env)
    assert (observer.period_s, observer.max_age_s, observer.url) == (2.0, 5.0, "http://localhost:1234")
    assert isinstance(observer.source, obs.Feed) and observer.source.path == Path("/tmp/feed.json")
    observer = obs.build_observer(_args(period=0.5, max_age=3.0, url="https://service.example"), env)
    assert (observer.period_s, observer.max_age_s, observer.url) == (0.5, 3.0, "https://service.example")


@pytest.mark.parametrize(
    "kwargs, env, fragment",
    [
        ({"simulate": "s.json", "feed": "f.json"}, {}, "exclude each other"),
        ({"simulate": "s.json"}, {obs.FEED_ENV: "f.json"}, "exclude each other"),
        ({"simulate": "s.json", "accept_simulated_feed": True}, {}, "about a feed"),
        ({}, {}, "no usable observer token"),
        ({}, {obs.TOKEN_ENV: "   "}, "no usable observer token"),
        ({}, {obs.TOKEN_ENV: "has space"}, "no usable observer token"),
        ({}, {obs.TOKEN_ENV: "tab\there"}, "no usable observer token"),
        ({}, {obs.TOKEN_ENV: "caf\u00e9-token"}, "no usable observer token"),
        ({}, {obs.TOKEN_ENV: "new\nline"}, "no usable observer token"),
        ({"period": 0.04}, {}, "0.05 to 10 seconds"),
        ({"period": 10.01}, {}, "0.05 to 10 seconds"),
        ({"period": float("nan")}, {}, "0.05 to 10 seconds"),
        ({"max_age": 0.0}, {}, "maximum age 0.05 to 60"),
        ({"max_age": 60.5}, {}, "maximum age 0.05 to 60"),
        ({"max_age": float("inf")}, {}, "maximum age 0.05 to 60"),
        ({}, {obs.PERIOD_ENV: "fast"}, "numbers of seconds"),
        ({}, {obs.MAX_AGE_ENV: "slow"}, "numbers of seconds"),
        ({"url": "http://10.0.0.5:8108"}, {}, "the address of the service must be"),
    ],
)
def test_build_observer_refuses(kwargs: dict[str, Any], env: dict[str, str], fragment: str) -> None:
    full = {**({} if "no usable" in fragment else GOOD_ENV), **env}
    with pytest.raises(obs.ObserverError, match=fragment):
        obs.build_observer(_args(**kwargs), full)


def test_build_observer_limits_of_the_period_and_the_age_are_inclusive() -> None:
    low = obs.build_observer(_args(period=0.05, max_age=0.05), dict(GOOD_ENV))
    high = obs.build_observer(_args(period=10, max_age=60), dict(GOOD_ENV))
    assert (low.period_s, low.max_age_s, high.period_s, high.max_age_s) == (0.05, 0.05, 10.0, 60.0)


def test_build_observer_token_file_beats_the_environment_and_a_bad_file_is_named_without_its_path(tmp_path: Path) -> None:
    good = tmp_path / "token"
    good.write_bytes(b"\xef\xbb\xbffile-token-123\n")
    assert obs.build_observer(_args(token_file=str(good)), dict(GOOD_ENV))._token == "file-token-123"
    with pytest.raises(obs.ObserverError) as caught:
        obs.build_observer(_args(token_file=str(tmp_path / "none")), dict(GOOD_ENV))
    assert "the token file cannot be read" in str(caught.value) and str(tmp_path) not in str(caught.value)
    binary = tmp_path / "binary"
    binary.write_bytes(b"\xff\xfe\xfa")
    with pytest.raises(obs.ObserverError, match="the token file cannot be read"):
        obs.build_observer(_args(token_file=str(binary)), dict(GOOD_ENV))
    empty = tmp_path / "empty"
    empty.write_text("\n", encoding="utf-8")
    with pytest.raises(obs.ObserverError, match="no usable observer token"):
        obs.build_observer(_args(token_file=str(empty)), dict(GOOD_ENV))


# --- Observer.step with an unreachable service ---------------------------------------


def test_step_says_the_service_cannot_be_reached_and_never_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*args: Any, **kwargs: Any) -> Any:
        raise ConnectionRefusedError("no")

    monkeypatch.setattr(obs._OPENER, "open", refuse)
    observer = obs.Observer(obs.NoFeed(), "http://127.0.0.1:9", "tok", 1.0, now=lambda: NOW)
    assert observer.step() == "the service cannot be reached (ConnectionRefusedError)"


def test_step_treats_a_garbled_answer_as_unreachable(monkeypatch: pytest.MonkeyPatch) -> None:
    class Garbled:
        def __enter__(self) -> "Garbled":
            return self

        def __exit__(self, *exc: object) -> None:
            return None

        def read(self, limit: int) -> bytes:
            return b"{not json"

    monkeypatch.setattr(obs._OPENER, "open", lambda *a, **k: Garbled())
    assert obs.Observer(obs.NoFeed(), "http://127.0.0.1:9", "tok", 1.0, now=lambda: NOW).step() == "the service cannot be reached (JSONDecodeError)"


def test_step_reports_a_non_object_answer_as_unknown_state(monkeypatch: pytest.MonkeyPatch) -> None:
    class Listing:
        def __enter__(self) -> "Listing":
            return self

        def __exit__(self, *exc: object) -> None:
            return None

        def read(self, limit: int) -> bytes:
            return b"[1]"

    monkeypatch.setattr(obs._OPENER, "open", lambda *a, **k: Listing())
    line = obs.Observer(obs.NoFeed(), "http://127.0.0.1:9", "tok", 1.0, now=lambda: NOW).step()
    assert line.startswith("unknown: no detection feed is configured")


def test_run_with_a_fatal_setting_exits_2_and_prints_no_token(capsys: pytest.CaptureFixture[str]) -> None:
    assert obs.run(_args(period=99), {obs.TOKEN_ENV: "secret-token-value"}) == 2
    err = capsys.readouterr().err
    assert "fatal" in err and "secret-token-value" not in err


def test_run_stops_after_count_and_warns_about_a_missing_feed(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(obs._OPENER, "open", lambda *a, **k: (_ for _ in ()).throw(OSError("down")))
    slept: list[float] = []
    assert obs.run(_args(count=3, period=0.05), dict(GOOD_ENV), sleep=slept.append) == 0
    captured = capsys.readouterr()
    assert "WARNING: no detection feed" in captured.err
    assert slept == [0.05, 0.05]  # no sleep after the last look
    assert captured.out.count("the service cannot be reached") == 1  # the same news is told once


def test_run_returns_0_on_a_keyboard_interrupt(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(obs._OPENER, "open", lambda *a, **k: (_ for _ in ()).throw(OSError("down")))

    def interrupt(_: float) -> None:
        raise KeyboardInterrupt

    assert obs.run(_args(count=0), dict(GOOD_ENV), sleep=interrupt) == 0


# --- fault events ----------------------------------------------------------------------


def _bad(data: object) -> str:
    with pytest.raises(FaultEventsConfigError) as caught:
        parse_fault_event_settings(data)
    return str(caught.value)


@pytest.mark.parametrize(
    "broker, fragment",
    [
        ("host", "faultEvents.broker must be a JSON object"),
        ([], "faultEvents.broker must be a JSON object"),
        ({"hostname": "x"}, "unknown field"),
        ({"host": ""}, "faultEvents.broker.host must be a text that is not empty"),
        ({"host": 5}, "faultEvents.broker.host must be a text that is not empty"),
        ({"clientId": ""}, "faultEvents.broker.clientId must be a text that is not empty"),
        ({"usernameFile": 5}, "faultEvents.broker.usernameFile must be a text"),
        ({"caFile": None}, "faultEvents.broker.caFile must be a text"),
        ({"tls": "yes"}, "faultEvents.broker.tls must be true or false"),
        ({"internal": 1}, "faultEvents.broker.internal must be true or false"),
        ({"port": 0}, "port must be an integer from 1 to 65535"),
        ({"port": 65536}, "port must be an integer from 1 to 65535"),
        ({"port": True}, "port must be an integer from 1 to 65535"),
        ({"port": 1883.0}, "port must be an integer from 1 to 65535"),
        ({"port": "1883"}, "port must be an integer from 1 to 65535"),
        ({"host": "10.0.0.7"}, "declare the broker internal"),
        ({"host": "broker.example", "internal": False}, "declare the broker internal"),
    ],
)
def test_fault_event_broker_refusals(broker: object, fragment: str) -> None:
    assert fragment in _bad({"broker": broker})


def test_fault_event_broker_accepts_the_limits_and_a_remote_host_declared_internal() -> None:
    settings = parse_fault_event_settings({"broker": {"host": "10.0.0.7", "internal": True, "port": 65535, "tls": True, "caFile": "/ca.pem", "clientId": "x"}})
    assert (settings.broker.host, settings.broker.port, settings.broker.tls, settings.broker.ca_file) == ("10.0.0.7", 65535, True, "/ca.pem")
    assert parse_fault_event_settings({"broker": {"host": "::1", "port": 1}}).broker.port == 1
    assert parse_fault_event_settings({"broker": None}).broker.client_id == "hydra-umc-safety-zones-faults"


@pytest.mark.parametrize(
    "data, fragment",
    [
        ("on", "must be a JSON object"),
        ([], "must be a JSON object"),
        ({"enabled": 1}, "enabled must be true or false"),
        ({"retain": "yes"}, "retain must be true or false"),
        ({"topic": "hydra/faults/#"}, "without wildcards"),
        ({"topic": "hydra/faults/+/x"}, "without wildcards"),
        ({"topic": "other/topic"}, "under hydra/faults/"),
        ({"topic": ""}, "under hydra/faults/"),
        ({"topic": 7}, "under hydra/faults/"),
        ({"source": ""}, "faultEvents.source must be 1 to 64"),
        ({"code": "a" * 65}, "faultEvents.code must be 1 to 64"),
        ({"code": "has space"}, "faultEvents.code must be 1 to 64"),
        ({"source": None}, "faultEvents.source must be 1 to 64"),
        ({"robotId": 5}, "robotId must be empty or 1 to 64"),
        ({"robotId": "a/b"}, "robotId must be empty or 1 to 64"),
        ({"minIntervalS": -0.1}, "minIntervalS must be a number from 0 to 3600"),
        ({"minIntervalS": 3601}, "minIntervalS must be a number from 0 to 3600"),
        ({"minIntervalS": True}, "minIntervalS must be a number from 0 to 3600"),
        ({"minIntervalS": "1"}, "minIntervalS must be a number from 0 to 3600"),
        ({"minIntervalS": float("nan")}, "minIntervalS must be a number from 0 to 3600"),
        ({"extra": 1}, "unknown field"),
    ],
)
def test_fault_event_settings_refusals(data: object, fragment: str) -> None:
    assert fragment in _bad(data)


def test_fault_event_settings_limits_are_accepted() -> None:
    assert parse_fault_event_settings({"minIntervalS": 0}).min_interval_s == 0.0
    assert parse_fault_event_settings({"minIntervalS": 3600}).min_interval_s == 3600.0
    assert parse_fault_event_settings({"robotId": "r" * 64, "source": "s" * 64}).robot_id == "r" * 64
    assert parse_fault_event_settings({"topic": "hydra/faults/a/b-c_d.e"}).topic == "hydra/faults/a/b-c_d.e"


def test_build_fault_event_texts() -> None:
    settings = FaultEventSettings(enabled=True, robot_id="arm-1")
    event = build_fault_event(settings, "READY", None)
    assert (event["state"], event["severity"], event["text"], event["robot_id"]) == ("cleared", "info", "safety state READY", "arm-1")
    assert build_fault_event(settings, "SAFE_STOP", "")["text"] == "safety state SAFE_STOP"
    assert build_fault_event(settings, "SAFE_STOP", 42)["text"] == "safety state SAFE_STOP"
    assert len(build_fault_event(settings, "FAULT", "x" * 1000)["text"]) == 240
    assert "robot_id" not in build_fault_event(FaultEventSettings(enabled=True), "FAULT", "r")
    unknown = build_fault_event(settings, "SOMETHING_NEW", "r")
    assert (unknown["state"], unknown["severity"]) == ("cleared", "info")


@pytest.mark.parametrize("response", [[], "text", None, 5, {"sdkSafetyState": "READY"}, {"sdkSafetyState": {"state": 3}}, {"sdkSafetyState": {}}])
def test_emitter_ignores_a_verdict_that_has_no_state_and_never_raises(response: Any) -> None:
    sent: list[bytes] = []
    emitter = FaultEventEmitter(FaultEventSettings(enabled=True, min_interval_s=0), lambda t, p, r: sent.append(p))
    emitter.observe(response)
    assert sent == [] and emitter.sent == 0


def test_emitter_counts_an_unexpected_failure_inside_observe_and_keeps_going() -> None:
    class Broken(dict):  # type: ignore[type-arg]
        def get(self, *args: Any) -> Any:
            raise RuntimeError("boom")

    emitter = FaultEventEmitter(FaultEventSettings(enabled=True), lambda t, p, r: None)
    emitter.observe(Broken())
    assert emitter.failed == 1 and emitter.sent == 0


def test_emitter_never_publishes_when_off() -> None:
    sent: list[bytes] = []
    FaultEventEmitter(FaultEventSettings(enabled=False), lambda t, p, r: sent.append(p)).observe({"sdkSafetyState": {"state": "SAFE_STOP"}})
    assert sent == []


def test_emitter_retry_after_a_failure_and_the_warning_is_told_once() -> None:
    logs: list[str] = []
    calls = {"n": 0}

    def flaky(topic: str, payload: bytes, retain: bool) -> None:
        calls["n"] += 1
        if calls["n"] <= 2:
            raise ConnectionError("down")

    emitter = FaultEventEmitter(FaultEventSettings(enabled=True, min_interval_s=0), flaky, log=logs.append)
    verdict = {"sdkSafetyState": {"state": "SAFE_STOP"}, "reason": "person"}
    for _ in range(3):
        emitter.observe(verdict)
    assert (emitter.failed, emitter.sent, calls["n"]) == (2, 1, 3)
    assert len(logs) == 1 and "ConnectionError" in logs[0] and "person" not in logs[0]


def test_emitter_interval_holds_back_a_change_but_never_a_retry_loop_of_the_same_state() -> None:
    now = {"t": 100.0}
    sent: list[str] = []
    emitter = FaultEventEmitter(
        FaultEventSettings(enabled=True, min_interval_s=5.0), lambda t, p, r: sent.append(json.loads(p)["severity"]), clock=lambda: now["t"]
    )
    emitter.observe({"sdkSafetyState": {"state": "INHIBITED"}})
    now["t"] = 104.9
    emitter.observe({"sdkSafetyState": {"state": "SAFE_STOP"}})
    assert sent == ["warning"]
    now["t"] = 105.0
    emitter.observe({"sdkSafetyState": {"state": "SAFE_STOP"}})
    emitter.observe({"sdkSafetyState": {"state": "SAFE_STOP"}})
    assert sent == ["warning", "critical"]


# --- MqttFaultPublisher ----------------------------------------------------------------------


class _Client:
    def __init__(self, *, async_connect: bool = True) -> None:
        self.calls: list[tuple[Any, ...]] = []
        if async_connect:
            self.connect_async = lambda host, port, keepalive: self.calls.append(("connect_async", host, port, keepalive))

    def reconnect_delay_set(self, **kw: Any) -> None:
        self.calls.append(("delay", kw))

    def connect(self, host: str, port: int, keepalive: int) -> None:
        self.calls.append(("connect", host, port, keepalive))

    def tls_set(self, **kw: Any) -> None:
        self.calls.append(("tls", kw))

    def username_pw_set(self, user: str, password: str | None) -> None:
        self.calls.append(("auth", user, password))

    def loop_start(self) -> None:
        self.calls.append(("loop_start",))

    def loop_stop(self) -> None:
        self.calls.append(("loop_stop",))

    def disconnect(self) -> None:
        self.calls.append(("disconnect",))


def test_publisher_publish_before_start_raises_and_the_emitter_survives() -> None:
    publisher = MqttFaultPublisher(FaultEventSettings(enabled=True))
    with pytest.raises(RuntimeError, match="not started"):
        publisher.publish("hydra/faults/x", b"{}", True)
    emitter = FaultEventEmitter(FaultEventSettings(enabled=True), publisher.publish)
    emitter.observe({"sdkSafetyState": {"state": "FAULT"}})
    assert (emitter.failed, emitter.sent) == (1, 0)


def test_publisher_stop_without_a_client_is_harmless() -> None:
    publisher = MqttFaultPublisher(FaultEventSettings(enabled=True))
    publisher.connected = True
    publisher.stop()
    assert publisher.connected is False


def test_publisher_tls_with_and_without_a_ca_file_and_the_blocking_connect_fallback() -> None:
    settings = parse_fault_event_settings({"enabled": True, "broker": {"tls": True, "caFile": "/ca.pem"}})
    client = _Client(async_connect=False)
    MqttFaultPublisher(settings, client).start()
    assert ("tls", {"ca_certs": "/ca.pem"}) in client.calls
    assert ("connect", "127.0.0.1", 1883, 30) in client.calls
    assert client.calls[-1] == ("loop_start",)
    no_ca = _Client()
    MqttFaultPublisher(parse_fault_event_settings({"enabled": True, "broker": {"tls": True}}), no_ca).start()
    assert ("tls", {"ca_certs": None}) in no_ca.calls
    assert ("connect_async", "127.0.0.1", 1883, 30) in no_ca.calls


def test_publisher_user_without_a_password_file_sends_none_and_a_missing_password_file_stops_the_start(tmp_path: Path) -> None:
    user = tmp_path / "user"
    user.write_bytes(b"\xef\xbb\xbfoperator\n")
    client = _Client()
    MqttFaultPublisher(parse_fault_event_settings({"enabled": True, "broker": {"usernameFile": str(user)}}), client).start()
    assert ("auth", "operator", None) in client.calls
    stopped = _Client()
    settings = parse_fault_event_settings({"enabled": True, "broker": {"usernameFile": str(user), "passwordFile": str(tmp_path / "none")}})
    with pytest.raises(FaultEventsConfigError, match="passwordFile cannot be read"):
        MqttFaultPublisher(settings, stopped).start()
    assert not any(call[0] in ("connect", "connect_async", "loop_start") for call in stopped.calls)


def test_publisher_refuses_a_credential_that_is_not_text_without_printing_it(tmp_path: Path) -> None:
    user = tmp_path / "user"
    user.write_bytes(b"\xff\xfe\xfa")
    settings = parse_fault_event_settings({"enabled": True, "broker": {"usernameFile": str(user)}})
    with pytest.raises(FaultEventsConfigError, match="usernameFile cannot be read: it is not UTF-8 text") as caught:
        MqttFaultPublisher(settings, _Client()).start()
    assert str(tmp_path) not in str(caught.value)


def test_publisher_without_paho_says_how_to_install_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "paho", None)
    monkeypatch.setitem(sys.modules, "paho.mqtt", None)
    monkeypatch.setitem(sys.modules, "paho.mqtt.client", None)
    with pytest.raises(FaultEventsConfigError, match=r"paho-mqtt \(pip install"):
        MqttFaultPublisher(FaultEventSettings(enabled=True)).start()


class _Reason:
    def __init__(self, failure: object) -> None:
        self.is_failure = failure


@pytest.mark.parametrize(
    "reason, connected",
    [(0, True), (None, True), (5, False), (_Reason(False), True), (_Reason(True), False), (_Reason("yes"), False)],  # a flag that is not a bool is ignored: the code itself decides
)
def test_publisher_connection_state_follows_the_reason_code(reason: object, connected: bool) -> None:
    publisher = MqttFaultPublisher(FaultEventSettings(enabled=True))
    publisher._on_connect(None, None, {}, reason)
    assert publisher.connected is connected
    publisher._on_disconnect(None, None, 1, 2)
    assert publisher.connected is False
