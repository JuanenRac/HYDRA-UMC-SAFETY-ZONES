# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - tests/test_huge_integers_everywhere.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""JSON allows an integer of any size: wherever a number is read, an integer too large for a float is a refusal of the document, never an overflow error."""
from __future__ import annotations

import copy
from datetime import datetime, timezone
from typing import Any

import pytest

from hydra_umc_safety_zones.config import (
    RobotBodySettings,
    parse_detections,
    parse_robot_body,
    parse_zone_set,
)
from hydra_umc_safety_zones.observation import parse_observation_status
from hydra_umc_safety_zones.stateful import parse_stateful_settings
from hydra_umc_safety_zones.vision_presence import parse_vision_presence

HUGE = 10**400


def leaves(node: Any, path: tuple = ()) -> list[tuple]:
    """The paths of every number (not a boolean) of a JSON document."""
    if isinstance(node, bool):
        return []
    if isinstance(node, (int, float)):
        return [path]
    found: list[tuple] = []
    if isinstance(node, dict):
        for key, value in node.items():
            found += leaves(value, (*path, key))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            found += leaves(value, (*path, index))
    return found


def with_huge(document: Any, path: tuple) -> Any:
    changed = copy.deepcopy(document)
    cursor = changed
    for step in path[:-1]:
        cursor = cursor[step]
    cursor[path[-1]] = HUGE
    return changed


def check_every_number(document: Any, parse: Any) -> int:
    paths = leaves(document)
    assert paths, "the document has no number to try"
    parse(document)  # a document the reader refuses as it is would prove nothing about its numbers
    for path in paths:
        try:
            parse(with_huge(document, path))
        except OverflowError as error:
            pytest.fail(f"an overflow error escaped for {path}: {error}")
        except Exception:  # noqa: BLE001 - any other refusal is the right answer here; only the overflow is the bug
            pass
    return len(paths)


ZONES = {
    "zones": [
        {"id": "box", "level": "danger", "min": {"x": 0, "y": 0, "z": 0}, "max": {"x": 2, "y": 2, "z": 2}},
        {"id": "ball", "level": "warning", "shape": "capsule", "start": {"x": 5, "y": 0, "z": 0}, "end": {"x": 5, "y": 1, "z": 0}, "radius": 1},
        {"id": "pipe", "level": "warning", "shape": "cylinder", "base_center": {"x": 9, "y": 0, "z": 0}, "radius": 1, "height": 2},
    ],
    "calibration": {"version": "c", "source": "manual", "calibrated_at": datetime.now(timezone.utc).date().isoformat(), "max_age_days": 30},
    "geometry": {"shapes": True, "robot_body": True},
}
DETECTIONS = {"objects": [{"id": "p", "position": {"x": 1, "y": 1, "z": 1}, "radiusM": 1, "confidence": 1}]}
BODY = {"segments": [{"id": "arm", "start": {"x": 0, "y": 0, "z": 1}, "end": {"x": 1, "y": 0, "z": 1}, "radius": 1}]}
OBSERVATION = {"active": True, "observedAt": "2026-01-01T00:00:00+00:00", "maxAgeSeconds": 5, "error": None}


def test_a_huge_integer_in_the_zones_is_never_an_overflow() -> None:
    assert check_every_number(ZONES, parse_zone_set) >= 15


def test_a_huge_integer_in_the_detections_the_body_and_the_observation_is_never_an_overflow() -> None:
    assert check_every_number(DETECTIONS, parse_detections) >= 5
    assert check_every_number(BODY, lambda document: parse_robot_body(document, RobotBodySettings(enabled=True))) >= 7
    assert check_every_number(OBSERVATION, parse_observation_status) >= 1


def test_a_huge_integer_in_the_stateful_and_vision_settings_is_never_an_overflow() -> None:
    stateful = {"enabled": True, "heartbeat_ttl_s": 3, "state_ttl_s": 5, "max_subscribers": 4, "keepalive_s": 15}
    assert check_every_number(stateful, parse_stateful_settings) >= 4
    vision = {"enabled": True, "url": "http://127.0.0.1:8200/detections", "labels": ["person"], "minConfidence": 1, "maxAgeMs": 500, "timeoutS": 2}
    assert check_every_number(vision, parse_vision_presence) >= 3


def test_a_huge_integer_is_refused_and_not_taken_for_a_number_that_fits() -> None:
    for parse, document in ((parse_zone_set, ZONES), (parse_detections, DETECTIONS)):
        refused = 0
        for path in leaves(document):
            try:
                parse(with_huge(document, path))
            except OverflowError:
                pytest.fail(f"overflow for {path}")
            except Exception:  # noqa: BLE001
                refused += 1
        assert refused >= 3
