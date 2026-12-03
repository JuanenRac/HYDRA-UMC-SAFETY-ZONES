# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - src/hydra_umc_safety_zones/motion_limit.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The speed limit of the tool that the motion request of version 2.0 of HYDRA-UMC-SERVER applied, taken as the tool speed of the zones. Off by default.

``POST /check`` already grows the zones by the distance the tool travels while the cell stops (``toolVelocityMps``). A server that carries out a motion request tells which
limit of the speed of the tool center point it applied (``tcp_speed_limit_mm_s``, at most 250). With ``motionLimit.enabled`` in the zones file this service reads it from the
optional field ``motionLimitMmS`` of ``POST /check`` and grows the zones by the larger of that limit and the measured speed, if one is given. Evidence: simulator.

- That speed is an ORDER, not a measurement: a robot may be slower (the zones are then larger than needed, never smaller) or faulty and faster (a measured speed above the limit wins).
- A value that is not known is never safe. With the option on and no limit and no measured speed, the hard ceiling of 250 mm/s is used, never zero. A limit that is not a finite number
  from above 0 to the ceiling (zero, negative, text, a boolean, above 250) is refused: the check is refused whole, nothing is clipped to something that looks safe.
- With the option off (the default) the verdict is the one of every earlier version, and a request that sends ``motionLimitMmS`` is refused so that nobody believes it was used.
- The emergency stop does not depend on this: it is the ordinary verdict of the zones and the gates.
"""
from __future__ import annotations

from dataclasses import dataclass

from .config import ConfigError
from .finite import is_finite

HARD_TCP_SPEED_MM_S = 250.0
_FIELDS = {"enabled"}


class MotionLimitConfigError(ValueError):
    """The ``motionLimit`` settings of the zones file are not valid."""


@dataclass(frozen=True)
class MotionLimitSettings:
    enabled: bool = False


def parse_motion_limit_settings(data: object) -> MotionLimitSettings:
    """Reads the optional ``motionLimit`` object; absent means off. Anything unknown or malformed is refused."""
    if data is None:
        return MotionLimitSettings()
    if not isinstance(data, dict):
        raise MotionLimitConfigError("motionLimit must be a JSON object")
    unknown = sorted(set(data) - _FIELDS)
    if unknown:
        raise MotionLimitConfigError(f"motionLimit has unknown field(s): {unknown}")
    enabled = data.get("enabled", False)
    if not isinstance(enabled, bool):
        raise MotionLimitConfigError(f"motionLimit.enabled must be true or false, got {enabled!r}")
    return MotionLimitSettings(enabled=enabled)


def parse_motion_limit(value: object) -> float:
    """The limit in millimeters per second: a finite number above 0 and at most the hard ceiling. Never converted, clipped or defaulted."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError("motionLimitMmS must be a number")
    if not is_finite(value):
        raise ConfigError("motionLimitMmS must be finite")
    if value <= 0:
        raise ConfigError("motionLimitMmS must be above 0: zero is not a limit that stops and not a limit that is lifted")
    if value > HARD_TCP_SPEED_MM_S:
        raise ConfigError(f"motionLimitMmS must be at most {HARD_TCP_SPEED_MM_S:g}")
    return float(value)


def effective_tool_velocity_mps(measured_mps: float | None, limit_mm_s: object | None, settings: MotionLimitSettings) -> float | None:
    """The tool speed the zones are grown for. Unchanged (``None`` stays ``None``) while the option is off; with it on, the larger of the limit and the measured speed."""
    if not settings.enabled:
        if limit_mm_s is not None:
            raise ConfigError("motionLimitMmS needs motionLimit.enabled in the zones file: this service does not use it")
        return measured_mps
    limit_mps = (HARD_TCP_SPEED_MM_S if limit_mm_s is None else parse_motion_limit(limit_mm_s)) / 1000.0
    return limit_mps if measured_mps is None else max(limit_mps, measured_mps)
