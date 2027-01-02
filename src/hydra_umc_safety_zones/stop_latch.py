# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - src/hydra_umc_safety_zones/stop_latch.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""An optional latch of the stop: after a danger the verdict stays a stop until somebody rearms the service.

Off by default (``serve --stop-latch``). Without it the service is ready again by the first clear verdict, and who keeps the stop is the consumer
(the HYDRA brain does, other readers may not). With it on, every verdict after a danger is answered ``SAFE_STOP`` until ``POST /rearm``, which is
accepted only when the checks have been clear, without a break, for at least ``min_clear_s`` seconds. The latch lives in memory: a restart of the
service starts unlatched (and with no verdict, which no consumer reads as ready).
"""
from __future__ import annotations

import threading

DEFAULT_MIN_CLEAR_S = 2.0

LATCHED_REASON = "stop latched after a danger: clear the cell and rearm (POST /rearm)"


class StopLatch:
    def __init__(self, min_clear_s: float = DEFAULT_MIN_CLEAR_S) -> None:
        if not 0.0 <= min_clear_s <= 3600.0:  # also refuses NaN
            raise ValueError(f"the minimum clear time of the stop latch must be from 0 to 3600 seconds, got {min_clear_s!r}")
        self.min_clear_s = float(min_clear_s)
        self._lock = threading.Lock()
        self._latched = False
        self._clear_since: float | None = None
        self._last_clear: float | None = None

    @property
    def latched(self) -> bool:
        with self._lock:
            return self._latched

    def apply(self, response: dict, now: float) -> None:
        """Look at one verdict and, while latched, turn it into a stop (in place). A failure (``FAULT``) keeps its own state."""
        sdk = response.get("sdkSafetyState")
        if not isinstance(sdk, dict):
            return
        state = sdk.get("state")
        with self._lock:
            if state == "SAFE_STOP":
                self._latched = True
                self._clear_since = None
            elif state == "READY":
                if self._clear_since is None:
                    self._clear_since = now
                self._last_clear = now
            else:
                self._clear_since = None
            if not self._latched:
                return
        response["stopLatched"] = True
        # a running machine is not "only inhibited" while the stop is latched: these marks would keep the safe heartbeat alive
        response.pop("armorInhibitOnly", None)
        response.pop("droidInhibitOnly", None)
        if state in ("SAFE_STOP", "FAULT"):
            return
        response["sdkSafetyState"] = {**sdk, "state": "SAFE_STOP"}
        if "state" in response:
            response["state"] = "danger"
        response["reason"] = f"{LATCHED_REASON}; now: {response.get('reason')}"

    def rearm(self, now: float, max_age_s: float) -> str | None:
        """Lift the latch. Returns None when it is lifted (or was not set), or why it is refused. ``max_age_s`` 0: a clear verdict never expires."""
        with self._lock:
            if not self._latched:
                return None
            if self._clear_since is None or self._last_clear is None:
                return "the last check is not clear"
            if max_age_s and now - self._last_clear > max_age_s:
                return "no recent check says the cell is clear"
            if now - self._clear_since < self.min_clear_s:
                return f"the cell has not been clear for {self.min_clear_s:g} s yet"
            self._latched = False
            return None
