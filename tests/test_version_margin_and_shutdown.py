# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - tests/test_version_margin_and_shutdown.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The version of an installed copy, a separation distance over the ceiling, and `serve` as a whole: CAN (a stand-in), the stateful mode and the token of the observer
together, SIGTERM, several checks at once, a broker that stays down and a cell state file whose verdict ages out."""
from __future__ import annotations

import json
import signal
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError
from pathlib import Path

import pytest

from hydra_umc_safety_zones import main as safety_main
from hydra_umc_safety_zones.api import SafetyZonesServer
from hydra_umc_safety_zones.can_estop import HeartbeatSender
from hydra_umc_safety_zones.cell_state_file import CellStateFileSettings, CellStateWriter
from hydra_umc_safety_zones.separation_eval import separation_report
from hydra_umc_safety_zones.config import parse_zone_set
from hydra_umc_safety_zones.zones import SeparationModel

from test_can_heartbeat_serve import Bus
from test_droid_estop import FakeClock, _call, _check_body, _server


def test_a_copy_of_the_sources_alone_knows_its_version_from_the_manifest(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(name: str) -> str:
        raise PackageNotFoundError(name)

    monkeypatch.setattr(safety_main, "version", missing)
    manifest = json.loads((Path(__file__).resolve().parent.parent / "hydra-umc.project.json").read_text(encoding="utf-8"))
    assert safety_main.get_version() == manifest["version"]


def test_a_separation_distance_over_the_ceiling_is_not_evaluated_and_not_safe() -> None:
    zone_set = parse_zone_set(
        {
            "zones": [{"id": "cell", "level": "danger", "min": {"x": 0, "y": 0, "z": 0}, "max": {"x": 1, "y": 1, "z": 1}}],
            "separation": {"approach_speed_mps": 1.6, "total_stop_time_s": 10.0, "intrusion_distance_m": 0.0},
        }
    )
    report = separation_report(zone_set, ())
    assert report["status"] == "not_evaluated" and "16.000 m is over the 10 m" in report["zones"][0]["reason"]
    assert SeparationModel(1.6, 10.0, 0.0).margin_m(0.0) == 10.0
    # a faster tool takes a model that fits when still over the ceiling too
    assert separation_report(parse_zone_set({"zones": [{"id": "c", "level": "danger", "min": {"x": 0, "y": 0, "z": 0}, "max": {"x": 1, "y": 1, "z": 1}}], "separation": {"approach_speed_mps": 1.0, "total_stop_time_s": 5.0, "intrusion_distance_m": 0.0}}), (), 2.0)["status"] == "not_evaluated"


def test_serve_with_can_the_stateful_mode_and_an_observer_token_judges_and_beats(tmp_path, monkeypatch) -> None:
    seen: dict = {}
    real_serve_forever = SafetyZonesServer.serve_forever
    observer = "an-observer-token-of-some-length"

    def run_a_round(self, *args, **kwargs):
        thread = threading.Thread(target=real_serve_forever, args=(self,), daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{self.server_address[1]}"
        seen["no-token"] = _call(base, "POST", "/heartbeat", {}, token=None)[0]
        beat = {"active": True, "observedAt": datetime.now(timezone.utc).isoformat(), "maxAgeSeconds": 3600, "error": None}
        seen["beat"] = _call(base, "POST", "/heartbeat", beat, token=observer)[0]
        seen["check"] = _call(base, "POST", "/check", {"detections": {"objects": []}}, token=observer)[1]["state"]
        seen["beats"] = heartbeats[0].is_safe()
        self.shutdown()
        thread.join(timeout=5)
        raise KeyboardInterrupt

    heartbeats: list = []
    monkeypatch.setattr(SafetyZonesServer, "serve_forever", run_a_round)
    monkeypatch.setattr(SafetyZonesServer, "start_watcher", lambda self: None)
    monkeypatch.setattr(HeartbeatSender, "start", lambda self: heartbeats.append(self))
    monkeypatch.setattr(safety_main, "open_bus", lambda config: Bus())
    monkeypatch.setattr(safety_main, "state_is_safe", lambda *args, **kwargs: True)
    zones = tmp_path / "zones.json"
    zones.write_text(
        json.dumps(
            {
                "zones": [{"id": "cell", "level": "danger", "min": {"x": 0, "y": 0, "z": 0}, "max": {"x": 2, "y": 2, "z": 2}}],
                "calibration": {"version": "c1", "source": "manual", "calibrated_at": datetime.now(timezone.utc).date().isoformat(), "max_age_days": 30},
            }
        ),
        encoding="utf-8",
    )
    can = tmp_path / "can_estop.json"
    can.write_text(json.dumps({"enabled": True}), encoding="utf-8")
    assert safety_main.main(["serve", "--port", "0", "--zones-file", str(zones), "--can-estop-config", str(can), "--stateful", "--observer-token", observer]) == 0
    assert seen == {"no-token": 401, "beat": 200, "check": "ready", "beats": True}


@pytest.mark.skipif(threading.current_thread() is not threading.main_thread(), reason="signals are set on the main thread only")
def test_sigterm_closes_serve_in_order(tmp_path, monkeypatch, capsys) -> None:
    def killed(self, *args, **kwargs):
        signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)

    previous = signal.getsignal(signal.SIGTERM)
    monkeypatch.setattr(SafetyZonesServer, "serve_forever", killed)
    assert safety_main.main(["serve", "--port", "0", "--allow-request-zones"]) == 0
    assert "shutting down" in capsys.readouterr().out
    assert signal.getsignal(signal.SIGTERM) == previous


def test_checks_at_the_same_time_all_answer_and_the_last_danger_wins() -> None:
    with _server(None, FakeClock()) as (base, _):
        with ThreadPoolExecutor(max_workers=8) as pool:
            answers = list(pool.map(lambda i: _call(base, "POST", "/check", _check_body(x=0.5 if i % 2 else 9.0)), range(24)))
        assert [status for status, _ in answers] == [200] * 24
        _call(base, "POST", "/check", _check_body(x=0.5))
        assert _call(base, "GET", "/state")[1]["sdkSafetyState"]["state"] == "SAFE_STOP"


def test_the_cell_state_word_ages_out_to_inhibited(tmp_path) -> None:
    clock = FakeClock()
    words: list[str] = []
    writer = CellStateWriter(CellStateFileSettings(enabled=True, path=str(tmp_path / "cell")), clock=clock, write=lambda path, word: words.append(word))
    writer.observe({"sdkSafetyState": {"state": "READY"}})
    assert words == ["READY"]
    clock.now += writer.settings.verdict_max_age_s + 1
    writer.publish()
    assert words[-1] == "INHIBITED"


def test_a_broker_that_stays_down_never_reaches_the_verdicts() -> None:
    mqtt = pytest.importorskip("paho.mqtt.client")
    from hydra_umc_safety_zones.zone_occupancy import ZoneOccupancyEmitter, ZoneOccupancySettings, build_publisher

    publisher = build_publisher(ZoneOccupancySettings(enabled=True), mqtt.Client(mqtt.CallbackAPIVersion.VERSION2))
    publisher.start()
    try:
        ticks = iter(range(10_000))
        emitter = ZoneOccupancyEmitter(ZoneOccupancySettings(enabled=True, refresh_s=1.0), publisher.publish, lambda: float(next(ticks)))
        for _ in range(500):
            emitter.observe({"breaches": [], "sdkSafetyState": {"state": "READY"}})
        assert emitter.sent + emitter.failed == 500
    finally:
        publisher.stop()
