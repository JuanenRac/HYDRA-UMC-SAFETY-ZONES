# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - src/hydra_umc_safety_zones/observer.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The observer of the stateful mode: the program that proves to the service that somebody is looking at the cell.

It reads a **feed** of what a tracker sees, in the frame of the zones, and sends it to the service with the observer token:
``POST /heartbeat`` (the tracker is alive, and when it last looked) and then ``POST /check`` (what it saw).

The feed is a file, or an address on this machine (or over https), that gives::

    {"evidence": "camera", "observedAt": "2026-01-01T12:00:00.000Z", "objects": [{"id": "p1", "position": {"x": 1.0, "y": 0.5, "z": 0.0}, "radiusM": 0.3}]}

or ``{"evidence": "camera", "error": "<what failed>"}`` when the tracker knows it cannot see (the ``CellPositions`` contract of the SDK). ``evidence`` says
where the data comes from. A feed that does not say it is not believed, and one that says ``"simulator"`` is believed only with ``--accept-simulated-feed``,
which is for benches: the installed unit never passes it.

It fails closed. No feed configured, a feed that cannot be read, that is old, dated in the future or malformed is sent as a failed observation, so the
service answers INHIBITED and says why; it is never turned into "nothing in the cell". A program that stops is a heartbeat that stops, which the service
also reads as INHIBITED.

``--simulate`` replays a scenario written in a file instead of a feed. It is for benches only: it says the cell is what the file says, not what is there.
The installed unit never uses it. Nothing here has been tried with a real tracker or camera.
"""
from __future__ import annotations

import argparse
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from hydra_umc_safety_zones.config import ConfigError, parse_detections
from hydra_umc_safety_zones.finite import is_finite
from hydra_umc_safety_zones.observation import CLOCK_SKEW_TOLERANCE_S

TOKEN_ENV = "SAFETY_ZONES_OBSERVER_TOKEN"
URL_ENV = "SAFETY_ZONES_OBSERVER_URL"
FEED_ENV = "SAFETY_ZONES_OBSERVER_FEED"
PERIOD_ENV = "SAFETY_ZONES_OBSERVER_PERIOD_S"
MAX_AGE_ENV = "SAFETY_ZONES_OBSERVER_MAX_AGE_S"
DEFAULT_URL = "http://127.0.0.1:8108"
DEFAULT_PERIOD_S = 0.3
DEFAULT_MAX_AGE_S = 1.0
MAX_FEED_BYTES = 256 * 1024
CAMERA, SIMULATOR = "camera", "simulator"  # the values of `evidence`
TIMEOUT_S = 1.0
_LOOPBACK = ("127.0.0.1", "localhost", "::1")


class ObserverError(ValueError):
    """The observer cannot be started with these settings."""


class FeedError(Exception):
    """The feed gives nothing that may be believed."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:  # a redirect would carry the token, or the answer, somewhere else
        return None


_OPENER = urllib.request.build_opener(_NoRedirect, urllib.request.ProxyHandler({}))


def check_address(address: str, what: str) -> str:
    """`address` when it is http on this machine or https anywhere; anything else would send the token (or take the evidence) in clear text."""
    parsed = urlparse(address)
    if parsed.scheme == "https" and parsed.hostname:
        return address.rstrip("/")
    if parsed.scheme == "http" and parsed.hostname in _LOOPBACK:
        return address.rstrip("/")
    raise ObserverError(f"{what} must be an https address, or an http address of this machine")


def _timestamp(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def parse_feed(raw: bytes, now: datetime, max_age_s: float, accept_simulated: bool = False) -> tuple[datetime, list[dict[str, Any]]]:
    """The instant and the objects of a feed answer, or FeedError. An answer without `objects` is not an empty cell."""
    if len(raw) > MAX_FEED_BYTES:
        raise FeedError("the answer of the feed is too large")
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise FeedError("the feed is not JSON") from None
    if not isinstance(data, dict):
        raise FeedError("the feed is not a JSON object")
    if data.get("error"):
        raise FeedError(f"the tracker reports: {str(data['error'])[:200]}")
    evidence = data.get("evidence")
    if evidence not in (CAMERA, SIMULATOR):
        raise FeedError(f'the feed does not say where its data comes from (evidence: "{CAMERA}" or "{SIMULATOR}")')
    if evidence == SIMULATOR and not accept_simulated:
        raise FeedError("the feed is a simulation (evidence: simulator), which does not release a cell (--accept-simulated-feed, benches only)")
    stamp = data.get("observedAt")
    if not isinstance(stamp, str):
        raise FeedError("the feed has no observedAt")
    try:
        observed = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        raise FeedError("observedAt is not an ISO 8601 time") from None
    if observed.tzinfo is None:
        raise FeedError("observedAt has no time zone")
    age = (now - observed).total_seconds()
    if age > max_age_s:
        raise FeedError(f"the last look of the tracker is {age:.1f}s old (limit {max_age_s}s)")
    if age < -CLOCK_SKEW_TOLERANCE_S:
        raise FeedError("observedAt is in the future")
    try:
        parse_detections({"objects": data["objects"]})
    except KeyError:
        raise FeedError("the feed has no objects") from None
    except (ConfigError, TypeError, ValueError) as exc:
        raise FeedError(f"invalid objects: {str(exc)[:200]}") from None
    return observed, data["objects"]


class Feed:
    """The feed named by the operator: a file path or an address."""

    def __init__(self, source: str, max_age_s: float, accept_simulated: bool = False) -> None:
        self.max_age_s = max_age_s
        self.accept_simulated = accept_simulated
        self.address = ""
        self.path: Path | None = None
        if "://" in source:
            self.address = check_address(source, "the feed")
        else:
            self.path = Path(source)

    def read(self, now: datetime) -> tuple[datetime, list[dict[str, Any]]]:
        try:
            if self.path is not None:
                with open(self.path, "rb") as stream:
                    raw = stream.read(MAX_FEED_BYTES + 1)
            else:
                with _OPENER.open(self.address, timeout=TIMEOUT_S) as answer:
                    raw = answer.read(MAX_FEED_BYTES + 1)
        except (OSError, ValueError, http.client.HTTPException) as exc:  # urllib errors are OSError
            raise FeedError(f"the feed cannot be read ({type(exc).__name__})") from None
        return parse_feed(raw, now, self.max_age_s, self.accept_simulated)


class NoFeed:
    """Nothing is configured: every look fails, so the service stays INHIBITED and says what is missing."""

    def read(self, now: datetime) -> tuple[datetime, list[dict[str, Any]]]:
        raise FeedError(f"no detection feed is configured ({FEED_ENV})")


class Simulator:
    """Replays `{"frames": [{"seconds": 2, "objects": [...]}, {"seconds": 1, "error": "camera lost"}]}`, over and over. Benches only."""

    def __init__(self, path: str, clock: Callable[[], float] = time.monotonic) -> None:
        try:
            frames = json.loads(Path(path).read_text(encoding="utf-8-sig"))["frames"]
            self.frames: list[tuple[float, list[dict[str, Any]], str]] = []
            for frame in frames:
                seconds = float(frame["seconds"])
                if not is_finite(seconds) or seconds <= 0:
                    raise ValueError("seconds must be positive")
                error = str(frame.get("error", ""))
                objects = [] if error else frame["objects"]
                parse_detections({"objects": objects})
                self.frames.append((seconds, objects, error))
            if not self.frames:
                raise ValueError("no frames")
        except (OSError, KeyError, TypeError, ValueError, AttributeError, OverflowError) as exc:
            raise ObserverError(f"the scenario cannot be used: {type(exc).__name__}: {exc}") from None
        self._clock = clock
        self._started = clock()

    def read(self, now: datetime) -> tuple[datetime, list[dict[str, Any]]]:
        at = (self._clock() - self._started) % sum(seconds for seconds, _, _ in self.frames)
        for frame in self.frames:
            if at < frame[0]:
                break
            at -= frame[0]
        _, objects, error = frame
        if error:
            raise FeedError(f"the scenario says: {error[:200]}")
        return now - timedelta(milliseconds=1), objects


class Observer:
    def __init__(self, source: Any, url: str, token: str, max_age_s: float, period_s: float = DEFAULT_PERIOD_S, now: Callable[[], datetime] = lambda: datetime.now(timezone.utc)) -> None:
        self.source = source
        self.url = check_address(url, "the address of the service")
        self.max_age_s = max_age_s
        self.period_s = period_s
        self._token = token
        self._now = now

    def _post(self, route: str, body: dict[str, Any]) -> dict[str, Any]:
        request = urllib.request.Request(
            self.url + route,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self._token}"},
            method="POST",
        )
        with _OPENER.open(request, timeout=TIMEOUT_S) as answer:
            data = json.loads(answer.read(MAX_FEED_BYTES))
        return data if isinstance(data, dict) else {}

    def step(self) -> str:
        """One look. The line that says what happened (the verdict of the service, or why it could not be asked)."""
        now = self._now()
        failure = ""
        observed: datetime | None = None
        objects: list[dict[str, Any]] = []
        try:
            observed, objects = self.source.read(now)
        except FeedError as exc:
            failure = str(exc)
        heartbeat: dict[str, Any] = {"active": True, "observedAt": None if failure else _timestamp(observed or now), "maxAgeSeconds": self.max_age_s}
        if failure:
            heartbeat["error"] = failure
        try:
            self._post("/heartbeat", heartbeat)
            verdict = self._post("/check", {"detections": {"objects": objects}})
        except urllib.error.HTTPError as exc:
            hint = " (is this the observer token of the service, and is the service stateful?)" if exc.code in (401, 404) else ""
            return f"the service refused: HTTP {exc.code}{hint}"
        except (OSError, ValueError, http.client.HTTPException) as exc:
            return f"the service cannot be reached ({type(exc).__name__})"
        state = str(verdict.get("state", "unknown"))
        return f"{state}: {failure}" if failure else state


def build_observer(args: argparse.Namespace, environ: dict[str, str]) -> Observer:
    if args.simulate and (args.feed or environ.get(FEED_ENV, "").strip()):
        raise ObserverError("--simulate and a feed exclude each other")
    if args.accept_simulated_feed and args.simulate:
        raise ObserverError("--accept-simulated-feed is about a feed; --simulate reads none")
    if args.token_file:
        try:
            token = Path(args.token_file).read_text(encoding="utf-8-sig").strip()
        except (OSError, UnicodeDecodeError) as exc:
            raise ObserverError(f"the token file cannot be read ({type(exc).__name__})") from None
    else:
        token = environ.get(TOKEN_ENV, "").strip()
    if not token or any(c.isspace() or not c.isprintable() or ord(c) > 126 for c in token):
        raise ObserverError(f"no usable observer token: set {TOKEN_ENV} or --token-file")
    try:
        period = float(args.period if args.period is not None else environ.get(PERIOD_ENV, "").strip() or DEFAULT_PERIOD_S)
        max_age = float(args.max_age if args.max_age is not None else environ.get(MAX_AGE_ENV, "").strip() or DEFAULT_MAX_AGE_S)
    except ValueError:
        raise ObserverError("the period and the maximum age are numbers of seconds") from None
    if not (is_finite(period) and 0.05 <= period <= 10 and is_finite(max_age) and 0.05 <= max_age <= 60):
        raise ObserverError("the period is 0.05 to 10 seconds and the maximum age 0.05 to 60")
    feed = args.feed or environ.get(FEED_ENV, "").strip()
    source: Any = Simulator(args.simulate) if args.simulate else Feed(feed, max_age, args.accept_simulated_feed) if feed else NoFeed()
    return Observer(source, args.url or environ.get(URL_ENV, "").strip() or DEFAULT_URL, token, max_age, period)


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--url", default="", help=f"the service (default: {URL_ENV} or {DEFAULT_URL})")
    parser.add_argument("--feed", default="", help=f"a file or an address that gives what the tracker sees (default: {FEED_ENV}); without one the cell stays INHIBITED")
    parser.add_argument("--token-file", default="", help=f"file with the observer token (default: the {TOKEN_ENV} environment variable)")
    parser.add_argument("--period", type=float, default=None, help=f"seconds between two looks (default: {PERIOD_ENV} or {DEFAULT_PERIOD_S})")
    parser.add_argument("--max-age", type=float, default=None, help=f"the oldest look of the tracker that counts, in seconds (default: {MAX_AGE_ENV} or {DEFAULT_MAX_AGE_S})")
    parser.add_argument("--simulate", default="", help="BENCH ONLY: replay a scenario file instead of a feed; the cell is what the file says, not what is there")
    parser.add_argument("--accept-simulated-feed", action="store_true", help='BENCH ONLY: believe a feed that says "evidence": "simulator" (a simulated camera); without this the cell stays INHIBITED')
    parser.add_argument("--count", type=int, default=0, help="stop after this many looks (default: never)")


def run(args: argparse.Namespace, environ: dict[str, str] | None = None, sleep: Callable[[float], None] = time.sleep) -> int:
    try:
        observer = build_observer(args, dict(os.environ) if environ is None else environ)
    except ObserverError as exc:
        print(f"[safety-observer] fatal: {exc}", file=sys.stderr)
        return 2
    if args.simulate:
        print("[safety-observer] WARNING: SIMULATION: the observations come from a file, not from the cell. Never use this on a machine that can move.", file=sys.stderr)
    elif args.accept_simulated_feed:
        print("[safety-observer] WARNING: SIMULATION: a simulated feed is accepted, so the observations may not be of the cell. Never use this on a machine that can move.", file=sys.stderr)
    elif isinstance(observer.source, NoFeed):
        print(f"[safety-observer] WARNING: no detection feed ({FEED_ENV}): the cell stays INHIBITED until one is configured", file=sys.stderr)
    print(f"[safety-observer] reporting to {observer.url}", flush=True)
    last = ""
    looks = 0
    try:
        while True:
            line = observer.step()
            if line.split(" is ")[0] != last.split(" is ")[0]:  # an age that grows is not news
                print(f"[safety-observer] {line}", flush=True)
                last = line
            looks += 1
            if args.count and looks >= args.count:
                return 0
            sleep(observer.period_s)
    except KeyboardInterrupt:
        return 0
