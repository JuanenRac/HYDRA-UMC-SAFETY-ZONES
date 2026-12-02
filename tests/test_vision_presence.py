# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - tests/test_vision_presence.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The reader of GET /detections of a vision node: off as shipped, and silence or a bad answer is never an all clear."""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from hydra_umc_safety_zones.vision_presence import (
    CLEAR, SEEN, UNKNOWN, VisionPresenceError, VisionPresenceSettings, fetch_presence, parse_vision_presence, read_presence,
)

ON = VisionPresenceSettings(True, "http://127.0.0.1:1/detections")


def item(label="person", confidence=0.9, age_ms=100):
    return {"label": label, "confidence": confidence, "age_ms": age_ms}


def test_absent_block_is_off():
    assert parse_vision_presence(None) is None


def test_block_is_off_unless_it_says_true():
    settings = parse_vision_presence({})
    assert settings is not None and settings.enabled is False


@pytest.mark.parametrize("config", [
    [], {"unknown": 1}, {"enabled": "yes"}, {"enabled": True}, {"enabled": True, "url": "https://x/detections"},
    {"enabled": True, "url": "http://u:p@127.0.0.1/detections"}, {"enabled": True, "url": "http://127.0.0.1/d?x=1"},
    {"labels": []}, {"labels": [""]}, {"labels": ["a"] * 17}, {"labels": "person"},
    {"minConfidence": 1.5}, {"minConfidence": True}, {"minConfidence": float("nan")},
    {"maxAgeMs": 0}, {"maxAgeMs": 60001}, {"maxAgeMs": 1.5}, {"timeoutS": 0}, {"timeoutS": 11},
])
def test_bad_blocks_are_refused(config):
    with pytest.raises(VisionPresenceError):
        parse_vision_presence(config)


def test_a_good_block():
    settings = parse_vision_presence({"enabled": True, "url": "http://127.0.0.1:8100/detections", "labels": ["person", "dog"],
                                      "minConfidence": 0.6, "maxAgeMs": 500, "timeoutS": 1})
    assert settings.labels == ("person", "dog") and settings.max_age_ms == 500
    assert settings.describe()["minConfidence"] == 0.6


def test_a_watched_label_in_view_is_seen():
    reading = read_presence({"detections": [item(), item("box")]}, ON)
    assert reading.status == SEEN and reading.labels == ("person",)


def test_nothing_watched_is_clear_not_safe():
    assert read_presence({"detections": []}, ON).status == CLEAR
    assert read_presence({"detections": [item("box")]}, ON).status == CLEAR


def test_a_weak_or_old_detection_is_not_seen():
    assert read_presence({"detections": [item(confidence=0.49)]}, ON).status == CLEAR
    assert read_presence({"detections": [item(age_ms=1001)]}, ON).status == CLEAR
    assert read_presence({"detections": [item(confidence=0.5, age_ms=1000)]}, ON).status == SEEN


@pytest.mark.parametrize("answer", [
    None, [], "x", {}, {"detections": "x"}, {"detections": [item()] * 65}, {"detections": [], "extra": 1}, {"detections": ["person"]},
    {"detections": [{"label": "person", "confidence": 0.9}]}, {"detections": [dict(item(), extra=1)]},
    {"detections": [item(label="")]}, {"detections": [item(label="x" * 101)]}, {"detections": [item(label=3)]},
    {"detections": [item(confidence=2)]}, {"detections": [item(confidence=True)]}, {"detections": [item(confidence=float("inf"))]},
    {"detections": [item(age_ms=-1)]}, {"detections": [item(age_ms=60001)]}, {"detections": [item(age_ms=1.0)]},
])
def test_a_bad_answer_is_unknown_never_clear(answer):
    assert read_presence(answer, ON).status == UNKNOWN


def test_off_settings_read_nothing():
    off = VisionPresenceSettings(False, "http://127.0.0.1:1/detections")
    assert fetch_presence(off, opener=_Boom()).status == UNKNOWN


class _Boom:
    def open(self, *args, **kwargs):
        raise AssertionError("an off reader must not touch the network")


def _serve(status, body, content_type="application/json", headers=None):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            self.send_response(status)
            for name, value in (headers or {}).items():
                self.send_header(name, value)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, VisionPresenceSettings(True, f"http://127.0.0.1:{server.server_port}/detections", timeout_s=2.0)


def _fetch(status, body, **kwargs):
    server, settings = _serve(status, body, **kwargs)
    try:
        return fetch_presence(settings)
    finally:
        server.shutdown()
        server.server_close()


def test_a_real_read_seen_and_clear():
    assert _fetch(200, json.dumps({"detections": [item()]}).encode()).status == SEEN
    assert _fetch(200, b'{"detections": []}').status == CLEAR


def test_the_route_off_at_the_node_is_unknown():
    reading = _fetch(404, b'{"error": "not found"}')
    assert reading.status == UNKNOWN and "404" in reading.reason


def test_a_redirect_is_not_followed():
    assert _fetch(302, b"", headers={"Location": "http://127.0.0.1:1/x"}).status == UNKNOWN


@pytest.mark.parametrize("body", [b"not json", b'{"detections": NaN}', b"\xff\xfe", b"x" * 20000, b'{"detections": [{"label": "a", "confidence": Infinity, "age_ms": 1}]}'])
def test_unusable_bodies_are_unknown(body):
    assert _fetch(200, body).status == UNKNOWN


def test_an_unreachable_node_is_unknown():
    assert fetch_presence(VisionPresenceSettings(True, "http://127.0.0.1:1/detections", timeout_s=0.5)).status == UNKNOWN
