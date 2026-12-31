# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - tests/test_can_heartbeat_serve.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The safe heartbeat of `serve` with its factory settings, and what the unit of the service must allow for a CAN bus. The bus is a stand-in."""
from __future__ import annotations

import json
import socket
from datetime import datetime, timezone
from pathlib import Path

import pytest

from hydra_umc_safety_zones import main as safety_main
from hydra_umc_safety_zones.api import SafetyZonesServer
from hydra_umc_safety_zones.can_estop import HeartbeatSender
from hydra_umc_safety_zones.main import main

ROOT = Path(__file__).resolve().parent.parent


class Bus:
    def send(self, msg, timeout=None) -> None:
        pass

    def shutdown(self) -> None:
        pass


def _serve(tmp_path: Path, monkeypatch, *extra: str):
    """Runs the whole start-up of `serve` with CAN on and returns (server, heartbeat sender); the sender thread and the serving loop never run."""
    seen: dict = {}

    def serve_forever(self, *args, **kwargs):
        seen["server"] = self
        raise KeyboardInterrupt

    monkeypatch.setattr(SafetyZonesServer, "serve_forever", serve_forever)
    monkeypatch.setattr(SafetyZonesServer, "start_watcher", lambda self: None)
    monkeypatch.setattr(HeartbeatSender, "start", lambda self: seen.__setitem__("heartbeat", self))
    monkeypatch.setattr(safety_main, "open_bus", lambda config: Bus())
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
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    assert main(["serve", "--port", str(port), "--zones-file", str(zones), "--can-estop-config", str(can), *extra]) == 0
    return seen["server"], seen["heartbeat"]


def test_the_heartbeat_believes_an_observer_that_was_given_on_the_command_line(tmp_path, monkeypatch, capsys) -> None:
    server, heartbeat = _serve(tmp_path, monkeypatch, "--stateful", "--observer-token", "an-observer-token-of-some-length")
    assert "NO safe heartbeat will be sent" not in capsys.readouterr().out
    monkeypatch.setattr(safety_main, "state_is_safe", lambda *args, **kwargs: True)
    assert heartbeat.is_safe() is True
    assert server.observer_token == "an-observer-token-of-some-length"


@pytest.mark.parametrize("extra", [(), ("--stateful",), ("--observer-token", "an-observer-token-of-some-length")])
def test_without_both_no_heartbeat_is_sent(tmp_path, monkeypatch, capsys, extra) -> None:
    _, heartbeat = _serve(tmp_path, monkeypatch, *extra)
    assert "NO safe heartbeat will be sent" in capsys.readouterr().out
    monkeypatch.setattr(safety_main, "state_is_safe", lambda *args, **kwargs: True)
    assert heartbeat.is_safe() is False


def test_the_unit_of_the_service_may_open_a_can_socket() -> None:
    unit = (ROOT / "systemd" / "hydra-umc-safety-zones.service").read_text(encoding="utf-8")
    families = [line.split("=", 1)[1].split() for line in unit.splitlines() if line.startswith("RestrictAddressFamilies=")]
    assert families and all("AF_CAN" in line for line in families)
