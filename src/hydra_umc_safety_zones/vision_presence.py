# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - src/hydra_umc_safety_zones/vision_presence.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Reads what a vision node says is in front of its camera (`GET /detections`, the `VisibleDetections` contract of the SDK) and turns it into one reading.

The answer has labels, confidences and ages but no positions, so it can never place an object in a zone. What it can say is that something to watch (by default a
person) is in view right now, and a reader that acts on it must never read silence as safety. A reading is therefore one of three:

* `seen`: a watched label is in view with at least the confidence asked for, not older than the limit;
* `clear`: the answer is valid and nothing watched is in view with that confidence and age (which says nothing about what the camera cannot see);
* `unknown`: the node cannot be reached, refused the read (the route is off at the node: 404), answered too slowly, too much, or something that does not
  validate. `unknown` is never `clear`.

Everything here is OFF as shipped: the settings are `None` unless the `visionPresence` block of the configuration says `enabled: true`, and nothing in this module
is called by the verdict of the service yet; what a `seen` or an `unknown` reading does to the verdict is a decision of the owner that is not taken. Only
standard library; the checks of the contract are written here so that the service keeps no dependency on the SDK package.
"""
from __future__ import annotations

import http.client
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse
from hydra_umc_safety_zones.finite import is_finite

DEFAULT_LABELS = ("person",)
DEFAULT_MIN_CONFIDENCE = 0.5
DEFAULT_MAX_AGE_MS = 1000
DEFAULT_TIMEOUT_S = 0.5
MAX_BODY_BYTES = 16384
MAX_ITEMS = 64
MAX_AGE_LIMIT_MS = 60_000
MAX_LABELS = 16
KEYS = {"enabled", "url", "labels", "minConfidence", "maxAgeMs", "timeoutS"}
SEEN, CLEAR, UNKNOWN = "seen", "clear", "unknown"


class VisionPresenceError(ValueError):
    """The `visionPresence` configuration or an answer of the node cannot be used."""


@dataclass(frozen=True)
class VisionPresenceSettings:
    enabled: bool
    url: str
    labels: tuple[str, ...] = DEFAULT_LABELS
    min_confidence: float = DEFAULT_MIN_CONFIDENCE
    max_age_ms: int = DEFAULT_MAX_AGE_MS
    timeout_s: float = DEFAULT_TIMEOUT_S

    def describe(self) -> dict[str, Any]:
        return {"enabled": self.enabled, "url": self.url, "labels": list(self.labels), "minConfidence": self.min_confidence,
                "maxAgeMs": self.max_age_ms, "timeoutS": self.timeout_s}


@dataclass(frozen=True)
class PresenceReading:
    status: str
    labels: tuple[str, ...] = ()
    reason: str = ""


def parse_vision_presence(config: object) -> VisionPresenceSettings | None:
    """The optional `visionPresence` block. None when absent; `enabled` is false unless the block says true; an enabled block needs a loopback or private URL."""
    if config is None:
        return None
    if not isinstance(config, dict) or set(config) - KEYS:
        raise VisionPresenceError(f"visionPresence is an object with the keys {sorted(KEYS)}")
    enabled = config.get("enabled", False)
    if not isinstance(enabled, bool):
        raise VisionPresenceError("visionPresence.enabled must be true or false")
    url = config.get("url", "")
    if not isinstance(url, str) or (enabled and not _usable_url(url)):
        raise VisionPresenceError("visionPresence.url must be an http URL with a host, no user name and no query, when the block is enabled")
    labels = config.get("labels", list(DEFAULT_LABELS))
    if not isinstance(labels, list) or not 1 <= len(labels) <= MAX_LABELS or any(not isinstance(item, str) or not 1 <= len(item) <= 100 for item in labels):
        raise VisionPresenceError(f"visionPresence.labels is a list of 1 to {MAX_LABELS} texts of 1 to 100 characters")
    confidence = config.get("minConfidence", DEFAULT_MIN_CONFIDENCE)
    if type(confidence) not in (int, float) or not is_finite(confidence) or not 0 <= confidence <= 1:
        raise VisionPresenceError("visionPresence.minConfidence must be a number from 0 to 1")
    age = config.get("maxAgeMs", DEFAULT_MAX_AGE_MS)
    if type(age) is not int or not 1 <= age <= MAX_AGE_LIMIT_MS:
        raise VisionPresenceError(f"visionPresence.maxAgeMs must be an integer from 1 to {MAX_AGE_LIMIT_MS}")
    timeout = config.get("timeoutS", DEFAULT_TIMEOUT_S)
    if type(timeout) not in (int, float) or not is_finite(timeout) or not 0 < timeout <= 10:
        raise VisionPresenceError("visionPresence.timeoutS must be a number above 0 and at most 10")
    return VisionPresenceSettings(enabled, url, tuple(labels), float(confidence), age, float(timeout))


def _usable_url(url: str) -> bool:
    parts = urlparse(url)
    return parts.scheme == "http" and bool(parts.hostname) and not parts.username and not parts.password and not parts.query and not parts.fragment


def read_presence(answer: object, settings: VisionPresenceSettings) -> PresenceReading:
    """The reading of an answer already parsed from JSON. Anything that is not the closed `VisibleDetections` shape is `unknown`, never `clear`."""
    problem = _contract_problem(answer)
    if problem:
        return PresenceReading(UNKNOWN, reason=problem)
    watched = set(settings.labels)
    seen = sorted({item["label"] for item in answer["detections"]  # type: ignore[index]
                   if item["label"] in watched and item["confidence"] >= settings.min_confidence and item["age_ms"] <= settings.max_age_ms})
    if seen:
        return PresenceReading(SEEN, tuple(seen))
    return PresenceReading(CLEAR)


def fetch_presence(settings: VisionPresenceSettings, opener: Any = None) -> PresenceReading:
    """Read the node once. The read is bounded (time and size), follows no redirect and fails to `unknown` on any error. Off settings read nothing."""
    if not settings.enabled:
        return PresenceReading(UNKNOWN, reason="the presence reader is off")
    use = opener or urllib.request.build_opener(_NoRedirect)
    try:
        request = urllib.request.Request(settings.url, headers={"Accept": "application/json"}, method="GET")
        with use.open(request, timeout=settings.timeout_s) as response:
            if getattr(response, "status", 200) != 200:
                return PresenceReading(UNKNOWN, reason=f"the node answered {response.status}")
            body = response.read(MAX_BODY_BYTES + 1)
    except urllib.error.HTTPError as error:
        return PresenceReading(UNKNOWN, reason=f"the node answered {error.code}")
    except (OSError, ValueError, http.client.HTTPException) as error:
        return PresenceReading(UNKNOWN, reason=f"the node cannot be read: {type(error).__name__}")
    if len(body) > MAX_BODY_BYTES:
        return PresenceReading(UNKNOWN, reason="the answer is too large")
    try:
        answer = json.loads(body.decode("utf-8"), parse_constant=_refuse_constant)
    except (ValueError, UnicodeDecodeError):
        return PresenceReading(UNKNOWN, reason="the answer is not JSON")
    return read_presence(answer, settings)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: object, **kwargs: object) -> None:  # type: ignore[override]
        return None


def _refuse_constant(name: str) -> object:
    raise ValueError(f"{name} is not a JSON number")


def _contract_problem(answer: object) -> str:
    """Why the answer is not a `VisibleDetections` (empty when it is). The same rules as the closed schema of the SDK."""
    if not isinstance(answer, dict) or set(answer) != {"detections"}:
        return "the answer is not an object with exactly detections"
    items = answer["detections"]
    if not isinstance(items, list) or len(items) > MAX_ITEMS:
        return f"detections must be a list of at most {MAX_ITEMS}"
    for item in items:
        if not isinstance(item, dict) or set(item) != {"label", "confidence", "age_ms"}:
            return "a detection must have exactly label, confidence and age_ms"
        label, confidence, age = item["label"], item["confidence"], item["age_ms"]
        if not isinstance(label, str) or not 1 <= len(label) <= 100:
            return "label must be a text of 1 to 100 characters"
        if type(confidence) not in (int, float) or not is_finite(confidence) or not 0 <= confidence <= 1:
            return "confidence must be a number from 0 to 1"
        if type(age) is not int or not 0 <= age <= MAX_AGE_LIMIT_MS:
            return f"age_ms must be an integer from 0 to {MAX_AGE_LIMIT_MS}"
    return ""
