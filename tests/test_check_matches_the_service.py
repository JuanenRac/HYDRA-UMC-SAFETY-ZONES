# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - `check` and the container agree with the service
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
from __future__ import annotations

from pathlib import Path

import pytest

from hydra_umc_safety_zones import main

ROOT = Path(__file__).resolve().parents[1]


def test_check_grows_the_zones_for_the_motion_limit_as_the_service_does(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    seen: list[float | None] = []

    def evaluate(*args, **kwargs):
        seen.append(kwargs.get("tool_velocity_mps"))
        raise RuntimeError("enough")

    monkeypatch.setattr(main, "load_zone_set", lambda path: type("Z", (), {"robot_body": None})())
    monkeypatch.setattr(main, "load_detections", lambda path: ())
    monkeypatch.setattr(main, "evaluate_safety", evaluate)
    monkeypatch.setattr(main, "_motion_limit_settings", lambda path: main.MotionLimitSettings(enabled=True))
    assert main._run_check("zones.json", "detections.json", None) == main.EXIT_INVALID_INPUT
    assert seen and seen[0] is not None and seen[0] > 0


def test_the_container_has_the_extras_and_asks_an_open_route_for_its_health() -> None:
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert '".[can,mqtt,ed25519]"' in text
    assert "server_identity probe --port 8108 --path /stats" in text  # the probe signs when a server identity key is set
