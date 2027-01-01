# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - tests/test_state_and_notice_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Edges where an old or a lost piece of news could stay in force: crossed checks, a stop of the service, a broker or a bridge that drops, and inputs read as something smaller."""
from __future__ import annotations

import http.server
import json
import signal
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from hydra_umc_safety_zones import main as safety_main
from hydra_umc_safety_zones.api import SafetyZonesServer
from hydra_umc_safety_zones.armor_alarm_mqtt import ArmorAlarmSubscriber
from hydra_umc_safety_zones.cell_state_file import CellStateFileSettings, CellStateWriter
from hydra_umc_safety_zones.config import ConfigError, parse_detections, parse_zone_set, strict_json_loads
from hydra_umc_safety_zones.droid_estop import DroidEstopGate, DroidEstopSettings
from hydra_umc_safety_zones.fault_events import MAX_QUEUED, FaultEventEmitter, FaultEventSettings, MqttFaultPublisher
from hydra_umc_safety_zones.observer import Feed, FeedError
from hydra_umc_safety_zones.signing import ALGORITHM, SigningError, load_key_file, verify
from hydra_umc_safety_zones.zone_occupancy import MAX_ZONES, ZoneOccupancyConfigError, check_zone_ids

TODAY = datetime.now(timezone.utc).date().isoformat()
ZONE = {"id": "cell", "level": "danger", "min": {"x": 0, "y": 0, "z": 0}, "max": {"x": 2, "y": 2, "z": 2}}
CALIBRATION = {"version": "c1", "source": "manual", "calibrated_at": TODAY, "max_age_days": 30}


def verdict(state: str) -> dict[str, Any]:
    return {"state": state.lower(), "reason": state, "breaches": [], "estopRequests": [], "sdkSafetyState": {"state": state}}


@pytest.fixture
def server():
    made = SafetyZonesServer(("127.0.0.1", 0), "test")
    yield made
    made.server_close()


def test_a_ready_of_an_earlier_check_does_not_replace_a_newer_stop(server) -> None:
    earlier, later = server.next_order(), server.next_order()
    server.log_decision(verdict("SAFE_STOP"), later)
    server.log_decision(verdict("READY"), earlier)
    assert server.last_verdict()["sdkSafetyState"]["state"] == "SAFE_STOP"
    server.log_decision(verdict("READY"), server.next_order())
    assert server.last_verdict()["sdkSafetyState"]["state"] == "READY"


def test_a_more_restrictive_verdict_of_an_earlier_check_is_still_applied(server) -> None:
    earlier, later = server.next_order(), server.next_order()
    server.log_decision(verdict("READY"), later)
    server.log_decision(verdict("SAFE_STOP"), earlier)
    assert server.last_verdict()["sdkSafetyState"]["state"] == "SAFE_STOP"


def test_the_cell_file_ends_in_the_stop_when_a_refresh_crosses_it(tmp_path: Path) -> None:
    written: list[str] = []
    first_write, go_on = threading.Event(), threading.Event()

    def slow_write(_path: str, word: str) -> None:
        if word == "READY" and not first_write.is_set():
            first_write.set()
            go_on.wait(2.0)
        written.append(word)

    writer = CellStateWriter(CellStateFileSettings(enabled=True, path=str(tmp_path / "state")), write=slow_write)
    writer._verdict, writer._verdict_at = "READY", writer._clock()  # noqa: SLF001
    refresh = threading.Thread(target=writer.publish)
    refresh.start()
    assert first_write.wait(2.0)
    danger = threading.Thread(target=writer.observe, args=(verdict("SAFE_STOP"),))
    danger.start()
    danger.join(0.3)
    go_on.set()
    refresh.join(2.0)
    danger.join(2.0)
    assert written[-1] == "SAFE_STOP"


def test_the_expiry_of_a_verdict_reaches_the_cell_file_and_the_fault_events() -> None:
    from hydra_umc_safety_zones.stateful import StatefulSettings

    now = [100.0]
    made = SafetyZonesServer(("127.0.0.1", 0), "test", stateful=StatefulSettings(enabled=True), clock=lambda: now[0])
    seen: list[str] = []

    class Spy:
        def observe(self, response: dict) -> None:
            seen.append(response["sdkSafetyState"]["state"])

    try:
        made.cell_state_writer = Spy()  # type: ignore[assignment]
        made.log_decision(verdict("READY"))
        now[0] += 3600
        made.watch_once()
    finally:
        made.server_close()
    assert seen == ["READY", "INHIBITED"]


def test_sigterm_is_taken_as_ctrl_c() -> None:
    previous = safety_main._install_sigterm()  # noqa: SLF001
    try:
        with pytest.raises(KeyboardInterrupt):
            signal.raise_signal(signal.SIGTERM)
    finally:
        signal.signal(signal.SIGTERM, previous)


def test_the_first_ready_of_a_run_clears_what_an_earlier_run_left_and_a_lost_clear_is_sent_again() -> None:
    sent: list[str] = []
    broken = [False]

    def publish(_topic: str, payload: bytes, _retain: bool) -> None:
        if broken[0]:
            raise OSError("down")
        sent.append(json.loads(payload)["state"])

    emitter = FaultEventEmitter(FaultEventSettings(enabled=True, min_interval_s=0.0), publish)
    emitter.observe(verdict("READY"))
    emitter.observe(verdict("SAFE_STOP"))
    broken[0] = True
    emitter.observe(verdict("READY"))
    broken[0] = False
    emitter.observe(verdict("READY"))
    emitter.observe(verdict("READY"))
    assert sent == ["cleared", "raised", "cleared"]


class Client:
    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple, dict]] = []

    def __getattr__(self, name: str):
        return lambda *args, **kwargs: self.calls.append((name, args, kwargs))

    def named(self, name: str) -> list[tuple]:
        return [(args, kwargs) for called, args, kwargs in self.calls if called == name]


def test_the_publisher_bounds_its_queue_and_leaves_a_last_will() -> None:
    client = Client()
    publisher = MqttFaultPublisher(FaultEventSettings(enabled=True), client, will=("hydra/faults/x", b"gone", True))
    publisher.start()
    publisher.connected = True
    publisher.stop()
    assert client.named("max_queued_messages_set") == [((MAX_QUEUED,), {})]
    assert client.named("will_set") == [(("hydra/faults/x", b"gone"), {"qos": 1, "retain": True})]
    assert client.named("publish") == [(("hydra/faults/x", b"gone"), {"qos": 1, "retain": True})]


def droid(now: float = 0.0) -> DroidEstopGate:
    gate = DroidEstopGate(DroidEstopSettings(enabled=True, hysteresis_s=5.0))
    body = {"session_ready": True, "cut_reason": "", "link_lost": False, "machine_state": None, "global_stop": "OFF", "observed_at": 1}
    gate.ingest("hydra/bridges/droids/state", json.dumps(body).encode(), now)
    return gate


def test_a_droid_reading_is_unknown_once_the_broker_is_lost() -> None:
    gate = droid()
    ArmorAlarmSubscriber(gate, client=Client())._on_disconnect(None, None)  # noqa: SLF001
    assert gate.status(100.0).state == "unknown" and gate.status(100.0).inhibits


def test_a_bridge_that_comes_back_without_a_new_state_does_not_hold_for_ever() -> None:
    gate = droid()
    gate.ingest("hydra/bridges/droids/availability", b"offline", 20.0)
    gate.ingest("hydra/bridges/droids/availability", b"online", 21.0)
    assert gate.status(22.0).state == "holding"
    assert gate.status(100000.0).state == "clear"


def test_zones_that_could_not_be_published_are_refused_at_start() -> None:
    check_zone_ids(("press-1", "cell_2"))
    with pytest.raises(ZoneOccupancyConfigError):
        check_zone_ids(("press 1",))
    with pytest.raises(ZoneOccupancyConfigError):
        check_zone_ids(tuple(f"z{n}" for n in range(MAX_ZONES + 1)))
    assert MAX_ZONES == 256


@pytest.mark.parametrize("field", ["radius", "radius_m", "radiusMm", "diameter"])
def test_a_size_under_another_name_is_refused_and_not_ignored(field: str) -> None:
    with pytest.raises(ConfigError, match="radiusM"):
        parse_detections({"objects": [{"id": "p", "position": {"x": 1, "y": 1, "z": 1}, field: 0.5}]})


@pytest.mark.parametrize("field", ["motion_limit", "robot_body", "cell_state", "zone_occupancy"])
def test_a_misspelled_option_of_the_zones_file_is_refused(field: str) -> None:
    with pytest.raises(ConfigError):
        parse_zone_set({"zones": [ZONE], "calibration": CALIBRATION, field: {"enabled": True}})


def test_a_repeated_key_is_refused() -> None:
    with pytest.raises(ValueError, match="twice"):
        strict_json_loads('{"a": 1, "a": 2}')


def test_a_signature_with_letters_outside_ascii_is_refused_and_does_not_raise() -> None:
    result = verify({"state": "READY"}, {"alg": ALGORITHM, "counter": 1, "sig": "ñ" * 64, "key_id": "k"}, b"k" * 32)
    assert not result.ok


def test_a_key_file_with_a_mark_or_in_utf16_is_read_or_refused_clearly(tmp_path: Path) -> None:
    key = "k" * 40
    marked = tmp_path / "marked"
    marked.write_text(key, encoding="utf-8-sig")
    assert load_key_file(marked) == key.encode()
    wide = tmp_path / "wide"
    wide.write_text(key, encoding="utf-16")
    with pytest.raises(SigningError):
        load_key_file(wide)


def test_an_answer_that_is_not_http_is_a_feed_error() -> None:
    class Garbage(http.server.BaseHTTPRequestHandler):
        def handle(self) -> None:
            self.rfile.readline()
            self.wfile.write(b"this is not HTTP\r\n")

    listener = http.server.HTTPServer(("127.0.0.1", 0), Garbage)
    thread = threading.Thread(target=listener.handle_request)
    thread.start()
    try:
        with pytest.raises(FeedError):
            Feed(f"http://127.0.0.1:{listener.server_address[1]}/feed", 1.0).read(datetime.now(timezone.utc))
    finally:
        thread.join(5)
        listener.server_close()


def test_a_bad_age_variable_only_matters_to_serve(monkeypatch, capsys) -> None:
    monkeypatch.setenv("SAFETY_ZONES_STATE_MAX_AGE_S", "abc")
    with pytest.raises(SystemExit) as help_exit:
        safety_main.main(["check", "--help"])
    assert help_exit.value.code == 0
    with pytest.raises(SystemExit) as serve_exit:
        safety_main.main(["serve", "--allow-request-zones"])
    assert serve_exit.value.code == 2


def test_a_hold_name_with_a_final_newline_is_refused() -> None:
    from hydra_umc_safety_zones.hold import HoldError, parse_hold_request

    with pytest.raises(HoldError):
        parse_hold_request({"robot": "arm-1\n", "reason": "x"})
